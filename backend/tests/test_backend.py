"""End-to-end golden workflow, exercised through authenticated roles.

The flow is driven the way the real apps drive it: the committee signs in for
planning and approval, the vendor signs in for their own portal and objection.
Each call carries the token of whoever is actually entitled to make it, so the
test doubles as a check that the role split does not block the happy path.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.mock_store import db

client = TestClient(app)
PASSWORD = db.DEMO_PASSWORD


def token(username: str) -> dict[str, str]:
    resp = client.post(
        "/api/auth/login", json={"username": username, "password": PASSWORD}
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture(scope="module")
def committee() -> dict[str, str]:
    return token("committee")


@pytest.fixture(scope="module")
def vendor_101() -> dict[str, str]:
    return token("v-101")


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health_states_the_data_source():
    """The API must never be ambiguous about whether data is synthetic."""
    body = client.get("/health").json()
    assert "data_source" in body
    assert body["auth"] == "enabled"


def test_golden_workflow(committee, vendor_101):
    # 1. Committee creates the scenario from a natural-language description.
    scenario_res = client.post(
        "/api/scenarios/create",
        json={
            "raw_description": "Emergency road construction on Commercial Road requires closing Zone Z-01 for 14 days."
        },
        headers=committee,
    )
    assert scenario_res.status_code == 200
    scenario_data = scenario_res.json()
    scenario_id = scenario_data["id"]
    assert "Z-01" in scenario_data["extracted_constraints"]["affected_zones"]

    # The scenario is attributed to the signed-in officer, not to a client-supplied id.
    assert scenario_data["created_by"] == "prof-committee-1"

    # 2. OR-Tools produces the alternatives.
    opt_res = client.post(
        f"/api/scenarios/{scenario_id}/run-optimization", headers=committee
    )
    assert opt_res.status_code == 200
    plans = opt_res.json()
    assert len(plans) == 3, "three objectives must yield three comparable plans"
    plan_a = plans[0]
    assert plan_a["is_feasible"] is True
    assert plan_a["unresolved_count"] == 0

    # 3. Committee publishes it to vendors.
    plan_id = plan_a["id"]
    pub_res = client.post(f"/api/plans/{plan_id}/publish", headers=committee)
    assert pub_res.status_code == 200
    assert pub_res.json()["status"] == "proposed"

    # 4. The vendor sees their own proposal, via the token rather than an id.
    vendor_res = client.get("/api/vendors/portal/me", headers=vendor_101)
    assert vendor_res.status_code == 200
    vendor_portal = vendor_res.json()
    assert vendor_portal["vendor"]["vendor_code"] == "V-101"
    assert vendor_portal["proposed_assignment"] is not None

    assignment_id = vendor_portal["proposed_assignment"]["id"]

    # 5. Vendor objects. No vendor_id in the body - it comes from the token.
    obj_res = client.post(
        "/api/objections/submit",
        json={
            "assignment_id": assignment_id,
            "reason_category": "excessive_distance",
            "comments": "Proposed spot is too far for fresh fruit cart transport.",
        },
        headers=vendor_101,
    )
    assert obj_res.status_code == 201
    objection_id = obj_res.json()["id"]

    # 6. Committee accepts the objection.
    review_res = client.post(
        f"/api/objections/{objection_id}/review",
        json={
            "status": "accepted",
            "committee_response": "Distance objection verified. Will re-allocate to closer zone.",
        },
        headers=committee,
    )
    assert review_res.status_code == 200

    # 7. Accepted feedback becomes a planning constraint and the optimiser reruns.
    reopt_res = client.post(
        f"/api/objections/scenarios/{scenario_id}/reoptimize", headers=committee
    )
    assert reopt_res.status_code == 200
    plan_c = reopt_res.json()
    assert plan_c["is_feasible"] is True

    # 8. Approval issues bilingual notices.
    approve_res = client.post(f"/api/plans/{plan_c['id']}/approve", headers=committee)
    assert approve_res.status_code == 200
    notices = approve_res.json()
    assert len(notices) > 0
    assert "இடம் மாற்ற அறிவிப்பு" in notices[0]["title_ta"]

    # 9. The decision history records the sequence, attributed to real accounts.
    audit = client.get("/api/audit", headers=committee).json()
    actions = [entry["action"] for entry in audit]
    for expected in (
        "CREATE_SCENARIO",
        "SUBMIT_OBJECTION",
        "REVIEW_OBJECTION",
        "REOPTIMIZE_SCENARIO",
    ):
        assert expected in actions, f"{expected} missing from the audit trail"

    submitted = next(e for e in audit if e["action"] == "SUBMIT_OBJECTION")
    assert submitted["performed_by"], "audit entries must name who acted"
