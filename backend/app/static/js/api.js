/**
 * Session and API client.
 *
 * Every network call the app makes goes through `api()`. The token is attached
 * in exactly one place, an expired session is handled in exactly one place, and
 * the backend's error message is surfaced rather than a generic failure. No
 * view talks to `fetch` directly.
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
    } catch { /* private mode: the session simply will not persist a reload */ }
  },
  clear() {
    try {
      sessionStorage.removeItem('sz_token');
      sessionStorage.removeItem('sz_profile');
    } catch { /* nothing to clear */ }
  },
};

/** Thrown for any non-2xx response, carrying the backend's own wording. */
export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

let onUnauthenticated = () => {};
export function setUnauthenticatedHandler(fn) { onUnauthenticated = fn; }

export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !headers['Content-Type']) headers['Content-Type'] = 'application/json';
  if (Session.token) headers.Authorization = `Bearer ${Session.token}`;

  let res;
  try {
    res = await fetch(`${BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError('Could not reach the server. Check your connection and try again.', 0);
  }

  if (res.status === 401) {
    Session.clear();
    onUnauthenticated();
    throw new ApiError('Your session has ended. Please sign in again.', 401);
  }

  if (!res.ok) {
    let detail = `Something went wrong (${res.status}).`;
    try {
      const body = await res.json();
      if (typeof body.detail === 'string') detail = body.detail;
      else if (Array.isArray(body.detail) && body.detail[0]?.msg) detail = body.detail[0].msg;
    } catch { /* keep the generic message */ }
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
    const res = await fetch(`${BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new ApiError(body.detail || 'Sign-in failed. Check your credentials.', res.status);
    Session.save(body.access_token, body.profile);
    return body.profile;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    throw new ApiError('Server connection error. Please retry or open http://localhost:8000.', 0);
  }
}

export function logout() {
  Session.clear();
  location.hash = '';
  location.reload();
}
