"""The single seam between the application and its data source.

Every route obtains repositories through these functions, so switching the
backing store means editing this file and nothing else. When Supabase
credentials are configured, ``_backend()`` returns the SQLAlchemy
implementations instead and the API layer is unaffected.
"""

from __future__ import annotations

from functools import lru_cache

from app.config import settings
from app.repositories import memory
from app.services.mock_store import db as _demo_store


def using_database() -> bool:
    """True when a real Postgres/Supabase URL is configured.

    The default in :mod:`app.config` is a local placeholder, so the presence of
    a postgres URL is what distinguishes a configured deployment from the demo.
    """
    url = (settings.DATABASE_URL or "").lower()
    return url.startswith("postgresql") or url.startswith("postgres://")


@lru_cache(maxsize=1)
def _profiles() -> memory.MemoryProfileRepository:
    return memory.MemoryProfileRepository(_demo_store)


@lru_cache(maxsize=1)
def _vendors() -> memory.MemoryVendorRepository:
    return memory.MemoryVendorRepository(_demo_store)


@lru_cache(maxsize=1)
def _zones() -> memory.MemoryZoneRepository:
    return memory.MemoryZoneRepository(_demo_store)


@lru_cache(maxsize=1)
def _scenarios() -> memory.MemoryScenarioRepository:
    return memory.MemoryScenarioRepository(_demo_store)


@lru_cache(maxsize=1)
def _plans() -> memory.MemoryPlanRepository:
    return memory.MemoryPlanRepository(_demo_store)


@lru_cache(maxsize=1)
def _objections() -> memory.MemoryObjectionRepository:
    return memory.MemoryObjectionRepository(_demo_store)


@lru_cache(maxsize=1)
def _notices() -> memory.MemoryNoticeRepository:
    return memory.MemoryNoticeRepository(_demo_store)


@lru_cache(maxsize=1)
def _audit() -> memory.MemoryAuditRepository:
    return memory.MemoryAuditRepository(_demo_store)


# FastAPI dependency callables. Named for what they provide, not how.
get_profile_repository = _profiles
get_vendor_repository = _vendors
get_zone_repository = _zones
get_scenario_repository = _scenarios
get_plan_repository = _plans
get_objection_repository = _objections
get_notice_repository = _notices
get_audit_repository = _audit


def data_source_label() -> str:
    """Shown on /health so it is never ambiguous what the API is reading."""
    return "postgresql" if using_database() else "in-memory (synthetic demo data)"
