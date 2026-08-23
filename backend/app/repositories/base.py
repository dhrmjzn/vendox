"""Repository interfaces.

The API and service layers depend on these Protocols, never on a concrete
store. Today the only implementation is backed by the in-memory demo store;
when Supabase credentials arrive a SQLAlchemy implementation satisfies the
same Protocols and only the provider in :mod:`app.repositories.provider`
changes. No route handler has to be touched.

Protocols rather than ABCs because the in-memory classes already exist in
spirit inside the store: structural typing keeps the adapter thin.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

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


@runtime_checkable
class ProfileRepository(Protocol):
    def get(self, profile_id: str) -> Profile | None: ...
    def get_by_username(self, username: str) -> Profile | None: ...
    def list(self) -> list[Profile]: ...


@runtime_checkable
class VendorRepository(Protocol):
    def get(self, vendor_id: str) -> Vendor | None: ...
    def get_by_code(self, code: str) -> Vendor | None: ...
    def get_by_profile(self, profile_id: str) -> Vendor | None: ...
    def list(self) -> list[Vendor]: ...
    def list_by_zone(self, zone_id: str) -> list[Vendor]: ...


@runtime_checkable
class ZoneRepository(Protocol):
    def get(self, zone_id: str) -> Zone | None: ...
    def list(self) -> list[Zone]: ...
    def category_capacities(self) -> dict[tuple[str, str], int]: ...


@runtime_checkable
class ScenarioRepository(Protocol):
    def get(self, scenario_id: str) -> Scenario | None: ...
    def list(self) -> list[Scenario]: ...
    def save(self, scenario: Scenario) -> Scenario: ...


@runtime_checkable
class PlanRepository(Protocol):
    def get(self, plan_id: str) -> PlanResult | None: ...
    def list(self) -> list[PlanResult]: ...
    def list_by_scenario(self, scenario_id: str) -> list[PlanResult]: ...
    def save(self, plan: PlanResult) -> PlanResult: ...
    def assignments_for_vendor(self, vendor_id: str) -> list[tuple[PlanResult, object]]:
        """Every (plan, assignment) pair touching this vendor."""
        ...


@runtime_checkable
class ObjectionRepository(Protocol):
    def get(self, objection_id: str) -> Objection | None: ...
    def list(self) -> list[Objection]: ...
    def list_by_vendor(self, vendor_id: str) -> list[Objection]: ...
    def save(self, objection: Objection) -> Objection: ...


@runtime_checkable
class NoticeRepository(Protocol):
    def get(self, notice_id: str) -> Notice | None: ...
    def list_by_vendor(self, vendor_id: str) -> list[Notice]: ...
    def save(self, notice: Notice) -> Notice: ...


@runtime_checkable
class AuditRepository(Protocol):
    def record(
        self,
        entity_type: str,
        entity_id: str,
        action: str,
        performed_by: str | None = None,
        payload: dict | None = None,
    ) -> AuditLogEntry: ...
    def list(self, limit: int = 200) -> list[AuditLogEntry]: ...
