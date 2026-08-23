/**
 * Committee dashboard.
 *
 * Built to answer "what needs my attention right now?" before it shows any
 * totals. Every figure comes from /api/dashboard/summary, which derives it from
 * repository state at request time — nothing on this page is written by hand.
 */

import { get, post } from '../api.js';
import { ZoneMap, mapLegend } from '../map.js';
import { badge, esc, fmt, kpi, modal, pageHead, toast, withBusy } from '../ui.js';

const SEVERITY_TONE = { critical: 'danger', warning: 'warn', info: 'info' };

function attentionPanel(items) {
  if (!items.length) {
    return `
      <div class="card">
        <div class="card-head"><h2>Nothing needs attention</h2></div>
        <p class="muted small">No infeasible plans, no objections waiting, and every
        active scenario has a published plan.</p>
      </div>`;
  }

  const order = { critical: 0, warning: 1, info: 2 };
  const sorted = [...items].sort((a, b) => order[a.severity] - order[b.severity]);

  return `
    <div class="card">
      <div class="card-head">
        <h2>Needs your attention</h2>
        ${badge(`${sorted.length}`, SEVERITY_TONE[sorted[0].severity])}
      </div>
      <div class="stack-sm">
        ${sorted.map((item) => `
          <a class="alert alert-${SEVERITY_TONE[item.severity]}"
             href="${esc(item.route)}"
             style="display:block;text-decoration:none">
            <strong>${esc(item.label)}</strong>
            <span class="small">${esc(item.detail)}</span>
          </a>`).join('')}
      </div>
    </div>`;
}

function occupancyTable(zones) {
  return `
    <div class="card">
      <div class="card-head"><h2>Zone capacity</h2></div>
      <p class="card-sub">Free pitches are what the optimiser can actually allocate into.</p>
      <div class="table-wrap hide-sm">
        <table>
          <thead>
            <tr><th>Zone</th><th class="num">Free</th><th class="num">Capacity</th>
                <th style="width:120px">Occupied</th><th class="num">Trading now</th></tr>
          </thead>
          <tbody>
            ${zones.map((z) => `
              <tr>
                <td><strong>${esc(z.code)}</strong> <span class="muted">${esc(z.name)}</span></td>
                <td class="num">${z.available_capacity}</td>
                <td class="num">${z.total_capacity}</td>
                <td>
                  <div class="row" style="gap:7px;flex-wrap:nowrap">
                    <div style="flex:1">${meterFor(z)}</div>
                    <span class="tiny muted nowrap">${fmt.pct(z.utilisation_pct)}</span>
                  </div>
                </td>
                <td class="num">${z.current_vendor_count}</td>
              </tr>`).join('')}
          </tbody>
        </table>
      </div>
      <div class="card-list only-sm">
        ${zones.map((z) => `
          <div class="card-row">
            <div class="row-top">
              <div><strong>${esc(z.code)}</strong><div class="tiny muted">${esc(z.name)}</div></div>
              ${badge(`${z.available_capacity} free`, z.available_capacity === 0 ? 'danger' : 'ok')}
            </div>
            ${meterFor(z)}
            <dl>
              <dt>Capacity</dt><dd>${z.total_capacity}</dd>
              <dt>Trading now</dt><dd>${z.current_vendor_count}</dd>
            </dl>
          </div>`).join('')}
      </div>
    </div>`;
}

function meterFor(zone) {
  const pct = zone.utilisation_pct;
  const tone = pct >= 100 ? 'is-danger' : pct >= 85 ? 'is-warn' : '';
  return `<div class="meter ${tone}"><i style="width:${Math.min(100, pct)}%"></i></div>`;
}

function activityPanel(events) {
  if (!events.length) {
    return `<div class="card"><div class="card-head"><h2>Recent activity</h2></div>
            <p class="muted small">Nothing has happened yet.</p></div>`;
  }
  return `
    <div class="card">
      <div class="card-head"><h2>Recent activity</h2>
        <a class="btn btn-sm btn-outline" href="#/audit">Full audit trail</a></div>
      <div class="timeline">
        ${events.map((e, i) => `
          <div class="tl-item">
            <div class="tl-rail">
              <span class="tl-dot"></span>
              ${i < events.length - 1 ? '<span class="tl-line"></span>' : ''}
            </div>
            <div class="tl-body">
              <div class="when">${esc(fmt.when(e.created_at))}</div>
              <div class="what">${esc(fmt.action(e.action))}</div>
              <div class="who">${esc(e.entity_type)} · ${esc(e.performed_by || 'system')}</div>
            </div>
          </div>`).join('')}
      </div>
    </div>`;
}

export async function dashboardView() {
  const s = await get('/dashboard/summary');

  const html = `
    ${pageHead({
      title: 'Committee dashboard',
      subtitle: 'Live figures from the planning database. Synthetic prototype data.',
      actions: `<button class="btn btn-outline" id="reset-demo">Reset demo data</button>
        <a class="btn btn-primary" href="#/scenarios/new">New scenario</a>`,
    })}

    <div class="stack">
      ${attentionPanel(s.needs_attention)}

      <div class="grid grid-kpi">
        ${kpi({ label: 'Registered vendors', value: fmt.int(s.active_vendors), foot: `${s.affected_vendors} affected by open scenarios` })}
        ${kpi({ label: 'Free pitches', value: fmt.int(s.available_slots), foot: `of ${fmt.int(s.total_capacity)} total capacity`, tone: s.available_slots < s.affected_vendors ? 'danger' : '' })}
        ${kpi({ label: 'Open scenarios', value: fmt.int(s.active_scenarios), foot: `${s.approved_scenarios} approved` })}
        ${kpi({ label: 'Plans generated', value: fmt.int(s.plans_generated), foot: `${s.proposed_plans} shared, ${s.approved_plans} approved` })}
        ${kpi({ label: 'Objections waiting', value: fmt.int(s.pending_objections), foot: `${s.resolved_objections} resolved`, tone: s.pending_objections ? 'warn' : '' })}
        ${kpi({ label: 'Unresolved vendors', value: fmt.int(s.unresolved_assignments), foot: 'in shared or approved plans', tone: s.unresolved_assignments ? 'danger' : 'ok' })}
        ${kpi({ label: 'Vendors accepted', value: fmt.int(s.acceptances), foot: `${s.notices_issued} notices issued` })}
      </div>

      <div class="card">
        <div class="card-head"><h2>Vending zones</h2>
          <a class="btn btn-sm btn-outline" href="#/zones">Zone detail</a></div>
        <div id="dash-map" class="map-frame short"></div>
        ${mapLegend(['candidate', 'full'])}
      </div>

      <div class="grid grid-2">
        ${occupancyTable(s.zone_occupancy)}
        ${activityPanel(s.recent_activity)}
      </div>
    </div>`;

  return {
    html,
    mount(root) {
      const map = new ZoneMap('dash-map');
      map.render({ zones: s.zone_occupancy, candidateZoneIds: s.zone_occupancy.map((z) => z.id) });

      root.querySelector('#reset-demo')?.addEventListener('click', async (e) => {
        const ok = await modal({
          title: 'Reset the prototype?',
          body: '<p>This clears every scenario, plan, objection and notice, and restores '
            + 'the seeded synthetic records. Useful before a rehearsal.</p>',
          footer: '<button class="btn btn-outline" data-close>Cancel</button>'
            + '<button class="btn btn-danger" data-confirm>Reset</button>',
          onMount(scrim, close) {
            scrim.querySelector('[data-confirm]').onclick = () => close(true);
          },
        });
        if (ok !== true) return;
        await withBusy(e.currentTarget, 'Resetting…', async () => {
          await post('/admin/reset-demo');
          toast('Demo data restored.', 'ok');
          setTimeout(() => location.reload(), 600);
        });
      });

      return () => map.destroy();
    },
  };
}
