// SAMVADZONE Main Application Controller & View Router

let activeDemoStep = 0;

document.addEventListener('DOMContentLoaded', () => {
  renderApp();
  // Global listener for i18n
  window.addEventListener('languageChanged', () => {
    renderApp();
  });
});

function setRole(role) {
  store.currentRole = role;
  if (role === 'VENDOR') {
    store.currentView = 'vendor_mobile';
  } else if (store.currentView === 'vendor_mobile') {
    store.currentView = 'overview';
  }
  renderApp();
}

function navigateTo(viewId) {
  store.currentView = viewId;
  renderApp();
}

function renderApp() {
  const root = document.getElementById('app-root');
  if (!root) return;

  const isVendorMobile = store.currentRole === 'VENDOR';

  root.innerHTML = `
    <!-- Top Header & Role Switcher -->
    <header class="bg-indigo-950 text-white sticky top-0 z-40 shadow-md">
      <div class="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <!-- Logo & Branding -->
        <div class="flex items-center space-x-3 cursor-pointer" onclick="navigateTo('overview')">
          <div class="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-500 to-sky-400 flex items-center justify-center font-black text-white text-lg shadow">
            SZ
          </div>
          <div>
            <div class="flex items-center space-x-2">
              <h1 class="font-extrabold text-lg tracking-tight" data-i18n="appTitle">${t('appTitle')}</h1>
              <span class="px-2 py-0.5 text-[10px] font-bold bg-sky-500/20 text-sky-300 rounded border border-sky-400/30">HACKATHON PROTOTYPE</span>
            </div>
            <p class="text-[11px] text-indigo-200 hidden sm:block">${t('subTagline')}</p>
          </div>
        </div>

        <!-- Right Controls: Role Switcher, i18n, Demo Mode -->
        <div class="flex items-center space-x-2">
          <!-- Role Switcher -->
          <div class="bg-indigo-900/80 p-1 rounded-xl flex items-center border border-indigo-700/50 text-xs font-medium">
            <button onclick="setRole('TVC_ADMIN')" class="px-3 py-1.5 rounded-lg transition ${store.currentRole === 'TVC_ADMIN' ? 'bg-sky-500 text-white font-bold shadow' : 'text-indigo-200 hover:text-white'}">
              TVC Admin
            </button>
            <button onclick="setRole('TVC_STAFF')" class="px-3 py-1.5 rounded-lg transition ${store.currentRole === 'TVC_STAFF' ? 'bg-sky-500 text-white font-bold shadow' : 'text-indigo-200 hover:text-white'}">
              TVC Staff
            </button>
            <button onclick="setRole('VENDOR')" class="px-3 py-1.5 rounded-lg transition ${store.currentRole === 'VENDOR' ? 'bg-amber-500 text-slate-950 font-bold shadow' : 'text-indigo-200 hover:text-white'}">
              📱 Vendor Mobile
            </button>
          </div>

          <!-- Language Switcher -->
          <button onclick="setLanguage(currentLang === 'en' ? 'ta' : 'en')" class="px-3 py-1.5 bg-indigo-800 hover:bg-indigo-700 text-white font-bold text-xs rounded-xl transition border border-indigo-600 flex items-center space-x-1">
            <span>🌐</span>
            <span data-i18n="langToggle">${t('langToggle')}</span>
          </button>
        </div>
      </div>

      <!-- Hackathon Guided Demo Stepper Bar -->
      <div class="demo-stepper-bar px-4 py-2 text-white border-t border-indigo-800/60 overflow-x-auto">
        <div class="max-w-7xl mx-auto flex items-center space-x-2 text-xs min-w-max">
          <span class="font-bold text-amber-300 mr-2 flex items-center space-x-1">
            <span>🏆 FLAGSHIP DEMO SIMULATOR:</span>
          </span>
          <button onclick="runDemoStep(1)" class="step-pill ${activeDemoStep === 1 ? 'active' : ''} px-2.5 py-1 bg-indigo-900/60 hover:bg-indigo-800 rounded-lg">1. Temple Fest Event</button>
          <span>➔</span>
          <button onclick="runDemoStep(2)" class="step-pill ${activeDemoStep === 2 ? 'active' : ''} px-2.5 py-1 bg-indigo-900/60 hover:bg-indigo-800 rounded-lg">2. Detect Affected (12)</button>
          <span>➔</span>
          <button onclick="runDemoStep(3)" class="step-pill ${activeDemoStep === 3 ? 'active' : ''} px-2.5 py-1 bg-indigo-900/60 hover:bg-indigo-800 rounded-lg">3. AI Relocation Engine</button>
          <span>➔</span>
          <button onclick="runDemoStep(4)" class="step-pill ${activeDemoStep === 4 ? 'active' : ''} px-2.5 py-1 bg-indigo-900/60 hover:bg-indigo-800 rounded-lg">4. Send Notifications</button>
          <span>➔</span>
          <button onclick="runDemoStep(5)" class="step-pill ${activeDemoStep === 5 ? 'active' : ''} px-2.5 py-1 bg-indigo-900/60 hover:bg-indigo-800 rounded-lg">5. Vendor Mobile Action</button>
          <span>➔</span>
          <button onclick="runDemoStep(6)" class="step-pill ${activeDemoStep === 6 ? 'active' : ''} px-2.5 py-1 bg-indigo-900/60 hover:bg-indigo-800 rounded-lg">6. TVC Objection Review</button>
          <span>➔</span>
          <button onclick="runDemoStep(7)" class="step-pill ${activeDemoStep === 7 ? 'active' : ''} px-2.5 py-1 bg-indigo-900/60 hover:bg-indigo-800 rounded-lg">7. Bilingual Notice</button>

          <button onclick="store.resetDemoState(); activeDemoStep=0; renderApp();" class="ml-4 px-2 py-0.5 bg-red-900/50 hover:bg-red-800 text-red-200 text-[11px] rounded border border-red-700">
            Reset Demo
          </button>
        </div>
      </div>
    </header>

    <!-- Main Workspace Container -->
    <div class="max-w-7xl mx-auto px-4 py-6 flex flex-col md:flex-row gap-6">
      ${!isVendorMobile ? `
        <!-- Desktop Sidebar Navigation -->
        <aside class="w-full md:w-64 bg-white rounded-2xl p-4 shadow-sm border border-slate-200 h-fit space-y-1 text-xs font-medium">
          <div class="text-[10px] font-bold text-slate-400 uppercase tracking-wider px-3 pb-2">TVC Portal Modules</div>
          
          <button onclick="navigateTo('overview')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'overview' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>📊</span> <span data-i18n="navOverview">${t('navOverview')}</span>
          </button>
          <button onclick="navigateTo('vendors')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'vendors' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>👥</span> <span data-i18n="navVendors">${t('navVendors')}</span>
          </button>
          <button onclick="navigateTo('zones')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'zones' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>📍</span> <span data-i18n="navZones">${t('navZones')}</span>
          </button>
          <button onclick="navigateTo('events')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'events' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>🎪</span> <span data-i18n="navEvents">${t('navEvents')}</span>
          </button>
          <button onclick="navigateTo('relocation')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'relocation' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>⚡</span> <span data-i18n="navRelocation">${t('navRelocation')}</span>
          </button>
          <button onclick="navigateTo('map')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'map' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>🗺️</span> <span data-i18n="navMap">${t('navMap')}</span>
          </button>
          <button onclick="navigateTo('notifications')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'notifications' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>🔔</span> <span data-i18n="navNotifications">${t('navNotifications')}</span>
          </button>
          <button onclick="navigateTo('objections')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'objections' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>⚖️</span> <span data-i18n="navObjections">${t('navObjections')}</span>
          </button>
          <button onclick="navigateTo('notice')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'notice' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>📜</span> <span data-i18n="navNotice">${t('navNotice')}</span>
          </button>
          <button onclick="navigateTo('qr')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'qr' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>🪪</span> <span data-i18n="navQR">${t('navQR')}</span>
          </button>
          <button onclick="navigateTo('ai')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'ai' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>🤖</span> <span data-i18n="navAI">${t('navAI')}</span>
          </button>
          <button onclick="navigateTo('audit')" class="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl transition ${store.currentView === 'audit' ? 'bg-indigo-50 text-indigo-900 font-bold' : 'text-slate-600 hover:bg-slate-50'}">
            <span>📜</span> <span data-i18n="navAudit">${t('navAudit')}</span>
          </button>
        </aside>
      ` : ''}

      <!-- Primary View Content Area -->
      <main class="flex-1">
        ${renderCurrentView()}
      </main>
    </div>

    <!-- Mobile Bottom Navigation Bar (When in Vendor Role) -->
    ${isVendorMobile ? `
      <div class="mobile-bottom-nav p-2 flex justify-around items-center text-[10px] text-slate-600 font-medium">
        <button onclick="navigateTo('vendor_mobile')" class="flex flex-col items-center p-1 text-indigo-600 font-bold">
          <span>🏠</span> <span>Home</span>
        </button>
        <button onclick="navigateTo('notice')" class="flex flex-col items-center p-1">
          <span>📜</span> <span>Notice</span>
        </button>
        <button onclick="navigateTo('qr')" class="flex flex-col items-center p-1">
          <span>🪪</span> <span>QR Cert</span>
        </button>
        <button onclick="setRole('TVC_ADMIN')" class="flex flex-col items-center p-1 text-amber-600">
          <span>⚙️</span> <span>Switch Admin</span>
        </button>
      </div>
    ` : ''}
  `;

  // Initialize Map if viewing Map or Overview
  if (store.currentView === 'map' || store.currentView === 'overview') {
    setTimeout(() => initGISMap('gis-map-container'), 100);
  }
}

// Router to render selected view
function renderCurrentView() {
  const view = store.currentView;

  if (view === 'overview') return renderOverviewDashboard();
  if (view === 'vendors') return renderVendorManagementTable();
  if (view === 'zones') return renderZoneManagementView();
  if (view === 'events') return renderEventsView();
  if (view === 'relocation') return renderRelocationEngine();
  if (view === 'map') return renderMapViewScreen();
  if (view === 'notifications') return renderNotificationsView();
  if (view === 'objections') return renderObjectionsView();
  if (view === 'notice') return renderBilingualNoticeGenerator();
  if (view === 'qr') return renderQRVerification();
  if (view === 'ai') return renderAIAssistant();
  if (view === 'audit') return renderAuditTrailView();
  if (view === 'vendor_mobile') return renderVendorMobileDashboard();

  return renderOverviewDashboard();
}

// --- 1. TVC Admin Overview Dashboard ---
function renderOverviewDashboard() {
  const vendors = store.getVendors();
  const zones = store.getZones();
  const events = store.getEvents();

  return `
    <div class="space-y-6">
      <!-- Welcome Header -->
      <div class="bg-gradient-to-r from-indigo-900 to-slate-900 text-white p-6 rounded-2xl shadow-md flex justify-between items-center">
        <div>
          <h2 class="text-xl font-bold">Town Vending Committee (TVC) Decision Support</h2>
          <p class="text-xs text-indigo-200 mt-1">Real-time Street Vending Management, Event Restrictions & AI Relocation Engine.</p>
        </div>
        <button onclick="runDemoStep(1)" class="px-4 py-2 bg-sky-500 hover:bg-sky-400 text-white font-bold text-xs rounded-xl shadow transition hidden sm:block">
          Run Temple Fest Demo Flow ➔
        </button>
      </div>

      <!-- Key Metrics Row -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div class="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium" data-i18n="totalVendors">${t('totalVendors')}</span>
          <span class="block text-3xl font-extrabold text-indigo-900 mt-1">${vendors.length}</span>
          <span class="text-[11px] text-emerald-600 font-medium">100% Certified Records</span>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium" data-i18n="activeEvents">${t('activeEvents')}</span>
          <span class="block text-3xl font-extrabold text-amber-600 mt-1">${events.length}</span>
          <span class="text-[11px] text-amber-700 font-medium">Temple Fest Flagged</span>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium" data-i18n="affectedVendors">${t('affectedVendors')}</span>
          <span class="block text-3xl font-extrabold text-red-600 mt-1">12</span>
          <span class="text-[11px] text-red-700 font-medium">Zone Z07 Restricted</span>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium" data-i18n="pendingObjections">${t('pendingObjections')}</span>
          <span class="block text-3xl font-extrabold text-indigo-600 mt-1">${store.objections.length}</span>
          <span class="text-[11px] text-indigo-700 font-medium">TVC Review Required</span>
        </div>
      </div>

      <!-- Split View: GIS Map & Live Relocation Queue -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- Leaflet Map -->
        <div class="lg:col-span-2 bg-white rounded-2xl p-4 border border-slate-200 shadow-sm flex flex-col">
          <div class="flex items-center justify-between pb-3 border-b mb-3">
            <h3 class="font-bold text-slate-900 text-sm flex items-center space-x-2">
              <span>🗺️ REAL-TIME GIS VENDING ZONES & RESTRICTIONS</span>
            </h3>
            <button onclick="navigateTo('map')" class="text-xs text-indigo-600 font-semibold hover:underline">Expand GIS Map ➔</button>
          </div>
          <div id="gis-map-container" class="w-full h-80 rounded-xl overflow-hidden border border-slate-200 z-10"></div>
        </div>

        <!-- Active Restrictions & Recommendations Sidebar -->
        <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-4">
          <h3 class="font-bold text-slate-900 text-sm border-b pb-2">ACTIVE EVENT RESTRICTIONS</h3>
          
          ${events.map(e => `
            <div class="p-3 bg-red-50 border border-red-200 rounded-xl space-y-1.5 text-xs">
              <div class="flex items-center justify-between">
                <span class="font-bold text-red-900">${e.name}</span>
                <span class="px-2 py-0.5 bg-red-600 text-white text-[10px] font-bold rounded">${e.status}</span>
              </div>
              <p class="text-red-800">Zone Affected: <strong>${e.affectedZone}</strong> (${e.startTime} - ${e.endTime})</p>
              <p class="text-slate-600 text-[11px]">${e.reason}</p>
              <div class="pt-2 flex justify-between items-center">
                <span class="font-bold text-red-700">12 Vendors Affected</span>
                <button onclick="navigateTo('relocation')" class="px-2.5 py-1 bg-red-600 hover:bg-red-700 text-white font-bold text-[11px] rounded-lg transition">
                  Run AI Relocation
                </button>
              </div>
            </div>
          `).join('')}

          <div class="pt-2 border-t text-xs">
            <span class="font-bold text-slate-800 block mb-2">ZONES NEAR CAPACITY</span>
            <div class="space-y-2">
              ${zones.filter(z => z.status === 'warning' || z.status === 'full').map(z => `
                <div class="flex items-center justify-between text-[11px]">
                  <span>${z.id} (${z.name})</span>
                  <span class="font-bold ${z.status === 'full' ? 'text-red-600' : 'text-amber-600'}">${z.occupied}/${z.capacity}</span>
                </div>
              `).join('')}
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
}

// --- 2. Vendor Management Table ---
function renderVendorManagementTable() {
  const vendors = store.getVendors();

  return `
    <div class="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b pb-4">
        <div>
          <h2 class="text-lg font-bold text-slate-900">VENDOR RECORDS MANAGEMENT</h2>
          <p class="text-xs text-slate-500">Central Directory of Registered Street Vendors in Greater Chennai.</p>
        </div>
        <div class="flex items-center space-x-2">
          <input type="text" placeholder="Search Vendor Name or ID..." class="px-3 py-1.5 border border-slate-300 rounded-xl text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"/>
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead class="bg-slate-50 text-slate-500 font-semibold border-b">
            <tr>
              <th class="p-3">Vendor ID</th>
              <th class="p-3">Name</th>
              <th class="p-3">Contact</th>
              <th class="p-3">Category</th>
              <th class="p-3">Current Zone</th>
              <th class="p-3">Cert Status</th>
              <th class="p-3">Relocation State</th>
              <th class="p-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            ${vendors.slice(0, 15).map(v => `
              <tr class="hover:bg-slate-50">
                <td class="p-3 font-mono font-bold text-indigo-900">${v.id}</td>
                <td class="p-3 font-medium text-slate-900">${v.name}</td>
                <td class="p-3 text-slate-600">${v.phone}</td>
                <td class="p-3 text-slate-600">${v.businessType}</td>
                <td class="p-3 font-semibold text-slate-800">${v.currentZone}</td>
                <td class="p-3"><span class="px-2 py-0.5 bg-emerald-100 text-emerald-800 font-bold rounded">${v.certificateStatus}</span></td>
                <td class="p-3">
                  <span class="px-2 py-0.5 text-[10px] font-bold rounded ${v.currentZone === 'Z07' ? 'bg-red-100 text-red-800' : 'bg-slate-100 text-slate-700'}">
                    ${v.currentZone === 'Z07' ? 'Assigned Z12' : 'Normal'}
                  </span>
                </td>
                <td class="p-3 text-right">
                  <button onclick="navigateTo('qr')" class="px-2 py-1 bg-indigo-50 text-indigo-700 hover:bg-indigo-100 font-medium rounded text-[11px]">
                    View QR Cert
                  </button>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

// --- 3. Zone Management View ---
function renderZoneManagementView() {
  const zones = store.getZones();
  return `
    <div class="space-y-6">
      <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
        <h2 class="text-lg font-bold text-slate-900">VENDING ZONES CAPACITY & BOUNDARIES</h2>
        <p class="text-xs text-slate-500 mt-1">Monitored Vending Zones with Capacity Thresholds and Allowed Trades.</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        ${zones.map(z => `
          <div class="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <div class="flex items-center justify-between">
              <span class="font-bold text-slate-900 text-sm">${z.id}: ${z.name}</span>
              <span class="px-2 py-0.5 text-[10px] font-bold rounded ${z.status === 'restricted' ? 'bg-red-100 text-red-800' : z.status === 'full' ? 'bg-orange-100 text-orange-800' : 'bg-emerald-100 text-emerald-800'}">
                ${z.status.toUpperCase()}
              </span>
            </div>
            
            <div class="space-y-1">
              <div class="flex justify-between text-xs font-medium text-slate-600">
                <span>Occupancy</span>
                <span>${z.occupied} / ${z.capacity}</span>
              </div>
              <div class="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                <div class="h-full ${z.status === 'restricted' ? 'bg-red-600' : z.status === 'full' ? 'bg-orange-500' : 'bg-emerald-500'}" style="width: ${(z.occupied/z.capacity)*100}%"></div>
              </div>
            </div>

            <div class="text-xs text-slate-500 space-y-1 pt-2 border-t">
              <p><strong>Allowed:</strong> ${z.allowed.join(', ')}</p>
              <p><strong>Time Slots:</strong> ${z.timeSlots.join(', ')}</p>
            </div>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

// --- 4. Events Screen ---
function renderEventsView() {
  const events = store.getEvents();
  return `
    <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
      <div class="flex items-center justify-between border-b pb-4">
        <div>
          <h2 class="text-lg font-bold text-slate-900">PUBLIC EVENTS & TEMPORARY RESTRICTIONS</h2>
          <p class="text-xs text-slate-500">Scheduled festivals, road works, and civic events triggering vendor relocation.</p>
        </div>
        <button onclick="alert('Creating new event... Default Temple Fest active.')" class="px-4 py-2 bg-indigo-600 text-white font-bold text-xs rounded-xl shadow">
          + Create Event Restriction
        </button>
      </div>

      <div class="space-y-4">
        ${events.map(e => `
          <div class="p-4 border rounded-xl bg-slate-50 space-y-2">
            <div class="flex justify-between items-center">
              <h3 class="font-bold text-slate-900 text-sm">${e.name}</h3>
              <span class="px-2.5 py-1 bg-red-100 text-red-800 text-xs font-bold rounded-lg">${e.type}</span>
            </div>
            <p class="text-xs text-slate-600">${e.reason}</p>
            <div class="flex flex-wrap gap-4 text-xs font-semibold text-slate-700 pt-2 border-t">
              <span>Zone: ${e.affectedZone}</span>
              <span>Date: ${e.startDate}</span>
              <span>Time: ${e.startTime} - ${e.endTime}</span>
            </div>
          </div>
        `).map(e => e).join('')}
      </div>
    </div>
  `;
}

// --- 5. Map View Screen ---
function renderMapViewScreen() {
  return `
    <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-lg font-bold text-slate-900">INTERACTIVE GIS MAP ENGINE</h2>
          <p class="text-xs text-slate-500">Real-time Leaflet GIS mapping restricted Zone Z07 and alternative Zone Z12.</p>
        </div>
      </div>
      <div id="gis-map-container" class="w-full h-[550px] rounded-xl border border-slate-200"></div>
    </div>
  `;
}

// --- 6. Notifications View ---
function renderNotificationsView() {
  return `
    <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
      <h2 class="text-lg font-bold text-slate-900 border-b pb-3">NOTIFICATION CENTER (PUSH / SMS / WHATSAPP)</h2>
      <div class="space-y-3">
        ${store.notifications.map(n => `
          <div class="p-4 border border-indigo-100 bg-indigo-50/40 rounded-xl space-y-1 text-xs">
            <div class="flex justify-between font-bold text-slate-800">
              <span>${n.title}</span>
              <span class="text-indigo-600">${n.date}</span>
            </div>
            <p class="text-slate-700">${n.message}</p>
            <div class="pt-2 text-[10px] text-slate-400 font-mono">Recipient: ${n.vendorName} (${n.vendorId}) | Channel: ${n.channel}</div>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

// --- 7. Objections View ---
function renderObjectionsView() {
  return `
    <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
      <h2 class="text-lg font-bold text-slate-900 border-b pb-3">TVC VENDOR OBJECTIONS REVIEW BOARD</h2>
      <div class="space-y-4">
        ${store.objections.map(o => `
          <div class="p-5 border rounded-2xl bg-amber-50/50 border-amber-200 space-y-3 text-xs">
            <div class="flex justify-between items-center">
              <span class="font-bold text-slate-900 text-sm">Objection ${o.id}: ${o.vendorName} (${o.vendorId})</span>
              <span class="px-2.5 py-1 bg-amber-200 text-amber-900 font-bold rounded-lg">${o.status}</span>
            </div>
            <p class="text-slate-800"><strong>Reason:</strong> ${o.reason}</p>
            <p class="text-slate-600"><em>"${o.comments}"</em></p>
            <div class="pt-2 border-t flex space-x-2">
              <button onclick="store.resolveObjection('${o.id}', 'Accepted', 'Alternative time slot allocated in Z12'); renderApp();" class="px-3 py-1.5 bg-emerald-600 text-white font-bold rounded-lg hover:bg-emerald-700">
                Accept & Reassign
              </button>
              <button onclick="store.resolveObjection('${o.id}', 'Rejected', 'Zone capacity full elsewhere'); renderApp();" class="px-3 py-1.5 bg-slate-200 text-slate-800 font-bold rounded-lg hover:bg-slate-300">
                Reject Objection
              </button>
            </div>
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

// --- 8. Audit Trail Log View ---
function renderAuditTrailView() {
  return `
    <div class="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
      <h2 class="text-lg font-bold text-slate-900 border-b pb-3">IMMUTABLE AUDIT TRAIL LOG</h2>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead class="bg-slate-50 text-slate-500 font-semibold border-b">
            <tr>
              <th class="p-3">Timestamp</th>
              <th class="p-3">User / Actor</th>
              <th class="p-3">Action</th>
              <th class="p-3">Entity</th>
              <th class="p-3">New Value / Log</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 font-mono">
            ${store.auditLogs.map(l => `
              <tr>
                <td class="p-3 text-slate-500">${l.timestamp}</td>
                <td class="p-3 font-semibold text-slate-800">${l.user}</td>
                <td class="p-3 text-indigo-700 font-bold">${l.action}</td>
                <td class="p-3 text-slate-600">${l.entity}</td>
                <td class="p-3 text-slate-900">${l.newValue}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

// --- 9. Vendor Mobile View ---
function renderVendorMobileDashboard() {
  const vendor = store.getVendorById(store.selectedVendorId) || store.getVendors()[0];

  return `
    <div class="max-w-md mx-auto bg-white rounded-3xl shadow-2xl border border-slate-200 overflow-hidden space-y-5 p-6 my-4">
      <!-- Top Mobile Header -->
      <div class="flex items-center justify-between border-b pb-4">
        <div>
          <span class="text-[10px] font-bold uppercase text-indigo-600 tracking-wider">VENDOR MOBILE PORTAL</span>
          <h2 class="text-lg font-extrabold text-slate-900">Vanakkam, ${vendor.name}!</h2>
          <p class="text-xs text-slate-500">Vendor ID: ${vendor.id} | ${vendor.businessType}</p>
        </div>
        <div class="w-10 h-10 rounded-2xl bg-amber-100 text-amber-800 font-bold flex items-center justify-center text-sm shadow-inner">
          ${vendor.id.slice(-2)}
        </div>
      </div>

      <!-- Urgent Relocation Alert -->
      <div class="p-4 bg-red-50 border-2 border-red-300 rounded-2xl space-y-3 text-xs">
        <div class="flex items-center space-x-2 text-red-800 font-bold">
          <span>⚠️ TEMPORARY RELOCATION NOTICE</span>
        </div>
        <p class="text-red-900 leading-relaxed">
          Temple Festival affects your current zone (<strong>Zone Z07</strong>) on <strong>25 Aug (5:00 PM - 11:00 PM)</strong>.
        </p>
        <div class="p-3 bg-white rounded-xl border border-red-200 text-slate-800 font-medium">
          Assigned Destination: <strong class="text-emerald-700">Zone Z12 (Central Exhibition Grounds)</strong><br/>
          Time Slot: <strong>17:00 - 19:00 (Slot A)</strong>
        </div>

        <div class="pt-2 flex flex-col gap-2">
          <button onclick="store.acceptAssignment('${vendor.id}'); alert('Assignment Accepted! Updated state logged.'); renderApp();" class="w-full py-3 bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-xs rounded-xl shadow transition">
            ✓ ACCEPT TEMPORARY ASSIGNMENT
          </button>
          <button onclick="showVendorObjectionModal('${vendor.id}')" class="w-full py-2.5 bg-white hover:bg-red-50 text-red-700 font-bold text-xs rounded-xl border border-red-300 transition">
            ✋ RAISE OBJECTION
          </button>
        </div>
      </div>

      <!-- Quick Action Cards -->
      <div class="grid grid-cols-2 gap-3 text-center text-xs font-bold">
        <button onclick="navigateTo('notice')" class="p-4 bg-indigo-50 text-indigo-900 rounded-2xl border border-indigo-100 hover:bg-indigo-100">
          📜 View Notice (தமிழ் / EN)
        </button>
        <button onclick="navigateTo('qr')" class="p-4 bg-slate-50 text-slate-900 rounded-2xl border border-slate-200 hover:bg-slate-100">
          🪪 QR Certificate
        </button>
      </div>
    </div>
  `;
}

// Vendor Objection Modal
function showVendorObjectionModal(vendorId) {
  const modal = document.createElement('div');
  modal.id = 'vendor-objection-modal';
  modal.className = 'fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4';
  
  modal.innerHTML = `
    <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4 text-xs">
      <h3 class="font-bold text-slate-900 text-sm border-b pb-2">RAISE OBJECTION TO TEMPORARY RELOCATION</h3>
      
      <div class="space-y-3">
        <div>
          <label class="font-semibold block text-slate-700 mb-1">Select Objection Reason:</label>
          <select id="obj-reason-select" class="w-full p-2.5 border rounded-xl text-xs text-slate-800">
            <option value="Too far from customer base">Too far from customer base</option>
            <option value="Unsuitable location for business type">Unsuitable location for trade</option>
            <option value="Accessibility / Mobility issue">Accessibility / Mobility issue</option>
            <option value="Timing / Slot conflict">Timing / Slot conflict</option>
            <option value="Other">Other concern</option>
          </select>
        </div>

        <div>
          <label class="font-semibold block text-slate-700 mb-1">Detailed Explanation:</label>
          <textarea id="obj-comments" rows="3" class="w-full p-2 border rounded-xl text-xs" placeholder="Explain your objection for TVC Review..."></textarea>
        </div>
      </div>

      <div class="pt-3 border-t flex justify-end space-x-2">
        <button onclick="document.getElementById('vendor-objection-modal').remove()" class="px-4 py-2 bg-slate-100 text-slate-700 rounded-xl font-bold">Cancel</button>
        <button onclick="submitObjectionFromModal('${vendorId}')" class="px-4 py-2 bg-red-600 text-white rounded-xl font-bold">Submit Objection</button>
      </div>
    </div>
  `;

  document.body.appendChild(modal);
}

function submitObjectionFromModal(vendorId) {
  const reason = document.getElementById('obj-reason-select').value;
  const comments = document.getElementById('obj-comments').value || "No additional comments";

  store.submitObjection(vendorId, reason, comments);
  document.getElementById('vendor-objection-modal').remove();
  alert('Objection submitted to TVC Review Board! Audit log updated.');
  renderApp();
}

// Stepper controller for Hackathon Demo Flow
function runDemoStep(step) {
  activeDemoStep = step;
  if (step === 1) {
    store.currentRole = 'TVC_ADMIN';
    navigateTo('events');
  } else if (step === 2) {
    store.detectAffectedVendors();
    store.currentRole = 'TVC_ADMIN';
    navigateTo('overview');
  } else if (step === 3) {
    store.runRelocationOptimization('MIN_DISTANCE');
    store.currentRole = 'TVC_ADMIN';
    navigateTo('relocation');
  } else if (step === 4) {
    store.dispatchNotifications();
    store.currentRole = 'TVC_ADMIN';
    navigateTo('notifications');
  } else if (step === 5) {
    store.currentRole = 'VENDOR';
    navigateTo('vendor_mobile');
  } else if (step === 6) {
    store.currentRole = 'TVC_ADMIN';
    navigateTo('objections');
  } else if (step === 7) {
    store.currentRole = 'TVC_ADMIN';
    navigateTo('notice');
  }
}

function switchOptimizationMode(mode) {
  store.runRelocationOptimization(mode);
  renderApp();
}
