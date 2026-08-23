"""Tests for the shared infeasibility diagnosis engine.

These pin the behaviour that makes "NO FEASIBLE ASSIGNMENT" trustworthy: the
report must name only rules that are actually load-bearing, and the numbers it
suggests must come from searching the instance rather than from a formula that
happens to look plausible.
"""

from __future__ import annotations

from app.optimization.diagnosis import (
    CAPACITY_RULE,
    COVERAGE_RULE,
    GROUP_CAPACITY_RULE,
    DiagnosisInput,
    capacity_shortfall,
    diagnose,
    minimal_conflict,
    satisfiable_under,
    smallest_workable_threshold,
    stranded_vendors,
)

DISTANCE = "distance_threshold"
AMENITY = "amenity_water"


def roomy() -> DiagnosisInput:
    """Three vendors, plenty of space, nothing blocked."""
    return DiagnosisInput(
        vendor_ids=("v1", "v2", "v3"),
        zone_capacity={"A": 5, "B": 5},
        blocked_by={},
    )


def test_unconstrained_instance_is_satisfiable():
    data = roomy()
    assert satisfiable_under(data, frozenset({COVERAGE_RULE, CAPACITY_RULE}))
    assert capacity_shortfall(data) == 0
    assert minimal_conflict(data) == ()


def test_conflict_names_only_load_bearing_rules():
    """An amenity rule that blocks one reachable pairing is not the problem."""
    data = DiagnosisInput(
        vendor_ids=("v1", "v2"),
        zone_capacity={"A": 5, "B": 5},
        # v1 cannot use A on amenity grounds, but B is wide open.
        blocked_by={("v1", "A"): frozenset({AMENITY})},
    )
    assert minimal_conflict(data) == (), "a satisfiable instance has no conflict"


def test_capacity_and_coverage_collide_when_space_runs_out():
    data = DiagnosisInput(
        vendor_ids=tuple(f"v{i}" for i in range(6)),
        zone_capacity={"A": 2, "B": 2},
        blocked_by={},
    )
    conflict = set(minimal_conflict(data))
    assert conflict == {CAPACITY_RULE, COVERAGE_RULE}


def test_dropping_coverage_makes_a_tight_instance_satisfiable():
    """Partial plans are legitimate; the engine must know that."""
    data = DiagnosisInput(
        vendor_ids=tuple(f"v{i}" for i in range(6)),
        zone_capacity={"A": 2},
        blocked_by={},
        require_coverage=False,
    )
    assert satisfiable_under(data, frozenset({CAPACITY_RULE}))
    assert minimal_conflict(data) == ()


def test_stranded_vendors_are_identified():
    data = DiagnosisInput(
        vendor_ids=("v1", "v2"),
        zone_capacity={"A": 5, "B": 5},
        blocked_by={
            ("v1", "A"): frozenset({DISTANCE}),
            ("v1", "B"): frozenset({DISTANCE}),
        },
    )
    assert stranded_vendors(data) == ("v1",)
    assert DISTANCE in minimal_conflict(data)


def test_capacity_shortfall_reflects_reachability_not_the_city_total():
    """The regression that made the live report incoherent.

    City-wide capacity is 40 for 6 vendors, so a headcount-versus-total formula
    reports no shortage. But the distance rule leaves only zone A reachable and
    A holds 2, so slots genuinely are short.
    """
    data = DiagnosisInput(
        vendor_ids=tuple(f"v{i}" for i in range(6)),
        zone_capacity={"A": 2, "FAR": 38},
        blocked_by={(f"v{i}", "FAR"): frozenset({DISTANCE}) for i in range(6)},
    )
    assert sum(data.zone_capacity.values()) > len(data.vendor_ids)
    assert capacity_shortfall(data) > 0, "must detect a local shortage"


def test_group_capacity_is_enforced_and_reported():
    """A per-category sub-limit can bind even when total capacity is ample."""
    data = DiagnosisInput(
        vendor_ids=("v1", "v2", "v3"),
        zone_capacity={"A": 10},
        blocked_by={},
        vendor_group={"v1": "food", "v2": "food", "v3": "food"},
        group_capacity={("A", "food"): 1},
    )
    assert not satisfiable_under(
        data, frozenset({COVERAGE_RULE, CAPACITY_RULE, GROUP_CAPACITY_RULE})
    )
    assert GROUP_CAPACITY_RULE in minimal_conflict(data)


def test_suggested_threshold_is_drawn_from_real_distances():
    distances = {
        ("v1", "A"): 900.0,
        ("v1", "B"): 2_400.0,
        ("v2", "A"): 950.0,
        ("v2", "B"): 2_500.0,
    }
    data = DiagnosisInput(
        vendor_ids=("v1", "v2"),
        zone_capacity={"A": 1, "B": 1},
        # A holds one; the second vendor must reach B, which is beyond 1 km.
        blocked_by={
            ("v1", "B"): frozenset({DISTANCE}),
            ("v2", "B"): frozenset({DISTANCE}),
        },
    )
    workable = smallest_workable_threshold(data, DISTANCE, distances, 1_000.0)

    assert workable in distances.values(), "must be a real distance, not a rounded guess"
    assert workable == 2_400.0


def test_no_workable_threshold_returns_none():
    data = DiagnosisInput(
        vendor_ids=("v1",),
        zone_capacity={"A": 1},
        blocked_by={("v1", "A"): frozenset({AMENITY})},
    )
    assert smallest_workable_threshold(data, DISTANCE, {("v1", "A"): 100.0}, 1_000.0) is None


def test_full_report_is_internally_consistent():
    data = DiagnosisInput(
        vendor_ids=tuple(f"v{i}" for i in range(6)),
        zone_capacity={"A": 2},
        blocked_by={},
    )
    report = diagnose(data)

    assert CAPACITY_RULE in report.conflicting_rules
    assert report.capacity_shortfall > 0, "naming capacity implies a real shortfall"
