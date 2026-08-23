"""The demo, driven through a real browser.

Everything here is about the layer the backend suite cannot see: whether the ES
modules load, the hash router resolves, and the page renders what the API
returned. The assertions therefore look at visible text, not at JSON - if a
value is correct in the response but never reaches the screen, this suite is the
only thing that will notice.

Run:  python -m pytest tests/e2e/test_browser_smoke.py
      python -m playwright install chromium     # once, if the browser is missing

A server is started automatically on a free port. Set SAMVADZONE_BASE_URL to
test an instance you are already running.
"""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import sign_in

CLOSURE = "scn-commercial-road-closure"
CHALLENGE = "scn-distance-constraint-challenge"


def open_scenario(page, scenario_id):
    page.goto(f"/#/scenarios/{scenario_id}")
    page.wait_for_selector(".page-head h1", timeout=15000)
    page.wait_for_selector("#plans-region", timeout=15000)


def run_optimiser(page):
    page.click("[data-action='optimise']")
    # The optimiser genuinely runs; three MILP solves take a moment.
    page.wait_for_selector(
        "#no-feasible-assignment, .plan-card, #optimisation-error", timeout=60000
    )


# ------------------------------------------------------------------ shell


def test_application_loads_and_committee_can_sign_in(page):
    page.goto("/")
    expect(page.locator("#login-form")).to_be_visible()
    sign_in(page, "committee")
    expect(page.locator(".app-shell")).to_be_visible()
    expect(page.locator(".brand-text")).to_contain_text("Committee console")
    # The honesty banner is part of the product, not decoration.
    expect(page.locator(".prototype-banner")).to_contain_text("synthetic data")


def test_dashboard_shows_live_figures_not_placeholders(committee_page):
    page = committee_page
    page.wait_for_selector(".kpi", timeout=15000)
    values = page.locator(".kpi .value").all_inner_texts()
    assert values, "the dashboard must render KPIs"
    assert any(re.search(r"\d", v) for v in values), "KPIs must carry real numbers"

    # Cross-check one figure against the API rather than trusting the digits.
    zones = page.evaluate(
        """async () => (await fetch('/api/zones/occupancy', {
             headers: { Authorization: 'Bearer ' + sessionStorage.getItem('sz_token') },
           }).then((r) => r.json())).length"""
    )
    expect(page.locator("body")).to_contain_text(str(zones))


def test_both_demo_scenarios_are_listed(committee_page):
    page = committee_page
    page.goto("/#/scenarios")
    page.wait_for_selector("table, .card-list", timeout=15000)
    expect(page.locator("body")).to_contain_text("Commercial Road Market Closure")
    expect(page.locator("body")).to_contain_text("Distance Constraint Challenge")


# ------------------------------------------------- scenario 1: it works


def test_successful_scenario_produces_visible_plans_and_assignments(committee_page):
    page = committee_page
    open_scenario(page, CLOSURE)
    expect(page.locator(".page-head h1")).to_contain_text("Commercial Road Market Closure")
    expect(page.locator("body")).to_contain_text("Displaced traders")

    run_optimiser(page)

    cards = page.locator(".plan-card")
    expect(cards).to_have_count(3)
    expect(page.locator("#no-feasible-assignment")).to_have_count(0)

    # Each plan states a trade-off and a measured total, not a bare label.
    expect(cards.first).to_contain_text("Total displacement")
    expect(cards.first).to_contain_text("Worst single move")
    expect(cards.first).to_contain_text("Preferences met")
    assert re.search(r"\d", cards.first.inner_text())

    # And the chosen plan's actual assignments reach the screen.
    page.locator(".plan-card [data-action='select']").first.click()
    page.wait_for_selector("#assign-table table, #assign-table .card-list", timeout=30000)
    expect(page.locator("#assign-table")).to_contain_text("V-1")


# ------------------------------------------- scenario 2: it refuses, and says why


def test_infeasible_scenario_states_the_constraint_before_it_is_run(committee_page):
    page = committee_page
    open_scenario(page, CHALLENGE)
    expect(page.locator("body")).to_contain_text("MAX RELOCATION DISTANCE")
    expect(page.locator("body")).to_contain_text("800 m")


def test_infeasible_scenario_reports_no_feasible_assignment(committee_page):
    page = committee_page
    open_scenario(page, CHALLENGE)
    run_optimiser(page)

    panel = page.locator("#no-feasible-assignment")
    expect(panel).to_be_visible()
    expect(panel).to_contain_text(re.compile("No feasible assignment", re.I))


def test_the_refusal_reads_as_a_result_not_a_crash(committee_page):
    page = committee_page
    open_scenario(page, CHALLENGE)
    run_optimiser(page)

    panel = page.locator("#no-feasible-assignment")
    expect(panel).to_contain_text("proved, not failed")
    expect(panel).to_contain_text("This is a result, not an error")
    expect(panel).to_contain_text("OPTIMAL")
    # An optimisation *error* is a different state and must not be shown here.
    expect(page.locator("#optimisation-error")).to_have_count(0)


def test_the_refusal_shows_the_constraint_and_the_real_distances(committee_page):
    page = committee_page
    open_scenario(page, CHALLENGE)
    run_optimiser(page)
    panel = page.locator("#no-feasible-assignment")

    expect(panel).to_contain_text("Max relocation distance")
    expect(panel).to_contain_text("800 m")
    expect(panel).to_contain_text("scenario policy cap")
    expect(panel).to_contain_text("maximum relocation distance")

    expect(panel).to_contain_text("Affected traders")
    expect(panel).to_contain_text("Candidate zones evaluated")

    # Every evaluated zone, with a measured distance and a verdict.
    rows = panel.locator("table tbody tr")
    assert rows.count() >= 3, "the committee must see what was rejected"
    body = panel.inner_text()
    for code in ("Z-01", "Z-02", "Z-03", "Z-04", "Z-05"):
        assert code in body, f"{code} missing from the candidate breakdown"
    assert "not eligible" in body.lower()
    assert re.search(r"[\d.]+ km|\d{3,} m", body), "real distances must be shown"


def test_the_refusal_recommends_but_does_not_act(committee_page):
    page = committee_page
    open_scenario(page, CHALLENGE)
    run_optimiser(page)
    panel = page.locator("#no-feasible-assignment")

    expect(panel).to_contain_text("WHAT WOULD MAKE A PLAN POSSIBLE")
    expect(panel).to_contain_text(re.compile(r"Raise the maximum relocation distance", re.I))
    expect(panel).to_contain_text("Nothing has been changed")


def test_no_fake_assignments_appear_for_the_infeasible_scenario(committee_page):
    """The point of the whole demonstration: nothing is invented to fill the page."""
    page = committee_page
    open_scenario(page, CHALLENGE)
    run_optimiser(page)

    expect(page.locator(".plan-card")).to_have_count(0)
    expect(page.locator("#assign-table")).to_have_count(0)
    expect(page.locator("[data-action='publish']")).to_have_count(0)
    expect(page.locator("[data-action='approve']")).to_have_count(0)

    body = page.locator("#plans-region").inner_text()
    assert "Total displacement" not in body, "no metrics for a plan that does not exist"
    for code in ("V-201", "V-202", "V-203"):
        assert f"{code} →" not in body and f"{code} -&gt;" not in body


# ------------------------------------------------------------------ vendor


@pytest.fixture
def published_plan(committee_page):
    """Put a shared allocation in front of V-101, the way the demo does.

    Done through the committee UI rather than by writing records, so the vendor
    test exercises a state the product can actually reach.
    """
    page = committee_page
    open_scenario(page, CLOSURE)
    run_optimiser(page)
    page.locator(".plan-card [data-action='select']").first.click()
    page.wait_for_selector("[data-action='publish']:not([disabled])", timeout=30000)
    page.click("[data-action='publish']")
    page.wait_for_selector(".toast-stack .toast", timeout=20000)
    return page


def test_vendor_sees_their_own_allocation_in_the_browser(published_plan, page):
    sign_in(page, "v-101")
    expect(page.locator(".brand-text")).to_contain_text("Vendor portal")
    page.wait_for_selector(".vendor-shell", timeout=15000)
    expect(page.locator(".v-hero")).to_contain_text("V-101")
    # The portal is a different product, not the console with items hidden.
    expect(page.locator(".sidenav")).to_have_count(0)

    # It renders Tamil first, so assert on the shape of the answer rather than
    # on English wording: the trader is shown a zone and a distance, and given
    # something to do about it.
    shell = page.locator(".vendor-shell")
    expect(shell).to_contain_text(re.compile(r"Z-0\d"))
    expect(shell.locator(".v-big-num")).to_be_visible()
    assert re.search(r"[\d.]+\s*(m|km)", shell.locator(".v-big-num").inner_text())
    expect(page.locator("[data-accept]")).to_be_visible()
    expect(page.locator("[data-why]")).to_be_visible()

    # And the trade-off explanation is reachable without leaving the page.
    page.click("[data-why]")
    page.wait_for_selector(".modal-scrim .modal", timeout=20000)


def test_vendor_cannot_reach_committee_pages_through_the_url(page):
    """Belt to the backend's braces. Server-side authorisation stays the authority;
    this only checks the UI does not hand a vendor a console page by accident."""
    sign_in(page, "v-101")
    page.goto("/#/vendors")
    page.wait_for_timeout(1200)
    body = page.locator("body").inner_text()
    assert "V-102" not in body, "another vendor's record must never render here"
    assert "Karthik Raja" not in body
