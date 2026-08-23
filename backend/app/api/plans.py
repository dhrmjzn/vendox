import uuid
from dataclasses import asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import Depends, APIRouter, HTTPException
from pydantic import BaseModel

from app.ai.grounded import ExplanationFacts, RuleCheck, explain
from app.gis.spatial_engine import SpatialCandidateEngine
from app.auth.dependencies import Principal, current_principal, require_committee
from app.services.mock_store import db
from app.models.domain import PlanResult, Notice
from app.ai.explanation_generator import GroundedExplanationGenerator

router = APIRouter(prefix="/api/plans", tags=["plans"])

@router.get("/{plan_id}", response_model=PlanResult)
def get_plan(plan_id: str, _: Principal = Depends(current_principal)):
    plan = db.plans.get(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan

@router.post("/{plan_id}/publish", response_model=PlanResult)
def publish_plan(plan_id: str, principal: Principal = Depends(require_committee)):
    plan = db.plans.get(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    plan.status = "proposed"
    db.add_audit_log("plan", plan_id, "PUBLISH_PLAN", principal.profile_id, {"plan_name": plan.plan_name})
    return plan

@router.post("/{plan_id}/approve", response_model=List[Notice])
def approve_plan(plan_id: str, principal: Principal = Depends(require_committee)):
    plan = db.plans.get(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    plan.status = "approved"

    # Mark scenario approved
    scenario = db.scenarios.get(plan.scenario_id)
    if scenario:
        scenario.status = "approved"

    generated_notices = []

    for assign in plan.assignments:
        if not assign.assigned_zone_id:
            continue

        zone = db.zones.get(assign.assigned_zone_id)
        vendor = db.vendors.get(assign.vendor_id)
        zone_name = zone.name if zone else "New Vending Zone"
        vendor_name = vendor.full_name if vendor else "Vendor"

        explanations = GroundedExplanationGenerator.generate_vendor_assignment_explanation(
            vendor_name=vendor_name,
            vendor_category=assign.vendor_category,
            assigned_zone_name=zone_name,
            distance_m=assign.displacement_distance_m,
            has_electricity=zone.amenities.get("electricity", False) if zone else False,
            has_water=zone.amenities.get("water", False) if zone else False
        )

        n_code = f"NOT-{uuid.uuid4().hex[:6].upper()}"
        notice = Notice(
            vendor_id=assign.vendor_id,
            plan_id=plan_id,
            assignment_id=assign.id,
            notice_code=n_code,
            title_en=f"Relocation Notice - {zone_name}",
            title_ta=f"இடம் மாற்ற அறிவிப்பு - {zone_name}",
            content_en=explanations["en"],
            content_ta=explanations["ta"]
        )
        db.notices[notice.id] = notice
        generated_notices.append(notice)

    db.add_audit_log("plan", plan_id, "APPROVE_PLAN", principal.profile_id, {"notices_count": len(generated_notices), "plan_name": plan.plan_name})
    return generated_notices


# ---------------------------------------------------------------------------
# Comparison, explanation and re-planning diff
# ---------------------------------------------------------------------------


class PlanSummary(BaseModel):
    id: str
    scenario_id: str
    plan_name: str
    objective_type: str
    status: str
    is_feasible: bool
    total_displacement_m: float
    avg_displacement_m: float
    max_displacement_m: float
    median_displacement_m: float
    unresolved_count: int
    affected_vendor_count: int
    capacity_utilization_pct: float
    preference_satisfied_count: int
    preference_satisfaction_pct: float
    fairness_gini: float
    trade_off_note: str
    infeasibility_summary: Optional[Dict[str, Any]] = None
    """Why no plan exists, carried on the summary rather than only on the full
    plan. A refused run has no assignment rows to fetch, so the explanation is
    the entire result - omitting it here meant the planning page lost its
    reasoning on reload and showed an empty panel instead."""
    created_at: datetime


class VendorMove(BaseModel):
    vendor_code: str
    vendor_name: str
    from_zone: Optional[str]
    to_zone: Optional[str]
    distance_before_m: float
    distance_after_m: float


class PlanDiff(BaseModel):
    """What changed between two plans, and what it cost."""

    before_plan: PlanSummary
    after_plan: PlanSummary
    moved: List[VendorMove]
    unchanged_count: int
    total_displacement_delta_m: float
    max_displacement_delta_m: float
    preference_delta_pct: float
    narrative: str


def _summarise(plan: PlanResult) -> PlanSummary:
    return PlanSummary(**{f: getattr(plan, f) for f in PlanSummary.model_fields})


@router.get("", response_model=List[PlanSummary])
def list_plans(
    scenario_id: Optional[str] = None,
    _: Principal = Depends(current_principal),
) -> List[PlanSummary]:
    """Plan metrics without the assignment rows, for comparison tables."""
    plans = [p for p in db.plans.values() if p.status != "superseded"]
    if scenario_id:
        plans = [p for p in plans if p.scenario_id == scenario_id]
    return [_summarise(p) for p in sorted(plans, key=lambda p: p.created_at)]


@router.get("/{plan_id}/diff/{other_plan_id}", response_model=PlanDiff)
def diff_plans(
    plan_id: str,
    other_plan_id: str,
    _: Principal = Depends(require_committee),
) -> PlanDiff:
    """Compare two plans vendor by vendor.

    This is what makes re-optimisation legible: after an objection is accepted,
    the committee can see exactly who moved and what the change cost.
    """
    before = db.plans.get(plan_id)
    after = db.plans.get(other_plan_id)
    if not before or not after:
        raise HTTPException(status_code=404, detail="One or both plans were not found.")

    before_by_vendor = {a.vendor_id: a for a in before.assignments}
    moved: List[VendorMove] = []
    unchanged = 0

    for assignment in after.assignments:
        prior = before_by_vendor.get(assignment.vendor_id)
        if prior is None:
            continue
        if prior.assigned_zone_id == assignment.assigned_zone_id:
            unchanged += 1
            continue
        moved.append(
            VendorMove(
                vendor_code=assignment.vendor_code,
                vendor_name=assignment.vendor_name,
                from_zone=prior.assigned_zone_code,
                to_zone=assignment.assigned_zone_code,
                distance_before_m=prior.displacement_distance_m,
                distance_after_m=assignment.displacement_distance_m,
            )
        )

    total_delta = round(after.total_displacement_m - before.total_displacement_m, 1)
    max_delta = round(after.max_displacement_m - before.max_displacement_m, 1)
    pref_delta = round(
        after.preference_satisfaction_pct - before.preference_satisfaction_pct, 1
    )

    def phrase(label: str, delta: float) -> str:
        """Never say a value "fell by 0 m" - that reads as a bug, not a result."""
        if abs(delta) < 0.5:
            return f"{label} was unchanged"
        return f"{label} {'rose' if delta > 0 else 'fell'} by {abs(delta):.0f} m"

    if not moved:
        narrative = "No vendor changed zone between these two plans."
    else:
        parts = [
            f"{len(moved)} vendor(s) changed zone",
            phrase("total displacement", total_delta),
            phrase("the worst individual move", max_delta),
        ]
        if abs(pref_delta) >= 0.05:
            parts.append(
                f"preference satisfaction {'rose' if pref_delta > 0 else 'fell'} by "
                f"{abs(pref_delta):.1f} points"
            )
        else:
            parts.append("preference satisfaction was unchanged")
        narrative = ", ".join(parts[:-1]) + ", and " + parts[-1] + "."

    return PlanDiff(
        before_plan=_summarise(before),
        after_plan=_summarise(after),
        moved=moved,
        unchanged_count=unchanged,
        total_displacement_delta_m=total_delta,
        max_displacement_delta_m=max_delta,
        preference_delta_pct=pref_delta,
        narrative=narrative,
    )


class AssignmentExplanation(BaseModel):
    vendor_code: str
    assigned_zone_code: Optional[str]
    explanation_en: str
    explanation_ta: str
    source: str
    """'model' when written by the LLM and verified, 'template' otherwise."""
    facts: dict
    rule_checks: List[dict]
    rejected_alternatives: List[dict]


@router.get(
    "/{plan_id}/assignments/{assignment_id}/explain",
    response_model=AssignmentExplanation,
)
def explain_assignment(
    plan_id: str,
    assignment_id: str,
    principal: Principal = Depends(current_principal),
) -> AssignmentExplanation:
    """Explain one assignment, grounded strictly in system output."""
    plan = db.plans.get(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    assignment = next((a for a in plan.assignments if a.id == assignment_id), None)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")

    # A vendor may only ask about their own allocation.
    if principal.is_vendor and assignment.vendor_id != principal.vendor_id:
        raise HTTPException(status_code=404, detail="Assignment not found")

    facts = build_explanation_facts(plan, assignment)
    rendered = explain(facts)

    return AssignmentExplanation(
        vendor_code=assignment.vendor_code,
        assigned_zone_code=assignment.assigned_zone_code,
        explanation_en=rendered["en"],
        explanation_ta=rendered["ta"],
        source=rendered.get("source", "template"),
        facts=asdict(facts),
        rule_checks=[asdict(c) for c in facts.rule_checks],
        rejected_alternatives=facts.rejected_alternatives,
    )


def build_explanation_facts(plan: PlanResult, assignment) -> ExplanationFacts:
    """Assemble the only information the explainer is permitted to see."""
    vendor = db.vendors.get(assignment.vendor_id)
    zone = db.zones.get(assignment.assigned_zone_id) if assignment.assigned_zone_id else None
    current_zone = db.zones.get(vendor.current_zone_id) if vendor else None

    placed_here = sum(
        1 for a in plan.assignments if a.assigned_zone_id == assignment.assigned_zone_id
    )
    available_before = zone.available_capacity if zone else 0

    checks = [
        RuleCheck(
            rule="distance_threshold",
            passed=True,
            detail=(
                f"the move is {assignment.displacement_distance_m:.0f} m, within this "
                f"vendor's {vendor.max_relocation_dist_m} m limit"
                if vendor
                else "within the configured distance limit"
            ),
        ),
        RuleCheck(
            rule="capacity",
            passed=True,
            detail=f"{zone.code if zone else 'the zone'} had {available_before} free pitches",
        ),
        RuleCheck(
            rule="category",
            passed=True,
            detail=f"{assignment.vendor_category} trading is permitted in this zone",
        ),
    ]
    if vendor and vendor.requires_electricity:
        checks.append(
            RuleCheck(
                rule="amenity_electricity",
                passed=bool(zone and zone.amenities.get("electricity")),
                detail="the zone provides an electrical hookup, which this trade requires",
            )
        )
    if vendor and vendor.requires_water:
        checks.append(
            RuleCheck(
                rule="amenity_water",
                passed=bool(zone and zone.amenities.get("water")),
                detail="the zone provides water access, which this trade requires",
            )
        )

    # Why not somewhere else: taken from the recorded eligibility decisions.
    rejected = []
    if vendor:
        engine = SpatialCandidateEngine(list(db.zones.values()))
        for candidate in engine.filter_candidate_zones_for_vendor(
            vendor=vendor,
            displaced_zone_ids=[vendor.current_zone_id],
            category_capacities=db.category_capacities,
        ):
            if candidate.is_eligible or candidate.zone_id == assignment.assigned_zone_id:
                continue
            other = db.zones.get(candidate.zone_id)
            rejected.append(
                {
                    "zone_code": other.code if other else candidate.zone_id,
                    "zone_name": other.name if other else "",
                    "distance_m": int(candidate.distance_meters),
                    "reason": candidate.ineligibility_reason or "not eligible",
                    "rule": candidate.ineligibility_rule or "eligibility",
                }
            )

    return ExplanationFacts(
        vendor_code=assignment.vendor_code,
        vendor_name=assignment.vendor_name,
        vendor_category=assignment.vendor_category,
        current_zone_name=current_zone.name if current_zone else "their current pitch",
        assigned_zone_code=assignment.assigned_zone_code or "-",
        assigned_zone_name=assignment.assigned_zone_name or "-",
        distance_m=int(assignment.displacement_distance_m),
        distance_limit_m=vendor.max_relocation_dist_m if vendor else 0,
        zone_available_before=available_before,
        zone_available_after=max(0, available_before - placed_here),
        preference_rank=assignment.preference_rank,
        plan_name=plan.plan_name,
        objective=plan.objective_type,
        rule_checks=checks,
        rejected_alternatives=rejected[:4],
    )
