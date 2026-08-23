import uuid
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

# Dataclass & Pydantic models for domain entities used across Backend, Solver, GIS & AI

class Profile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: str # 'committee' | 'vendor'
    full_name: str
    phone: Optional[str] = None
    preferred_language: str = "en"
    created_at: Optional[datetime] = None
    username: Optional[str] = None
    password_hash: Optional[str] = None
    """PBKDF2 digest. Never serialised to clients - see PublicProfile."""


class PublicProfile(BaseModel):
    """What the API is allowed to say about an account."""
    id: str
    role: str
    full_name: str
    preferred_language: str = "en"
    vendor_id: Optional[str] = None
    vendor_code: Optional[str] = None

class Zone(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    code: str
    name: str
    lat: float
    lng: float
    boundary_geojson: Optional[Dict[str, Any]] = None
    total_capacity: int
    occupied_slots: int = 0
    """Pitches already held by traders who are not part of this scenario."""
    amenities: Dict[str, bool] = Field(default_factory=lambda: {"electricity": False, "water": False, "shade": True})
    is_active: bool = True

    @property
    def available_capacity(self) -> int:
        """Slots a displaced vendor could actually be placed into."""
        return max(0, self.total_capacity - self.occupied_slots)

class ZoneCategoryCapacity(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    zone_id: str
    vendor_category: str
    max_category_capacity: int

class Vendor(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    profile_id: Optional[str] = None
    vendor_code: str
    full_name: str
    phone: Optional[str] = None
    category: str # 'fruit_vegetable', 'prepared_food', 'textile', 'flowers', 'electronics'
    current_zone_id: str
    current_lat: float
    current_lng: float
    requires_electricity: bool = False
    requires_water: bool = False
    max_relocation_dist_m: int = 2000
    preferred_zone_ids: List[str] = Field(default_factory=list)
    """Zones the vendor would rather move to, best first. A soft signal: it
    shapes the objective but can never override a hard constraint."""

class ScenarioExtractedConstraints(BaseModel):
    affected_zones: List[str] = Field(default_factory=list)
    closure_duration_days: Optional[int] = 14
    closure_reason: Optional[str] = "Civic Infrastructure Work"
    special_rules: List[str] = Field(default_factory=list)
    max_relocation_distance_m: Optional[int] = None
    """A scenario-wide cap on how far any trader may be moved.

    Distinct from each vendor's own ``max_relocation_dist_m``, which is what
    that individual is willing to travel. A committee policy ("emergency moves
    stay within 800 m so traders keep their regular customers") binds everyone,
    so the effective limit for a pairing is the tighter of the two. Left unset,
    only the vendor's own limit applies.
    """

class Scenario(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    raw_description: str
    status: str = "draft" # 'draft', 'extracted', 'analyzed', 'planned', 'approved'
    affected_zone_ids: List[str] = Field(default_factory=list)
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    extracted_constraints: ScenarioExtractedConstraints = Field(default_factory=ScenarioExtractedConstraints)
    created_by: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CandidateZoneResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    scenario_id: str
    vendor_id: str
    zone_id: str
    distance_meters: float
    is_eligible: bool = True
    ineligibility_reason: Optional[str] = None
    ineligibility_rule: Optional[str] = None
    """Stable rule code (not the human sentence), used for conflict diagnosis."""

class AssignmentResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    plan_id: str
    vendor_id: str
    vendor_code: str
    vendor_name: str
    vendor_category: str
    assigned_zone_id: Optional[str] = None
    assigned_zone_code: Optional[str] = None
    assigned_zone_name: Optional[str] = None
    assigned_lat: Optional[float] = None
    assigned_lng: Optional[float] = None
    displacement_distance_m: float
    preference_rank: Optional[int] = None
    """0-based position in the vendor's preference list, or None if unpreferred."""
    explanation_en: str
    explanation_ta: str

class PlanResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    scenario_id: str
    plan_name: str
    objective_type: str # 'min_total_distance', 'fairness_balanced', 'reoptimized'
    is_feasible: bool = True
    total_displacement_m: float = 0.0
    avg_displacement_m: float = 0.0
    max_displacement_m: float = 0.0
    unresolved_count: int = 0
    affected_vendor_count: int = 0
    median_displacement_m: float = 0.0
    capacity_utilization_pct: float = 0.0
    preference_satisfied_count: int = 0
    preference_satisfaction_pct: float = 0.0
    fairness_gini: float = 0.0
    """Inequality of the displacement burden. 0.0 = everyone moves equally."""
    trade_off_note: str = ""
    """What this objective buys and what it costs, in plain language."""
    infeasibility_summary: Optional[Dict[str, Any]] = None
    status: str = "draft" # 'draft', 'proposed', 'approved', 'superseded'
    assignments: List[AssignmentResult] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Objection(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    assignment_id: str
    plan_id: Optional[str] = None
    scenario_id: Optional[str] = None
    """Carried on the objection so re-planning can be offered from the review
    screen without re-deriving which scenario the assignment belonged to."""
    vendor_id: str
    reason_category: str # 'excessive_distance', 'lack_of_amenities', 'accessibility_issue', 'livelihood_conflict', 'other'
    comments: Optional[str] = None
    status: str = "pending" # 'pending', 'accepted', 'rejected'
    committee_response: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Notice(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    vendor_id: str
    plan_id: str
    assignment_id: str
    notice_code: str
    title_en: str
    title_ta: str
    content_en: str
    content_ta: str
    issued_at: datetime = Field(default_factory=datetime.utcnow)

class AuditLogEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    entity_type: str
    entity_id: str
    action: str
    performed_by: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
