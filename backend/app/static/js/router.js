/**
 * Hash router.
 *
 * Views are async functions that return HTML and may mount behaviour
 * afterwards. Every view is reachable by URL, so there are no dead ends and a
 * reload keeps you where you were.
 */

import { errorState, loading } from './ui.js';

const routes = [];
let outlet = null;
let onNavigate = () => {};
let currentCleanup = null;
let navigationId = 0;

/** @param {string} pattern e.g. '/scenarios/:id' */
export function route(pattern, view, opts = {}) {
  const names = [];
  const regex = new RegExp(
    '^' + pattern.replace(/:([A-Za-z_]+)/g, (_, name) => {
      names.push(name);
      return '([^/]+)';
    }) + '$',
  );
  routes.push({ regex, names, view, ...opts });
}

export function setOutlet(el) { outlet = el; }
export function setNavigateHandler(fn) { onNavigate = fn; }

export function currentPath() {
  const raw = location.hash.replace(/^#/, '');
  return raw === '' ? '/' : raw;
}

export function go(path) {
  location.hash = path;
}

function match(path) {
  for (const r of routes) {
    const m = path.match(r.regex);
    if (m) {
      const params = {};
      r.names.forEach((name, i) => { params[name] = decodeURIComponent(m[i + 1]); });
      return { ...r, params };
    }
  }
  return null;
}

export async function render() {
  if (!outlet) return;
  const id = ++navigationId;
  const path = currentPath();
  const found = match(path);

  currentCleanup?.();
  currentCleanup = null;
  onNavigate(path);

  if (!found) {
    outlet.innerHTML = errorState({ message: `No page exists at ${path}.` });
    return;
  }

  outlet.innerHTML = loading();
  try {
    const result = await found.view(found.params, outlet);
    // A later navigation owns the outlet, including its mount and cleanup.
    if (id !== navigationId) return;
    if (typeof result === 'string') outlet.innerHTML = result;
    else if (result && typeof result === 'object') {
      outlet.innerHTML = result.html ?? '';
      currentCleanup = result.mount?.(outlet) ?? null;
    }
    outlet.scrollTop = 0;
    window.scrollTo({ top: 0 });
  } catch (err) {
    if (id !== navigationId) return;
    outlet.innerHTML = errorState(err, 'onclick="location.reload()"');
  }
}

export function start() {
  window.addEventListener('hashchange', render);
  render();
}
