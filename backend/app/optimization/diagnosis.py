"""Why an allocation is impossible, computed rather than asserted.

A solver that returns "no feasible assignment" and stops is not much more
useful than one that guesses. What a committee needs is which rules collided
and what the smallest change would be.

The engine here is deliberately generic: it knows nothing about vending,
distances or amenities. It takes a set of blocked (vendor, zone) pairs, each
labelled with the rule names responsible, and works out which of those rules
are genuinely load-bearing. Whatever rule vocabulary the GIS and rules layers
already produce is the vocabulary the report speaks, so eligibility logic lives
in one place and is never restated here.

The minimisation matters. CP-SAT's own SufficientAssumptionsForInfeasibility
returns a *sufficient* core, and in practice hands back every assumption -
which would have the report blaming rules that forbid nothing in that scenario.
Deleting each candidate rule and re-testing costs a handful of trivial solves
and leaves a core in which every named rule is doing work.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ortools.sat.python import cp_model

COVERAGE_RULE = "coverage"
"""Every affected vendor must be placed somewhere."""

CAPACITY_RULE = "capacity"
"""No zone may hold more vendors than it has slots."""

GROUP_CAPACITY_RULE = "category_capacity"
"""No zone may exceed its per-category sub-limit (e.g. cooked food stalls)."""

_PROBE_TIME_LIMIT_S = 5.0


@dataclass(frozen=True)
class DiagnosisInput:
    vendor_ids: tuple[str, ...]
    zone_capacity: Mapping[str, int]
    blocked_by: Mapping[tuple[str, str], frozenset[str]]
    """(vendor_id, zone_id) -> rule names that forbid the pairing."""
    require_coverage: bool = True
    vendor_group: Mapping[str, str] | None = None
    """vendor_id -> group key (trade category). Needed for group capacity."""
    group_capacity: Mapping[tuple[str, str], int] | None = None
    """(zone_id, group key) -> sub-limit within that zone."""


@dataclass(frozen=True)
class Diagnosis:
    conflicting_rules: tuple[str, ...]
    """A minimal set of rules that cannot all hold at once."""
    stranded_vendor_ids: tuple[str, ...]
    """Vendors with no admissible zone under the full rule set."""
    capacity_shortfall: int
    """Extra slots needed overall, 0 if capacity is not the binding issue."""


def _probe_solver() -> cp_model.CpSolver:
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = _PROBE_TIME_LIMIT_S
    solver.parameters.random_seed = 42
    solver.parameters.num_search_workers = 1
    return solver


def active_rules(data: DiagnosisInput) -> set[str]:
    """Rules that actually restrict this instance.

    A rule forbidding nothing here must never surface in a conflict report.
    """
    rules: set[str] = {CAPACITY_RULE}
    if data.require_coverage:
        rules.add(COVERAGE_RULE)
    if data.group_capacity:
        rules.add(GROUP_CAPACITY_RULE)
    for names in data.blocked_by.values():
        rules |= names
    return rules


def satisfiable_under(data: DiagnosisInput, rules: frozenset[str]) -> bool:
    """Is a valid allocation possible when only ``rules`` are enforced?"""
    model = cp_model.CpModel()
    zone_ids = list(data.zone_capacity)
    x = {(v, z): model.NewBoolVar("") for v in data.vendor_ids for z in zone_ids}

    for v in data.vendor_ids:
        for z in zone_ids:
            if data.blocked_by.get((v, z), frozenset()) & rules:
                model.Add(x[v, z] == 0)
        total = sum(x[v, z] for z in zone_ids)
        if COVERAGE_RULE in rules:
            model.Add(total == 1)
        else:
            model.Add(total <= 1)

    if CAPACITY_RULE in rules:
        for z in zone_ids:
            model.Add(sum(x[v, z] for v in data.vendor_ids) <= data.zone_capacity[z])

    if GROUP_CAPACITY_RULE in rules and data.group_capacity and data.vendor_group:
        for (z, group), limit in data.group_capacity.items():
            if z not in zone_ids:
                continue
            members = [v for v in data.vendor_ids if data.vendor_group.get(v) == group]
            if members:
                model.Add(sum(x[v, z] for v in members) <= limit)

    return _probe_solver().Solve(model) in (cp_model.OPTIMAL, cp_model.FEASIBLE)


def minimal_conflict(data: DiagnosisInput) -> tuple[str, ...]:
    """Deletion-based minimal unsatisfiable subset over the rule names.

    Returns an empty tuple when the instance is satisfiable: there is no
    conflict to report, and a solvable plan must never come back carrying one.
    """
    core = active_rules(data)
    if satisfiable_under(data, frozenset(core)):
        return ()

    for rule in sorted(core):
        trial = core - {rule}
        if not satisfiable_under(data, frozenset(trial)):
            # Still impossible without it, so it was never part of the conflict.
            core = trial

    return tuple(sorted(core))


def stranded_vendors(data: DiagnosisInput) -> tuple[str, ...]:
    """Vendors blocked from every zone, capacity aside."""
    zone_ids = list(data.zone_capacity)
    return tuple(
        v
        for v in data.vendor_ids
        if all(data.blocked_by.get((v, z), frozenset()) for z in zone_ids)
    )


def capacity_shortfall(data: DiagnosisInput) -> int:
    """Extra slots per zone that would restore feasibility, 0 if capacity is fine.

    Comparing headcount against total capacity is not enough: a distance
    threshold can make only two zones reachable while the city as a whole has
    ample room, so the city-wide sum says there is no shortage when there
    plainly is one. This searches for the smallest uniform per-zone increase
    that actually makes the instance solvable.
    """
    rules = frozenset(active_rules(data))
    if satisfiable_under(data, rules):
        return 0

    for extra in range(1, len(data.vendor_ids) + 1):
        widened = DiagnosisInput(
            vendor_ids=data.vendor_ids,
            zone_capacity={z: c + extra for z, c in data.zone_capacity.items()},
            blocked_by=data.blocked_by,
            require_coverage=data.require_coverage,
            vendor_group=data.vendor_group,
            group_capacity=(
                {k: v + extra for k, v in data.group_capacity.items()}
                if data.group_capacity
                else None
            ),
        )
        if satisfiable_under(widened, frozenset(active_rules(widened))):
            return extra

    return 0


def diagnose(data: DiagnosisInput) -> Diagnosis:
    """Full report: what collided, who is stuck, and how short the space is."""
    return Diagnosis(
        conflicting_rules=minimal_conflict(data),
        stranded_vendor_ids=stranded_vendors(data),
        capacity_shortfall=capacity_shortfall(data),
    )


def smallest_workable_threshold(
    data: DiagnosisInput,
    distance_rule: str,
    distances: Mapping[tuple[str, str], float],
    current_threshold_m: float,
) -> float | None:
    """Lowest distance threshold that restores feasibility, or None if none does.

    Binary search over the distances actually present, so the answer is a real
    number from the data rather than a rounded guess.
    """
    candidates = sorted({d for d in distances.values() if d > current_threshold_m})
    if not candidates:
        return None

    def feasible_at(threshold: float) -> bool:
        relaxed = {
            pair: frozenset(r for r in rules if r != distance_rule)
            | ({distance_rule} if distances.get(pair, 0.0) > threshold else frozenset())
            for pair, rules in data.blocked_by.items()
        }
        trial = DiagnosisInput(
            vendor_ids=data.vendor_ids,
            zone_capacity=data.zone_capacity,
            blocked_by=relaxed,
            require_coverage=data.require_coverage,
        )
        return satisfiable_under(trial, frozenset(active_rules(trial)))

    lo, hi, found = 0, len(candidates) - 1, None
    while lo <= hi:
        mid = (lo + hi) // 2
        if feasible_at(candidates[mid]):
            found = candidates[mid]
            hi = mid - 1
        else:
            lo = mid + 1

    return found
