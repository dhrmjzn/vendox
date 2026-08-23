"""Mobile layout, measured rather than assumed.

The responsive work was built to a set of rules - card lists instead of tables,
44 px targets, scroll containers on wide content - but rules are not evidence.
These tests render the real pages at real phone widths and measure: nothing may
overflow sideways, nothing interactive may be too small to hit, and no dialog
may be clipped off the screen.

The vendor portal matters most here. A trader reads their allocation on a phone,
outdoors, in a hurry; a horizontal scrollbar on that page is not a cosmetic
defect, it is the product failing the person it exists for.
"""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import sign_in

CLOSURE = "scn-commercial-road-closure"
CHALLENGE = "scn-distance-constraint-challenge"

# A small Android and a common iPhone. The narrower one is the real test.
PHONES = [
    pytest.param({"width": 360, "height": 740}, id="360x740"),
    pytest.param({"width": 390, "height": 844}, id="390x844"),
]

COMMITTEE_PAGES = ["/#/", "/#/scenarios", "/#/objections", "/#/notices",
                   "/#/vendors", "/#/zones", "/#/audit"]


@pytest.fixture
def phone(browser, base_url, request):
    """A phone-sized page, with console errors surfaced on failure."""
    context = browser.new_context(
        base_url=base_url,
        viewport=getattr(request, "param", {"width": 360, "height": 740}),
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    page = context.new_page()
    console: list[str] = []
    page.on("pageerror", lambda e: console.append(f"pageerror: {e}"))
    yield page
    report = getattr(request.node, "rep_call", None)
    if report is not None and report.failed:
        from tests.e2e.conftest import ARTIFACTS
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        shot = ARTIFACTS / f"{request.node.name.replace('/', '_')[:80]}.png"
        try:
            page.screenshot(path=str(shot), full_page=True)
            print(f"\nscreenshot: {shot}")
        except Exception as exc:
            print(f"\nscreenshot failed: {exc}")
        try:
            region = page.locator("#plans-region")
            if region.count():
                print("#plans-region text:\n  "
                      + region.inner_text()[:700].replace("\n", "\n  "))
            at = page.locator("#assign-table")
            print("#assign-table count:", at.count())
            if at.count():
                print("#assign-table html: " + at.inner_html()[:400])
        except Exception as exc:
            print(f"dom dump failed: {exc}")
        if console:
            print("browser console:\n  " + "\n  ".join(console[-10:]))
    context.close()


def overflow(page):
    """How far the page can be scrolled sideways. Anything above zero is a bug.

    Measured against the documented element rather than a screenshot so the
    failure names a number, and compared with a 1 px tolerance because
    sub-pixel rounding at a 2x device scale factor is not a layout defect.
    """
    return page.evaluate(
        """() => {
             const d = document.documentElement;
             return Math.max(0, d.scrollWidth - d.clientWidth);
           }"""
    )


def widest_offender(page):
    """The element actually sticking out, for a failure message worth reading."""
    return page.evaluate(
        """() => {
             const limit = document.documentElement.clientWidth;
             let worst = null;
             for (const el of document.querySelectorAll('body *')) {
               const r = el.getBoundingClientRect();
               if (r.width === 0) continue;
               const over = Math.round(r.right - limit);
               if (over > 1 && (!worst || over > worst.over)) {
                 worst = {
                   over,
                   tag: el.tagName.toLowerCase(),
                   cls: (el.className || '').toString().slice(0, 60),
                   text: (el.textContent || '').trim().slice(0, 50),
                 };
               }
             }
             return worst;
           }"""
    )


def assert_no_sideways_scroll(page, where):
    px = overflow(page)
    assert px == 0, f"{where}: page scrolls {px}px sideways. Widest: {widest_offender(page)}"


# ------------------------------------------------------------------ committee


@pytest.mark.parametrize("phone", PHONES, indirect=True)
def test_committee_pages_never_scroll_sideways(phone):
    sign_in(phone, "committee")
    for path in COMMITTEE_PAGES:
        phone.goto(path)
        phone.wait_for_selector("#outlet .content-narrow > *", timeout=20000)
        phone.wait_for_timeout(250)
        assert_no_sideways_scroll(phone, path)


def test_scenario_workspace_never_scrolls_sideways(phone):
    """The densest page in the product: tables, a map, and plan cards."""
    sign_in(phone, "committee")
    phone.goto(f"/#/scenarios/{CLOSURE}")
    phone.wait_for_selector("#plans-region", timeout=20000)
    assert_no_sideways_scroll(phone, "scenario detail, before optimising")

    phone.click("[data-action='optimise']")
    phone.wait_for_selector(".plan-card", timeout=60000)
    phone.wait_for_timeout(300)
    assert_no_sideways_scroll(phone, "scenario detail, with plans")

    phone.locator(".plan-card [data-action='select']").first.click()
    # The desktop table is present but display:none at this width, and a comma
    # selector resolves to the first match - so wait on the card list the phone
    # actually shows, not on whichever element happens to come first in the DOM.
    phone.wait_for_selector("#assign-table .card-list .card-row", timeout=30000)
    assert_no_sideways_scroll(phone, "scenario detail, with assignments")

    # The allocation must be legible here, not merely present.
    cards = phone.locator("#assign-table .card-list .card-row")
    assert cards.count() > 0
    first = cards.first.inner_text()
    assert re.search(r"V-\d+", first), f"no vendor code in the mobile card: {first!r}"
    assert re.search(r"[\d.]+\s*(m|km)", first), f"no distance in the mobile card: {first!r}"


def test_the_refusal_panel_fits_a_phone(phone):
    """Its widest content is a five-column table of rejected zones."""
    sign_in(phone, "committee")
    phone.goto(f"/#/scenarios/{CHALLENGE}")
    phone.wait_for_selector("#plans-region", timeout=20000)
    phone.click("[data-action='optimise']")
    phone.wait_for_selector("#no-feasible-assignment", timeout=60000)
    phone.wait_for_timeout(300)

    assert_no_sideways_scroll(phone, "no-feasible-assignment panel")

    # The explanation must still be readable, not merely contained: on a phone
    # the table is replaced by a card list rather than shrunk into columns.
    panel = phone.locator("#no-feasible-assignment")
    expect(panel.locator(".card-list")).to_be_visible()
    body = panel.inner_text()
    for code in ("Z-01", "Z-03", "Z-05"):
        assert code in body
    assert "800 m" in body


def test_wide_content_scrolls_inside_its_own_container(phone):
    """A table too wide for the screen must scroll itself, never the page."""
    sign_in(phone, "committee")
    phone.goto("/#/vendors")
    phone.wait_for_selector("#outlet .content-narrow > *", timeout=20000)

    unconfined = phone.evaluate(
        """() => {
             const bad = [];
             for (const t of document.querySelectorAll('table')) {
               if (getComputedStyle(t).display === 'none') continue;
               let el = t.parentElement, scrollable = false;
               while (el && el !== document.body) {
                 const o = getComputedStyle(el).overflowX;
                 if (o === 'auto' || o === 'scroll') { scrollable = true; break; }
                 el = el.parentElement;
               }
               if (!scrollable) bad.push(t.className || '(table)');
             }
             return bad;
           }"""
    )
    assert not unconfined, f"tables with no horizontal scroll container: {unconfined}"


def test_the_navigation_drawer_opens_and_closes(phone):
    """On a phone the sidebar collapses; if the toggle fails, the console is a dead end."""
    sign_in(phone, "committee")
    toggle = phone.locator("#nav-toggle")
    expect(toggle).to_be_visible()

    toggle.click()
    expect(phone.locator("#sidenav")).to_have_class(re.compile(r"\bopen\b"))
    assert_no_sideways_scroll(phone, "with the nav drawer open")

    phone.locator("#sidenav a[href='#/zones']").click()
    phone.wait_for_timeout(400)
    expect(phone.locator("#sidenav")).not_to_have_class(re.compile(r"\bopen\b"))


def test_a_dialog_is_fully_visible_and_dismissible(phone):
    """A modal clipped off a small screen strands the user with no way back."""
    sign_in(phone, "committee")
    phone.goto(f"/#/scenarios/{CLOSURE}")
    phone.wait_for_selector("#plans-region", timeout=20000)
    phone.click("[data-action='optimise']")
    phone.wait_for_selector(".plan-card", timeout=60000)
    phone.locator(".plan-card [data-action='select']").first.click()
    phone.wait_for_selector("#assign-table .card-list .card-row", timeout=30000)
    phone.locator("#assign-table .card-list [data-action='explain']").first.click()

    dialog = phone.locator(".modal-scrim .modal")
    expect(dialog).to_be_visible()
    box = dialog.bounding_box()
    view = phone.viewport_size
    assert box["x"] >= -1, f"dialog starts off-screen at x={box['x']}"
    assert box["x"] + box["width"] <= view["width"] + 1, "dialog is cut off on the right"
    assert box["y"] >= -1, f"dialog top is above the viewport at y={box['y']}"
    assert_no_sideways_scroll(phone, "with a dialog open")

    phone.keyboard.press("Escape")
    expect(dialog).to_have_count(0)


# --------------------------------------------------------------------- vendor


@pytest.mark.parametrize("phone", PHONES, indirect=True)
def test_vendor_portal_never_scrolls_sideways(with_published_plan, phone):
    sign_in(phone, "v-101")
    phone.wait_for_selector(".vendor-shell", timeout=20000)
    phone.wait_for_timeout(300)
    assert_no_sideways_scroll(phone, "vendor portal")


def test_every_vendor_control_is_big_enough_to_hit(with_published_plan, phone):
    """44 px is the smallest reliably tappable target.

    The vendor portal is held one-handed by someone who may be older, may be
    wearing gloves, and is not looking closely. Buttons that pass on a desktop
    mouse can be unusable here.
    """
    sign_in(phone, "v-101")
    phone.wait_for_selector(".vendor-shell", timeout=20000)

    small = phone.evaluate(
        """() => {
             const out = [];
             for (const el of document.querySelectorAll(
                    '.vendor-shell button, .vendor-shell a, .vendor-shell select')) {
               // The OpenStreetMap credit is a legal attribution, not a control
               // the trader is meant to operate. Map conventions keep it small
               // and enlarging it would crowd the pitch it sits over.
               if (el.closest('.leaflet-control-attribution')) continue;
               const r = el.getBoundingClientRect();
               if (r.width === 0 || r.height === 0) continue;
               if (r.height < 44 || r.width < 44) {
                 out.push({
                   text: (el.textContent || '').trim().slice(0, 24),
                   w: Math.round(r.width), h: Math.round(r.height),
                 });
               }
             }
             return out;
           }"""
    )
    assert not small, f"tap targets under 44px: {small}"


def test_vendor_text_is_large_enough_to_read(with_published_plan, phone):
    """Nothing on the trader's page may fall below 12px."""
    sign_in(phone, "v-101")
    phone.wait_for_selector(".vendor-shell", timeout=20000)

    tiny = phone.evaluate(
        """() => {
             const out = [];
             for (const el of document.querySelectorAll('.vendor-shell *')) {
               if (!el.childNodes.length) continue;
               const text = [...el.childNodes]
                 .filter((n) => n.nodeType === 3)
                 .map((n) => n.textContent.trim()).join('');
               if (!text) continue;
               const size = parseFloat(getComputedStyle(el).fontSize);
               if (size < 12) out.push({ size, text: text.slice(0, 30) });
             }
             return out;
           }"""
    )
    assert not tiny, f"text below 12px on the vendor portal: {tiny}"
