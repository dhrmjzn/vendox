from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from app.auth.dependencies import Principal, current_principal, require_committee
from pydantic import BaseModel, Field
from app.services.mock_store import db
from app.models.domain import Scenario, ScenarioExtractedConstraints, PlanResult
from app.ai.scenario_parser import AIScenarioParser
from app.gis.spatial_engine import SpatialCandidateEngine
from app.optimization.solver import VendorAllocationSolver

router = APIRouter(prefix="/api/scenarios", tags=["scenarios"])

class CreateScenarioRequest(BaseModel):
    # created_by is taken from the access token, never the client.
    raw_description: str = Field(min_length=10, max_length=4000)

class ScenarioResponse(BaseModel):
    scenario: Scenario
    plans: List[PlanResult] = []

@router.get("", response_model=List[Scenario])
def list_scenarios(_: Principal = Depends(current_principal)):
    return list(db.scenarios.values())

@router.post("/create", response_model=Scenario)
async def create_scenario(req: CreateScenarioRequest, principal: Principal = Depends(require_committee)):
    available_codes = [z.code for z in db.zones.values()]
    parser = AIScenarioParser(available_zone_codes=available_codes)
    
    parsed = await parser.parse_scenario_description(req.raw_description)

    # Match parsed zone codes to zone IDs
    affected_ids = [z.id for z in db.zones.values() if z.code in parsed.affected_zone_codes]
    if not affected_ids and db.zones:
        affected_ids = ["z-01"] # Default to Z-01 Commercial Rd

    extracted = ScenarioExtractedConstraints(
        affected_zones=parsed.affected_zone_codes,
        closure_duration_days=parsed.closure_duration_days,
        closure_reason=parsed.closure_reason,
        special_rules=parsed.special_rules
    )

    scenario = Scenario(
        title=parsed.title,
        raw_description=req.raw_description,
        status="extracted",
        affected_zone_ids=affected_ids,
        extracted_constraints=extracted,
        created_by=principal.profile_id
    )

    db.scenarios[scenario.id] = scenario
    db.add_audit_log("scenario", scenario.id, "CREATE_SCENARIO", principal.profile_id, {"title": scenario.title, "affected_zones": parsed.affected_zone_codes})

    return scenario

@router.post("/{scenario_id}/run-optimization", response_model=List[PlanResult])
def run_optimization(scenario_id: str, principal: Principal = Depends(require_committee)):
    scenario = db.scenarios.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    # 1. Identify affected vendors
    affected_vendors = [
        v for v in db.vendors.values() if v.current_zone_id in scenario.affected_zone_ids
    ]
    if not affected_vendors:
        # Fallback to all vendors if none specifically match
        affected_vendors = list(db.vendors.values())

    # 2. Run GIS Spatial Candidate Engine
    #    A scenario may carry a relocation cap of its own. It is applied here,
    #    in the same filter as every other rule, so it shows up in the candidate
    #    matrix as a real rejection with a real distance attached rather than as
    #    a special case further down.
    distance_cap = scenario.extracted_constraints.max_relocation_distance_m
    spatial_engine = SpatialCandidateEngine(list(db.zones.values()))
    candidate_matrix = []

    for v in affected_vendors:
        cands = spatial_engine.filter_candidate_zones_for_vendor(
            vendor=v,
            displaced_zone_ids=scenario.affected_zone_ids,
            category_capacities=db.category_capacities,
            max_distance_override=distance_cap
        )
        candidate_matrix.extend(cands)

    # 3. Run OR-Tools MILP Solver for Plan A & Plan B
    solver = VendorAllocationSolver(
        scenario_id=scenario_id,
        vendors=affected_vendors,
        zones=list(db.zones.values()),
        candidate_matrix=candidate_matrix,
        category_capacities=db.category_capacities,
        distance_threshold_m=distance_cap
    )

    # Three objectives, three genuinely different trade-offs. None is labelled
    # best: the committee picks a point on the curve.
    plans = [
        solver.solve(plan_name="Plan A - Lowest total distance", objective_type="min_total_distance"),
        solver.solve(plan_name="Plan B - Fairest worst case", objective_type="fairness_balanced"),
        solver.solve(plan_name="Plan C - Preference aware", objective_type="preference_aware"),
    ]

    # Re-running replaces the previous alternatives rather than adding to them.
    # Only drafts: a plan that has been shared with vendors or approved is part
    # of the record and stays visible. Without this the planning page grew by
    # three cards every run, and the committee had to work out which set was
    # current from the timestamps.
    for existing in db.plans.values():
        if existing.scenario_id == scenario_id and existing.status == "draft":
            existing.status = "superseded"

    for plan in plans:
        db.plans[plan.id] = plan

    feasible = [p for p in plans if p.is_feasible]
    errored = [
        p for p in plans
        if (p.infeasibility_summary or {}).get("outcome") == "SOLVER_ERROR"
    ]
    if errored:
        outcome = "SOLVER_ERROR"
    elif feasible:
        outcome = "FEASIBLE"
    else:
        outcome = "NO_FEASIBLE_ASSIGNMENT"

    scenario.status = "planned"
    db.add_audit_log(
        "scenario", scenario_id, "RUN_OPTIMIZATION", principal.profile_id,
        {
            "generated_plans": [p.id for p in plans],
            "affected_vendors": len(affected_vendors),
            "candidate_pairs": len(candidate_matrix),
            "eligible_pairs": sum(1 for c in candidate_matrix if c.is_eligible),
            "max_relocation_distance_m": distance_cap,
            "result": outcome,
            "feasible_plans": len(feasible),
        },
    )

    # A refusal is a decision the committee acted on, so it is recorded in its
    # own right rather than being inferable only from an empty plan list. No
    # assignments are created for it - there are none to create.
    if outcome == "NO_FEASIBLE_ASSIGNMENT":
        summary = plans[0].infeasibility_summary or {}
        db.add_audit_log(
            "scenario", scenario_id, "NO_FEASIBLE_ASSIGNMENT", principal.profile_id,
            {
                "result": "NO_FEASIBLE_ASSIGNMENT",
                "solver_status": summary.get("solver_status"),
                "affected_vendors": len(affected_vendors),
                "distance_threshold_m": summary.get("distance_threshold_m"),
                "distance_threshold_source": summary.get("distance_threshold_source"),
                "conflicting_rules": summary.get("conflicting_rules", []),
                "candidate_zones_evaluated": summary.get("candidate_zones_evaluated"),
                "constraint_summary": summary.get("conflict_details"),
            },
        )

    return plans


class AffectedVendor(BaseModel):
    id: str
    vendor_code: str
    full_name: str
    category: str
    current_lat: float
    current_lng: float
    max_relocation_dist_m: int
    requires_electricity: bool
    requires_water: bool
    preferred_zone_codes: List[str]


class CandidateZoneSummary(BaseModel):
    zone_id: str
    zone_code: str
    zone_name: str
    lat: float
    lng: float
    available_capacity: int
    eligible_vendor_count: int
    blocked_vendor_count: int
    nearest_distance_m: Optional[float]
    block_reasons: List[str]


class ScenarioDetail(BaseModel):
    scenario: Scenario
    max_relocation_distance_m: Optional[int] = None
    """The scenario-wide relocation cap in force, if the committee set one."""
    affected_zone_codes: List[str]
    affected_vendors: List[AffectedVendor]
    candidate_zones: List[CandidateZoneSummary]
    plan_ids: List[str]


@router.get("/{scenario_id}", response_model=ScenarioDetail)
def get_scenario(scenario_id: str, _: Principal = Depends(current_principal)) -> ScenarioDetail:
    """Everything the planning screen needs: who is affected and where they could go."""
    scenario = db.scenarios.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    affected = [
        v for v in db.vendors.values() if v.current_zone_id in scenario.affected_zone_ids
    ]

    distance_cap = scenario.extracted_constraints.max_relocation_distance_m
    engine = SpatialCandidateEngine(list(db.zones.values()))
    per_zone: dict = {}
    for vendor in affected:
        for cand in engine.filter_candidate_zones_for_vendor(
            vendor=vendor,
            displaced_zone_ids=scenario.affected_zone_ids,
            category_capacities=db.category_capacities,
            max_distance_override=distance_cap,
        ):
            bucket = per_zone.setdefault(
                cand.zone_id, {"eligible": 0, "blocked": 0, "nearest": None, "reasons": set()}
            )
            if cand.is_eligible:
                bucket["eligible"] += 1
                if bucket["nearest"] is None or cand.distance_meters < bucket["nearest"]:
                    bucket["nearest"] = cand.distance_meters
            else:
                bucket["blocked"] += 1
                if cand.ineligibility_reason:
                    bucket["reasons"].add(cand.ineligibility_reason)

    candidates = []
    for zone_id, stats in per_zone.items():
        zone = db.zones.get(zone_id)
        if not zone:
            continue
        candidates.append(
            CandidateZoneSummary(
                zone_id=zone.id,
                zone_code=zone.code,
                zone_name=zone.name,
                lat=zone.lat,
                lng=zone.lng,
                available_capacity=zone.available_capacity,
                eligible_vendor_count=stats["eligible"],
                blocked_vendor_count=stats["blocked"],
                nearest_distance_m=round(stats["nearest"], 1) if stats["nearest"] else None,
                block_reasons=sorted(stats["reasons"])[:3],
            )
        )
    candidates.sort(key=lambda c: (-c.eligible_vendor_count, c.zone_code))

    zone_codes = [
        db.zones[z].code for z in scenario.affected_zone_ids if z in db.zones
    ]

    return ScenarioDetail(
        scenario=scenario,
        max_relocation_distance_m=distance_cap,
        affected_zone_codes=zone_codes,
        affected_vendors=[
            AffectedVendor(
                id=v.id,
                vendor_code=v.vendor_code,
                full_name=v.full_name,
                category=v.category,
                current_lat=v.current_lat,
                current_lng=v.current_lng,
                max_relocation_dist_m=v.max_relocation_dist_m,
                requires_electricity=v.requires_electricity,
                requires_water=v.requires_water,
                preferred_zone_codes=[
                    db.zones[z].code for z in v.preferred_zone_ids if z in db.zones
                ],
            )
            for v in affected
        ],
        candidate_zones=candidates,
        plan_ids=[p.id for p in db.plans.values() if p.scenario_id == scenario_id],
    )
