"""Dashboard summary, zone occupancy and notices.

Every figure here is derived from repository state at request time. Nothing is
precomputed or stored as a display value, so a number on the dashboard can
always be traced back to the records that produced it.
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.auth.dependencies import Principal, current_principal, require_committee
from app.models.domain import Notice
from app.repositories.provider import (
    get_audit_repository,
    get_objection_repository,
    get_plan_repository,
    get_scenario_repository,
    get_vendor_repository,
    get_zone_repository,
)

router = APIRouter(prefix="/api", tags=["dashboard"])


class AttentionItem(BaseModel):
    """Something the committee needs to act on, with somewhere to go."""

    kind: str
    label: str
    detail: str
    severity: str  # 'info' | 'warning' | 'critical'
    route: str


class ZoneOccupancy(BaseModel):
    id: str
    code: str
    name: str
    lat: float
    lng: float
    total_capacity: int
    occupied_slots: int
    available_capacity: int
    utilisation_pct: float
    amenities: dict
    current_vendor_count: int


class DashboardSummary(BaseModel):
    active_vendors: int
    total_zones: int
    available_slots: int
    total_capacity: int
    active_scenarios: int
    planned_scenarios: int
    approved_scenarios: int
    affected_vendors: int
    plans_generated: int
    proposed_plans: int
    approved_plans: int
    pending_objections: int
    resolved_objections: int
    unresolved_assignments: int
    notices_issued: int
    acceptances: int
    needs_attention: List[AttentionItem]
    zone_occupancy: List[ZoneOccupancy]
    recent_activity: List[dict]


@router.get("/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary(_: Principal = Depends(require_committee)) -> DashboardSummary:
    vendors = get_vendor_repository().list()
    zones = get_zone_repository().list()
    scenarios = get_scenario_repository().list()
    # Superseded plans are history, not outstanding work.
    plans = [p for p in get_plan_repository().list() if p.status != "superseded"]
    objections = get_objection_repository().list()

    from app.services.mock_store import db  # notices + acceptances live alongside

    active_scenarios = [s for s in scenarios if s.status not in ("approved", "archived")]
    affected_zone_ids = {z for s in active_scenarios for z in s.affected_zone_ids}
    affected_vendors = [v for v in vendors if v.current_zone_id in affected_zone_ids]

    pending = [o for o in objections if o.status == "pending"]
    resolved = [o for o in objections if o.status != "pending"]

    proposed_plans = [p for p in plans if p.status == "proposed"]
    approved_plans = [p for p in plans if p.status == "approved"]
    unresolved = sum(p.unresolved_count for p in proposed_plans + approved_plans)

    # --- what needs attention, most pressing first -------------------------
    attention: List[AttentionItem] = []

    # One refusal, one item. Every objective failing on the same scenario is a
    # single finding about that scenario's constraints, and listing it three
    # times would push the genuinely separate items off the top of the list.
    scenario_titles = {s.id: s.title for s in scenarios}
    seen_scenarios: set = set()
    for plan in plans:
        if plan.is_feasible or plan.scenario_id in seen_scenarios:
            continue
        seen_scenarios.add(plan.scenario_id)
        summary = plan.infeasibility_summary or {}
        errored = summary.get("outcome") == "SOLVER_ERROR"
        title = scenario_titles.get(plan.scenario_id, plan.plan_name)
        attention.append(
            AttentionItem(
                kind="solver_error" if errored else "infeasible_plan",
                label=(
                    f"{title}: the optimiser run failed" if errored
                    else f"{title}: no feasible assignment exists"
                ),
                detail=summary.get("conflict_details", "Constraints conflict."),
                severity="critical" if errored else "warning",
                route=f"#/scenarios/{plan.scenario_id}",
            )
        )

    if pending:
        attention.append(
            AttentionItem(
                kind="pending_objections",
                label=f"{len(pending)} objection{'s' if len(pending) != 1 else ''} awaiting review",
                detail="Vendors are waiting on a decision before the plan can be finalised.",
                severity="warning",
                route="#/objections",
            )
        )

    for scenario in active_scenarios:
        scenario_plans = [p for p in plans if p.scenario_id == scenario.id]
        if not scenario_plans:
            attention.append(
                AttentionItem(
                    kind="scenario_unplanned",
                    label=f"{scenario.title} has no plans yet",
                    detail="Run the optimiser to generate allocation alternatives.",
                    severity="warning",
                    route=f"#/scenarios/{scenario.id}",
                )
            )
        elif not any(p.is_feasible for p in scenario_plans):
            # Already reported above as a refusal. Telling the committee it has
            # plans to publish, when what it has is a proof that none exist,
            # would send them looking for a button that is correctly absent.
            pass
        elif not any(p.status in ("proposed", "approved") for p in scenario_plans):
            attention.append(
                AttentionItem(
                    kind="plan_unpublished",
                    label=f"{scenario.title} has unpublished plans",
                    detail="Compare the alternatives and share one with vendors.",
                    severity="info",
                    route=f"#/scenarios/{scenario.id}",
                )
            )

    tight = [z for z in zones if z.available_capacity == 0]
    if tight:
        attention.append(
            AttentionItem(
                kind="zones_full",
                label=f"{len(tight)} zone{'s' if len(tight) != 1 else ''} at full capacity",
                detail=", ".join(z.code for z in tight) + " cannot take further vendors.",
                severity="info",
                route="#/zones",
            )
        )

    occupancy = [
        ZoneOccupancy(
            id=z.id,
            code=z.code,
            name=z.name,
            lat=z.lat,
            lng=z.lng,
            total_capacity=z.total_capacity,
            occupied_slots=z.occupied_slots,
            available_capacity=z.available_capacity,
            utilisation_pct=round((z.occupied_slots / max(1, z.total_capacity)) * 100, 1),
            amenities=z.amenities,
            current_vendor_count=len(get_vendor_repository().list_by_zone(z.id)),
        )
        for z in zones
    ]

    recent = [
        {
            "action": e.action,
            "entity_type": e.entity_type,
            "entity_id": e.entity_id,
            "performed_by": e.performed_by,
            "created_at": e.created_at.isoformat(),
            "payload": e.payload,
        }
        for e in get_audit_repository().list(limit=12)
    ]

    return DashboardSummary(
        active_vendors=len(vendors),
        total_zones=len(zones),
        available_slots=sum(z.available_capacity for z in zones),
        total_capacity=sum(z.total_capacity for z in zones),
        active_scenarios=len(active_scenarios),
        planned_scenarios=len([s for s in scenarios if s.status == "planned"]),
        approved_scenarios=len([s for s in scenarios if s.status == "approved"]),
        affected_vendors=len(affected_vendors),
        plans_generated=len(plans),
        proposed_plans=len(proposed_plans),
        approved_plans=len(approved_plans),
        pending_objections=len(pending),
        resolved_objections=len(resolved),
        unresolved_assignments=unresolved,
        notices_issued=len(db.notices),
        acceptances=len(db.acceptances),
        needs_attention=attention,
        zone_occupancy=occupancy,
        recent_activity=recent,
    )


@router.get("/zones/occupancy", response_model=List[ZoneOccupancy])
def zone_occupancy(_: Principal = Depends(current_principal)) -> List[ZoneOccupancy]:
    """Zones with live occupancy, for the map and the zones page."""
    vendors = get_vendor_repository()
    return [
        ZoneOccupancy(
            id=z.id,
            code=z.code,
            name=z.name,
            lat=z.lat,
            lng=z.lng,
            total_capacity=z.total_capacity,
            occupied_slots=z.occupied_slots,
            available_capacity=z.available_capacity,
            utilisation_pct=round((z.occupied_slots / max(1, z.total_capacity)) * 100, 1),
            amenities=z.amenities,
            current_vendor_count=len(vendors.list_by_zone(z.id)),
        )
        for z in get_zone_repository().list()
    ]


@router.get("/notices", response_model=List[Notice])
def list_notices(
    vendor_id: Optional[str] = None,
    principal: Principal = Depends(current_principal),
) -> List[Notice]:
    """Committee sees every issued notice; a vendor sees only their own."""
    from app.services.mock_store import db

    if principal.is_committee:
        notices = list(db.notices.values())
        if vendor_id:
            notices = [n for n in notices if n.vendor_id == vendor_id]
    else:
        notices = [n for n in db.notices.values() if n.vendor_id == principal.vendor_id]

    return sorted(notices, key=lambda n: n.issued_at, reverse=True)


@router.post("/admin/reset-demo")
def reset_demo(principal: Principal = Depends(require_committee)) -> dict:
    """Return the prototype to its seeded state.

    Only ever touches synthetic data. Present so a rehearsal or a demo can start
    clean without restarting the server.
    """
    from app.services.mock_store import db

    db.reset()
    db.add_audit_log("system", "demo", "RESET_DEMO_DATA", principal.profile_id, {})
    return {
        "reset": True,
        "vendors": len(db.vendors),
        "zones": len(db.zones),
        "message": "Synthetic demo data restored.",
    }
