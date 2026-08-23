"""In-memory repository implementations over the seeded demo store.

Thin adapters, deliberately. They exist so route handlers stop reaching into
``db.vendors`` dictionaries directly, which is what makes the eventual swap to
SQLAlchemy a provider change rather than a rewrite. Any logic beyond lookup
and persistence belongs in the service layer, not here.
"""

from __future__ import annotations

from app.models.domain import (
    AuditLogEntry,
    Notice,
    Objection,
    PlanResult,
    Profile,
    Scenario,
    Vendor,
    Zone,
)
from app.services.mock_store import InMemoryStore


class MemoryProfileRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def get(self, profile_id: str) -> Profile | None:
        return self._store.profiles.get(profile_id)

    def get_by_username(self, username: str) -> Profile | None:
        target = username.strip().lower()
        for p in self._store.profiles.values():
            if (getattr(p, "username", None) or "").lower() == target:
                return p
        return None

    def list(self) -> list[Profile]:
        return list(self._store.profiles.values())


class MemoryVendorRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def get(self, vendor_id: str) -> Vendor | None:
        return self._store.vendors.get(vendor_id)

    def get_by_code(self, code: str) -> Vendor | None:
        target = code.strip().upper()
        for v in self._store.vendors.values():
            if v.vendor_code.upper() == target:
                return v
        return None

    def get_by_profile(self, profile_id: str) -> Vendor | None:
        for v in self._store.vendors.values():
            if v.profile_id == profile_id:
                return v
        return None

    def list(self) -> list[Vendor]:
        return list(self._store.vendors.values())

    def list_by_zone(self, zone_id: str) -> list[Vendor]:
        return [v for v in self._store.vendors.values() if v.current_zone_id == zone_id]


class MemoryZoneRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def get(self, zone_id: str) -> Zone | None:
        return self._store.zones.get(zone_id)

    def list(self) -> list[Zone]:
        return list(self._store.zones.values())

    def category_capacities(self) -> dict[tuple[str, str], int]:
        return dict(self._store.category_capacities)


class MemoryScenarioRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def get(self, scenario_id: str) -> Scenario | None:
        return self._store.scenarios.get(scenario_id)

    def list(self) -> list[Scenario]:
        return list(self._store.scenarios.values())

    def save(self, scenario: Scenario) -> Scenario:
        self._store.scenarios[scenario.id] = scenario
        return scenario


class MemoryPlanRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def get(self, plan_id: str) -> PlanResult | None:
        return self._store.plans.get(plan_id)

    def list(self) -> list[PlanResult]:
        return list(self._store.plans.values())

    def list_by_scenario(self, scenario_id: str) -> list[PlanResult]:
        return [p for p in self._store.plans.values() if p.scenario_id == scenario_id]

    def save(self, plan: PlanResult) -> PlanResult:
        self._store.plans[plan.id] = plan
        return plan

    def assignments_for_vendor(self, vendor_id: str) -> list[tuple[PlanResult, object]]:
        found: list[tuple[PlanResult, object]] = []
        for plan in self._store.plans.values():
            for assignment in plan.assignments:
                if assignment.vendor_id == vendor_id:
                    found.append((plan, assignment))
        return found


class MemoryObjectionRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def get(self, objection_id: str) -> Objection | None:
        return self._store.objections.get(objection_id)

    def list(self) -> list[Objection]:
        return list(self._store.objections.values())

    def list_by_vendor(self, vendor_id: str) -> list[Objection]:
        return [o for o in self._store.objections.values() if o.vendor_id == vendor_id]

    def save(self, objection: Objection) -> Objection:
        self._store.objections[objection.id] = objection
        return objection


class MemoryNoticeRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def get(self, notice_id: str) -> Notice | None:
        return self._store.notices.get(notice_id)

    def list_by_vendor(self, vendor_id: str) -> list[Notice]:
        return [n for n in self._store.notices.values() if n.vendor_id == vendor_id]

    def save(self, notice: Notice) -> Notice:
        self._store.notices[notice.id] = notice
        return notice


class MemoryAuditRepository:
    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def record(
        self,
        entity_type: str,
        entity_id: str,
        action: str,
        performed_by: str | None = None,
        payload: dict | None = None,
    ) -> AuditLogEntry:
        return self._store.add_audit_log(entity_type, entity_id, action, performed_by, payload)

    def list(self, limit: int = 200) -> list[AuditLogEntry]:
        return list(reversed(self._store.audit_logs))[:limit]
