/**
 * Leaflet map, driven entirely by API data.
 *
 * Nothing here knows a coordinate. Zones arrive from /api/zones/occupancy and
 * vendors from the scenario detail endpoint, so what the map shows is always
 * what the planner actually used. Markers encode state — affected, candidate,
 * full, assigned — so the map supports the decision rather than decorating it.
 */

const TILES = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';
const ATTRIBUTION = '&copy; OpenStreetMap contributors';

const COLOURS = {
  affected: '#a3323f',
  candidate: '#1f6b4f',
  full: '#9a6116',
  neutral: '#4a5f66',
  vendor: '#0d5c69',
  assigned: '#2d5580',
};

export class ZoneMap {
  constructor(containerId) {
    this.containerId = containerId;
    this.map = null;
    this.layers = [];
    this.pendingResize = null;
  }

  ensure() {
    if (this.map) return this.map;
    const el = document.getElementById(this.containerId);
    if (!el || !window.L) return null;
    this.map = window.L.map(el, { scrollWheelZoom: false });
    window.L.tileLayer(TILES, { attribution: ATTRIBUTION, maxZoom: 19 }).addTo(this.map);
    this.map.setView([13.085, 80.272], 14);
    return this.map;
  }

  clear() {
    this.layers.forEach((l) => this.map?.removeLayer(l));
    this.layers = [];
  }

  destroy() {
    // Cancel the deferred resize first. Leaflet tears down its panes in
    // remove(), so a timer that fires afterwards reaches for a position on an
    // element that no longer exists and throws. Navigating away from a map page
    // within the timer's window was enough to trigger it.
    clearTimeout(this.pendingResize);
    this.pendingResize = null;
    this.clear();
    this.map?.remove();
    this.map = null;
  }

  #add(layer) {
    layer.addTo(this.map);
    this.layers.push(layer);
    return layer;
  }

  /**
   * @param {object} opts
   * @param {Array}  opts.zones           zone occupancy records
   * @param {Array}  opts.affectedZoneIds ids closed by the scenario
   * @param {Array}  opts.candidateZoneIds ids the GIS layer offered
   * @param {Array}  opts.vendors         affected vendors with coordinates
   * @param {Array}  opts.assignments     proposed vendor -> zone moves
   */
  render({ zones = [], affectedZoneIds = [], candidateZoneIds = [], vendors = [], assignments = [] }) {
    const map = this.ensure();
    if (!map) return;
    this.clear();

    const affected = new Set(affectedZoneIds);
    const candidates = new Set(candidateZoneIds);
    const bounds = [];

    for (const zone of zones) {
      const isAffected = affected.has(zone.id);
      const isCandidate = candidates.has(zone.id);
      const isFull = zone.available_capacity === 0;

      const colour = isAffected ? COLOURS.affected
        : isFull ? COLOURS.full
        : isCandidate ? COLOURS.candidate
        : COLOURS.neutral;

      this.#add(window.L.circle([zone.lat, zone.lng], {
        radius: 190,
        color: colour,
        fillColor: colour,
        fillOpacity: isAffected ? 0.30 : isCandidate ? 0.20 : 0.08,
        weight: isAffected || isCandidate ? 2.5 : 1.5,
        dashArray: isAffected ? '6 4' : null,
      })).bindPopup(`
        <strong>${zone.code} — ${zone.name}</strong><br>
        ${isAffected ? '<em>Closed by this scenario</em><br>' : ''}
        Free pitches: ${zone.available_capacity} of ${zone.total_capacity}<br>
        Currently trading: ${zone.current_vendor_count}<br>
        ${Object.entries(zone.amenities || {})
          .filter(([, v]) => v).map(([k]) => k).join(', ') || 'no listed amenities'}
      `);

      bounds.push([zone.lat, zone.lng]);
    }

    for (const vendor of vendors) {
      this.#add(window.L.circleMarker([vendor.current_lat, vendor.current_lng], {
        radius: 5,
        color: COLOURS.vendor,
        fillColor: COLOURS.vendor,
        fillOpacity: 0.85,
        weight: 1,
      })).bindPopup(`
        <strong>${vendor.vendor_code} — ${vendor.full_name}</strong><br>
        ${String(vendor.category || '').replace(/_/g, ' ')}<br>
        Will travel up to ${vendor.max_relocation_dist_m} m
      `);
      bounds.push([vendor.current_lat, vendor.current_lng]);
    }

    // Proposed moves drawn as lines, so displacement is visible as distance.
    for (const move of assignments) {
      if (!move.from || !move.to) continue;
      this.#add(window.L.polyline([move.from, move.to], {
        color: COLOURS.assigned,
        weight: 2,
        opacity: 0.55,
        dashArray: '4 4',
      })).bindPopup(`${move.label ?? 'Proposed move'}`);
    }

    if (bounds.length) {
      map.fitBounds(bounds, { padding: [34, 34], maxZoom: 15 });
    }
    // Deferred because the container is often still being laid out when render
    // runs; guarded because the view may be gone by the time it fires.
    clearTimeout(this.pendingResize);
    this.pendingResize = setTimeout(() => {
      this.pendingResize = null;
      if (this.map === map) map.invalidateSize();
    }, 60);
  }
}

export function mapLegend(items = ['affected', 'candidate', 'full', 'vendor']) {
  const labels = {
    affected: ['Closed by scenario', COLOURS.affected],
    candidate: ['Candidate zone', COLOURS.candidate],
    full: ['No free pitches', COLOURS.full],
    vendor: ['Affected vendor', COLOURS.vendor],
    assigned: ['Proposed move', COLOURS.assigned],
  };
  return `<div class="map-legend">${items.map((key) => {
    const [label, colour] = labels[key];
    return `<span><i style="border-color:${colour};background:${colour}33"></i>${label}</span>`;
  }).join('')}</div>`;
}
