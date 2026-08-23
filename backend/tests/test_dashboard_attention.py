"""What the dashboard puts in front of the committee first.

Kept in its own module so it runs against the seeded store. The attention list
reasons over every plan on file, which is correct - but it means a module that
has been relaxing constraints to prove a point is not the state to judge the
default demo by.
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
    token = client.post(
        "/api/auth/login", json={"username": "committee", "password": db.DEMO_PASSWORD}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def attention(client, headers):
    return client.get("/api/dashboard/summary", headers=headers).json()["needs_attention"]


def test_unplanned_scenarios_are_surfaced_before_anything_is_run(client, committee):
    items = attention(client, committee)
    unplanned = [i for i in items if i["kind"] == "scenario_unplanned"]
    routes = {i["route"] for i in unplanned}
    assert f"#/scenarios/{CHALLENGE}" in routes
    assert f"#/scenarios/{CLOSURE}" in routes


def test_a_refusal_is_one_item_not_one_per_objective(client, committee):
    client.post(f"/api/scenarios/{CHALLENGE}/run-optimization", headers=committee)
    items = attention(client, committee)

    refusals = [
        i for i in items if i["kind"] == "infeasible_plan" and CHALLENGE in i["route"]
    ]
    assert len(refusals) == 1, "three failed objectives are one finding"
    assert refusals[0]["route"] == f"#/scenarios/{CHALLENGE}"
    assert refusals[0]["detail"], "it must say what collided, not just that something did"
    assert "no feasible assignment" in refusals[0]["label"].lower()


def test_a_refused_scenario_is_not_advertised_as_having_plans_to_publish(client, committee):
    """There is no publish button on that page, and the dashboard must agree."""
    client.post(f"/api/scenarios/{CHALLENGE}/run-optimization", headers=committee)
    items = attention(client, committee)
    assert not [
        i for i in items if i["kind"] == "plan_unpublished" and CHALLENGE in i["route"]
    ]


def test_a_solvable_scenario_is_advertised_as_having_plans_to_publish(client, committee):
    """The suppression above must be specific to refusals, not blanket."""
    client.post(f"/api/scenarios/{CLOSURE}/run-optimization", headers=committee)
    items = attention(client, committee)
    assert [i for i in items if i["kind"] == "plan_unpublished" and CLOSURE in i["route"]]
