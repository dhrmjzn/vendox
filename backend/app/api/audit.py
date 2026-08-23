from typing import List
from fastapi import APIRouter, Depends
from app.services.mock_store import db
from app.auth.dependencies import Principal, current_principal, require_committee
from app.models.domain import AuditLogEntry, Zone

router = APIRouter(tags=["audit_and_zones"])

@router.get("/api/audit", response_model=List[AuditLogEntry])
def get_audit_logs(_: Principal = Depends(require_committee)):
    """Decision history. Committee only - it records who did what."""
    return sorted(db.audit_logs, key=lambda x: x.created_at, reverse=True)

@router.get("/api/zones", response_model=List[Zone])
def get_zones(_: Principal = Depends(current_principal)):
    """Zone reference data. Any signed-in user - vendors need zone names."""
    return list(db.zones.values())
