/**
 * Shared rendering helpers.
 *
 * Small and boring on purpose: escaping, formatting, the four page states, and
 * the two overlays. Views compose these rather than hand-rolling markup, which
 * is what keeps loading/empty/error handling consistent across the app.
 */

/** Escape anything that came from data before it reaches innerHTML. */
export function esc(value) {
  if (value === null || value === undefined) return '';
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export const fmt = {
  metres(m) {
    if (m === null || m === undefined) return '—';
    const n = Number(m);
    return n >= 1000 ? `${(n / 1000).toFixed(2)} km` : `${Math.round(n)} m`;
  },
  int(n) { return Number(n ?? 0).toLocaleString(); },
  pct(n) { return `${Number(n ?? 0).toFixed(0)}%`; },
  gini(n) { return Number(n ?? 0).toFixed(3); },
  when(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return '—';
    return d.toLocaleString(undefined, {
      day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit',
    });
  },
  category(key) {
    return String(key || '').replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
  },
  action(key) {
    return String(key || '').replace(/_/g, ' ').toLowerCase()
      .replace(/\b\w/g, (c) => c.toUpperCase());
  },
};

/* ---------------------------------------------------------------- states */

export function loading(message = 'Loading…') {
  return `
    <div class="stack" aria-busy="true" aria-live="polite">
      <div class="skeleton" style="height:64px"></div>
      <div class="skeleton" style="height:150px"></div>
      <div class="skeleton" style="height:110px"></div>
      <p class="sr-only">${esc(message)}</p>
    </div>`;
}

export function empty({ glyph = '—', title, body, action = '' }) {
  return `
    <div class="card">
      <div class="state">
        <div class="glyph" aria-hidden="true">${esc(glyph)}</div>
        <h3>${esc(title)}</h3>
        <p>${esc(body)}</p>
        ${action}
      </div>
    </div>`;
}

export function errorState(err, retryAttr = '') {
  const forbidden = err?.status === 403;
  return `
    <div class="card">
      <div class="state">
        <div class="glyph" aria-hidden="true">!</div>
        <h3>${forbidden ? 'You do not have access to this' : 'That did not load'}</h3>
        <p>${esc(err?.message || 'Please try again.')}</p>
        ${retryAttr ? `<button class="btn btn-outline" ${retryAttr}>Try again</button>` : ''}
      </div>
    </div>`;
}

/* ---------------------------------------------------------------- pieces */

export function badge(text, tone = '') {
  return `<span class="badge ${tone ? `badge-${tone}` : ''}">${esc(text)}</span>`;
}

const STATUS_TONE = {
  draft: '', extracted: 'info', planned: 'info', proposed: 'accent',
  approved: 'ok', superseded: '', pending: 'warn', accepted: 'ok', rejected: 'danger',
};
export function statusBadge(status) {
  return badge(fmt.action(status), STATUS_TONE[status] ?? '');
}

export function meter(used, total) {
  const pct = total > 0 ? Math.min(100, (used / total) * 100) : 0;
  const tone = pct >= 100 ? 'is-danger' : pct >= 85 ? 'is-warn' : '';
  return `<div class="meter ${tone}"><i style="width:${pct.toFixed(1)}%"></i></div>`;
}

export function kpi({ label, value, foot = '', tone = '' }) {
  return `
    <div class="kpi ${tone ? `is-${tone}` : ''}">
      <div class="label">${esc(label)}</div>
      <div class="value">${esc(value)}</div>
      ${foot ? `<div class="foot">${esc(foot)}</div>` : ''}
    </div>`;
}

export function pageHead({ title, subtitle = '', actions = '' }) {
  return `
    <div class="page-head">
      <div class="titles">
        <h1>${esc(title)}</h1>
        ${subtitle ? `<p>${esc(subtitle)}</p>` : ''}
      </div>
      ${actions ? `<div class="actions">${actions}</div>` : ''}
    </div>`;
}

/* ---------------------------------------------------------------- overlays */

export function toast(message, tone = '') {
  let stack = document.querySelector('.toast-stack');
  if (!stack) {
    stack = document.createElement('div');
    stack.className = 'toast-stack';
    stack.setAttribute('role', 'status');
    stack.setAttribute('aria-live', 'polite');
    document.body.appendChild(stack);
  }
  const el = document.createElement('div');
  el.className = `toast ${tone}`;
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 5200);
}

let closeActiveModal = null;

/**
 * Show a modal. Resolves with the value passed to `close(value)`, or null if
 * dismissed. Focus moves in, Escape and the scrim dismiss, focus returns.
 */
export function modal({ title, body, footer = '', onMount }) {
  return new Promise((resolve) => {
    const previouslyFocused = document.activeElement;
    const scrim = document.createElement('div');
    scrim.className = 'modal-scrim';
    scrim.innerHTML = `
      <div class="modal" role="dialog" aria-modal="true" aria-label="${esc(title)}">
        <div class="modal-head">
          <h2>${esc(title)}</h2>
          <button class="btn btn-sm btn-outline" data-close aria-label="Close">✕</button>
        </div>
        <div class="modal-body">${body}</div>
        ${footer ? `<div class="modal-foot">${footer}</div>` : ''}
      </div>`;

    const close = (value = null) => {
      document.removeEventListener('keydown', onKey);
      scrim.remove();
      closeActiveModal = null;
      if (previouslyFocused?.focus) previouslyFocused.focus();
      resolve(value);
    };
    const onKey = (e) => { if (e.key === 'Escape') close(null); };

    scrim.addEventListener('click', (e) => {
      if (e.target === scrim || e.target.hasAttribute('data-close')) close(null);
    });
    document.addEventListener('keydown', onKey);
    document.body.appendChild(scrim);
    closeActiveModal = close;

    const focusable = scrim.querySelector('input, select, textarea, button:not([data-close])');
    (focusable || scrim.querySelector('[data-close]'))?.focus();

    onMount?.(scrim, close);
  });
}

export function closeModal(value = null) { closeActiveModal?.(value); }

/** Run an async action with a button spinner and standard error reporting. */
export async function withBusy(button, label, fn) {
  if (!button) return fn();
  const original = button.innerHTML;
  button.disabled = true;
  button.innerHTML = esc(label);
  try {
    return await fn();
  } catch (err) {
    toast(err.message || 'That did not work.', 'err');
    throw err;
  } finally {
    button.disabled = false;
    button.innerHTML = original;
  }
}
