"""Pure data structures for the allocation engine.

Deliberately free of database and framework imports: the solver is fed plain
values so it can be unit-tested without Postgres, and so the authoritative
distance source (PostGIS) can be swapped for haversine in tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Objective(str, Enum):
    """What the solver is asked to minimise."""

    MIN_TOTAL = "min_total"
    """Minimise summed displacement. Efficient, but can strand one vendor far away."""

    MIN_MAX = "min_max"
    """Minimise the worst single displacement. Fairer tail, higher total."""

    PREFERENCE_WEIGHTED = "preference_weighted"
    """Minimise displacement plus a penalty for ignoring stated preferences."""


class RuleFamily(str, Enum):
    """Hard-constraint families, each gated by its own assumption literal.

    The gating is what makes infeasibility explainable: when the model is
    UNSAT, CP-SAT hands back the subset of these families that collide.
    """

    COVERAGE = "coverage"
    CAPACITY = "capacity"
    DISTANCE_THRESHOLD = "distance_threshold"
    CATEGORY = "category"
    ACCESSIBILITY = "accessibility"
    ZONE_CLOSURE = "zone_closure"


RULE_LABELS: dict[RuleFamily, str] = {
    RuleFamily.COVERAGE: "every affected vendor must be placed",
    RuleFamily.CAPACITY: "zone capacity limits",
    RuleFamily.DISTANCE_THRESHOLD: "maximum relocation distance",
    RuleFamily.CATEGORY: "trade-category restrictions",
    RuleFamily.ACCESSIBILITY: "accessibility requirements",
    RuleFamily.ZONE_CLOSURE: "zones closed by this scenario",
}


@dataclass(frozen=True)
class Vendor:
    id: str
    category: str
    preferred_zone_ids: tuple[str, ...] = ()
    requires_accessible: bool = False


@dataclass(frozen=True)
class Zone:
    id: str
    capacity: int
    allowed_categories: frozenset[str] | None = None
    """None means the zone permits every trade category."""
    is_accessible: bool = True
    is_closed: bool = False


@dataclass(frozen=True)
class Constraints:
    max_distance_m: float | None = None
    require_full_coverage: bool = True
    """When True the model must place every vendor, so it can genuinely be
    INFEASIBLE. When False the solver places as many as it can and reports the
    rest as unresolved."""
    unassigned_penalty_m: float = 50_000.0
    """Cost charged per unplaced vendor in best-effort mode. Must exceed any
    real distance so the solver never leaves someone out to save travel."""
    preference_penalty_m: float = 400.0
    """Cost added when a vendor lands outside their preferred zones, expressed
    in metres so it trades off against distance on one scale."""


@dataclass(frozen=True)
class Assignment:
    vendor_id: str
    zone_id: str
    distance_m: float
    preference_rank: int | None
    """0-based index into the vendor's preference list; None if unpreferred."""


@dataclass
class PlanMetrics:
    assigned_count: int
    unresolved_count: int
    total_distance_m: float
    mean_distance_m: float
    median_distance_m: float
    max_distance_m: float
    preference_satisfied_count: int
    gini: float
    """Inequality of the displacement burden. 0.0 = everyone moves equally."""
    zone_utilisation: dict[str, tuple[int, int]] = field(default_factory=dict)
    """zone_id -> (placed, capacity)."""


@dataclass
class Conflict:
    """One reason the model could not be satisfied."""

    families: tuple[RuleFamily, ...]
    affected_vendor_ids: tuple[str, ...]
    detail: str


@dataclass
class Relaxation:
    """A concrete change that would restore feasibility."""

    family: RuleFamily
    description: str


@dataclass
class PlanResult:
    feasible: bool
    objective: Objective
    assignments: list[Assignment] = field(default_factory=list)
    unresolved_vendor_ids: list[str] = field(default_factory=list)
    metrics: PlanMetrics | None = None
    conflicts: list[Conflict] = field(default_factory=list)
    relaxations: list[Relaxation] = field(default_factory=list)
    solver_status: str = ""
    solve_time_s: float = 0.0
