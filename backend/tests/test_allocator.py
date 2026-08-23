"""Tests for the allocation engine.

The point of these is to pin the two claims the committee has to be able to
defend: a hard constraint is never violated, and an impossible request is
reported as impossible with a usable reason.
"""

from __future__ import annotations

import random

import pytest

from app.optimization.allocator import allocate
from app.optimization.geo import distance_matrix, haversine_m
from app.optimization.models import (
    Constraints,
    Objective,
    RuleFamily,
    Vendor,
    Zone,
)

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def grid_distances(
    vendors: list[Vendor], zones: list[Zone], table: dict[tuple[str, str], float]
) -> dict[tuple[str, str], float]:
    """Explicit distance table, so instances read clearly in the test body."""
    return {(v.id, z.id): table[v.id, z.id] for v in vendors for z in zones}


def random_instance(seed: int):
    rng = random.Random(seed)
    n_v, n_z = rng.randint(4, 10), rng.randint(2, 4)
    vendors = [Vendor(id=f"v{i}", category="general") for i in range(n_v)]
    # Enough total capacity to keep the instance feasible.
    caps = [n_v // n_z + 2 for _ in range(n_z)]
    zones = [Zone(id=f"z{j}", capacity=caps[j]) for j in range(n_z)]
    distances = {
        (v.id, z.id): float(rng.randint(50, 5_000)) for v in vendors for z in zones
    }
    return vendors, zones, distances


# --------------------------------------------------------------------------
# geo
# --------------------------------------------------------------------------


def test_haversine_matches_known_separation():
    # Chennai Central to Marina Beach, roughly 2.4 km apart.
    d = haversine_m(13.0827, 80.2707, 13.0500, 80.2824)
    assert 3_000 < d < 4_200


def test_distance_matrix_covers_every_pair():
    m = distance_matrix(
        {"v1": (13.03, 80.26), "v2": (13.04, 80.27)},
        {"z1": (13.05, 80.28), "z2": (13.02, 80.25)},
    )
    assert set(m) == {("v1", "z1"), ("v1", "z2"), ("v2", "z1"), ("v2", "z2")}
    assert all(d > 0 for d in m.values())


# --------------------------------------------------------------------------
# feasible allocation
# --------------------------------------------------------------------------


def test_places_every_vendor_when_room_exists():
    vendors = [Vendor(f"v{i}", "food") for i in range(3)]
    zones = [Zone("A", capacity=2), Zone("B", capacity=2)]
    distances = {(v.id, z.id): 100.0 * (i + 1) for i, v in enumerate(vendors) for z in zones}

    result = allocate(vendors, zones, distances, Constraints())

    assert result.feasible
    assert len(result.assignments) == 3
    assert result.unresolved_vendor_ids == []
    assert {a.vendor_id for a in result.assignments} == {"v0", "v1", "v2"}


def test_capacity_is_never_exceeded():
    """The hard constraint the spec cares most about."""
    vendors = [Vendor(f"v{i}", "food") for i in range(5)]
    zones = [Zone("TIGHT", capacity=2), Zone("ROOMY", capacity=3)]
    # Make TIGHT overwhelmingly attractive so a greedy approach would overfill it.
    distances = {
        **{(v.id, "TIGHT"): 10.0 for v in vendors},
        **{(v.id, "ROOMY"): 5_000.0 for v in vendors},
    }

    result = allocate(vendors, zones, distances, Constraints())

    assert result.feasible
    placed_in_tight = sum(1 for a in result.assignments if a.zone_id == "TIGHT")
    assert placed_in_tight == 2, "solver must respect capacity even when it costs distance"


def test_trade_category_restriction_is_enforced():
    vendors = [Vendor("v1", "flowers"), Vendor("v2", "food")]
    zones = [
        Zone("FLOWERS_ONLY", capacity=5, allowed_categories=frozenset({"flowers"})),
        Zone("ANY", capacity=5),
    ]
    distances = {
        ("v1", "FLOWERS_ONLY"): 10.0,
        ("v1", "ANY"): 900.0,
        ("v2", "FLOWERS_ONLY"): 10.0,
        ("v2", "ANY"): 900.0,
    }

    result = allocate(vendors, zones, distances, Constraints())

    assert result.feasible
    placement = {a.vendor_id: a.zone_id for a in result.assignments}
    assert placement["v1"] == "FLOWERS_ONLY"
    assert placement["v2"] == "ANY", "food vendor must not enter a flowers-only zone"


def test_accessibility_requirement_is_enforced():
    vendors = [Vendor("v1", "food", requires_accessible=True)]
    zones = [Zone("STEPS", capacity=5, is_accessible=False), Zone("RAMP", capacity=5)]
    distances = {("v1", "STEPS"): 10.0, ("v1", "RAMP"): 2_000.0}

    result = allocate(vendors, zones, distances, Constraints())

    assert result.feasible
    assert result.assignments[0].zone_id == "RAMP"


def test_closed_zones_are_excluded():
    vendors = [Vendor("v1", "food")]
    zones = [Zone("CLOSED", capacity=5, is_closed=True), Zone("OPEN", capacity=5)]
    distances = {("v1", "CLOSED"): 10.0, ("v1", "OPEN"): 2_000.0}

    result = allocate(vendors, zones, distances, Constraints())

    assert result.assignments[0].zone_id == "OPEN"


def test_preference_weighted_favours_stated_preference():
    vendors = [Vendor("v1", "food", preferred_zone_ids=("WANTED",))]
    zones = [Zone("WANTED", capacity=1), Zone("OTHER", capacity=1)]
    # OTHER is nearer, but only slightly - less than the preference penalty.
    distances = {("v1", "WANTED"): 500.0, ("v1", "OTHER"): 300.0}

    nearest = allocate(vendors, zones, distances, Constraints(), Objective.MIN_TOTAL)
    preferred = allocate(vendors, zones, distances, Constraints(), Objective.PREFERENCE_WEIGHTED)

    assert nearest.assignments[0].zone_id == "OTHER"
    assert preferred.assignments[0].zone_id == "WANTED"
    assert preferred.assignments[0].preference_rank == 0


# --------------------------------------------------------------------------
# objectives
# --------------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(12))
def test_objective_tradeoff_invariants_hold(seed):
    """min-total never loses on total; min-max never loses on the tail.

    This is the trade-off the committee is being asked to choose between, so
    it needs to be a property of the engine rather than a claim in a slide.
    """
    vendors, zones, distances = random_instance(seed)

    by_total = allocate(vendors, zones, distances, Constraints(), Objective.MIN_TOTAL)
    by_tail = allocate(vendors, zones, distances, Constraints(), Objective.MIN_MAX)

    assert by_total.feasible and by_tail.feasible
    assert by_total.metrics.total_distance_m <= by_tail.metrics.total_distance_m + 1e-6
    assert by_tail.metrics.max_distance_m <= by_total.metrics.max_distance_m + 1e-6


def test_min_max_strictly_improves_the_tail_somewhere():
    """Guards against the two objectives silently collapsing into aliases."""
    improved = False
    for seed in range(40):
        vendors, zones, distances = random_instance(seed)
        by_total = allocate(vendors, zones, distances, Constraints(), Objective.MIN_TOTAL)
        by_tail = allocate(vendors, zones, distances, Constraints(), Objective.MIN_MAX)
        if by_tail.metrics.max_distance_m < by_total.metrics.max_distance_m:
            improved = True
            break
    assert improved, "min-max must actually differ from min-total on some instance"


# --------------------------------------------------------------------------
# infeasibility - the part that has to explain itself
# --------------------------------------------------------------------------


def test_tight_distance_threshold_is_infeasible_and_suggests_a_threshold():
    vendors = [Vendor(f"v{i}", "food") for i in range(3)]
    zones = [Zone("FAR", capacity=10)]
    distances = {(v.id, "FAR"): 2_400.0 for v in vendors}

    result = allocate(vendors, zones, distances, Constraints(max_distance_m=1_000.0))

    assert not result.feasible
    assert result.solver_status == "INFEASIBLE"
    assert RuleFamily.DISTANCE_THRESHOLD in result.conflicts[0].families
    assert set(result.conflicts[0].affected_vendor_ids) == {"v0", "v1", "v2"}

    thresholds = [r for r in result.relaxations if r.family is RuleFamily.DISTANCE_THRESHOLD]
    assert thresholds, "must propose a workable threshold, not just refuse"
    assert "2.4 km" in thresholds[0].description


def test_insufficient_capacity_is_infeasible_and_suggests_slots():
    vendors = [Vendor(f"v{i}", "food") for i in range(6)]
    zones = [Zone("A", capacity=2), Zone("B", capacity=2)]
    distances = {(v.id, z.id): 500.0 for v in vendors for z in zones}

    result = allocate(vendors, zones, distances, Constraints())

    assert not result.feasible
    assert RuleFamily.CAPACITY in result.conflicts[0].families
    assert any(r.family is RuleFamily.CAPACITY for r in result.relaxations)


def test_category_deadlock_names_the_blocked_category():
    vendors = [Vendor("v1", "fireworks")]
    zones = [Zone("A", capacity=5, allowed_categories=frozenset({"food"}))]
    distances = {("v1", "A"): 200.0}

    result = allocate(vendors, zones, distances, Constraints())

    assert not result.feasible
    assert RuleFamily.CATEGORY in result.conflicts[0].families
    assert any("fireworks" in r.description for r in result.relaxations)


def test_best_effort_mode_reports_unresolved_instead_of_failing():
    """Partial plans are a legitimate outcome; they just must be labelled."""
    vendors = [Vendor(f"v{i}", "food") for i in range(6)]
    zones = [Zone("A", capacity=2), Zone("B", capacity=2)]
    distances = {(v.id, z.id): 500.0 for v in vendors for z in zones}

    result = allocate(
        vendors, zones, distances, Constraints(require_full_coverage=False)
    )

    assert result.feasible
    assert len(result.assignments) == 4
    assert len(result.unresolved_vendor_ids) == 2
    assert result.metrics.unresolved_count == 2


def test_no_candidate_zones_is_reported_not_crashed():
    vendors = [Vendor("v1", "food")]

    result = allocate(vendors, [], {}, Constraints())

    assert not result.feasible
    assert result.solver_status == "NO_CANDIDATE_ZONES"
    assert result.conflicts[0].affected_vendor_ids == ("v1",)


def test_empty_vendor_set_is_a_trivially_valid_plan():
    result = allocate([], [Zone("A", capacity=5)], {}, Constraints())
    assert result.feasible
    assert result.metrics.assigned_count == 0


# --------------------------------------------------------------------------
# metrics and determinism
# --------------------------------------------------------------------------


def test_metrics_are_computed_from_the_actual_assignments():
    vendors = [Vendor("v1", "food"), Vendor("v2", "food")]
    zones = [Zone("A", capacity=1), Zone("B", capacity=1)]
    distances = {
        ("v1", "A"): 100.0,
        ("v1", "B"): 900.0,
        ("v2", "A"): 900.0,
        ("v2", "B"): 300.0,
    }

    result = allocate(vendors, zones, distances, Constraints())
    m = result.metrics

    assert m.total_distance_m == 400.0
    assert m.mean_distance_m == 200.0
    assert m.max_distance_m == 300.0
    assert m.zone_utilisation == {"A": (1, 1), "B": (1, 1)}
    assert 0.0 <= m.gini <= 1.0


def test_gini_is_zero_when_the_burden_is_shared_equally():
    vendors = [Vendor(f"v{i}", "food") for i in range(4)]
    zones = [Zone("A", capacity=4)]
    distances = {(v.id, "A"): 750.0 for v in vendors}

    result = allocate(vendors, zones, distances, Constraints())

    assert result.metrics.gini == pytest.approx(0.0)


def test_same_inputs_produce_the_same_plan():
    """An appeal months later has to re-derive the identical decision."""
    vendors, zones, distances = random_instance(seed=7)

    first = allocate(vendors, zones, distances, Constraints())
    second = allocate(vendors, zones, distances, Constraints())

    assert [(a.vendor_id, a.zone_id) for a in first.assignments] == [
        (a.vendor_id, a.zone_id) for a in second.assignments
    ]


def test_conflict_core_names_only_load_bearing_rules():
    """Regression: the core must not blame rules that forbid nothing here.

    CP-SAT's own SufficientAssumptionsForInfeasibility returned all six
    families regardless of relevance, which made the report read as canned.
    """
    vendors = [Vendor(f"v{i}", "food") for i in range(3)]
    zones = [Zone("FAR", capacity=10)]  # roomy, open, accessible, all categories
    distances = {(v.id, "FAR"): 2_400.0 for v in vendors}

    result = allocate(vendors, zones, distances, Constraints(max_distance_m=1_000.0))

    families = set(result.conflicts[0].families)
    assert RuleFamily.DISTANCE_THRESHOLD in families
    assert families.isdisjoint(
        {RuleFamily.ACCESSIBILITY, RuleFamily.ZONE_CLOSURE, RuleFamily.CATEGORY}
    ), f"irrelevant rules named in conflict: {families}"
    assert RuleFamily.CAPACITY not in families, "capacity is not binding at 10 slots for 3 vendors"
