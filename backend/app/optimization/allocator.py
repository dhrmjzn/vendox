"""Constrained vendor-to-zone allocation on CP-SAT.

Two properties matter more here than raw solve speed, because both are things
the committee has to be able to defend:

1. A hard constraint cannot be violated. Feasibility is structural, not a
   post-hoc check that something else might have skipped.
2. When no allocation exists, the model says so *and* names the colliding
   constraint families and what would restore feasibility. The core is
   minimised by deletion so every rule it names is genuinely load-bearing,
   rather than a bare "no solution".

Distances arrive as a precomputed matrix in metres, so the solver never talks
to PostGIS directly and stays unit-testable.
"""

from __future__ import annotations

import statistics
from time import perf_counter

from ortools.sat.python import cp_model

from .diagnosis import (
    CAPACITY_RULE,
    COVERAGE_RULE,
    DiagnosisInput,
    minimal_conflict as _generic_minimal_conflict,
)
from .models import (
    RULE_LABELS,
    Assignment,
    Conflict,
    Constraints,
    Objective,
    PlanMetrics,
    PlanResult,
    Relaxation,
    RuleFamily,
    Vendor,
    Zone,
)

# Solve determinism. A demo and a test suite both need the same plan every run,
# and an appeal needs to be able to re-derive a past decision exactly.
RANDOM_SEED = 42
MAX_SOLVE_SECONDS = 10.0

DistanceMatrix = dict[tuple[str, str], float]


def _eligibility_blockers(
    vendor: Vendor,
    zone: Zone,
    distance_m: float,
    constraints: Constraints,
) -> set[RuleFamily]:
    """Which hard-constraint families forbid this vendor in this zone."""
    blockers: set[RuleFamily] = set()

    if zone.is_closed:
        blockers.add(RuleFamily.ZONE_CLOSURE)
    if zone.allowed_categories is not None and vendor.category not in zone.allowed_categories:
        blockers.add(RuleFamily.CATEGORY)
    if vendor.requires_accessible and not zone.is_accessible:
        blockers.add(RuleFamily.ACCESSIBILITY)
    if constraints.max_distance_m is not None and distance_m > constraints.max_distance_m:
        blockers.add(RuleFamily.DISTANCE_THRESHOLD)

    return blockers


def _preference_rank(vendor: Vendor, zone_id: str) -> int | None:
    try:
        return vendor.preferred_zone_ids.index(zone_id)
    except ValueError:
        return None


from .metrics import gini as _gini


def _build_metrics(
    assignments: list[Assignment],
    unresolved: list[str],
    zones: list[Zone],
) -> PlanMetrics:
    distances = [a.distance_m for a in assignments]
    placed_per_zone: dict[str, int] = {}
    for a in assignments:
        placed_per_zone[a.zone_id] = placed_per_zone.get(a.zone_id, 0) + 1

    return PlanMetrics(
        assigned_count=len(assignments),
        unresolved_count=len(unresolved),
        total_distance_m=sum(distances),
        mean_distance_m=statistics.fmean(distances) if distances else 0.0,
        median_distance_m=statistics.median(distances) if distances else 0.0,
        max_distance_m=max(distances) if distances else 0.0,
        preference_satisfied_count=sum(1 for a in assignments if a.preference_rank is not None),
        gini=_gini(distances),
        zone_utilisation={z.id: (placed_per_zone.get(z.id, 0), z.capacity) for z in zones},
    )


def _new_solver(time_limit_s: float = MAX_SOLVE_SECONDS) -> cp_model.CpSolver:
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.random_seed = RANDOM_SEED
    # Single worker keeps the search deterministic; at this problem size the
    # parallel speedup is irrelevant and reproducibility is not.
    solver.parameters.num_search_workers = 1
    return solver


def allocate(
    vendors: list[Vendor],
    zones: list[Zone],
    distances: DistanceMatrix,
    constraints: Constraints,
    objective: Objective = Objective.MIN_TOTAL,
    time_limit_s: float = MAX_SOLVE_SECONDS,
) -> PlanResult:
    """Allocate vendors to zones, or explain why it cannot be done."""
    started = perf_counter()

    if not vendors:
        return PlanResult(
            feasible=True,
            objective=objective,
            metrics=_build_metrics([], [], zones),
            solver_status="EMPTY",
            solve_time_s=perf_counter() - started,
        )

    if not zones:
        # No candidate zones at all: infeasible under coverage, otherwise a
        # plan in which nobody moves anywhere.
        return PlanResult(
            feasible=not constraints.require_full_coverage,
            objective=objective,
            unresolved_vendor_ids=sorted(v.id for v in vendors),
            metrics=_build_metrics([], [v.id for v in vendors], zones),
            conflicts=(
                [
                    Conflict(
                        families=(RuleFamily.COVERAGE,),
                        affected_vendor_ids=tuple(sorted(v.id for v in vendors)),
                        detail="No candidate zones were found for this scenario.",
                    )
                ]
                if constraints.require_full_coverage
                else []
            ),
            solver_status="NO_CANDIDATE_ZONES",
            solve_time_s=perf_counter() - started,
        )

    model = cp_model.CpModel()

    # One assumption literal per constraint family. An UNSAT core over these
    # is small enough for a person to read.
    family_lits: dict[RuleFamily, cp_model.IntVar] = {
        family: model.NewBoolVar(f"assume_{family.value}") for family in RuleFamily
    }

    x: dict[tuple[str, str], cp_model.IntVar] = {}
    for v in vendors:
        for z in zones:
            x[v.id, z.id] = model.NewBoolVar(f"x_{v.id}_{z.id}")

    # Eligibility, gated so a violation traces back to a named family.
    for v in vendors:
        for z in zones:
            d = distances[v.id, z.id]
            for family in _eligibility_blockers(v, z, d, constraints):
                model.Add(x[v.id, z.id] == 0).OnlyEnforceIf(family_lits[family])

    # Each vendor lands in at most one zone, always.
    for v in vendors:
        model.Add(sum(x[v.id, z.id] for z in zones) <= 1)

    placed = {v.id: model.NewBoolVar(f"placed_{v.id}") for v in vendors}
    for v in vendors:
        model.Add(sum(x[v.id, z.id] for z in zones) == placed[v.id])

    if constraints.require_full_coverage:
        for v in vendors:
            model.Add(placed[v.id] == 1).OnlyEnforceIf(family_lits[RuleFamily.COVERAGE])

    for z in zones:
        model.Add(
            sum(x[v.id, z.id] for v in vendors) <= z.capacity
        ).OnlyEnforceIf(family_lits[RuleFamily.CAPACITY])

    # --- objective -------------------------------------------------------
    # Costs are integer metres so distance and preference trade off on one scale.
    def cost(v: Vendor, z: Zone) -> int:
        c = distances[v.id, z.id]
        if objective is Objective.PREFERENCE_WEIGHTED and _preference_rank(v, z.id) is None:
            c += constraints.preference_penalty_m
        return round(c)

    travel = sum(cost(v, z) * x[v.id, z.id] for v in vendors for z in zones)
    unplaced_cost = sum(
        round(constraints.unassigned_penalty_m) * (1 - placed[v.id]) for v in vendors
    )

    if objective is Objective.MIN_MAX:
        # Lexicographic: flatten the worst case first, then break ties on total
        # displacement so the vendors who aren't binding still get sane zones.
        worst = model.NewIntVar(0, round(max(distances.values())) + 1, "worst")
        for v in vendors:
            for z in zones:
                model.Add(worst >= round(distances[v.id, z.id])).OnlyEnforceIf(x[v.id, z.id])
        model.Minimize(worst + unplaced_cost)
    else:
        model.Minimize(travel + unplaced_cost)

    model.AddAssumptions(list(family_lits.values()))

    solver = _new_solver(time_limit_s)
    status = solver.Solve(model)

    if status in (cp_model.INFEASIBLE, cp_model.MODEL_INVALID):
        result = _explain_infeasibility(vendors, zones, distances, constraints)
        result.objective = objective
        result.solve_time_s = perf_counter() - started
        return result

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return PlanResult(
            feasible=False,
            objective=objective,
            solver_status=solver.StatusName(status),
            solve_time_s=perf_counter() - started,
            conflicts=[
                Conflict(
                    families=(),
                    affected_vendor_ids=(),
                    detail="The solver did not reach a conclusion within the time limit.",
                )
            ],
        )

    # Second lexicographic pass for MIN_MAX: hold the worst case, cut the total.
    if objective is Objective.MIN_MAX:
        best_worst = solver.Value(worst)
        model.Add(worst <= best_worst)
        model.Minimize(travel + unplaced_cost)
        solver = _new_solver(time_limit_s)
        status = solver.Solve(model)

    assignments: list[Assignment] = []
    unresolved: list[str] = []
    for v in vendors:
        chosen = next((z for z in zones if solver.Value(x[v.id, z.id])), None)
        if chosen is None:
            unresolved.append(v.id)
            continue
        assignments.append(
            Assignment(
                vendor_id=v.id,
                zone_id=chosen.id,
                distance_m=distances[v.id, chosen.id],
                preference_rank=_preference_rank(v, chosen.id),
            )
        )

    assignments.sort(key=lambda a: a.vendor_id)
    return PlanResult(
        feasible=True,
        objective=objective,
        assignments=assignments,
        unresolved_vendor_ids=sorted(unresolved),
        metrics=_build_metrics(assignments, unresolved, zones),
        solver_status=solver.StatusName(status),
        solve_time_s=perf_counter() - started,
    )


# ---------------------------------------------------------------------------
# Infeasibility
# ---------------------------------------------------------------------------


def _active_families(
    vendors: list[Vendor],
    zones: list[Zone],
    distances: DistanceMatrix,
    constraints: Constraints,
) -> set[RuleFamily]:
    """Families that actually restrict this instance.

    A rule that forbids nothing here must never appear in a conflict report.
    """
    active: set[RuleFamily] = {RuleFamily.CAPACITY}
    if constraints.require_full_coverage:
        active.add(RuleFamily.COVERAGE)
    for v in vendors:
        for z in zones:
            active |= _eligibility_blockers(v, z, distances[v.id, z.id], constraints)
    return active


def _diagnosis_input(
    vendors: list[Vendor],
    zones: list[Zone],
    distances: DistanceMatrix,
    constraints: Constraints,
) -> DiagnosisInput:
    """Express this instance in the shared diagnosis vocabulary."""
    blocked = {
        (v.id, z.id): frozenset(
            f.value for f in _eligibility_blockers(v, z, distances[v.id, z.id], constraints)
        )
        for v in vendors
        for z in zones
    }
    return DiagnosisInput(
        vendor_ids=tuple(v.id for v in vendors),
        zone_capacity={z.id: z.capacity for z in zones},
        blocked_by={k: val for k, val in blocked.items() if val},
        require_coverage=constraints.require_full_coverage,
    )


def _minimal_conflict(
    vendors: list[Vendor],
    zones: list[Zone],
    distances: DistanceMatrix,
    constraints: Constraints,
) -> tuple[RuleFamily, ...]:
    """Minimal set of rule families that cannot all hold at once.

    Delegates to the shared engine in :mod:`diagnosis` so the live MILP path
    and this CP-SAT path report conflicts through identical logic.
    """
    names = _generic_minimal_conflict(
        _diagnosis_input(vendors, zones, distances, constraints)
    )
    by_value = {f.value: f for f in RuleFamily}
    by_value[CAPACITY_RULE] = RuleFamily.CAPACITY
    by_value[COVERAGE_RULE] = RuleFamily.COVERAGE
    return tuple(sorted((by_value[n] for n in names if n in by_value), key=lambda f: f.value))


def _explain_infeasibility(
    vendors: list[Vendor],
    zones: list[Zone],
    distances: DistanceMatrix,
    constraints: Constraints,
) -> PlanResult:
    """Turn UNSAT into a named conflict plus concrete relaxations."""
    families = _minimal_conflict(vendors, zones, distances, constraints)

    # Which vendors have no admissible zone left under the full rule set.
    stranded = [
        v.id
        for v in vendors
        if all(
            _eligibility_blockers(v, z, distances[v.id, z.id], constraints) for z in zones
        )
    ]

    detail = (
        "These constraints cannot all hold at once: "
        + " · ".join(RULE_LABELS[f] for f in families)
        + "."
        if families
        else "The constraint set has no solution."
    )
    if stranded:
        detail += f" {len(stranded)} vendor(s) have no admissible zone."

    return PlanResult(
        feasible=False,
        objective=Objective.MIN_TOTAL,
        conflicts=[
            Conflict(families=families, affected_vendor_ids=tuple(stranded), detail=detail)
        ],
        relaxations=_find_relaxations(vendors, zones, distances, constraints, families),
        solver_status="INFEASIBLE",
    )


def _is_feasible(
    vendors: list[Vendor],
    zones: list[Zone],
    distances: DistanceMatrix,
    constraints: Constraints,
) -> bool:
    """Feasibility-only probe used while searching for a working relaxation."""
    model = cp_model.CpModel()
    x = {
        (v.id, z.id): model.NewBoolVar(f"x_{v.id}_{z.id}") for v in vendors for z in zones
    }
    for v in vendors:
        for z in zones:
            if _eligibility_blockers(v, z, distances[v.id, z.id], constraints):
                model.Add(x[v.id, z.id] == 0)
        model.Add(sum(x[v.id, z.id] for z in zones) == 1)
    for z in zones:
        model.Add(sum(x[v.id, z.id] for v in vendors) <= z.capacity)

    return _new_solver().Solve(model) in (cp_model.OPTIMAL, cp_model.FEASIBLE)


def _find_relaxations(
    vendors: list[Vendor],
    zones: list[Zone],
    distances: DistanceMatrix,
    constraints: Constraints,
    families: tuple[RuleFamily, ...],
) -> list[Relaxation]:
    """Smallest changes that would restore feasibility.

    Answering "raise the threshold to 1.6 km" is the difference between a
    system that refuses and one that helps.
    """
    out: list[Relaxation] = []
    from dataclasses import replace

    # Distance: binary-search the tightest threshold that still works.
    if RuleFamily.DISTANCE_THRESHOLD in families and constraints.max_distance_m is not None:
        candidates = sorted({round(d) for d in distances.values() if d > constraints.max_distance_m})
        lo, hi, found = 0, len(candidates) - 1, None
        while lo <= hi:
            mid = (lo + hi) // 2
            if _is_feasible(
                vendors, zones, distances, replace(constraints, max_distance_m=candidates[mid])
            ):
                found = candidates[mid]
                hi = mid - 1
            else:
                lo = mid + 1
        if found is not None:
            out.append(
                Relaxation(
                    family=RuleFamily.DISTANCE_THRESHOLD,
                    description=(
                        f"Raise the maximum relocation distance from "
                        f"{constraints.max_distance_m / 1000:.1f} km to {found / 1000:.1f} km."
                    ),
                )
            )

    # Capacity: how many extra slots would clear the shortfall.
    if RuleFamily.CAPACITY in families:
        for extra in range(1, len(vendors) + 1):
            widened = [replace(z, capacity=z.capacity + extra) for z in zones]
            if _is_feasible(vendors, widened, distances, constraints):
                out.append(
                    Relaxation(
                        family=RuleFamily.CAPACITY,
                        description=(
                            f"Add {extra} slot(s) to each candidate zone, or open "
                            f"an additional zone."
                        ),
                    )
                )
                break

    if RuleFamily.CATEGORY in families:
        blocked = sorted(
            {
                v.category
                for v in vendors
                if all(
                    RuleFamily.CATEGORY
                    in _eligibility_blockers(v, z, distances[v.id, z.id], constraints)
                    for z in zones
                )
            }
        )
        if blocked:
            out.append(
                Relaxation(
                    family=RuleFamily.CATEGORY,
                    description=(
                        "Permit these trade categories in at least one candidate zone: "
                        + ", ".join(blocked)
                        + "."
                    ),
                )
            )

    if RuleFamily.COVERAGE in families and not out:
        out.append(
            Relaxation(
                family=RuleFamily.COVERAGE,
                description=(
                    "Allow a partial plan, leaving some vendors unresolved for "
                    "manual handling, instead of requiring every vendor to be placed."
                ),
            )
        )

    return out
