/**
 * The committee's reference and review screens: vendors, zones, objections,
 * notices and the audit trail.
 *
 * Objections is the one that does work rather than reporting: accepting an
 * objection turns it into a hard constraint and offers the re-optimise action
 * straight away, so the feedback loop is completed on the page where the
 * decision is made.
 */

import { get, post } from '../api.js';
import { ZoneMap, mapLegend } from '../map.js';
import {
  badge, empty, esc, fmt, modal, pageHead, statusBadge, toast, withBusy,
} from '../ui.js';

/* ---------------------------------------------------------------- vendors */

export async function vendorsView() {
  const [vendors, zones] = await Promise.all([get('/vendors'), get('/zones/occupancy')]);
  const zoneName = new Map(zones.map((z) => [z.id, `${z.code} ${z.name}`]));

  return pageHead({
    title: 'Vendor register',
    subtitle: `${vendors.length} registered traders. Synthetic prototype records.`,
  }) + `
    <div class="table-wrap hide-sm">
      <table>
        <thead><tr><th>Code</th><th>Name</th><th>Trade</th><th>Current zone</th>
          <th class="num">Will travel</th><th>Requires</th></tr></thead>
        <tbody>
          ${vendors.map((v) => `
            <tr>
              <td class="mono">${esc(v.vendor_code)}</td>
              <td>${esc(v.full_name)}</td>
              <td>${esc(fmt.category(v.category))}</td>
              <td class="small">${esc(zoneName.get(v.current_zone_id) || v.current_zone_id)}</td>
              <td class="num">${fmt.metres(v.max_relocation_dist_m)}</td>
              <td>${[v.requires_electricity && 'power', v.requires_water && 'water']
                  .filter(Boolean).map((x) => badge(x)).join(' ') || '<span class="tiny muted">—</span>'}</td>
            </tr>`).join('')}
        </tbody>
      </table>
    </div>
    <div class="card-list only-sm">
      ${vendors.map((v) => `
        <div class="card-row">
          <div class="row-top"><strong>${esc(v.vendor_code)} ${esc(v.full_name)}</strong>
            ${badge(fmt.category(v.category))}</div>
          <dl>
            <dt>Zone</dt><dd>${esc(zoneName.get(v.current_zone_id) || '—')}</dd>
            <dt>Will travel</dt><dd>${fmt.metres(v.max_relocation_dist_m)}</dd>
          </dl>
        </div>`).join('')}
    </div>`;
}

/* ------------------------------------------------------------------ zones */

export async function zonesView() {
  const zones = await get('/zones/occupancy');

  const html = pageHead({
    title: 'Zones and capacity',
    subtitle: 'Free pitches are the only slots the optimiser can allocate into.',
  }) + `
    <div class="card">
      <div id="zones-map" class="map-frame"></div>
      ${mapLegend(['candidate', 'full'])}
    </div>
    <div class="grid grid-2" style="margin-top:14px">
      ${zones.map((z) => `
        <div class="card">
          <div class="between">
            <div><h3>${esc(z.code)} · ${esc(z.name)}</h3>
              <div class="tiny muted">${Object.entries(z.amenities || {})
                .filter(([, v]) => v).map(([k]) => k).join(' · ') || 'no listed amenities'}</div></div>
            ${badge(`${z.available_capacity} free`, z.available_capacity === 0 ? 'danger'
              : z.available_capacity < 5 ? 'warn' : 'ok')}
          </div>
          <div style="margin:12px 0 6px">
            <div class="meter ${z.utilisation_pct >= 100 ? 'is-danger' : z.utilisation_pct >= 85 ? 'is-warn' : ''}">
              <i style="width:${Math.min(100, z.utilisation_pct)}%"></i></div>
          </div>
          <div class="between tiny muted">
            <span>${z.occupied_slots} of ${z.total_capacity} pitches taken</span>
            <span>${fmt.pct(z.utilisation_pct)}</span>
          </div>
        </div>`).join('')}
    </div>`;

  return {
    html,
    mount() {
      const map = new ZoneMap('zones-map');
      map.render({ zones, candidateZoneIds: zones.map((z) => z.id) });
      return () => map.destroy();
    },
  };
}

/* -------------------------------------------------------------- objections */

export async function objectionsView() {
  const [objections, vendors, plans] = await Promise.all([
    get('/objections'), get('/vendors'), get('/plans'),
  ]);
  const vendorById = new Map(vendors.map((v) => [v.id, v]));

  if (!objections.length) {
    return pageHead({
      title: 'Vendor objections',
      subtitle: 'Traders can contest a proposed pitch. Accepted objections become planning constraints.',
    }) + empty({
      glyph: '◇',
      title: 'No objections yet',
      body: 'Once a plan is shared, traders who cannot work with their proposed pitch can say so here.',
    });
  }

  const pending = objections.filter((o) => o.status === 'pending');
  const settled = objections.filter((o) => o.status !== 'pending');

  const html = pageHead({
    title: 'Vendor objections',
    subtitle: `${pending.length} awaiting review, ${settled.length} settled.`,
  }) + `
    <div class="stack">
      ${pending.length ? `
        <div class="card">
          <div class="card-head"><h2>Awaiting your review</h2>${badge(`${pending.length}`, 'warn')}</div>
          <div class="stack-sm">${pending.map((o) => objectionCard(o, vendorById, true)).join('')}</div>
        </div>` : ''}

      ${settled.length ? `
        <div class="card">
          <div class="card-head"><h2>Settled</h2></div>
          <div class="stack-sm">${settled.map((o) => objectionCard(o, vendorById, false)).join('')}</div>
        </div>` : ''}

      <div id="reopt-out"></div>
    </div>`;

  return {
    html,
    mount(root) {
      root.addEventListener('click', async (event) => {
        const btn = event.target.closest('[data-review]');
        if (btn) {
          const decision = btn.dataset.decision;
          const note = await askForNote(decision);
          if (note === null) return;
          await withBusy(btn, 'Saving…', async () => {
            await post(`/objections/${btn.dataset.review}/review`, {
              status: decision, committee_response: note,
            });
            toast(`Objection ${decision}.`, 'ok');
            if (decision === 'accepted') {
              root.querySelector('#reopt-out').innerHTML = reoptimisePrompt(btn.dataset.scenario);
            } else {
              location.reload();
            }
          });
          return;
        }

        const reopt = event.target.closest('[data-reoptimise]');
        if (reopt) {
          const scenarioId = reopt.dataset.reoptimise;
          await withBusy(reopt, 'Re-optimising…', async () => {
            const before = plans.filter((p) => p.scenario_id === scenarioId)
              .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];
            const after = await post(`/objections/scenarios/${scenarioId}/reoptimize`);
            if (before) {
              const diff = await get(`/plans/${before.id}/diff/${after.id}`);
              root.querySelector('#reopt-out').innerHTML = reoptimiseResult(diff, scenarioId);
            } else {
              toast('New plan generated.', 'ok');
            }
          });
        }
      });
    },
  };
}

function objectionCard(o, vendorById, actionable) {
  const vendor = vendorById.get(o.vendor_id);
  return `
    <div class="card" style="padding:13px">
      <div class="between">
        <div>
          <strong>${esc(vendor?.vendor_code || '—')} ${esc(vendor?.full_name || 'Vendor')}</strong>
          <div class="tiny muted">${esc(fmt.when(o.created_at))}</div>
        </div>
        ${statusBadge(o.status)}
      </div>
      <div style="margin:8px 0">
        ${badge(fmt.action(o.reason_category), 'warn')}
        ${o.comments ? `<p class="small" style="margin:7px 0 0">“${esc(o.comments)}”</p>` : ''}
      </div>
      ${o.committee_response ? `<div class="alert alert-info" style="padding:8px 11px">
        <span class="small"><strong>Committee response:</strong> ${esc(o.committee_response)}</span></div>` : ''}
      ${actionable ? `
        <div class="row" style="margin-top:8px">
          <button class="btn btn-sm btn-primary" data-review="${esc(o.id)}" data-decision="accepted"
            data-scenario="${esc(o.scenario_id || '')}">Accept</button>
          <button class="btn btn-sm btn-outline" data-review="${esc(o.id)}" data-decision="rejected">Reject</button>
        </div>` : ''}
    </div>`;
}

async function askForNote(decision) {
  return modal({
    title: decision === 'accepted' ? 'Accept this objection' : 'Reject this objection',
    body: `
      <p class="small muted">${decision === 'accepted'
        ? 'Accepting excludes the objected zone for this trader and lets you re-run the optimiser.'
        : 'The trader will see your reason, so please be specific.'}</p>
      <div class="field">
        <label for="obj-note">Response to the vendor</label>
        <textarea id="obj-note" class="textarea" placeholder="${decision === 'accepted'
          ? 'Distance concern verified against the survey; re-allocating closer.'
          : 'The proposed pitch is within the agreed distance and meets your trade requirements.'}"></textarea>
      </div>`,
    footer: `<button class="btn btn-outline" data-close>Cancel</button>
             <button class="btn btn-primary" data-confirm>Save decision</button>`,
    onMount(scrim, close) {
      scrim.querySelector('[data-confirm]').onclick = () =>
        close(scrim.querySelector('#obj-note').value.trim() || 'Reviewed by the committee.');
    },
  });
}

function reoptimisePrompt(scenarioId) {
  if (!scenarioId) {
    return `<div class="alert alert-ok"><strong>Objection accepted.</strong>
      <span class="small">Open the scenario to re-run the optimiser with this constraint applied.</span></div>`;
  }
  return `
    <div class="card">
      <div class="card-head"><h2>Re-plan with this objection applied</h2></div>
      <p class="card-sub">The objected zone is now excluded for that trader. Re-running the
        optimiser produces a fresh plan you can compare against the current one.</p>
      <button class="btn btn-primary btn-lg" data-reoptimise="${esc(scenarioId)}">Re-run the optimiser</button>
    </div>`;
}

function reoptimiseResult(diff, scenarioId) {
  const arrow = (n) => (n > 0 ? `+${fmt.metres(n)}` : n < 0 ? `−${fmt.metres(Math.abs(n))}` : 'no change');
  return `
    <div class="card">
      <div class="card-head"><h2>Before and after</h2>${badge('re-optimised', 'accent')}</div>
      <div class="alert alert-info"><strong>${esc(diff.narrative)}</strong></div>
      <div class="grid grid-kpi" style="margin-top:12px">
        <div class="kpi"><div class="label">Vendors moved</div><div class="value">${diff.moved.length}</div>
          <div class="foot">${diff.unchanged_count} unchanged</div></div>
        <div class="kpi"><div class="label">Total displacement</div><div class="value">${arrow(diff.total_displacement_delta_m)}</div></div>
        <div class="kpi"><div class="label">Worst single move</div><div class="value">${arrow(diff.max_displacement_delta_m)}</div></div>
        <div class="kpi"><div class="label">Preferences met</div><div class="value">${diff.preference_delta_pct > 0 ? '+' : ''}${diff.preference_delta_pct}%</div></div>
      </div>
      ${diff.moved.length ? `
        <div class="table-wrap" style="margin-top:12px">
          <table>
            <thead><tr><th>Vendor</th><th>From</th><th>To</th><th class="num">Before</th><th class="num">After</th></tr></thead>
            <tbody>${diff.moved.map((m) => `
              <tr><td><span class="mono">${esc(m.vendor_code)}</span> ${esc(m.vendor_name)}</td>
                <td>${badge(m.from_zone || '—')}</td><td>${badge(m.to_zone || '—', 'accent')}</td>
                <td class="num">${fmt.metres(m.distance_before_m)}</td>
                <td class="num">${fmt.metres(m.distance_after_m)}</td></tr>`).join('')}
            </tbody>
          </table>
        </div>` : ''}
      <div class="divider"></div>
      <a class="btn btn-primary" href="#/scenarios/${esc(scenarioId)}">Review and approve in the scenario</a>
    </div>`;
}

/* ---------------------------------------------------------------- notices */

export async function noticesView() {
  const [notices, vendors] = await Promise.all([get('/notices'), get('/vendors')]);
  const vendorById = new Map(vendors.map((v) => [v.id, v]));

  if (!notices.length) {
    return pageHead({ title: 'Notices', subtitle: 'Issued when a plan is approved.' })
      + empty({
        glyph: '◇', title: 'No notices issued',
        body: 'Approving a plan generates a bilingual notice for every affected trader.',
      });
  }

  return pageHead({
    title: 'Notices',
    subtitle: `${notices.length} issued. Each trader sees only their own.`,
  }) + `<div class="grid grid-2">
    ${notices.map((n) => {
      const v = vendorById.get(n.vendor_id);
      return `
        <div class="card">
          <div class="between">
            <span class="mono tiny">${esc(n.notice_code)}</span>
            <span class="tiny muted">${esc(fmt.when(n.issued_at))}</span>
          </div>
          <h3 style="margin-top:8px">${esc(n.title_en)}</h3>
          <div class="tiny muted">${esc(v?.vendor_code || '')} ${esc(v?.full_name || '')}</div>
          <div class="divider"></div>
          <p class="small">${esc(n.content_en)}</p>
          <p class="small ta" lang="ta">${esc(n.content_ta)}</p>
          <div class="alert" style="padding:7px 10px;margin-top:6px">
            <span class="tiny muted">Prototype record. Not a legally binding order.</span>
          </div>
        </div>`;
    }).join('')}
  </div>`;
}

/* ------------------------------------------------------------------ audit */

export async function auditView() {
  const entries = await get('/audit');

  if (!entries.length) {
    return pageHead({ title: 'Audit trail' })
      + empty({ glyph: '◇', title: 'Nothing recorded yet', body: 'Actions appear here as they happen.' });
  }

  return pageHead({
    title: 'Audit trail',
    subtitle: 'Who did what, when, and to which record. Newest first.',
  }) + `
    <div class="card">
      <div class="timeline">
        ${entries.map((e, i) => `
          <div class="tl-item">
            <div class="tl-rail">
              <span class="tl-dot"></span>
              ${i < entries.length - 1 ? '<span class="tl-line"></span>' : ''}
            </div>
            <div class="tl-body">
              <div class="when">${esc(fmt.when(e.created_at))}</div>
              <div class="what">${esc(fmt.action(e.action))}</div>
              <div class="who">${esc(e.entity_type)} · ${esc(e.entity_id.slice(0, 8))}…
                · by ${esc(e.performed_by || 'system')}</div>
              ${Object.keys(e.payload || {}).length
                ? `<div class="payload">${esc(JSON.stringify(e.payload))}</div>` : ''}
            </div>
          </div>`).join('')}
      </div>
    </div>`;
}
