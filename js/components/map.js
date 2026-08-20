// SAMVADZONE Leaflet GIS Map Component

let leafletMapInstance = null;

function initGISMap(containerId = 'gis-map-container') {
  const container = document.getElementById(containerId);
  if (!container) return;

  // Clear existing map instance if re-initializing
  if (leafletMapInstance) {
    leafletMapInstance.remove();
    leafletMapInstance = null;
  }

  // Center around Chennai Temple District coordinates (13.0340, 80.2685)
  leafletMapInstance = L.map(containerId).setView([13.0345, 80.2675], 14);

  // Add OpenStreetMap tile layer
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors | SAMVADZONE GIS Engine',
    maxZoom: 18
  }).addTo(leafletMapInstance);

  const zones = store.getZones();
  const vendors = store.getVendors();

  // Draw Zones as Circles / Polygons
  zones.forEach(zone => {
    let color = '#16a34a'; // Green Safe
    let statusText = 'Safe Capacity';
    let isRestricted = zone.status === 'restricted';

    if (zone.status === 'warning') {
      color = '#ca8a04';
      statusText = 'Warning (>85%)';
    } else if (zone.status === 'full') {
      color = '#ea580c';
      statusText = 'Full Capacity';
    } else if (isRestricted) {
      color = '#dc2626';
      statusText = 'RESTRICTED ZONE (Temple Festival)';
    }

    const circle = L.circle([zone.lat, zone.lng], {
      color: color,
      fillColor: color,
      fillOpacity: isRestricted ? 0.45 : 0.25,
      radius: isRestricted ? 350 : 250,
      className: isRestricted ? 'leaflet-restricted-zone' : ''
    }).addTo(leafletMapInstance);

    // Popup Content
    const popupContent = `
      <div class="p-2 font-sans">
        <div class="flex items-center justify-between border-b pb-1 mb-2">
          <span class="font-bold text-slate-800 text-sm">${zone.id}: ${zone.name}</span>
          <span class="px-2 py-0.5 text-xs font-semibold rounded ${isRestricted ? 'bg-red-100 text-red-700' : 'bg-slate-100 text-slate-700'}">
            ${statusText}
          </span>
        </div>
        <div class="text-xs space-y-1 text-slate-600">
          <p><strong>Capacity:</strong> ${zone.occupied} / ${zone.capacity} occupied</p>
          <p><strong>Allowed Trades:</strong> ${zone.allowed.join(', ')}</p>
          <p><strong>Time Slots:</strong> ${zone.timeSlots.join(', ')}</p>
        </div>
        ${isRestricted ? `
          <div class="mt-2 p-1.5 bg-red-50 border border-red-200 rounded text-xs text-red-700 font-medium">
            ⚠️ 12 Vendors Affected. Recommended Temporary Alternative: <strong>Zone Z12 (Central Exhibition Grounds)</strong>
          </div>
        ` : ''}
      </div>
    `;

    circle.bindPopup(popupContent);
  });

  // Plot Vendor Markers (Sample plotting top 15 vendors)
  vendors.slice(0, 15).forEach((vendor, idx) => {
    const parentZone = zones.find(z => z.id === vendor.currentZone);
    if (!parentZone) return;

    // Small random offset around zone center for visualization
    const latOffset = (Math.sin(idx * 2) * 0.0018);
    const lngOffset = (Math.cos(idx * 2) * 0.0018);

    const isRelocated = vendor.currentZone === 'Z07';
    const markerColor = isRelocated ? '#dc2626' : '#2563eb';

    const customMarkerIcon = L.divIcon({
      className: 'custom-vendor-pin',
      html: `<div style="background-color: ${markerColor}; width: 14px; height: 14px; border-radius: 50%; border: 2px solid white; box-shadow: 0 0 4px rgba(0,0,0,0.4);"></div>`,
      iconSize: [14, 14],
      iconAnchor: [7, 7]
    });

    const marker = L.marker([parentZone.lat + latOffset, parentZone.lng + lngOffset], { icon: customMarkerIcon }).addTo(leafletMapInstance);

    marker.bindPopup(`
      <div class="p-1 font-sans text-xs">
        <strong class="text-slate-800">${vendor.id} - ${vendor.name}</strong><br/>
        <span class="text-slate-500">${vendor.businessType}</span><br/>
        <span>Zone: ${vendor.currentZone} ${isRelocated ? '➔ Assigned Z12' : ''}</span>
      </div>
    `);
  });

  // Draw relocation vector line from Z07 to Z12 if active plan exists
  const z07 = zones.find(z => z.id === 'Z07');
  const z12 = zones.find(z => z.id === 'Z12');

  if (z07 && z12) {
    const polyline = L.polyline([
      [z07.lat, z07.lng],
      [z12.lat, z12.lng]
    ], {
      color: '#0284c7',
      weight: 3,
      dashArray: '6, 8',
      opacity: 0.8
    }).addTo(leafletMapInstance);

    polyline.bindPopup("<strong>Fair Relocation Route Vector:</strong> Zone Z07 (Temple Square) ➔ Zone Z12 (Central Exhibition Grounds)");
  }

  // Force map redraw to fit container
  setTimeout(() => {
    if (leafletMapInstance) {
      leafletMapInstance.invalidateSize();
    }
  }, 300);
}
