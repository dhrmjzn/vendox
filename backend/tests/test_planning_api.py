"""Dashboard, scenario detail, plan comparison and grounded explanation."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.ai.grounded import ExplanationFacts, RuleCheck, render_template, ungrounded_numbers
from app.main import app
from app.services.mock_store import db

PASSWORD = db.DEMO_PASSWORD


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def auth(client: TestClient, username: str) -> dict[str, str]:
    resp = client.post("/api/auth/login", json={"username": username, "password": PASSWORD})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture(scope="module")
def planned(client):
    """A scenario with three plans generated, shared across the tests below."""
    committee = auth(client, "committee")
    scenario = client.post(
        "/api/scenarios/create",
        json={"raw_description": "Commercial Road Market closed 14 days for storm-drain work"},
        headers=committee,
    ).json()
    plans = client.post(
        f"/api/scenarios/{scenario['id']}/run-optimization", headers=committee
    ).json()
    return {"headers": committee, "scenario": scenario, "plans": plans}


# --------------------------------------------------------------------------
# dashboard
# --------------------------------------------------------------------------


def test_dashboard_numbers_come_from_the_repository(client, planned):
    body = client.get("/api/dashboard/summary", headers=planned["headers"]).json()

    assert body["active_vendors"] == len(db.vendors)
    assert body["total_zones"] == len(db.zones)
    assert body["available_slots"] == sum(z.available_capacity for z in db.zones.values())
    assert body["total_capacity"] == sum(z.total_capacity for z in db.zones.values())
    assert body["plans_generated"] == len(db.plans)


def test_dashboard_is_committee_only(client):
    assert client.get("/api/dashboard/summary", headers=auth(client, "v-101")).status_code == 403
    assert client.get("/api/dashboard/summary").status_code == 401


def test_dashboard_surfaces_what_needs_attention(client, planned):
    body = client.get("/api/dashboard/summary", headers=planned["headers"]).json()
    kinds = {item["kind"] for item in body["needs_attention"]}
    # Plans exist but none published yet, so that should be flagged.
    assert kinds, "a dashboard that never asks for action is just decoration"
    assert all(item["route"].startswith("#/") for item in body["needs_attention"])


def test_zone_occupancy_is_internally_consistent(client, planned):
    for zone in client.get("/api/zones/occupancy", headers=planned["headers"]).json():
        assert zone["available_capacity"] == zone["total_capacity"] - zone["occupied_slots"]
        assert 0 <= zone["utilisation_pct"] <= 100


# --------------------------------------------------------------------------
# scenario detail
# --------------------------------------------------------------------------


def test_scenario_detail_lists_affected_vendors_and_candidates(client, planned):
    detail = client.get(
        f"/api/scenarios/{planned['scenario']['id']}", headers=planned["headers"]
    ).json()

    affected_ids = set(planned["scenario"]["affected_zone_ids"])
    expected = [v for v in db.vendors.values() if v.current_zone_id in affected_ids]
    assert len(detail["affected_vendors"]) == len(expected)

    assert detail["candidate_zones"], "planning needs somewhere to put people"
    for candidate in detail["candidate_zones"]:
        assert candidate["zone_id"] not in affected_ids, "a closed zone is not a candidate"
        assert candidate["eligible_vendor_count"] + candidate["blocked_vendor_count"] > 0


def test_blocked_candidates_carry_a_reason(client, planned):
    detail = client.get(
        f"/api/scenarios/{planned['scenario']['id']}", headers=planned["headers"]
    ).json()
    blocked = [c for c in detail["candidate_zones"] if c["blocked_vendor_count"]]
    assert blocked, "this fixture should have some ineligible pairings"
    assert all(c["block_reasons"] for c in blocked), "a rejection must say why"


# --------------------------------------------------------------------------
# plan comparison
# --------------------------------------------------------------------------


def test_three_plans_are_generated_with_trade_off_notes(client, planned):
    plans = planned["plans"]
    assert len(plans) == 3
    assert len({p["objective_type"] for p in plans}) == 3
    for plan in plans:
        assert plan["trade_off_note"], "a plan must say what it costs, not just what it wins"


def test_preference_aware_plan_actually_satisfies_more_preferences(client, planned):
    """Guards against the three objectives collapsing into the same answer."""
    by_objective = {p["objective_type"]: p for p in planned["plans"]}
    cheapest = by_objective["min_total_distance"]
    preferred = by_objective["preference_aware"]

    assert (
        preferred["preference_satisfaction_pct"] > cheapest["preference_satisfaction_pct"]
    ), "the preference-aware plan must differ from the cheapest one"
    assert preferred["total_displacement_m"] >= cheapest["total_displacement_m"], (
        "and it should cost something - otherwise the cheapest plan was not optimal"
    )


def test_fairness_plan_never_has_a_worse_tail_than_the_cheapest(client, planned):
    by_objective = {p["objective_type"]: p for p in planned["plans"]}
    assert (
        by_objective["fairness_balanced"]["max_displacement_m"]
        <= by_objective["min_total_distance"]["max_displacement_m"] + 1e-6
    )


def test_plan_diff_reports_who_moved_and_what_it_cost(client, planned):
    a, c_plan = planned["plans"][0], planned["plans"][2]
    diff = client.get(
        f"/api/plans/{a['id']}/diff/{c_plan['id']}", headers=planned["headers"]
    ).json()

    assert diff["moved"], "these two plans should differ"
    assert diff["unchanged_count"] >= 0
    assert diff["narrative"]
    for move in diff["moved"]:
        assert move["from_zone"] != move["to_zone"]

    total = len(diff["moved"]) + diff["unchanged_count"]
    assert total == len([x for x in c_plan["assignments"] if x["assigned_zone_id"]])


def test_plan_diff_is_committee_only(client, planned):
    a, b = planned["plans"][0], planned["plans"][1]
    resp = client.get(f"/api/plans/{a['id']}/diff/{b['id']}", headers=auth(client, "v-101"))
    assert resp.status_code == 403


# --------------------------------------------------------------------------
# grounded explanation
# --------------------------------------------------------------------------


def test_explanation_is_grounded_in_the_facts_it_reports(client, planned):
    plan = planned["plans"][0]
    assignment = plan["assignments"][0]
    body = client.get(
        f"/api/plans/{plan['id']}/assignments/{assignment['id']}/explain",
        headers=planned["headers"],
    ).json()

    assert body["explanation_en"] and body["explanation_ta"]
    assert body["source"] in ("model", "template")
    assert body["rule_checks"], "the explanation must show which checks ran"

    # The distance quoted must be the distance the optimiser actually used.
    assert str(int(assignment["displacement_distance_m"])) in body["explanation_en"]


def test_vendor_cannot_ask_about_another_vendors_assignment(client, planned):
    plan = planned["plans"][0]
    someone_else = next(
        a for a in plan["assignments"] if a["vendor_code"] != "V-101"
    )
    resp = client.get(
        f"/api/plans/{plan['id']}/assignments/{someone_else['id']}/explain",
        headers=auth(client, "v-101"),
    )
    assert resp.status_code == 404


def test_validator_accepts_numbers_that_come_from_the_facts():
    facts = ExplanationFacts(
        vendor_code="V-101", vendor_name="A", vendor_category="flowers",
        current_zone_name="Old", assigned_zone_code="Z-05", assigned_zone_name="New",
        distance_m=868, distance_limit_m=1500,
        zone_available_before=12, zone_available_after=3,
        preference_rank=0, plan_name="Plan A", objective="min_total_distance",
        rule_checks=[RuleCheck("capacity", True, "space available")],
    )
    grounded = "The move is 868 m, inside the 1500 m limit. 12 pitches were free."
    assert ungrounded_numbers(grounded, facts) == []


def test_validator_catches_an_invented_number():
    """The check that makes 'grounded' a property rather than a promise."""
    facts = ExplanationFacts(
        vendor_code="V-101", vendor_name="A", vendor_category="flowers",
        current_zone_name="Old", assigned_zone_code="Z-05", assigned_zone_name="New",
        distance_m=868, distance_limit_m=1500,
        zone_available_before=12, zone_available_after=3,
        preference_rank=0, plan_name="Plan A", objective="min_total_distance",
        rule_checks=[RuleCheck("capacity", True, "space available")],
    )
    hallucinated = "The move is 868 m and saves you 4200 rupees a month."
    assert "4200" in ungrounded_numbers(hallucinated, facts)


def test_template_renderer_needs_no_model(client):
    facts = ExplanationFacts(
        vendor_code="V-9", vendor_name="Test Trader", vendor_category="textile",
        current_zone_name="Old Market", assigned_zone_code="Z-03", assigned_zone_name="Park Plaza",
        distance_m=940, distance_limit_m=2000,
        zone_available_before=12, zone_available_after=8,
        preference_rank=None, plan_name="Plan A", objective="min_total_distance",
        rule_checks=[RuleCheck("capacity", True, "the zone had free pitches")],
    )
    out = render_template(facts)
    assert out["source"] == "template"
    assert "940" in out["en"] and "Park Plaza" in out["en"]
    assert out["ta"] and out["ta"] != out["en"]
    assert ungrounded_numbers(out["en"], facts) == [], "our own template must be grounded"


# --------------------------------------------------------------------------
# notices
# --------------------------------------------------------------------------


def test_vendor_only_sees_their_own_notices(client, planned):
    committee = planned["headers"]
    plan = planned["plans"][0]
    client.post(f"/api/plans/{plan['id']}/publish", headers=committee)
    client.post(f"/api/plans/{plan['id']}/approve", headers=committee)

    all_notices = client.get("/api/notices", headers=committee).json()
    assert all_notices, "approval should issue notices"

    vendor = auth(client, "v-101")
    mine = client.get("/api/notices", headers=vendor).json()
    own_id = db.vendors["vendor-001"].id
    assert all(n["vendor_id"] == own_id for n in mine)
    assert len(mine) < len(all_notices)


def test_notices_are_bilingual(client, planned):
    notices = client.get("/api/notices", headers=planned["headers"]).json()
    for notice in notices[:3]:
        assert notice["content_en"] and notice["content_ta"]
        assert notice["content_en"] != notice["content_ta"]
