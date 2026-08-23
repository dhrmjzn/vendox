"""Great-circle distance.

PostGIS is the authoritative distance source in the running system
(``ST_Distance`` over ``geography``, which returns metres). This module exists
so the solver can be exercised in tests without a database, and as a fallback
if the spatial query is unavailable. Both paths return metres on the same
straight-line definition, so results are comparable.

Straight-line, not road-network: stated plainly wherever distances surface in
the UI. Routing is a future addition, not a claim this prototype makes.
"""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_M = 6_371_008.8


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points, in metres."""
    p1, p2 = radians(lat1), radians(lat2)
    dp = p2 - p1
    dl = radians(lon2 - lon1)
    a = sin(dp / 2) ** 2 + cos(p1) * cos(p2) * sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))


def distance_matrix(
    vendor_points: dict[str, tuple[float, float]],
    zone_points: dict[str, tuple[float, float]],
) -> dict[tuple[str, str], float]:
    """Build the ``(vendor_id, zone_id) -> metres`` mapping the solver expects."""
    return {
        (vid, zid): haversine_m(vlat, vlon, zlat, zlon)
        for vid, (vlat, vlon) in vendor_points.items()
        for zid, (zlat, zlon) in zone_points.items()
    }
