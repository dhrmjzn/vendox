from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from app.services.mock_store import db
from app.auth.dependencies import Principal, current_principal, require_committee, vendor_scope
from app.models.domain import Objection, PlanResult, Vendor
from app.gis.spatial_engine import SpatialCandidateEngine
from app.optimization.solver import VendorAllocationSolver

router = APIRouter(prefix="/api/objections", tags=["objections"])

VALID_REASONS = {
    "excessive_distance",
    "lack_of_amenities",
    "accessibility_issue",
    "livelihood_conflict",
    "other",
}


class SubmitObjectionRequest(BaseModel):
    # No vendor_id field: identity comes from the access token. Taking it from
    # the body would let any caller file an objection in another vendor's name.
    assignment_id: str
    reason_category: str
    comments: Optional[str] = Field(default=None, max_length=2000)

class ReviewObjectionRequest(BaseModel):
    status: str # 'accepted' | 'rejected'
    committee_response: Optional[str] = None

@router.get("", response_model=List[Objection])
def list_objections(principal: Principal = Depends(current_principal)):
    """Committee sees every objection; a vendor sees only their own."""
    if principal.is_committee:
        return list(db.objections.values())
    return [o for o in db.objections.values() if o.vendor_id == principal.vendor_id]

@router.post("/submit", response_model=Objection, status_code=status.HTTP_201_CREATED)
def submit_objection(req: SubmitObjectionRequest, vendor: Vendor = Depends(vendor_scope)):
    if req.reason_category not in VALID_REASONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Choose a reason from: " + ", ".join(sorted(VALID_REASONS)) + ".",
        )

    # The assignment must belong to this vendor, or one vendor could object to
    # another's allocation and drag it into re-optimisation.
    owning_plan = next(
        (
            plan for plan in db.plans.values()
            if any(a.id == req.assignment_id and a.vendor_id == vendor.id for a in plan.assignments)
        ),
        None,
    )
    if owning_plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="That proposed allocation was not found for your account.",
        )

    already_open = any(
        o.vendor_id == vendor.id
        and o.assignment_id == req.assignment_id
        and o.status == "pending"
        for o in db.objections.values()
    )
    if already_open:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have an objection under review for this allocation.",
        )

    objection = Objection(
        assignment_id=req.assignment_id,
        plan_id=owning_plan.id,
        scenario_id=owning_plan.scenario_id,
        vendor_id=vendor.id,
        reason_category=req.reason_category,
        comments=req.comments,
        status="pending"
    )
    db.objections[objection.id] = objection
    db.add_audit_log(
        "objection", objection.id, "SUBMIT_OBJECTION", vendor.profile_id,
        {"reason": req.reason_category, "vendor_code": vendor.vendor_code},
    )
    return objection

@router.post("/{objection_id}/review", response_model=Objection)
def review_objection(
    objection_id: str,
    req: ReviewObjectionRequest,
    principal: Principal = Depends(require_committee),
):
    objection = db.objections.get(objection_id)
    if not objection:
        raise HTTPException(status_code=404, detail="Objection not found")
    if req.status not in ("accepted", "rejected"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Status must be 'accepted' or 'rejected'.",
        )

    objection.status = req.status
    objection.committee_response = req.committee_response
    objection.reviewed_at = datetime.utcnow()

    db.add_audit_log("objection", objection_id, "REVIEW_OBJECTION", principal.profile_id, {"status": req.status, "response": req.committee_response})
    return objection

@router.post("/scenarios/{scenario_id}/reoptimize", response_model=PlanResult)
def reoptimize_scenario(scenario_id: str, principal: Principal = Depends(require_committee)):
    scenario = db.scenarios.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    # Gather accepted objection locks: (vendor_id, assigned_zone_id)
    accepted_locks = []
    for obj in db.objections.values():
        if obj.status == "accepted":
            # Find the assigned zone vendor objected to
            for plan in db.plans.values():
                for assign in plan.assignments:
                    if assign.id == obj.assignment_id and assign.assigned_zone_id:
                        accepted_locks.append((obj.vendor_id, assign.assigned_zone_id))

    affected_vendors = [v for v in db.vendors.values() if v.current_zone_id in scenario.affected_zone_ids]
    if not affected_vendors:
        affected_vendors = list(db.vendors.values())

    spatial_engine = SpatialCandidateEngine(list(db.zones.values()))
    candidate_matrix = []

    for v in affected_vendors:
        v_objected_zones = [z_id for (v_id, z_id) in accepted_locks if v_id == v.id]
        cands = spatial_engine.filter_candidate_zones_for_vendor(
            vendor=v,
            displaced_zone_ids=scenario.affected_zone_ids,
            category_capacities=db.category_capacities,
            accepted_objections=v_objected_zones
        )
        candidate_matrix.extend(cands)

    solver = VendorAllocationSolver(
        scenario_id=scenario_id,
        vendors=affected_vendors,
        zones=list(db.zones.values()),
        candidate_matrix=candidate_matrix,
        category_capacities=db.category_capacities
    )

    reoptimized_plan = solver.solve(
        plan_name="Plan C (Re-Optimized Post-Objection)",
        objective_type="reoptimized",
        accepted_objection_locks=accepted_locks
    )

    db.plans[reoptimized_plan.id] = reoptimized_plan
    db.add_audit_log("scenario", scenario_id, "REOPTIMIZE_SCENARIO", principal.profile_id, {"reoptimized_plan_id": reoptimized_plan.id, "accepted_locks_count": len(accepted_locks)})

    return reoptimized_plan
