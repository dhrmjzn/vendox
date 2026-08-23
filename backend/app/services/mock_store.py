from typing import List, Dict, Optional, Tuple
from app.models.domain import (
    Zone, ZoneCategoryCapacity, Vendor, Scenario, ScenarioExtractedConstraints,
    CandidateZoneResult, PlanResult, AssignmentResult, Objection, Notice,
    AuditLogEntry, Profile
)
from app.gis.spatial_engine import SpatialCandidateEngine
from app.optimization.solver import VendorAllocationSolver
from app.ai.explanation_generator import GroundedExplanationGenerator

class InMemoryStore:
    """In-memory data store with pre-seeded Chennai demo data for standalone execution."""

    def __init__(self):
        self.profiles: Dict[str, Profile] = {}
        self.zones: Dict[str, Zone] = {}
        self.category_capacities: Dict[Tuple[str, str], int] = {}
        self.vendors: Dict[str, Vendor] = {}
        self.scenarios: Dict[str, Scenario] = {}
        self.plans: Dict[str, PlanResult] = {}
        self.objections: Dict[str, Objection] = {}
        self.notices: Dict[str, Notice] = {}
        self.audit_logs: List[AuditLogEntry] = []
        # vendor_id -> {assignment_id, accepted_at}
        self.acceptances: Dict[str, dict] = {}

        self._build()

    def _build(self):
        self._seed_data()
        self._seed_preferences()
        self._seed_credentials()
        self._seed_scenarios()

    def reset(self):
        """Return the store to its seeded state.

        Used between test modules so one workflow cannot leave an approved plan
        lying around that the next one mistakes for its own, and exposed to the
        committee as a demo reset so a rehearsal can start from a clean slate.
        """
        self.profiles.clear()
        self.zones.clear()
        self.category_capacities.clear()
        self.vendors.clear()
        self.scenarios.clear()
        self.plans.clear()
        self.objections.clear()
        self.notices.clear()
        self.acceptances.clear()
        self.audit_logs.clear()
        self._build()

    def _seed_data(self):
        # 1. Seed Profiles
        p1 = Profile(id="prof-committee-1", role="committee", full_name="Officer R. Sundaram (TVC Chair)", phone="+919876543210", preferred_language="en")
        p2 = Profile(id="prof-vendor-1", role="vendor", full_name="Priya Subramanian", phone="+919876543211", preferred_language="ta")
        self.profiles[p1.id] = p1
        self.profiles[p2.id] = p2

        # 2. Seed 5 Zones (Chennai Market Grid)
        z1 = Zone(id="z-01", code="Z-01", name="Commercial Road Market", lat=13.0825, lng=80.2725, total_capacity=20, occupied_slots=0, amenities={"electricity": True, "water": True, "shade": True})
        z2 = Zone(id="z-02", code="Z-02", name="Station Market Promenade", lat=13.0835, lng=80.2805, total_capacity=15, occupied_slots=9, amenities={"electricity": True, "water": False, "shade": True})
        z3 = Zone(id="z-03", code="Z-03", name="Park Plaza Arcade", lat=13.0895, lng=80.2675, total_capacity=18, occupied_slots=6, amenities={"electricity": False, "water": False, "shade": True})
        z4 = Zone(id="z-04", code="Z-04", name="Harbour Square Complex", lat=13.0905, lng=80.2875, total_capacity=12, occupied_slots=3, amenities={"electricity": True, "water": True, "shade": False})
        z5 = Zone(id="z-05", code="Z-05", name="Metro Hub Plaza", lat=13.0810, lng=80.2630, total_capacity=25, occupied_slots=13, amenities={"electricity": True, "water": True, "shade": True})

        # An outlying market roughly 4 km north-west of the central cluster.
        # The distance is the point: it sits outside every central trader's own
        # travel limit, so it never quietly changes the main scenario, and its
        # own traders have nowhere close to go - which is what makes a genuine
        # infeasibility demonstrable without inventing data.
        z6 = Zone(id="z-06", code="Z-06", name="Perambur Siding Market", lat=13.1180, lng=80.2450, total_capacity=8, occupied_slots=3, amenities={"electricity": False, "water": False, "shade": True})

        for z in [z1, z2, z3, z4, z5, z6]:
            self.zones[z.id] = z

        # Category Capacities
        self.category_capacities = {
            (z1.id, "fruit_vegetable"): 8, (z1.id, "prepared_food"): 6, (z1.id, "textile"): 6,
            (z2.id, "fruit_vegetable"): 5, (z2.id, "prepared_food"): 4, (z2.id, "textile"): 6,
            (z3.id, "fruit_vegetable"): 6, (z3.id, "flowers"): 6, (z3.id, "textile"): 6,
            (z4.id, "prepared_food"): 5, (z4.id, "fruit_vegetable"): 4, (z4.id, "flowers"): 3,
            (z5.id, "fruit_vegetable"): 10, (z5.id, "prepared_food"): 8, (z5.id, "textile"): 7,
            (z6.id, "fruit_vegetable"): 4, (z6.id, "flowers"): 3, (z6.id, "textile"): 3,
        }

        # 3. Seed 25 Displaced Vendors in Zone Z-01
        vendor_data = [
            ("V-101", "Priya Subramanian", "fruit_vegetable", False, False, 1500, p2.id),
            ("V-102", "Karthik Raja", "fruit_vegetable", False, False, 1500, None),
            ("V-103", "M. Anbazhagan", "prepared_food", True, True, 1500, None),
            ("V-104", "S. Meenakshi", "flowers", False, True, 2000, None),
            ("V-105", "R. Velu", "textile", False, False, 2000, None),
            ("V-106", "D. Vijay", "fruit_vegetable", False, False, 1500, None),
            ("V-107", "G. Kavitha", "prepared_food", True, False, 1500, None),
            ("V-108", "K. Murugan", "textile", False, False, 2000, None),
            ("V-109", "S. Lakshmi", "flowers", False, True, 2000, None),
            ("V-110", "P. Ramesh", "fruit_vegetable", False, False, 1500, None),
            ("V-111", "T. Selvi", "prepared_food", True, True, 1500, None),
            ("V-112", "A. Mohammed", "textile", False, False, 2000, None),
            ("V-113", "R. Deepa", "fruit_vegetable", False, False, 1500, None),
            ("V-114", "N. Kumar", "prepared_food", True, False, 1500, None),
            ("V-115", "M. Saravanan", "flowers", False, True, 2000, None),
            ("V-116", "E. Balaji", "fruit_vegetable", False, False, 1500, None),
            ("V-117", "K. Uma", "textile", False, False, 2000, None),
            ("V-118", "V. Ganesh", "prepared_food", True, True, 1500, None),
            ("V-119", "C. Soundar", "fruit_vegetable", False, False, 1500, None),
            ("V-120", "P. Divya", "flowers", False, True, 2000, None),
            ("V-121", "J. Robert", "textile", False, False, 2000, None),
            ("V-122", "S. Gomathi", "fruit_vegetable", False, False, 1500, None),
            ("V-123", "B. Dinesh", "prepared_food", True, False, 1500, None),
            ("V-124", "M. Kausalya", "flowers", False, True, 2000, None),
            ("V-125", "T. Rajiv", "textile", False, False, 2000, None),
        ]

        # Spread the traders across a realistic market footprint, roughly 650m
        # across. A tight cluster would give every vendor near-identical
        # distances to every zone, which collapses the allocation problem: all
        # objectives would return the same answer and plan comparison would be
        # meaningless. A real market street genuinely spans a few hundred metres.
        base_lat, base_lng = 13.0815, 80.2710
        for i, (code, name, cat, elec, water, max_d, prof_id) in enumerate(vendor_data):
            v_id = f"vendor-{i+1:03d}"
            lat_offset = (i % 5) * 0.0015
            lng_offset = (i // 5) * 0.0015
            v = Vendor(
                id=v_id,
                profile_id=prof_id,
                vendor_code=code,
                full_name=name,
                category=cat,
                current_zone_id="z-01",
                current_lat=base_lat + lat_offset,
                current_lng=base_lng + lng_offset,
                requires_electricity=elec,
                requires_water=water,
                max_relocation_dist_m=max_d
            )
            self.vendors[v.id] = v

        # Traders at the outlying siding. Their own travel limits are generous
        # (5 km), so nothing about *them* makes relocation impossible - a plan
        # exists whenever only their personal limits apply. What removes it is
        # the scenario's policy cap, which is exactly the constraint the second
        # demo scenario is built to exercise.
        siding_data = [
            ("V-201", "L. Chandrasekar", "flowers", False, False, 5000),
            ("V-202", "H. Fathima", "fruit_vegetable", False, False, 5000),
            ("V-203", "N. Ilangovan", "textile", False, False, 5000),
        ]
        for i, (code, name, cat, elec, water, max_d) in enumerate(siding_data):
            v = Vendor(
                id=f"vendor-2{i+1:02d}",
                profile_id=None,
                vendor_code=code,
                full_name=name,
                category=cat,
                current_zone_id="z-06",
                current_lat=13.1180 + (i * 0.0008),
                current_lng=80.2450 + (i * 0.0006),
                requires_electricity=elec,
                requires_water=water,
                max_relocation_dist_m=max_d,
            )
            self.vendors[v.id] = v

    # What each trade actually wants from a pitch, weighted. Ranking preferences
    # by proximity instead would make the preference-aware objective a restatement
    # of minimum-distance, and the two plans would be identical by construction.
    TRADE_PRIORITIES = {
        "prepared_food": {"water": 3.0, "electricity": 2.5, "shade": 1.0},
        "fruit_vegetable": {"water": 2.5, "shade": 2.0, "electricity": 0.5},
        "flowers": {"shade": 3.0, "water": 2.0, "electricity": 0.5},
        "textile": {"shade": 2.0, "electricity": 1.5, "water": 0.5},
    }

    def _seed_preferences(self):
        """Give each vendor two preferred alternative zones.

        Ranked by how well the pitch suits their trade - a cooked-food seller
        wants water and power, a flower seller wants shade - with distance only
        as a tie-break. That is what a vendor asked to nominate alternatives
        would actually say, and it means preference genuinely pulls against
        proximity instead of agreeing with it.

        Preferences stay a soft signal: the optimiser weighs them, the rules
        layer still decides what is permitted.
        """
        from app.gis.spatial_engine import haversine_distance_m

        for vendor in self.vendors.values():
            wants = self.TRADE_PRIORITIES.get(vendor.category, {})
            others = [z for z in self.zones.values() if z.id != vendor.current_zone_id]

            def score(zone):
                fit = sum(w for amenity, w in wants.items() if zone.amenities.get(amenity))
                # Bigger markets mean more footfall, which traders value.
                fit += min(zone.total_capacity, 25) / 25.0
                distance = haversine_distance_m(
                    vendor.current_lat, vendor.current_lng, zone.lat, zone.lng
                )
                return (-fit, distance)

            vendor.preferred_zone_ids = [z.id for z in sorted(others, key=score)[:2]]

    # Synthetic demo credentials. Every seeded account shares one password so
    # the demo is easy to drive; the hash is computed once and reused because
    # PBKDF2 at production iteration counts would otherwise add seconds to
    # every process start for no security benefit on fabricated accounts.
    DEMO_PASSWORD = "demo1234"

    def _seed_credentials(self):
        from app.auth.security import hash_password

        shared_hash = hash_password(self.DEMO_PASSWORD)

        for profile in self.profiles.values():
            profile.username = profile.username or (
                "committee" if profile.role == "committee" else None
            )
            profile.password_hash = shared_hash

        # Give every vendor a sign-in of their own. Without this only one
        # vendor could log in, and vendor-to-vendor isolation would be
        # untestable - which is exactly the property that most needs proving.
        for vendor in self.vendors.values():
            if vendor.profile_id and vendor.profile_id in self.profiles:
                self.profiles[vendor.profile_id].username = vendor.vendor_code.lower()
                continue

            profile = Profile(
                id=f"prof-{vendor.vendor_code.lower()}",
                role="vendor",
                full_name=vendor.full_name,
                phone=vendor.phone,
                preferred_language="ta",
                username=vendor.vendor_code.lower(),
                password_hash=shared_hash,
            )
            self.profiles[profile.id] = profile
            vendor.profile_id = profile.id

    def _seed_scenarios(self):
        """Two scenarios the demo can be driven from without touching any data.

        Both are ordinary records created through the same model the wizard
        produces; neither carries a precomputed result. Optimisation still has
        to be run, and what it returns is whatever the constraints imply.
        """
        closure = Scenario(
            id="scn-commercial-road-closure",
            title="Commercial Road Market Closure",
            raw_description=(
                "Emergency storm-water drain replacement closes the Commercial Road "
                "Market (Z-01) for 14 days from Monday. All registered traders there "
                "need temporary pitches for the duration of the works."
            ),
            status="extracted",
            affected_zone_ids=["z-01"],
            extracted_constraints=ScenarioExtractedConstraints(
                affected_zones=["Z-01"],
                closure_duration_days=14,
                closure_reason="Storm-water drain replacement",
                special_rules=[
                    "Each trader's own maximum travel distance applies.",
                    "Zone and per-category capacity limits are hard constraints.",
                ],
            ),
            created_by="prof-committee-1",
        )

        # The closing demonstration. Nothing here is arranged to produce a
        # particular answer beyond the policy cap being genuinely restrictive:
        # the siding is 4 km from the nearest alternative and the cap is 800 m,
        # so the optimiser has to conclude what it concludes. Raise the cap and
        # the same scenario becomes solvable, which is the honest test that the
        # constraint is doing the work rather than a canned response.
        challenge = Scenario(
            id="scn-distance-constraint-challenge",
            title="Distance Constraint Challenge",
            raw_description=(
                "Perambur Siding Market (Z-06) must close for 5 days while the railway "
                "level crossing is rebuilt. Committee policy caps emergency relocation "
                "at 800 m so traders keep their regular customers."
            ),
            status="extracted",
            affected_zone_ids=["z-06"],
            extracted_constraints=ScenarioExtractedConstraints(
                affected_zones=["Z-06"],
                closure_duration_days=5,
                closure_reason="Railway level-crossing reconstruction",
                max_relocation_distance_m=800,
                special_rules=[
                    "Committee policy caps relocation at 800 m for this closure.",
                    "Every displaced trader must be placed - no partial plan.",
                ],
            ),
            created_by="prof-committee-1",
        )

        for scenario in (closure, challenge):
            self.scenarios[scenario.id] = scenario

    def add_audit_log(self, entity_type: str, entity_id: str, action: str, performed_by: Optional[str] = None, payload: Optional[dict] = None):
        entry = AuditLogEntry(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            performed_by=performed_by,
            payload=payload or {}
        )
        self.audit_logs.append(entry)
        return entry

db = InMemoryStore()
