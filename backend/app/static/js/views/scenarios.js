/**
 * Scenario list and the creation wizard.
 *
 * The wizard exists to make one boundary visible: what the AI extracted is a
 * draft, shown separately and editable, and nothing is planned until a person
 * confirms it. That confirmation step is the product, not a formality.
 */

import { get, post } from '../api.js';
import { go } from '../router.js';
import { badge, empty, esc, fmt, pageHead, statusBadge, toast, withBusy } from '../ui.js';

const SAMPLE = 'Emergency road construction on Commercial Road requires closing Zone Z-01 '
  + 'for 14 days from next Monday. All fruit, food and flower traders there need temporary pitches.';

export async function scenariosView() {
  const [scenarios, plans] = await Promise.all([get('/scenarios'), get('/plans')]);
  const planCount = new Map();
  plans.forEach((p) => planCount.set(p.scenario_id, (planCount.get(p.scenario_id) || 0) + 1));

  if (!scenarios.length) {
    return pageHead({
      title: 'Scenarios',
      subtitle: 'A scenario describes a disruption that displaces traders.',
      actions: '<a class="btn btn-primary" href="#/scenarios/new">New scenario</a>',
    }) + empty({
      glyph: '◇',
      title: 'No scenarios yet',
      body: 'Describe a road closure, festival or flood in plain language and the system will turn it into a planning problem.',
      action: '<a class="btn btn-primary" href="#/scenarios/new">Create the first scenario</a>',
    });
  }

  const rows = [...scenarios].reverse();

  return pageHead({
    title: 'Scenarios',
    subtitle: `${rows.length} scenario${rows.length === 1 ? '' : 's'} on record.`,
    actions: '<a class="btn btn-primary" href="#/scenarios/new">New scenario</a>',
  }) + `
    <div class="table-wrap hide-sm">
      <table>
        <thead><tr>
          <th>Scenario</th><th>Status</th><th>Affected zones</th>
          <th class="num">Days</th><th class="num">Plans</th><th>Created</th><th></th>
        </tr></thead>
        <tbody>
          ${rows.map((s) => `
            <tr>
              <td><strong>${esc(s.title)}</strong>
                <div class="tiny muted">${esc((s.raw_description || '').slice(0, 90))}${s.raw_description?.length > 90 ? '…' : ''}</div></td>
              <td>${statusBadge(s.status)}</td>
              <td>${(s.extracted_constraints?.affected_zones || []).map((z) => badge(z, 'accent')).join(' ') || '—'}</td>
              <td class="num">${s.extracted_constraints?.closure_duration_days ?? '—'}</td>
              <td class="num">${planCount.get(s.id) || 0}</td>
              <td class="tiny muted nowrap">${esc(fmt.when(s.created_at))}</td>
              <td><a class="btn btn-sm btn-outline" href="#/scenarios/${esc(s.id)}">Open</a></td>
            </tr>`).join('')}
        </tbody>
      </table>
    </div>

    <div class="card-list only-sm">
      ${rows.map((s) => `
        <a class="card-row" href="#/scenarios/${esc(s.id)}" style="text-decoration:none;color:inherit;display:block">
          <div class="row-top">
            <strong>${esc(s.title)}</strong>${statusBadge(s.status)}
          </div>
          <dl>
            <dt>Zones</dt><dd>${(s.extracted_constraints?.affected_zones || []).join(', ') || '—'}</dd>
            <dt>Duration</dt><dd>${s.extracted_constraints?.closure_duration_days ?? '—'} days</dd>
            <dt>Plans</dt><dd>${planCount.get(s.id) || 0}</dd>
          </dl>
        </a>`).join('')}
    </div>`;
}

/* ------------------------------------------------------------------ wizard */

export async function newScenarioView() {
  const zones = await get('/zones/occupancy');

  const html = `
    ${pageHead({
      title: 'New scenario',
      subtitle: 'Describe the disruption in your own words. You will review what the system extracts before anything is planned.',
      actions: '<a class="btn btn-outline" href="#/scenarios">Cancel</a>',
    })}

    <div class="grid grid-2">
      <div class="card">
        <div class="card-head"><h2>1 · Describe what is happening</h2></div>
        <div class="field">
          <label for="sc-text">Scenario description</label>
          <textarea id="sc-text" class="textarea"
            placeholder="For example: Emergency road work will close the Commercial Road market for two weeks from Monday."></textarea>
          <div class="hint">Plain language is fine. Mention the place, how long, and why.</div>
        </div>
        <div class="row">
          <button class="btn btn-primary" id="sc-extract">Extract details</button>
          <button class="btn btn-outline" id="sc-sample">Use an example</button>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h2>2 · Check what was understood</h2></div>
        <div id="sc-extracted">
          <div class="state">
            <div class="glyph" aria-hidden="true">◇</div>
            <p>Nothing extracted yet. Write a description and choose <strong>Extract details</strong>.</p>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head"><h2>Zones on file</h2></div>
      <p class="card-sub">Naming one of these in your description helps the system identify the affected area.</p>
      <div class="row">
        ${zones.map((z) => `<span class="chip"><strong>${esc(z.code)}</strong> ${esc(z.name)}
          <span class="tiny muted">${z.available_capacity} free</span></span>`).join('')}
      </div>
    </div>`;

  return {
    html,
    mount(root) {
      const text = root.querySelector('#sc-text');
      const panel = root.querySelector('#sc-extracted');

      root.querySelector('#sc-sample').onclick = () => { text.value = SAMPLE; text.focus(); };

      root.querySelector('#sc-extract').onclick = async (e) => {
        const raw = text.value.trim();
        if (raw.length < 10) {
          toast('Please describe the disruption in a little more detail.', 'err');
          text.focus();
          return;
        }
        await withBusy(e.currentTarget, 'Reading…', async () => {
          const scenario = await post('/scenarios/create', { raw_description: raw });
          panel.innerHTML = extractedPanel(scenario);
          panel.querySelector('#sc-confirm').onclick = () => go(`/scenarios/${scenario.id}`);
        });
      };
    },
  };
}

function extractedPanel(scenario) {
  const c = scenario.extracted_constraints || {};
  const zones = c.affected_zones || [];
  const rules = c.special_rules || [];

  return `
    <div class="alert alert-info" style="margin-bottom:12px">
      <strong>This is an interpretation, not a decision.</strong>
      <span class="small">Nothing has been planned. Check the values below — they become the
      constraints the optimiser works to.</span>
    </div>

    <dl class="plan-card" style="border:0;padding:0;gap:0">
      <div class="metrics" style="grid-template-columns:auto 1fr">
        <dt>Title</dt><dd style="text-align:left">${esc(scenario.title)}</dd>
        <dt>Affected zones</dt><dd style="text-align:left">${zones.map((z) => badge(z, 'accent')).join(' ') || '<span class="muted">none identified</span>'}</dd>
        <dt>Duration</dt><dd style="text-align:left">${c.closure_duration_days ?? '—'} days</dd>
        <dt>Reason</dt><dd style="text-align:left">${esc(c.closure_reason || '—')}</dd>
      </div>
    </dl>

    ${rules.length ? `<div class="divider"></div>
      <div class="tiny muted strong" style="margin-bottom:4px">CONSTRAINTS APPLIED</div>
      <ul class="small muted" style="margin:0;padding-left:18px">
        ${rules.map((r) => `<li>${esc(r)}</li>`).join('')}
      </ul>` : ''}

    <div class="divider"></div>
    <button class="btn btn-primary btn-block" id="sc-confirm">
      Looks right — continue to planning
    </button>
    <div class="hint center" style="margin-top:6px">You can still review affected vendors before running the optimiser.</div>`;
}
