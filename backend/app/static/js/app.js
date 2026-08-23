/**
 * Application shell - VendoX.
 *
 * Decides which product the signed-in person gets. A committee officer gets the
 * console with its full navigation; a vendor gets the portal and nothing else.
 * The shell only hides what the API already refuses — authorisation lives on
 * the server, and this is presentation.
 */

import { Session, login, logout, setUnauthenticatedHandler, get } from './api.js';
import { restoreLang, t } from './i18n.js';
import { go, route, setNavigateHandler, setOutlet, start } from './router.js';
import { esc } from './ui.js';

import { dashboardView } from './views/dashboard.js';
import { newScenarioView, scenariosView } from './views/scenarios.js';
import { scenarioDetailView } from './views/scenario-detail.js';
import { auditView, noticesView, objectionsView, vendorsView, zonesView } from './views/registers.js';
import { vendorPortalView } from './views/vendor-portal.js';

const COMMITTEE_NAV = [
  { group: 'Planning Core' },
  { path: '/', label: 'Dashboard' },
  { path: '/scenarios', label: 'Scenarios' },
  { group: 'Trader Participation' },
  { path: '/objections', label: 'Objections', badge: 'pending_objections' },
  { path: '/notices', label: 'Notices' },
  { group: 'Registry & GIS' },
  { path: '/vendors', label: 'Vendors' },
  { path: '/zones', label: 'Zones & map' },
  { path: '/audit', label: 'Audit trail' },
];

const VENDOR_NAV = [
  { path: '/', label: 'home' },
  { path: '/notices', label: 'notices' },
];

let deferredInstallPrompt = null;
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredInstallPrompt = e;
  document.querySelectorAll('.pwa-install-btn').forEach((btn) => {
    btn.style.display = 'inline-flex';
  });
});

async function promptAppInstall() {
  if (deferredInstallPrompt) {
    deferredInstallPrompt.prompt();
    const { outcome } = await deferredInstallPrompt.userChoice;
    if (outcome === 'accepted') {
      document.querySelectorAll('.pwa-install-btn').forEach((btn) => {
        btn.style.display = 'none';
      });
    }
    deferredInstallPrompt = null;
  } else {
    alert('To install VendoX as an app:\n\n• On Android / Chrome: Tap browser menu (⋮) -> "Install App" or "Add to Home screen"\n• On iOS / Safari: Tap Share (⎋) -> "Add to Home Screen"');
  }
}

/* ------------------------------------------------------------------ login */

function loginScreen(message = '') {
  document.body.innerHTML = `
    <main class="login-page">
      <div class="login-card">
        <div class="login-brand">
          <div class="mark" aria-hidden="true">VX</div>
          <h1>VendoX</h1>
          <p class="muted small" style="margin-top:6px">
            Intelligent Civic Scenario Planning &amp; Fair Vending Allocation</p>
        </div>

        <form class="card" id="login-form" novalidate>
          <div class="field">
            <label for="username">Username / Trader Code</label>
            <input class="input" id="username" autocomplete="username" required
                   autocapitalize="none" spellcheck="false" placeholder="committee, v-101, or v-102">
          </div>
          <div class="field">
            <label for="password">Security Password</label>
            <input class="input" id="password" type="password" autocomplete="current-password" required placeholder="demo1234">
          </div>
          <p class="alert alert-danger ${message ? '' : 'sr-only'}" id="login-error"
             role="alert">${esc(message)}</p>
          <button class="btn btn-primary btn-block btn-lg" type="submit" id="login-submit">
            <span>Sign in to VendoX</span> ➔
          </button>

          <div class="demo-accounts">
            <div class="tiny muted strong" style="margin-bottom:8px;letter-spacing:0.06em;">⚡ ONE-TAP DEMO ACCESS</div>
            <div class="row" style="gap:8px; flex-wrap:wrap;">
              <button type="button" class="btn btn-sm btn-outline" data-quick-user="committee" style="flex:1;">🏛️ Committee Officer</button>
              <button type="button" class="btn btn-sm btn-outline" data-quick-user="v-101" style="flex:1;">🛒 Vendor (Priya)</button>
            </div>
            <div style="margin-top:14px; text-align:center;">
              <button type="button" class="btn btn-sm btn-secondary pwa-install-btn" id="login-install-btn" style="display:${deferredInstallPrompt ? 'inline-flex' : 'none'}; width:100%;">
                📲 Install VendoX Native App
              </button>
            </div>
            <p class="tiny muted" style="margin:10px 0 0; text-align:center;">
              Password <code>demo1234</code>. Data in this VendoX instance is synthetic Chennai market data.</p>
          </div>
        </form>
      </div>
    </main>`;

  const form = document.getElementById('login-form');
  const error = document.getElementById('login-error');

  const installBtn = document.getElementById('login-install-btn');
  if (installBtn) {
    installBtn.onclick = promptAppInstall;
  }

  document.querySelectorAll('[data-quick-user]').forEach((btn) => {
    btn.onclick = async () => {
      const u = btn.dataset.quickUser;
      document.getElementById('username').value = u;
      document.getElementById('password').value = 'demo1234';
      const submit = document.getElementById('login-submit');
      submit.disabled = true;
      submit.textContent = 'Entering VendoX…';
      error.classList.add('sr-only');
      try {
        await login(u, 'demo1234');
        boot();
      } catch (err) {
        error.textContent = err.message;
        error.classList.remove('sr-only');
        submit.disabled = false;
        submit.textContent = 'Sign in to VendoX ➔';
      }
    };
  });

  form.onsubmit = async (e) => {
    e.preventDefault();
    const submit = document.getElementById('login-submit');
    submit.disabled = true;
    submit.textContent = 'Signing in…';
    error.classList.add('sr-only');
    try {
      await login(
        document.getElementById('username').value.trim(),
        document.getElementById('password').value,
      );
      boot();
    } catch (err) {
      error.textContent = err.message;
      error.classList.remove('sr-only');
      submit.disabled = false;
      submit.textContent = 'Sign in to VendoX ➔';
    }
  };

  document.getElementById('username').focus();
}

/* ------------------------------------------------------------------ shell */

function shell(profile) {
  const isCommittee = profile.role === 'committee';
  const nav = isCommittee ? COMMITTEE_NAV : VENDOR_NAV;

  document.body.innerHTML = `
    <div class="app-shell">
      <div class="prototype-banner">
        Prototype · synthetic data · decision-support only, not an official government system
      </div>

      <header class="topbar">
        ${isCommittee ? `<button class="btn btn-sm btn-outline nav-toggle" id="nav-toggle"
          aria-label="Menu" aria-expanded="false">☰</button>` : ''}
        <div class="brand">
          <div class="mark" aria-hidden="true">VX</div>
          <div class="brand-text">
            <strong>VendoX</strong>
            <span>${isCommittee ? 'Committee console' : 'Vendor portal'}</span>
          </div>
        </div>

        ${isCommittee ? `
        <div class="hud-status-badge hide-sm" style="margin-left:8px;">
          <span class="dot"></span>
          <span>VENDOX CORE: ACTIVE</span>
        </div>` : ''}

        <div class="spacer"></div>
        <button class="btn btn-sm btn-secondary pwa-install-btn" id="shell-install-btn" style="display:${deferredInstallPrompt ? 'inline-flex' : 'none'}; margin-right:8px;">
          📲 Install App
        </button>
        <span class="badge badge-accent hide-sm">${esc(
          isCommittee ? profile.full_name : `${profile.vendor_code} · ${profile.full_name}`)}</span>
        <button class="btn btn-sm btn-outline" id="sign-out">
          ${esc(isCommittee ? 'Sign out' : t('signOut'))}
        </button>
      </header>

      <div class="layout">
        ${isCommittee ? `<nav class="sidenav" id="sidenav" aria-label="Sections">
          ${nav.map((item) => item.group
            ? `<div class="nav-group">${esc(item.group)}</div>`
            : `<a href="#${item.path}" data-nav="${item.path}">
                 <span>${esc(item.label)}</span>
                 ${item.badge ? `<span class="count" data-count="${item.badge}">0</span>` : ''}
               </a>`).join('')}
        </nav>` : ''}

        <main class="content" id="outlet" tabindex="-1">
          <div class="content-narrow"></div>
        </main>
      </div>
    </div>`;

  document.getElementById('sign-out').onclick = logout;
  const shellInstall = document.getElementById('shell-install-btn');
  if (shellInstall) shellInstall.onclick = promptAppInstall;

  const sidenav = document.getElementById('sidenav');
  const toggle = document.getElementById('nav-toggle');
  if (toggle && sidenav) {
    let scrim = null;
    const closeNav = () => {
      sidenav.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      scrim?.remove();
      scrim = null;
    };
    toggle.onclick = () => {
      const open = sidenav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
      if (open) {
        scrim = document.createElement('div');
        scrim.className = 'nav-scrim';
        scrim.onclick = closeNav;
        document.body.appendChild(scrim);
      } else closeNav();
    };
    sidenav.addEventListener('click', (e) => { if (e.target.closest('a')) closeNav(); });
  }

  setOutlet(document.querySelector('#outlet .content-narrow'));
  setNavigateHandler((path) => {
    document.querySelectorAll('[data-nav]').forEach((a) => {
      const active = a.dataset.nav === path
        || (a.dataset.nav !== '/' && path.startsWith(a.dataset.nav));
      if (active) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
  });
}

async function refreshNavCounts() {
  if (!Session.isCommittee) return;
  try {
    const s = await get('/dashboard/summary');
    document.querySelectorAll('[data-count]').forEach((el) => {
      const value = s[el.dataset.count] ?? 0;
      el.textContent = value;
      el.style.display = value ? '' : 'none';
    });
  } catch { /* the badge is a convenience, not a requirement */ }
}

/* ------------------------------------------------------------------ routes */

function registerRoutes(isCommittee) {
  if (isCommittee) {
    route('/', dashboardView);
    route('/scenarios', scenariosView);
    route('/scenarios/new', newScenarioView);
    route('/scenarios/:id', scenarioDetailView);
    route('/objections', objectionsView);
    route('/notices', noticesView);
    route('/vendors', vendorsView);
    route('/zones', zonesView);
    route('/audit', auditView);
    route('/plans/:id', async ({ id }) => {
      const plan = await get(`/plans/${id}`);
      go(`/scenarios/${plan.scenario_id}`);
      return '';
    });
  } else {
    route('/', vendorPortalView);
    route('/notices', vendorPortalView);
  }
}

/* ------------------------------------------------------------------- boot */

function boot() {
  const profile = Session.profile;
  if (!Session.token || !profile) {
    loginScreen();
    return;
  }
  shell(profile);
  registerRoutes(profile.role === 'committee');
  start();
  refreshNavCounts();
  window.addEventListener('hashchange', refreshNavCounts);
}

restoreLang();
setUnauthenticatedHandler(() => loginScreen('Your session has ended. Please sign in again.'));
window.addEventListener('DOMContentLoaded', boot);
