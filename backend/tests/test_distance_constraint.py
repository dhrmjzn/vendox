"""The seeded refusal scenario, and the proof that it is not staged.

The demo's closing moment is the system declining to produce a plan. That is
only worth showing if the refusal is genuinely derived, so these tests attack it
from the direction a sceptic would: change the one constraint that is supposed
to be causing it and check the answer flips. If raising the cap did not make the
same scenario solvable, the "NO FEASIBLE ASSIGNMENT" would be decoration.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.mock_store import db

CHALLENGE = "scn-distance-constraint-challenge"
CLOSURE = "scn-commercial-road-closure"


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def committee(client):
    resp = client.post(
        "/api/auth/login", json={"username": "committee", "password": db.DEMO_PASSWORD}
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def run(client, headers, scenario_id):
    resp = client.post(f"/api/scenarios/{scenario_id}/run-optimization", headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


# ---------------------------------------------------------------- seeded data


def test_both_demo_scenarios_are_seeded(client, committee):
    """A judge should never have to create data to see either outcome."""
    scenarios = {s["id"]: s for s in client.get("/api/scenarios", headers=committee).json()}
    assert CLOSURE in scenarios
    assert CHALLENGE in scenarios
    assert scenarios[CHALLENGE]["title"] == "Distance Constraint Challenge"
    # Neither arrives with a result already attached.
    plans = client.get("/api/plans", headers=committee).json()
    assert not [p for p in plans if p["scenario_id"] in (CLOSURE, CHALLENGE)]


def test_the_cap_is_a_stored_scenario_constraint(client, committee):
    """Not a constant in the engine: a value on the scenario record."""
    detail = client.get(f"/api/scenarios/{CHALLENGE}", headers=committee).json()
    assert detail["max_relocation_distance_m"] == 800
    assert detail["scenario"]["extracted_constraints"]["max_relocation_distance_m"] == 800


def test_affected_traders_could_travel_further_than_the_cap_allows(client, committee):
    """The cap, not the traders' own willingness, is what binds.

    Each affected trader will travel 5 km. If the seed relied on their personal
    limits instead, the scenario constraint would be doing no work and the demo
    would be claiming something it had not shown.
    """
    detail = client.get(f"/api/scenarios/{CHALLENGE}", headers=committee).json()
    assert detail["affected_vendors"], "the challenge scenario must displace somebody"
    for vendor in detail["affected_vendors"]:
        assert vendor["max_relocation_dist_m"] > 800


# ------------------------------------------------------------- the refusal


def test_optimiser_refuses_and_no_plan_is_feasible(client, committee):
    plans = run(client, committee, CHALLENGE)
    assert len(plans) == 3
    assert not any(p["is_feasible"] for p in plans), "no objective may claim success"


def test_refusal_creates_no_assignments(client, committee):
    """A refusal must be empty-handed. Half a plan is worse than none."""
    for plan in run(client, committee, CHALLENGE):
        assert plan["unresolved_count"] == plan["affected_vendor_count"]
        assert not [a for a in plan["assignments"] if a["assigned_zone_id"]]
        assert plan["total_displacement_m"] == 0.0


def test_refusal_is_reported_as_a_result_not_a_failure(client, committee):
    summary = run(client, committee, CHALLENGE)[0]["infeasibility_summary"]
    assert summary["reason"] == "NO FEASIBLE ASSIGNMENT"
    assert summary["outcome"] == "NO_FEASIBLE_ASSIGNMENT"
    assert summary["outcome"] != "SOLVER_ERROR"
    # The solver finished and proved the optimum; it did not error out.
    assert "OPTIMAL" in summary["solver_status"] or "INFEASIBLE" in summary["solver_status"]


def test_refusal_names_the_binding_constraint_and_its_source(client, committee):
    summary = run(client, committee, CHALLENGE)[0]["infeasibility_summary"]
    assert "distance_threshold" in summary["conflicting_rules"]
    assert summary["distance_threshold_m"] == 800
    assert summary["distance_threshold_source"] == "scenario policy cap"
    assert summary["scenario_distance_cap_m"] == 800


def test_every_candidate_zone_is_listed_with_its_real_distance(client, committee):
    """The breakdown must be measured, not narrated."""
    from app.gis.spatial_engine import haversine_distance_m

    summary = run(client, committee, CHALLENGE)[0]["infeasibility_summary"]
    rows = summary["candidate_breakdown"]
    assert rows, "the committee must see what was evaluated"
    assert summary["candidate_zones_evaluated"] == len(rows)

    affected = [v for v in db.vendors.values() if v.current_zone_id == "z-06"]
    for row in rows:
        zone = db.zones[row["zone_id"]]
        expected = min(
            haversine_distance_m(v.current_lat, v.current_lng, zone.lat, zone.lng)
            for v in affected
        )
        assert row["nearest_distance_m"] == pytest.approx(expected, abs=0.5)
        assert row["nearest_distance_m"] > 800
        assert row["verdict"] == "NOT ELIGIBLE"
        assert "distance_threshold" in row["rules"]

    # Sorted nearest-first, so the first row is the one worth arguing about.
    assert rows == sorted(rows, key=lambda r: r["nearest_distance_m"])


def test_suggested_relaxation_is_a_threshold_that_actually_works(client, committee):
    """Take the system's own advice and check it was worth taking.

    The suggested figure has to clear the *hardest* trader's nearest zone, not
    the easiest, so it is always above the first row of the breakdown. Asserting
    the number is what a plausible-sounding wrong answer would also pass; the
    test that means something is applying it and seeing a plan come back.
    """
    import re

    summary = run(client, committee, CHALLENGE)[0]["infeasibility_summary"]
    advice = [s for s in summary["suggested_relaxations"] if "distance" in s.lower()]
    assert advice, "a distance conflict must come with a distance suggestion"

    suggested_km = float(re.search(r"to ([\d.]+) km", advice[0]).group(1))
    assert suggested_km > summary["candidate_breakdown"][0]["nearest_distance_m"] / 1000

    scenario = db.scenarios[CHALLENGE]
    original = scenario.extracted_constraints.max_relocation_distance_m
    scenario.extracted_constraints.max_relocation_distance_m = int(suggested_km * 1000)
    try:
        plans = run(client, committee, CHALLENGE)
        assert all(p["is_feasible"] for p in plans), (
            f"the system suggested {suggested_km} km; at that cap a plan must exist"
        )
    finally:
        scenario.extracted_constraints.max_relocation_distance_m = original


def test_refusal_is_recorded_in_the_audit_trail(client, committee):
    run(client, committee, CHALLENGE)
    audit = client.get("/api/audit", headers=committee).json()

    attempts = [
        e for e in audit
        if e["action"] == "RUN_OPTIMIZATION" and e["entity_id"] == CHALLENGE
    ]
    assert attempts, "the attempt itself must be recorded"
    assert attempts[0]["payload"]["result"] == "NO_FEASIBLE_ASSIGNMENT"

    refusals = [
        e for e in audit
        if e["action"] == "NO_FEASIBLE_ASSIGNMENT" and e["entity_id"] == CHALLENGE
    ]
    assert refusals, "the outcome must be recorded in its own right"
    entry = refusals[0]
    assert entry["performed_by"], "attributed to whoever ran it"
    assert entry["created_at"]
    assert entry["payload"]["distance_threshold_m"] == 800
    assert entry["payload"]["constraint_summary"]
    assert "distance_threshold" in entry["payload"]["conflicting_rules"]


# ------------------------------------------------- the constraint is load-bearing


def test_raising_only_the_cap_makes_the_same_scenario_solvable(client, committee):
    """The one test that proves the refusal is derived rather than staged.

    Nothing changes except the scenario's own cap - same traders, same zones,
    same distances, same solver. If the answer did not flip, the threshold would
    not be what produced it.
    """
    scenario = db.scenarios[CHALLENGE]
    original = scenario.extracted_constraints.max_relocation_distance_m
    assert run(client, committee, CHALLENGE)[0]["is_feasible"] is False

    scenario.extracted_constraints.max_relocation_distance_m = 4200
    try:
        plans = run(client, committee, CHALLENGE)
        assert all(p["is_feasible"] for p in plans), "4.2 km is enough to reach Z-03"
        placed = [a for a in plans[0]["assignments"] if a["assigned_zone_id"]]
        assert len(placed) == plans[0]["affected_vendor_count"]
        assert all(0 < a["displacement_distance_m"] <= 4200 for a in placed)
    finally:
        scenario.extracted_constraints.max_relocation_distance_m = original

    assert run(client, committee, CHALLENGE)[0]["is_feasible"] is False


def test_the_cap_does_not_leak_into_the_other_scenario(client, committee):
    """Scenario 2's policy must not quietly constrain scenario 1."""
    plans = run(client, committee, CLOSURE)
    assert len(plans) == 3
    assert all(p["is_feasible"] for p in plans)
    assert all(p["unresolved_count"] == 0 for p in plans)
    worst = max(p["max_displacement_m"] for p in plans)
    assert worst > 800, "these traders legitimately move further than the other cap"

    detail = client.get(f"/api/scenarios/{CLOSURE}", headers=committee).json()
    assert detail["max_relocation_distance_m"] is None


def test_the_explanation_survives_a_page_reload(client, committee):
    """The plan *list* must carry the refusal, not just the run that produced it.

    The planning page reloads its plans from the list endpoint. When that
    endpoint dropped the summary, a refreshed page showed the refusal panel with
    no threshold, no distances and no zone count - the one screen in the product
    where an empty state is indistinguishable from a fabricated one.
    """
    produced = {p["id"] for p in run(client, committee, CHALLENGE)}
    listed = [
        p for p in client.get(f"/api/plans?scenario_id={CHALLENGE}", headers=committee).json()
        if p["id"] in produced
    ]
    # Earlier runs in this module deliberately relaxed the cap, and those plans
    # are still on file. Only the ones this run produced are under test.
    assert len(listed) == len(produced) == 3

    for plan in listed:
        assert plan["is_feasible"] is False
        summary = plan["infeasibility_summary"]
        assert summary, "a refused plan must explain itself from the list endpoint too"
        assert summary["reason"] == "NO FEASIBLE ASSIGNMENT"
        assert summary["distance_threshold_m"] == 800
        assert summary["conflict_details"]
        assert summary["candidate_breakdown"]
        assert summary["candidate_zones_evaluated"] == len(summary["candidate_breakdown"])


def test_feasible_plans_carry_no_infeasibility_summary(client, committee):
    """The absence of a summary is itself information; it must stay meaningful."""
    run(client, committee, CLOSURE)
    listed = client.get(f"/api/plans?scenario_id={CLOSURE}", headers=committee).json()
    assert listed
    for plan in listed:
        assert plan["is_feasible"] is True
        assert plan["infeasibility_summary"] is None
