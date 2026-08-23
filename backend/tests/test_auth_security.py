"""Authentication and authorization tests.

The headline case is vendor-to-vendor isolation: holding a valid vendor token
must not let a caller read another vendor's record by editing the URL. Both
callers are legitimately authenticated, so a role check alone would pass and
the data would still leak - only an ownership check on the resource closes it.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.mock_store import db

PASSWORD = db.DEMO_PASSWORD


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def sign_in(client: TestClient, username: str, password: str = PASSWORD):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def auth(client: TestClient, username: str) -> dict[str, str]:
    resp = sign_in(client, username)
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# --------------------------------------------------------------------------
# sign-in
# --------------------------------------------------------------------------


def test_committee_can_sign_in(client):
    body = sign_in(client, "committee").json()
    assert body["profile"]["role"] == "committee"
    assert body["profile"]["vendor_id"] is None
    assert body["token_type"] == "bearer"


def test_vendor_sign_in_carries_their_vendor_identity(client):
    body = sign_in(client, "v-101").json()
    assert body["profile"]["role"] == "vendor"
    assert body["profile"]["vendor_code"] == "V-101"
    assert body["profile"]["vendor_id"]


def test_password_hash_is_never_returned(client):
    body = sign_in(client, "v-101").json()
    assert "password_hash" not in body["profile"]
    assert PASSWORD not in str(body["profile"])


def test_wrong_password_is_rejected(client):
    assert sign_in(client, "committee", "not-the-password").status_code == 401


def test_unknown_user_is_indistinguishable_from_wrong_password(client):
    """Otherwise the endpoint becomes a way to enumerate valid accounts."""
    unknown = sign_in(client, "no-such-account", "whatever")
    wrong = sign_in(client, "committee", "wrong")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json()["detail"] == wrong.json()["detail"]


# --------------------------------------------------------------------------
# tokens
# --------------------------------------------------------------------------


PROTECTED = [
    ("get", "/api/vendors"),
    ("get", "/api/vendors/portal/me"),
    ("get", "/api/vendors/portal/V-101"),
    ("get", "/api/zones"),
    ("get", "/api/audit"),
    ("get", "/api/scenarios"),
    ("get", "/api/objections"),
]


@pytest.mark.parametrize("method,path", PROTECTED)
def test_every_protected_route_rejects_anonymous_callers(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_tampered_token_is_rejected(client):
    headers = auth(client, "committee")
    tampered = headers["Authorization"][:-3] + "aaa"
    assert client.get("/api/vendors", headers={"Authorization": tampered}).status_code == 401


def test_garbage_token_is_rejected(client):
    assert client.get(
        "/api/vendors", headers={"Authorization": "Bearer not.a.token"}
    ).status_code == 401


def test_signature_must_verify(client):
    """A token signed with the wrong key must not be accepted."""
    from jose import jwt

    forged = jwt.encode(
        {"sub": "prof-committee-1", "role": "committee", "name": "Attacker"},
        "the-wrong-secret",
        algorithm="HS256",
    )
    assert client.get(
        "/api/vendors", headers={"Authorization": f"Bearer {forged}"}
    ).status_code == 401


# --------------------------------------------------------------------------
# vendor isolation - the central requirement
# --------------------------------------------------------------------------


def test_vendor_cannot_read_another_vendor_by_changing_the_url(client):
    headers = auth(client, "v-101")

    own = client.get("/api/vendors/portal/V-101", headers=headers)
    assert own.status_code == 200
    assert own.json()["vendor"]["vendor_code"] == "V-101"

    for victim in ("V-102", "V-103", "V-110"):
        stolen = client.get(f"/api/vendors/portal/{victim}", headers=headers)
        assert stolen.status_code == 404, f"{victim} leaked to V-101"
        assert victim not in stolen.text


def test_vendor_cannot_reach_another_vendor_by_internal_id(client):
    """Guessing the surrogate key must fail the same way as guessing the code."""
    headers = auth(client, "v-101")
    victim_id = db.vendors["vendor-002"].id
    resp = client.get(f"/api/vendors/portal/{victim_id}", headers=headers)
    assert resp.status_code == 404


def test_portal_me_returns_the_callers_own_record(client):
    for username, code in (("v-101", "V-101"), ("v-105", "V-105")):
        resp = client.get("/api/vendors/portal/me", headers=auth(client, username))
        assert resp.status_code == 200
        assert resp.json()["vendor"]["vendor_code"] == code


def test_committee_may_read_any_vendor(client):
    headers = auth(client, "committee")
    for code in ("V-101", "V-102", "V-103"):
        resp = client.get(f"/api/vendors/portal/{code}", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["vendor"]["vendor_code"] == code


def test_vendor_cannot_download_the_vendor_roster(client):
    assert client.get("/api/vendors", headers=auth(client, "v-101")).status_code == 403


def test_missing_vendor_is_404_for_committee_too(client):
    resp = client.get("/api/vendors/portal/V-999", headers=auth(client, "committee"))
    assert resp.status_code == 404


# --------------------------------------------------------------------------
# committee-only operations
# --------------------------------------------------------------------------


def test_vendor_cannot_read_the_audit_trail(client):
    assert client.get("/api/audit", headers=auth(client, "v-101")).status_code == 403


def test_vendor_cannot_create_a_scenario(client):
    resp = client.post(
        "/api/scenarios/create",
        json={"raw_description": "Let me reroute the whole market to my street"},
        headers=auth(client, "v-101"),
    )
    assert resp.status_code == 403


def test_vendor_cannot_approve_a_plan(client):
    """A vendor approving their own allocation would defeat committee oversight."""
    resp = client.post("/api/plans/any-plan-id/approve", headers=auth(client, "v-101"))
    assert resp.status_code == 403


def test_vendor_cannot_review_objections(client):
    resp = client.post(
        "/api/objections/some-id/review",
        json={"status": "accepted"},
        headers=auth(client, "v-101"),
    )
    assert resp.status_code == 403


def test_vendor_cannot_trigger_reoptimization(client):
    resp = client.post(
        "/api/objections/scenarios/some-scenario/reoptimize",
        headers=auth(client, "v-101"),
    )
    assert resp.status_code == 403


def test_committee_cannot_file_an_objection_as_a_vendor(client):
    """Objection submission is scoped to vendor accounts by design."""
    resp = client.post(
        "/api/objections/submit",
        json={"assignment_id": "x", "reason_category": "excessive_distance"},
        headers=auth(client, "committee"),
    )
    assert resp.status_code == 403


# --------------------------------------------------------------------------
# objection ownership
# --------------------------------------------------------------------------


def test_objection_cannot_be_filed_against_someone_elses_assignment(client):
    """The request body has no vendor_id, and the assignment must be the
    caller's own - so there is no route to objecting on another's behalf."""
    committee = auth(client, "committee")
    scenario = client.post(
        "/api/scenarios/create",
        json={"raw_description": "Commercial Road Market closed 14 days for storm-drain work"},
        headers=committee,
    ).json()
    plans = client.post(
        f"/api/scenarios/{scenario['id']}/run-optimization", headers=committee
    ).json()

    assignments = plans[0]["assignments"]
    mine = next(a for a in assignments if a["vendor_code"] == "V-101")
    theirs = next(a for a in assignments if a["vendor_code"] == "V-102")

    v101 = auth(client, "v-101")

    hijack = client.post(
        "/api/objections/submit",
        json={"assignment_id": theirs["id"], "reason_category": "excessive_distance"},
        headers=v101,
    )
    assert hijack.status_code == 404, "V-101 objected to V-102's allocation"

    own = client.post(
        "/api/objections/submit",
        json={"assignment_id": mine["id"], "reason_category": "excessive_distance",
              "comments": "Too far to push a cart uphill."},
        headers=v101,
    )
    assert own.status_code == 201
    assert own.json()["vendor_id"] == db.vendors["vendor-001"].id


def test_vendor_sees_only_their_own_objections(client):
    listed = client.get("/api/objections", headers=auth(client, "v-105")).json()
    own_id = db.vendors["vendor-005"].id
    assert all(o["vendor_id"] == own_id for o in listed)


def test_objection_reason_must_be_a_known_category(client):
    resp = client.post(
        "/api/objections/submit",
        json={"assignment_id": "x", "reason_category": "because-i-said-so"},
        headers=auth(client, "v-102"),
    )
    assert resp.status_code == 422


# --------------------------------------------------------------------------
# identity
# --------------------------------------------------------------------------


def test_me_reflects_the_signed_in_account(client):
    body = client.get("/api/auth/me", headers=auth(client, "v-101")).json()
    assert body["role"] == "vendor"
    assert body["vendor_code"] == "V-101"

    body = client.get("/api/auth/me", headers=auth(client, "committee")).json()
    assert body["role"] == "committee"


def test_me_requires_a_token(client):
    assert client.get("/api/auth/me").status_code == 401


# --------------------------------------------------------------------------
# acceptance - real state, not a toast
# --------------------------------------------------------------------------


def test_acceptance_requires_a_vendor_account(client):
    assert client.post(
        "/api/vendors/portal/me/accept", headers=auth(client, "committee")
    ).status_code == 403


def test_acceptance_is_anonymous_blocked(client):
    assert client.post("/api/vendors/portal/me/accept").status_code == 401


def test_accepting_records_state_and_an_audit_entry(client):
    committee = auth(client, "committee")
    scenario = client.post(
        "/api/scenarios/create",
        json={"raw_description": "Commercial Road Market closed 10 days for cable laying work"},
        headers=committee,
    ).json()
    plans = client.post(
        f"/api/scenarios/{scenario['id']}/run-optimization", headers=committee
    ).json()
    client.post(f"/api/plans/{plans[0]['id']}/publish", headers=committee)

    vendor = auth(client, "v-108")

    before = client.get("/api/vendors/portal/me", headers=vendor).json()
    assert before["proposed_assignment"] is not None
    assert before["accepted"] is False

    resp = client.post("/api/vendors/portal/me/accept", headers=vendor)
    assert resp.status_code == 200
    assert resp.json()["accepted"] is True
    assert resp.json()["message_ta"], "the notice must exist in Tamil too"

    after = client.get("/api/vendors/portal/me", headers=vendor).json()
    assert after["accepted"] is True, "acceptance must persist, not just return 200"
    assert after["accepted_at"]

    actions = [e["action"] for e in client.get("/api/audit", headers=committee).json()]
    assert "ACCEPT_ALLOCATION" in actions


def test_cannot_accept_while_an_objection_is_pending(client):
    committee = auth(client, "committee")
    scenario = client.post(
        "/api/scenarios/create",
        json={"raw_description": "Commercial Road Market closed 10 days for drainage work"},
        headers=committee,
    ).json()
    plans = client.post(
        f"/api/scenarios/{scenario['id']}/run-optimization", headers=committee
    ).json()
    client.post(f"/api/plans/{plans[0]['id']}/publish", headers=committee)

    vendor = auth(client, "v-112")
    portal = client.get("/api/vendors/portal/me", headers=vendor).json()

    filed = client.post(
        "/api/objections/submit",
        json={
            "assignment_id": portal["proposed_assignment"]["id"],
            "reason_category": "accessibility_issue",
        },
        headers=vendor,
    )
    assert filed.status_code == 201

    blocked = client.post("/api/vendors/portal/me/accept", headers=vendor)
    assert blocked.status_code == 409
