/**
 * Session and resilient API client for VendoX.
 *
 * Includes automatic retry on transient network flickers, comprehensive
 * error handling, and clean session management.
 */

const BASE = '/api';

export const Session = {
  get token() {
    try { return sessionStorage.getItem('sz_token'); } catch { return null; }
  },
  get profile() {
    try { return JSON.parse(sessionStorage.getItem('sz_profile') || 'null'); }
    catch { return null; }
  },
  get role() { return this.profile?.role ?? null; },
  get isCommittee() { return this.role === 'committee'; },
  get isVendor() { return this.role === 'vendor'; },
  save(token, profile) {
    try {
      sessionStorage.setItem('sz_token', token);
      sessionStorage.setItem('sz_profile', JSON.stringify(profile));
    } catch { /* private mode */ }
  },
  clear() {
    try {
      sessionStorage.removeItem('sz_token');
      sessionStorage.removeItem('sz_profile');
    } catch { /* nothing to clear */ }
  },
};

/** Thrown for any non-2xx response, carrying descriptive wording. */
export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

let onUnauthenticated = () => {};
export function setUnauthenticatedHandler(fn) { onUnauthenticated = fn; }

/** Resilient fetch with single automatic retry for transient network drops */
async function resilientFetch(url, options = {}, retries = 1) {
  try {
    const res = await fetch(url, options);
    // If reverse proxy returns 502/504 Bad Gateway, retry once
    if ((res.status === 502 || res.status === 504) && retries > 0) {
      await new Promise((r) => setTimeout(r, 600));
      return resilientFetch(url, options, retries - 1);
    }
    return res;
  } catch (err) {
    if (retries > 0) {
      await new Promise((r) => setTimeout(r, 600));
      return resilientFetch(url, options, retries - 1);
    }
    throw err;
  }
}

export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';
  if (Session.token) headers.Authorization = `Bearer ${Session.token}`;

  let res;
  try {
    res = await resilientFetch(`${BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError('Cannot reach VendoX server. If using a remote link, ensure the server is active, or use http://localhost:8000.', 0);
  }

  if (res.status === 401) {
    Session.clear();
    onUnauthenticated();
    throw new ApiError('Your session has ended. Please sign in again.', 401);
  }

  if (!res.ok) {
    let detail = `Server responded with status ${res.status}.`;
    try {
      const body = await res.json();
      if (typeof body.detail === 'string') detail = body.detail;
      else if (Array.isArray(body.detail) && body.detail[0]?.msg) detail = body.detail[0].msg;
    } catch { /* keep status text */ }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) return null;
  return res.json();
}

export const get = (path) => api(path);
export const post = (path, body) =>
  api(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) });

export async function login(username, password) {
  try {
    const res = await resilientFetch(`${BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });

    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new ApiError(body.detail || 'Sign-in failed. Please verify username and password.', res.status);
    }

    Session.save(body.access_token, body.profile);
    return body.profile;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError('Connection lost. Please make sure the local server is running or refresh the page.', 0);
  }
}

export function logout() {
  Session.clear();
  location.hash = '';
  location.reload();
}
