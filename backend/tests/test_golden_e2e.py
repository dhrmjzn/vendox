"""The golden workflow, end to end, as the demo will be driven.

Seventeen checkpoints from a cold committee sign-in through to the audit trail,
including the one that must fail: a vendor reaching for another vendor's record.
If this file passes, the demo works.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.mock_store import db

PASSWORD = db.DEMO_PASSWORD


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def sign_in(client, username):
    resp = client.post("/api/auth/login", json={"username": username, "password": PASSWORD})
    assert resp.status_code == 200, f"{username}: {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_golden_workflow_end_to_end(client):
    steps = []

    def record(n, what):
        steps.append(f"{n:02d} {what}")

    # 1 -- committee sign-in
    committee = sign_in(client, "committee")
    me = client.get("/api/auth/me", headers=committee).json()
    assert me["role"] == "committee"
    record(1, "committee signs in")

    # 2 -- dashboard reflects the database, not constants
    dash = client.get("/api/dashboard/summary", headers=committee).json()
    assert dash["active_vendors"] == len(db.vendors)
    assert dash["total_zones"] == len(db.zones)
    assert dash["available_slots"] == sum(z.available_capacity for z in db.zones.values())
    record(2, "dashboard loads live figures")

    # 3 -- scenario created from natural language
    scenario = client.post(
        "/api/scenarios/create",
        json={
            "raw_description": "Emergency storm-drain work closes the Commercial Road "
                               "market for 14 days from Monday. Traders need temporary pitches."
        },
        headers=committee,
    ).json()
    scenario_id = scenario["id"]
    record(3, "scenario created from a description")

    # 4 -- extraction produced structured constraints for a human to confirm
    constraints = scenario["extracted_constraints"]
    assert constraints["affected_zones"], "extraction must identify the affected area"
    assert constraints["closure_duration_days"] == 14
    assert scenario["status"] == "extracted", "not planned until a person confirms"
    record(4, "structured scenario extracted and awaiting confirmation")

    # 5 -- affected vendors identified from zone membership
    detail = client.get(f"/api/scenarios/{scenario_id}", headers=committee).json()
    affected = detail["affected_vendors"]
    assert affected, "the scenario must displace somebody"
    record(5, f"{len(affected)} affected vendors identified")

    # 6 -- candidate zones come from the spatial + rules layer
    candidates = detail["candidate_zones"]
    assert candidates
    assert all(c["zone_id"] not in scenario["affected_zone_ids"] for c in candidates)
    assert any(c["blocked_vendor_count"] for c in candidates), "rules must exclude something"
    record(6, f"{len(candidates)} candidate zones from GIS + rules")

    # 7 -- optimiser produces alternatives
    plans = client.post(
        f"/api/scenarios/{scenario_id}/run-optimization", headers=committee
    ).json()
    assert len(plans) == 3
    assert all(p["is_feasible"] for p in plans)
    record(7, "optimiser produced three feasible plans")

    # 8 -- the alternatives genuinely trade off against each other
    by_obj = {p["objective_type"]: p for p in plans}
    assert (by_obj["preference_aware"]["preference_satisfaction_pct"]
            > by_obj["min_total_distance"]["preference_satisfaction_pct"])
    assert (by_obj["min_total_distance"]["total_displacement_m"]
            <= by_obj["preference_aware"]["total_displacement_m"])
    assert all(p["trade_off_note"] for p in plans)
    record(8, "plans differ and each states its cost")

    chosen = by_obj["min_total_distance"]
    client.post(f"/api/plans/{chosen['id']}/publish", headers=committee)
    record(9, "plan shared with vendors")

    # 10 -- vendor sign-in and own allocation
    vendor = sign_in(client, "v-101")
    portal = client.get("/api/vendors/portal/me", headers=vendor).json()
    assert portal["vendor"]["vendor_code"] == "V-101"
    assert portal["proposed_assignment"], "the vendor must see their proposal"
    assert portal["plan_id"]
    record(10, "vendor sees their own allocation")

    # 11 -- and cannot see anybody else's
    for other in ("V-102", "V-107", db.vendors["vendor-003"].id):
        resp = client.get(f"/api/vendors/portal/{other}", headers=vendor)
        assert resp.status_code == 404, f"{other} leaked to V-101"
    assert client.get("/api/vendors", headers=vendor).status_code == 403
    record(11, "cross-vendor access refused")

    # 12 -- grounded explanation, verified against the facts
    assignment = portal["proposed_assignment"]
    explain = client.get(
        f"/api/plans/{portal['plan_id']}/assignments/{assignment['id']}/explain",
        headers=vendor,
    ).json()
    assert str(int(assignment["displacement_distance_m"])) in explain["explanation_en"]
    assert explain["explanation_ta"] and explain["rule_checks"]
    record(12, "explanation grounded in the recorded distance")

    # 13 -- vendor objects
    objection = client.post(
        "/api/objections/submit",
        json={
            "assignment_id": assignment["id"],
            "reason_category": "excessive_distance",
            "comments": "Too far to push a loaded cart uphill each morning.",
        },
        headers=vendor,
    )
    assert objection.status_code == 201
    objection_id = objection.json()["id"]
    assert objection.json()["scenario_id"] == scenario_id
    record(13, "vendor objection recorded against their own assignment")

    # 14 -- committee reviews and accepts
    reviewed = client.post(
        f"/api/objections/{objection_id}/review",
        json={"status": "accepted", "committee_response": "Verified; re-allocating closer."},
        headers=committee,
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "accepted"
    record(14, "committee accepted the objection")

    # 15 -- accepted feedback becomes a constraint and the optimiser reruns
    replanned = client.post(
        f"/api/objections/scenarios/{scenario_id}/reoptimize", headers=committee
    ).json()
    assert replanned["is_feasible"]

    diff = client.get(
        f"/api/plans/{chosen['id']}/diff/{replanned['id']}", headers=committee
    ).json()
    assert diff["narrative"]
    objected_zone = assignment["assigned_zone_id"]
    new_for_vendor = next(
        a for a in replanned["assignments"] if a["vendor_code"] == "V-101"
    )
    assert new_for_vendor["assigned_zone_id"] != objected_zone, (
        "the objected zone must be excluded for that vendor, not merely noted"
    )
    record(15, f"re-optimised; {len(diff['moved'])} vendors moved")

    # 16 -- approval issues bilingual notices
    notices = client.post(f"/api/plans/{replanned['id']}/approve", headers=committee).json()
    assert notices
    assert all(n["content_en"] and n["content_ta"] for n in notices)
    record(16, f"approved; {len(notices)} bilingual notices issued")

    # 17 -- the audit trail carries the whole decision, attributed
    audit = client.get("/api/audit", headers=committee).json()
    actions = [e["action"] for e in audit]
    for expected in (
        "SIGN_IN", "CREATE_SCENARIO", "RUN_OPTIMIZATION", "PUBLISH_PLAN",
        "SUBMIT_OBJECTION", "REVIEW_OBJECTION", "REOPTIMIZE_SCENARIO", "APPROVE_PLAN",
    ):
        assert expected in actions, f"{expected} missing from the audit trail"
    assert all(e["performed_by"] for e in audit if e["action"] != "SYSTEM")
    record(17, "audit trail records every step with an author")

    print("\n" + "\n".join(steps))


def test_vendor_sees_their_notice_after_approval(client):
    """The loop closes back at the person it affects."""
    vendor = sign_in(client, "v-101")
    portal = client.get("/api/vendors/portal/me", headers=vendor).json()
    assert portal["notice"], "an approved plan must reach the vendor"
    assert portal["notice"]["content_ta"]


def test_infeasible_scenario_refuses_and_explains(client):
    """The closing beat: the system says no, and says why."""
    committee = sign_in(client, "committee")

    original = {v.id: v.max_relocation_dist_m for v in db.vendors.values()}
    for v in db.vendors.values():
        v.max_relocation_dist_m = 600
    try:
        scenario = client.post(
            "/api/scenarios/create",
            json={"raw_description": "Commercial Road Market closed 7 days for cable works"},
            headers=committee,
        ).json()
        plans = client.post(
            f"/api/scenarios/{scenario['id']}/run-optimization", headers=committee
        ).json()

        blocked = [p for p in plans if not p["is_feasible"]]
        assert blocked, "a 600 m limit cannot place these vendors"

        summary = blocked[0]["infeasibility_summary"]
        assert summary["reason"] == "NO FEASIBLE ASSIGNMENT"
        assert summary["conflicting_rules"], "it must name which rules collided"
        assert summary["suggested_relaxations"], "and what would make it possible"
        assert any("distance" in r.lower() for r in summary["suggested_relaxations"])
    finally:
        for v in db.vendors.values():
            v.max_relocation_dist_m = original[v.id]
