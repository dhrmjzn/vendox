"""Vendor directory and the vendor's own portal.

Access rules, enforced server-side on every route:

- The directory is committee-only. It is a roster of private records.
- ``/portal/me`` is the route a vendor app should use; it derives identity
  from the token and takes no identifier at all, so there is nothing to tamper
  with.
- ``/portal/{identifier}`` still exists for committee review, but a vendor
  calling it gets their own record or a 404. Passing another vendor's code
  does not disclose that the code is real.
"""

from __future__ import annotations

from typing import List, Optional

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.auth.dependencies import (
    Principal,
    authorize_vendor_access,
    current_principal,
    require_committee,
    resolve_vendor_or_404,
    vendor_scope,
)
from app.models.domain import AssignmentResult, Notice, Objection, Vendor
from app.services.mock_store import db
from app.repositories.provider import (
    get_notice_repository,
    get_objection_repository,
    get_plan_repository,
    get_vendor_repository,
    get_zone_repository,
)

router = APIRouter(prefix="/api/vendors", tags=["vendors"])


class VendorPortalPayload(BaseModel):
    vendor: Vendor
    current_zone_name: str
    proposed_assignment: Optional[AssignmentResult] = None
    proposed_zone_name: Optional[str] = None
    plan_status: Optional[str] = None
    plan_id: Optional[str] = None
    notice: Optional[Notice] = None
    objection: Optional[Objection] = None
    accepted: bool = False
    accepted_at: Optional[str] = None


class AcceptanceResponse(BaseModel):
    accepted: bool
    assignment_id: str
    accepted_at: str
    message_en: str
    message_ta: str


def _build_portal(vendor: Vendor) -> VendorPortalPayload:
    zones = get_zone_repository()
    plans = get_plan_repository()

    current_zone = zones.get(vendor.current_zone_id)

    # Prefer an approved allocation; fall back to the latest proposal.
    proposed = None
    plan_status = None
    plan_id = None
    for plan, assignment in plans.assignments_for_vendor(vendor.id):
        if plan.status not in ("proposed", "approved"):
            continue
        if proposed is None or plan.status == "approved":
            proposed = assignment
            plan_status = plan.status
            plan_id = plan.id
        if plan.status == "approved":
            break

    proposed_zone = (
        zones.get(proposed.assigned_zone_id)
        if proposed is not None and proposed.assigned_zone_id
        else None
    )

    notices = get_notice_repository().list_by_vendor(vendor.id)
    objections = get_objection_repository().list_by_vendor(vendor.id)

    acceptance = db.acceptances.get(vendor.id)

    return VendorPortalPayload(
        vendor=vendor,
        current_zone_name=current_zone.name if current_zone else "Current location",
        proposed_assignment=proposed,
        proposed_zone_name=proposed_zone.name if proposed_zone else None,
        plan_status=plan_status,
        plan_id=plan_id,
        notice=notices[-1] if notices else None,
        objection=objections[-1] if objections else None,
        accepted=bool(acceptance and proposed and acceptance["assignment_id"] == proposed.id),
        accepted_at=acceptance["accepted_at"] if acceptance else None,
    )


@router.post("/portal/me/accept", response_model=AcceptanceResponse)
def accept_my_allocation(vendor: Vendor = Depends(vendor_scope)) -> AcceptanceResponse:
    """Record that the vendor accepts their proposed allocation.

    Real state and a real audit entry: acceptance is part of the decision
    record the committee relies on, so it cannot be a client-side toast.
    """
    portal = _build_portal(vendor)
    if portal.proposed_assignment is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="There is no proposed allocation for you to accept yet.",
        )

    open_objection = any(
        o.status == "pending" for o in get_objection_repository().list_by_vendor(vendor.id)
    )
    if open_objection:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Your objection is still under review. You cannot accept until it is resolved.",
        )

    accepted_at = datetime.now(timezone.utc).isoformat()
    db.acceptances[vendor.id] = {
        "assignment_id": portal.proposed_assignment.id,
        "accepted_at": accepted_at,
    }
    db.add_audit_log(
        "assignment",
        portal.proposed_assignment.id,
        "ACCEPT_ALLOCATION",
        vendor.profile_id,
        {"vendor_code": vendor.vendor_code, "zone": portal.proposed_zone_name},
    )

    zone = portal.proposed_zone_name or "the proposed location"
    return AcceptanceResponse(
        accepted=True,
        assignment_id=portal.proposed_assignment.id,
        accepted_at=accepted_at,
        message_en=f"You have accepted the allocation at {zone}.",
        message_ta=f"{zone} இடத்தை நீங்கள் ஏற்றுக்கொண்டீர்கள்.",
    )


@router.get("", response_model=List[Vendor])
def list_vendors(_: Principal = Depends(require_committee)) -> List[Vendor]:
    """Full vendor roster. Committee only."""
    return get_vendor_repository().list()


@router.get("/portal/me", response_model=VendorPortalPayload)
def my_portal(vendor: Vendor = Depends(vendor_scope)) -> VendorPortalPayload:
    """The signed-in vendor's own allocation. Identity comes from the token."""
    return _build_portal(vendor)


@router.get("/portal/{identifier}", response_model=VendorPortalPayload)
def get_vendor_portal(
    identifier: str,
    principal: Principal = Depends(current_principal),
) -> VendorPortalPayload:
    vendor = resolve_vendor_or_404(identifier)
    authorize_vendor_access(principal, vendor)
    return _build_portal(vendor)
