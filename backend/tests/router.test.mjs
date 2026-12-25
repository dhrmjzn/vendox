// Run with node --test tests/router.test.mjs on Node 22.7+.
import test from 'node:test';
import assert from 'node:assert/strict';
import { route, render, setOutlet } from '../app/static/js/router.js';

test('late views cannot overwrite a newer page or steal its cleanup', async () => {
  globalThis.location = { hash: '' };
  globalThis.window = { scrollTo() {} };
  const outlet = {};
  setOutlet(outlet);
  let finish;
  let mounts = 0;
  let cleanups = 0;
  route('/slow', () => new Promise((resolve, reject) => {
    finish = { resolve, reject };
  }));
  route('/fast', () => ({
    html: 'current',
    mount: () => () => { cleanups++; },
  }));
  for (const failed of [false, true]) {
    location.hash = '#/slow';
    const stale = render();
    location.hash = '#/fast';
    await render();
    if (failed) finish.reject(new Error('old request'));
    else finish.resolve({ html: 'obsolete', mount: () => { mounts++; } });
    await stale;
    assert.equal(outlet.innerHTML, 'current');
    assert.equal(mounts, 0);
    location.hash = '#/missing';
    await render();
  }
  assert.equal(cleanups, 2);
});
