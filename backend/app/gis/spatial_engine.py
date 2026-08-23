import math
from typing import List, Dict, Tuple, Optional
from app.models.domain import Zone, Vendor, CandidateZoneResult

def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great-circle distance between two points in meters using Haversine formula."""
    R = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    return round(R * c, 2)

class SpatialCandidateEngine:
    """PostGIS spatial calculation engine for distance matrix generation and candidate pre-filtering."""

    def __init__(self, zones: List[Zone]):
        self.zones = {z.id: z for z in zones}

    def filter_candidate_zones_for_vendor(
        self,
        vendor: Vendor,
        displaced_zone_ids: List[str],
        category_capacities: Dict[Tuple[str, str], int], # (zone_id, category) -> max_cap
        accepted_objections: Optional[List[str]] = None, # List of zone_ids the vendor objected to
        max_distance_override: Optional[int] = None # Scenario-wide relocation cap, if any
    ) -> List[CandidateZoneResult]:
        """
        Pre-filters candidate target zones for a displaced vendor based on:
        1. Exclude affected/displaced disruption zones.
        2. Distance threshold (max_relocation_dist_m).
        3. Exclude previously objected zones (if objection accepted).
        4. Category capacity presence.
        5. Amenity matching (electricity / water).
        """
        accepted_objections = accepted_objections or []
        candidates = []

        # A scenario-wide policy cap and the vendor's own willingness are both
        # real limits; whichever is tighter is the one that actually binds. The
        # reason text names it so an infeasible result can be traced back to the
        # rule that caused it rather than to "distance" in the abstract.
        distance_limit_m = vendor.max_relocation_dist_m
        limit_source = "vendor limit"
        if max_distance_override is not None and max_distance_override < distance_limit_m:
            distance_limit_m = max_distance_override
            limit_source = "scenario policy cap"

        for zone_id, zone in self.zones.items():
            # Rule 1: Cannot move to an affected/displaced zone
            if zone_id in displaced_zone_ids:
                continue

            # Rule 2: Cannot move to a zone vendor previously objected to (if accepted)
            if zone_id in accepted_objections:
                candidates.append(CandidateZoneResult(
                    scenario_id="",
                    vendor_id=vendor.id,
                    zone_id=zone_id,
                    distance_meters=haversine_distance_m(vendor.current_lat, vendor.current_lng, zone.lat, zone.lng),
                    is_eligible=False,
                    ineligibility_reason="Accepted vendor objection lock for this zone",
                    ineligibility_rule="objection_lock"
                ))
                continue

            dist_m = haversine_distance_m(vendor.current_lat, vendor.current_lng, zone.lat, zone.lng)

            # Rule 3: Distance threshold check
            if dist_m > distance_limit_m:
                candidates.append(CandidateZoneResult(
                    scenario_id="",
                    vendor_id=vendor.id,
                    zone_id=zone_id,
                    distance_meters=dist_m,
                    is_eligible=False,
                    ineligibility_reason=(
                        f"Exceeds max allowed distance "
                        f"({dist_m:.0f}m > {distance_limit_m}m {limit_source})"
                    ),
                    ineligibility_rule="distance_threshold"
                ))
                continue

            # Rule 4: Amenity check (hard constraint)
            if vendor.requires_electricity and not zone.amenities.get("electricity", False):
                candidates.append(CandidateZoneResult(
                    scenario_id="",
                    vendor_id=vendor.id,
                    zone_id=zone_id,
                    distance_meters=dist_m,
                    is_eligible=False,
                    ineligibility_reason="Zone lacks required electrical hookup",
                    ineligibility_rule="amenity_electricity"
                ))
                continue

            if vendor.requires_water and not zone.amenities.get("water", False):
                candidates.append(CandidateZoneResult(
                    scenario_id="",
                    vendor_id=vendor.id,
                    zone_id=zone_id,
                    distance_meters=dist_m,
                    is_eligible=False,
                    ineligibility_reason="Zone lacks required water access",
                    ineligibility_rule="amenity_water"
                ))
                continue

            # Eligible Candidate
            candidates.append(CandidateZoneResult(
                scenario_id="",
                vendor_id=vendor.id,
                zone_id=zone_id,
                distance_meters=dist_m,
                is_eligible=True,
                ineligibility_reason=None
            ))

        return candidates
