import math
import statistics
from typing import List, Dict, Tuple, Optional
from ortools.linear_solver import pywraplp
from app.models.domain import Vendor, Zone, CandidateZoneResult, PlanResult, AssignmentResult
from app.optimization.metrics import gini
from app.optimization.diagnosis import (
    DiagnosisInput,
    diagnose,
    smallest_workable_threshold,
)

# What each objective buys and what it costs. Stated plainly so the committee
# chooses a trade-off rather than being told which plan is "best".
TRADE_OFF_NOTES: Dict[str, str] = {
    "min_total_distance": "Lowest total travel across all vendors. May place a "
                          "small number of vendors much further than the rest.",
    "fairness_balanced": "Protects the worst-affected vendor by penalising long "
                         "moves disproportionately. Total distance is usually higher.",
    "preference_aware": "Favours zones vendors asked for. Can raise both total and "
                        "worst-case distance in exchange for fewer objections.",
    "reoptimized": "Rebuilt after accepted objections, which are excluded as "
                   "hard constraints.",
}

# Human-readable names for the rule codes the GIS and rules layers emit.
RULE_LABELS: Dict[str, str] = {
    "coverage": "every affected vendor must be placed",
    "capacity": "zone capacity limits",
    "category_capacity": "per-category sub-limits",
    "distance_threshold": "maximum relocation distance",
    "objection_lock": "zones excluded by accepted vendor objections",
    "amenity_electricity": "electricity requirement",
    "amenity_water": "water requirement",
    "zone_closure": "zones closed by this scenario",
    "eligibility": "zone eligibility rules",
}

# Solver status codes, named. Used only to report *how* a run ended so the
# committee can tell a proved result from a failed one.
_STATUS_NAMES: Dict[int, str] = {
    pywraplp.Solver.OPTIMAL: "OPTIMAL",
    pywraplp.Solver.FEASIBLE: "FEASIBLE",
    pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
    pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
    pywraplp.Solver.ABNORMAL: "ABNORMAL",
    pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
}


class VendorAllocationSolver:
    """Google OR-Tools MILP Solver Engine for Constrained Multi-Objective Vending Relocation."""

    def __init__(
        self,
        scenario_id: str,
        vendors: List[Vendor],
        zones: List[Zone],
        candidate_matrix: List[CandidateZoneResult],
        category_capacities: Dict[Tuple[str, str], int], # (zone_id, category) -> max_cap
        distance_threshold_m: Optional[int] = None # Scenario-wide relocation cap, if any
    ):
        self.scenario_id = scenario_id
        self.distance_threshold_m = distance_threshold_m
        self.vendors = {v.id: v for v in vendors}
        self.zones = {z.id: z for z in zones}
        self.category_capacities = category_capacities

        # Map candidate list: (vendor_id, zone_id) -> CandidateZoneResult
        self.eligible_candidates: Dict[Tuple[str, str], CandidateZoneResult] = {
            (c.vendor_id, c.zone_id): c for c in candidate_matrix if c.is_eligible
        }
        # The rejected pairings are what makes an infeasible run explainable,
        # so they are kept rather than filtered away.
        self.all_candidates: List[CandidateZoneResult] = list(candidate_matrix)

    def solve(
        self,
        plan_name: str,
        objective_type: str = "min_total_distance", # 'min_total_distance' | 'fairness_balanced' | 'reoptimized'
        accepted_objection_locks: Optional[List[Tuple[str, str]]] = None # List of (vendor_id, zone_id) locks
    ) -> PlanResult:
        accepted_objection_locks = accepted_objection_locks or []

        # Create SCIP/CBC MIP Solver instance
        solver = pywraplp.Solver.CreateSolver("SCIP")
        if not solver:
            solver = pywraplp.Solver.CreateSolver("CBC")
        if not solver:
            raise RuntimeError("OR-Tools MILP Solver initialization failed (SCIP/CBC unavailable)")

        # 1. Decision Variables
        # x[v, z]: Binary variable = 1 if vendor v assigned to zone z
        x: Dict[Tuple[str, str], pywraplp.Variable] = {}
        # u[v]: Slack binary variable = 1 if vendor v is unassigned
        u: Dict[str, pywraplp.Variable] = {}

        for v_id in self.vendors:
            u[v_id] = solver.BoolVar(f"unassigned_{v_id}")

        for (v_id, z_id), candidate in self.eligible_candidates.items():
            # Check if vendor objected to this zone and objection was accepted
            if (v_id, z_id) in accepted_objection_locks:
                continue # Do not create variable = hard zero
            x[v_id, z_id] = solver.BoolVar(f"x_{v_id}_{z_id}")

        # 2. Hard Constraints

        # Constraint 1: Uniqueness (Each vendor assigned to at most 1 zone or marked unassigned)
        for v_id in self.vendors:
            assigned_vars = [x[v_id, z_id] for z_id in self.zones if (v_id, z_id) in x]
            solver.Add(sum(assigned_vars) + u[v_id] == 1)

        # Constraint 2: Total Zone Capacity
        for z_id, zone in self.zones.items():
            incoming_vars = [x[v_id, z_id] for v_id in self.vendors if (v_id, z_id) in x]
            if incoming_vars:
                solver.Add(sum(incoming_vars) <= zone.available_capacity)

        # Constraint 3: Zone Category Capacity
        for z_id in self.zones:
            # Group vendors by category
            categories = set(v.category for v in self.vendors.values())
            for cat in categories:
                max_cat_cap = self.category_capacities.get((z_id, cat))
                if max_cat_cap is not None:
                    cat_vars = [
                        x[v_id, z_id] for v_id, v in self.vendors.items()
                        if v.category == cat and (v_id, z_id) in x
                    ]
                    if cat_vars:
                        solver.Add(sum(cat_vars) <= max_cat_cap)

        # 3. Objective Function Formulation
        objective = solver.Objective()
        UNASSIGNED_PENALTY = 500000.0  # Massive penalty for leaving vendor unassigned

        # Plan B minimises the worst individual displacement, then uses total
        # distance only to break ties. Expressed lexicographically by weighting
        # the worst case above any achievable total, so shaving a metre off the
        # worst vendor always beats saving distance elsewhere.
        worst_var = None
        if objective_type == "fairness_balanced":
            worst_var = solver.NumVar(0.0, solver.infinity(), "worst_displacement")
            BIG_M = 100000.0
            for (v_id, z_id), var in x.items():
                d = self.eligible_candidates[v_id, z_id].distance_meters
                # Active only when the vendor is actually placed in this zone.
                solver.Add(worst_var >= d - BIG_M * (1 - var))

        for (v_id, z_id), var in x.items():
            dist_m = self.eligible_candidates[v_id, z_id].distance_meters
            if objective_type == "fairness_balanced":
                # Phase one cares only about the worst case; distance is ignored
                # here and minimised in the second pass below.
                weight = 0.0
            elif objective_type == "preference_aware":
                # Distance plus a surcharge for ignoring a stated preference, so
                # the two trade off on one scale (metres). Soft by construction:
                # it can never make an ineligible zone eligible.
                vendor = self.vendors[v_id]
                rank = (
                    vendor.preferred_zone_ids.index(z_id)
                    if z_id in vendor.preferred_zone_ids
                    else None
                )
                weight = dist_m + (0.0 if rank == 0 else 250.0 if rank == 1 else 600.0)
            else:
                # Linear distance penalty (Min total distance)
                weight = dist_m

            objective.SetCoefficient(var, float(weight))

        for v_id, var in u.items():
            objective.SetCoefficient(var, UNASSIGNED_PENALTY)

        if worst_var is not None:
            # Weight of 1 is enough: the unassigned penalty is orders larger, so
            # placing everyone always wins over shrinking the worst case.
            objective.SetCoefficient(worst_var, 1.0)

        objective.SetMinimization()

        # 4. Execute Solve
        status = solver.Solve()

        if worst_var is not None and status in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
            # Second lexicographic pass: hold the worst case at the value just
            # proved achievable, then minimise total distance within that bound.
            # Done as two solves rather than one weighted objective because the
            # weight needed to order the terms strictly would have to exceed the
            # unassigned penalty, at which point leaving everyone unplaced
            # becomes the cheapest answer.
            best_worst = worst_var.solution_value()
            solver.Add(worst_var <= best_worst + 1e-6)

            objective = solver.Objective()
            for (v_id, z_id), var in x.items():
                objective.SetCoefficient(
                    var, float(self.eligible_candidates[v_id, z_id].distance_meters)
                )
            for v_id, var in u.items():
                objective.SetCoefficient(var, UNASSIGNED_PENALTY)
            objective.SetMinimization()
            status = solver.Solve()

        # Check feasibility.
        #
        # Two very different things can go wrong here and they must not be
        # reported as one. The model always admits a solution because every
        # vendor has an "unassigned" slack variable, so a status other than
        # OPTIMAL/FEASIBLE means the solver itself failed - a bug or a resource
        # limit, not a statement about the city. Conflating the two would let a
        # crashed solver masquerade as a confident "no such plan exists".
        if status not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
            if status == pywraplp.Solver.INFEASIBLE:
                summary = self.diagnose_infeasibility(solver_status="INFEASIBLE (proved)")
            else:
                summary = {
                    "reason": "OPTIMIZATION ERROR",
                    "outcome": "SOLVER_ERROR",
                    "solver_status": _STATUS_NAMES.get(status, str(status)),
                    "conflict_details": (
                        "The solver did not return a result. This is a fault in the "
                        "optimisation run, not a finding about the scenario - no "
                        "conclusion should be drawn about whether a plan exists."
                    ),
                    "conflicting_rules": [],
                    "suggested_relaxations": [],
                }
            return PlanResult(
                scenario_id=self.scenario_id,
                plan_name=plan_name,
                objective_type=objective_type,
                is_feasible=False,
                unresolved_count=len(self.vendors),
                affected_vendor_count=len(self.vendors),
                trade_off_note=TRADE_OFF_NOTES.get(objective_type, ""),
                infeasibility_summary=summary
            )

        # 5. Process Solution Assignments & KPI Metrics
        assignments: List[AssignmentResult] = []
        total_dist = 0.0
        max_dist = 0.0
        unresolved_count = 0
        assigned_count = 0

        for v_id, vendor in self.vendors.items():
            assigned_z_id = None
            for z_id in self.zones:
                if (v_id, z_id) in x and x[v_id, z_id].solution_value() > 0.5:
                    assigned_z_id = z_id
                    break

            if assigned_z_id:
                zone = self.zones[assigned_z_id]
                dist_m = self.eligible_candidates[v_id, assigned_z_id].distance_meters
                total_dist += dist_m
                max_dist = max(max_dist, dist_m)
                assigned_count += 1

                # Grounded explanation string templates
                exp_en = f"Assigned to {zone.name} ({zone.code}) located {dist_m:.0f}m away based on category capacity and amenity match."
                exp_ta = f"{zone.name} ({zone.code}) பகுதிக்கு {dist_m:.0f}மீ தொலைவில் ஒதுக்கீடு செய்யப்பட்டுள்ளது."

                assignments.append(AssignmentResult(
                    plan_id="",
                    vendor_id=v_id,
                    vendor_code=vendor.vendor_code,
                    vendor_name=vendor.full_name,
                    vendor_category=vendor.category,
                    assigned_zone_id=assigned_z_id,
                    assigned_zone_code=zone.code,
                    assigned_zone_name=zone.name,
                    assigned_lat=zone.lat,
                    assigned_lng=zone.lng,
                    displacement_distance_m=dist_m,
                    preference_rank=(
                        vendor.preferred_zone_ids.index(assigned_z_id)
                        if assigned_z_id in vendor.preferred_zone_ids
                        else None
                    ),
                    explanation_en=exp_en,
                    explanation_ta=exp_ta
                ))
            else:
                unresolved_count += 1
                assignments.append(AssignmentResult(
                    plan_id="",
                    vendor_id=v_id,
                    vendor_code=vendor.vendor_code,
                    vendor_name=vendor.full_name,
                    vendor_category=vendor.category,
                    assigned_zone_id=None,
                    displacement_distance_m=0.0,
                    explanation_en="Unassigned due to capacity or constraint limits.",
                    explanation_ta="திறன் எல்லை காரணமாக இடம் ஒதுக்கப்படவில்லை."
                ))

        avg_dist = round(total_dist / max(1, assigned_count), 2)
        total_capacity = sum(z.available_capacity for z in self.zones.values())
        capacity_utilization = round((assigned_count / max(1, total_capacity)) * 100.0, 1)

        placed_distances = sorted(
            a.displacement_distance_m for a in assignments if a.assigned_zone_id
        )
        median_dist = round(statistics.median(placed_distances), 2) if placed_distances else 0.0
        preference_hits = sum(1 for a in assignments if a.preference_rank is not None)
        preference_pct = round((preference_hits / max(1, assigned_count)) * 100.0, 1)

        # A plan that leaves vendors unplaced is a partial result, not a
        # success. Report it as such and explain which rules stranded them,
        # rather than presenting it as a clean allocation.
        partial_summary = None
        if unresolved_count:
            # The solve completed and proved this the optimum. That the optimum
            # leaves vendors unplaced is a result about the constraints, and is
            # labelled as such.
            partial_summary = self.diagnose_infeasibility(
                solver_status="OPTIMAL (proved)" if status == pywraplp.Solver.OPTIMAL
                else "FEASIBLE"
            )

        return PlanResult(
            scenario_id=self.scenario_id,
            plan_name=plan_name,
            objective_type=objective_type,
            is_feasible=unresolved_count == 0,
            infeasibility_summary=partial_summary,
            total_displacement_m=round(total_dist, 2),
            avg_displacement_m=avg_dist,
            max_displacement_m=round(max_dist, 2),
            unresolved_count=unresolved_count,
            affected_vendor_count=len(self.vendors),
            median_displacement_m=median_dist,
            capacity_utilization_pct=capacity_utilization,
            preference_satisfied_count=preference_hits,
            preference_satisfaction_pct=preference_pct,
            fairness_gini=gini(placed_distances),
            trade_off_note=TRADE_OFF_NOTES.get(objective_type, ""),
            assignments=assignments
        )


    # ------------------------------------------------------------------
    # Infeasibility diagnosis
    # ------------------------------------------------------------------

    def _diagnosis_input(self) -> DiagnosisInput:
        """Express this instance in the shared diagnosis vocabulary."""
        # Start from "nothing is permitted" and open up only the pairings the
        # GIS and rules layers actually approved. Reading the rejections alone
        # would silently treat a pairing that never appeared in the candidate
        # matrix - the closed zone, most importantly - as available, and the
        # diagnosis would then report a solvable instance as solvable.
        eligible = {
            (c.vendor_id, c.zone_id) for c in self.all_candidates if c.is_eligible
        }
        recorded_rule = {
            (c.vendor_id, c.zone_id): (c.ineligibility_rule or "eligibility")
            for c in self.all_candidates
            if not c.is_eligible
        }

        blocked: Dict[Tuple[str, str], frozenset] = {}
        for v_id in self.vendors:
            for z_id in self.zones:
                if (v_id, z_id) in eligible:
                    continue
                blocked[v_id, z_id] = frozenset(
                    {recorded_rule.get((v_id, z_id), "zone_closure")}
                )

        return DiagnosisInput(
            vendor_ids=tuple(self.vendors),
            zone_capacity={z_id: z.available_capacity for z_id, z in self.zones.items()},
            blocked_by=blocked,
            require_coverage=True,
            vendor_group={v_id: v.category for v_id, v in self.vendors.items()},
            group_capacity=self.category_capacities or None,
        )

    def _rejected_candidate_breakdown(self) -> List[Dict]:
        """Per zone: how close it actually is, and which rule shut it out.

        Aggregated over the affected vendors so the committee reads one row per
        zone rather than one per pairing. The distance is the nearest any
        affected vendor gets to that zone, which is the figure that decides
        whether relaxing the threshold would help.
        """
        per_zone: Dict[str, Dict] = {}
        for cand in self.all_candidates:
            zone = self.zones.get(cand.zone_id)
            if zone is None:
                continue
            row = per_zone.setdefault(
                cand.zone_id,
                {
                    "zone_id": zone.id,
                    "zone_code": zone.code,
                    "zone_name": zone.name,
                    "available_capacity": zone.available_capacity,
                    "nearest_distance_m": None,
                    "eligible_vendor_count": 0,
                    "blocked_vendor_count": 0,
                    "rules": set(),
                    "reasons": set(),
                },
            )
            if row["nearest_distance_m"] is None or cand.distance_meters < row["nearest_distance_m"]:
                row["nearest_distance_m"] = cand.distance_meters
            if cand.is_eligible:
                row["eligible_vendor_count"] += 1
            else:
                row["blocked_vendor_count"] += 1
                row["rules"].add(cand.ineligibility_rule or "eligibility")
                if cand.ineligibility_reason:
                    row["reasons"].add(cand.ineligibility_reason)

        rows = []
        for row in per_zone.values():
            rules = sorted(row.pop("rules"))
            row.pop("reasons")
            rows.append(
                {
                    **row,
                    "nearest_distance_m": (
                        round(row["nearest_distance_m"], 1)
                        if row["nearest_distance_m"] is not None else None
                    ),
                    "rules": rules,
                    "verdict": "ELIGIBLE" if row["eligible_vendor_count"] else "NOT ELIGIBLE",
                    "why": (
                        "; ".join(RULE_LABELS.get(r, r) for r in rules)
                        if rules else "within all limits"
                    ),
                }
            )
        rows.sort(key=lambda r: (r["nearest_distance_m"] is None, r["nearest_distance_m"] or 0))
        return rows

    def effective_distance_threshold_m(self) -> int:
        """The tightest relocation limit actually applied in this run."""
        vendor_min = min(
            (v.max_relocation_dist_m for v in self.vendors.values()), default=0
        )
        if self.distance_threshold_m is None:
            return vendor_min
        return min(vendor_min, self.distance_threshold_m)

    def diagnose_infeasibility(self, solver_status: str = "OPTIMAL (proved)") -> Dict:
        """Name the colliding rules and the smallest change that would help.

        Every figure here is computed from the actual instance - the minimal
        conflict comes from deleting rules and re-testing, and the suggested
        distance threshold is a real value drawn from the candidate matrix.
        """
        data = self._diagnosis_input()
        report = diagnose(data)

        distances = {
            (c.vendor_id, c.zone_id): c.distance_meters for c in self.all_candidates
        }
        current_threshold = self.effective_distance_threshold_m()

        relaxations: List[str] = []
        if "distance_threshold" in report.conflicting_rules:
            workable = smallest_workable_threshold(
                data, "distance_threshold", distances, float(current_threshold)
            )
            if workable is not None:
                relaxations.append(
                    f"Raise the maximum relocation distance from "
                    f"{current_threshold / 1000:.1f} km to {workable / 1000:.1f} km."
                )
        if report.capacity_shortfall > 0:
            relaxations.append(
                f"Add {report.capacity_shortfall} slot(s) to each candidate zone "
                f"(or open an additional zone within reach)."
            )
        if "category_capacity" in report.conflicting_rules:
            relaxations.append(
                "Raise the per-category sub-limit in at least one candidate zone."
            )
        for amenity in ("amenity_electricity", "amenity_water"):
            if amenity in report.conflicting_rules:
                relaxations.append(
                    f"Provide {amenity.split('_')[1]} at a candidate zone, or waive "
                    f"it as a hard requirement for the affected vendors."
                )
        if not relaxations:
            relaxations.append(
                "Allow a partial plan, leaving some vendors unresolved for manual "
                "handling, instead of requiring every vendor to be placed."
            )

        threshold_source = (
            "scenario policy cap"
            if self.distance_threshold_m is not None
            and self.distance_threshold_m <= current_threshold
            else "vendor limit"
        )

        return {
            "reason": "NO FEASIBLE ASSIGNMENT",
            # The optimiser ran to completion. It did not fail; it proved that
            # under these constraints no allocation exists. The UI leans on this
            # to keep the two apart.
            "outcome": "NO_FEASIBLE_ASSIGNMENT",
            "solver_status": solver_status,
            "distance_threshold_m": current_threshold,
            "distance_threshold_source": threshold_source,
            "scenario_distance_cap_m": self.distance_threshold_m,
            "candidate_zones_evaluated": len(self._rejected_candidate_breakdown()),
            "candidate_breakdown": self._rejected_candidate_breakdown(),
            "conflicting_rules": list(report.conflicting_rules),
            "conflict_details": (
                "These constraints cannot all hold at once: "
                + " · ".join(RULE_LABELS.get(r, r) for r in report.conflicting_rules)
                + "."
            ),
            "stranded_vendor_ids": list(report.stranded_vendor_ids),
            "displaced_vendor_count": len(self.vendors),
            "total_available_capacity": sum(z.available_capacity for z in self.zones.values()),
            "capacity_shortfall": report.capacity_shortfall,
            "suggested_relaxations": relaxations,
        }
