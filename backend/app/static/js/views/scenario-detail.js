/**
 * Scenario planning workspace.
 *
 * The whole decision chain on one page: who is displaced, where GIS says they
 * could go, what the optimiser produced, how the alternatives trade off, and
 * why any individual assignment holds. Each plan carries its own cost, and no
 * plan is labelled best — the committee chooses.
 */

import { get, post } from '../api.js';
import { ZoneMap, mapLegend } from '../map.js';
import {
  badge, empty, esc, fmt, kpi, modal, pageHead, statusBadge, toast, withBusy,
} from '../ui.js';

const state = { scenarioId: null, plans: [], selectedPlanId: null, detail: null, zones: [] };

export async function scenarioDetailView({ id }) {
  const [detail, zones, plans] = await Promise.all([
    get(`/scenarios/${id}`),
    get('/zones/occupancy'),
    get(`/plans?scenario_id=${encodeURIComponent(id)}`),
  ]);

  state.scenarioId = id;
  state.detail = detail;
  state.zones = zones;
  state.plans = plans;
  state.selectedPlanId = plans.find((p) => p.status === 'approved')?.id
    ?? plans.find((p) => p.status === 'proposed')?.id
    ?? plans[0]?.id
    ?? null;

  const s = detail.scenario;

  const html = `
    ${pageHead({
      title: esc(s.title),
      subtitle: s.raw_description,
      actions: `${statusBadge(s.status)}
        <a class="btn btn-outline" href="#/scenarios">All scenarios</a>`,
    })}

    <div class="stack">
      ${understandingCard(detail)}
      ${affectedCard(detail)}
      ${candidateCard(detail)}

      <div class="card">
        <div class="card-head"><h2>Map</h2></div>
        <p class="card-sub">Closed area, displaced traders and the zones that could take them.</p>
        <div id="plan-map" class="map-frame"></div>
        ${mapLegend(['affected', 'candidate', 'full', 'vendor'])}
      </div>

      <div id="plans-region">${plansRegion()}</div>
    </div>`;

  return {
    html,
    mount(root) {
      const map = new ZoneMap('plan-map');
      map.render({
        zones,
        affectedZoneIds: s.affected_zone_ids,
        candidateZoneIds: detail.candidate_zones.map((c) => c.zone_id),
        vendors: detail.affected_vendors,
      });
      bindPlanActions(root, map);
      return () => map.destroy();
    },
  };
}

/* ------------------------------------------------------------------ cards */

function understandingCard(detail) {
  const c = detail.scenario.extracted_constraints || {};
  return `
    <div class="card">
      <div class="card-head">
        <h2>What the system understood</h2>
        ${badge('AI extraction · confirmed by committee', 'info')}
      </div>
      <div class="row" style="gap:18px">
        <div><div class="tiny muted">AFFECTED ZONES</div>
          <div>${(detail.affected_zone_codes || []).map((z) => badge(z, 'accent')).join(' ') || '—'}</div></div>
        <div><div class="tiny muted">DURATION</div><div class="strong">${c.closure_duration_days ?? '—'} days</div></div>
        <div><div class="tiny muted">REASON</div><div class="strong">${esc(c.closure_reason || '—')}</div></div>
        <div><div class="tiny muted">DISPLACED</div><div class="strong">${detail.affected_vendors.length} traders</div></div>
        ${detail.max_relocation_distance_m ? `
          <div><div class="tiny muted">MAX RELOCATION DISTANCE</div>
            <div class="strong">${fmt.metres(detail.max_relocation_distance_m)}
              <span class="tiny muted">policy cap</span></div></div>` : ''}
      </div>
      ${(c.special_rules || []).length ? `
        <div class="divider"></div>
        <div class="tiny muted strong" style="margin-bottom:4px">CONSTRAINTS IN FORCE</div>
        <ul class="small muted" style="margin:0;padding-left:18px">
          ${c.special_rules.map((r) => `<li>${esc(r)}</li>`).join('')}
        </ul>` : ''}
    </div>`;
}

function affectedCard(detail) {
  const vendors = detail.affected_vendors;
  if (!vendors.length) {
    return empty({
      glyph: '◇', title: 'No vendors are affected',
      body: 'No traders are registered in the zones this scenario closes, so there is nothing to re-plan.',
    });
  }
  return `
    <div class="card">
      <div class="card-head"><h2>Displaced traders</h2>${badge(`${vendors.length}`, 'accent')}</div>
      <div class="table-wrap hide-sm" style="max-height:320px;overflow-y:auto">
        <table>
          <thead><tr><th>Code</th><th>Name</th><th>Trade</th>
            <th class="num">Will travel</th><th>Needs</th><th>Prefers</th></tr></thead>
          <tbody>
            ${vendors.map((v) => `
              <tr>
                <td class="mono">${esc(v.vendor_code)}</td>
                <td>${esc(v.full_name)}</td>
                <td>${esc(fmt.category(v.category))}</td>
                <td class="num">${fmt.metres(v.max_relocation_dist_m)}</td>
                <td>${[v.requires_electricity && 'power', v.requires_water && 'water']
                    .filter(Boolean).map((x) => badge(x)).join(' ') || '<span class="muted tiny">—</span>'}</td>
                <td>${(v.preferred_zone_codes || []).map((z) => badge(z)).join(' ') || '—'}</td>
              </tr>`).join('')}
          </tbody>
        </table>
      </div>
      <div class="card-list only-sm">
        ${vendors.slice(0, 8).map((v) => `
          <div class="card-row">
            <div class="row-top"><strong>${esc(v.vendor_code)} ${esc(v.full_name)}</strong>
              ${badge(fmt.category(v.category))}</div>
            <dl><dt>Will travel</dt><dd>${fmt.metres(v.max_relocation_dist_m)}</dd>
                <dt>Prefers</dt><dd>${(v.preferred_zone_codes || []).join(', ') || '—'}</dd></dl>
          </div>`).join('')}
        ${vendors.length > 8 ? `<p class="tiny muted center">and ${vendors.length - 8} more</p>` : ''}
      </div>
    </div>`;
}

function candidateCard(detail) {
  const candidates = detail.candidate_zones;
  if (!candidates.length) {
    return empty({
      glyph: '!', title: 'No candidate zones',
      body: 'PostGIS found no zone that any displaced trader could legally reach. Widen the distance threshold or open another zone.',
    });
  }
  return `
    <div class="card">
      <div class="card-head"><h2>Candidate zones</h2>
        ${badge('spatial query + rule filter', 'info')}</div>
      <p class="card-sub">Eligibility is decided per vendor and zone before the optimiser sees anything.</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Zone</th><th class="num">Free</th><th class="num">Eligible</th>
            <th class="num">Blocked</th><th class="num">Nearest</th><th>Why blocked</th></tr></thead>
          <tbody>
            ${candidates.map((c) => `
              <tr>
                <td><strong>${esc(c.zone_code)}</strong> <span class="muted">${esc(c.zone_name)}</span></td>
                <td class="num">${c.available_capacity}</td>
                <td class="num">${c.eligible_vendor_count}</td>
                <td class="num">${c.blocked_vendor_count || '—'}</td>
                <td class="num">${c.nearest_distance_m ? fmt.metres(c.nearest_distance_m) : '—'}</td>
                <td class="tiny muted">${(c.block_reasons || []).map(esc).join('; ') || '—'}</td>
              </tr>`).join('')}
          </tbody>
        </table>
      </div>
    </div>`;
}

/* ------------------------------------------------------------------ plans */

function plansRegion() {
  if (!state.plans.length) {
    return `
      <div class="card">
        <div class="state">
          <div class="glyph" aria-hidden="true">⟐</div>
          <h3>No plans generated yet</h3>
          <p>The optimiser will produce three alternatives with different trade-offs.
             Nothing is decided until you choose one.</p>
          <button class="btn btn-primary btn-lg" data-action="optimise">Run the optimiser</button>
        </div>
      </div>`;
  }

  const infeasible = state.plans.filter((p) => !p.is_feasible);
  const feasible = state.plans.filter((p) => p.is_feasible);
  const best = bestOf(feasible);

  // Every objective failing is not three errors, it is one finding about the
  // scenario. Showing it once, in full, is both more honest and more readable
  // than repeating a red banner per plan.
  if (!feasible.length && infeasible.length) return noFeasibleAssignmentPanel(infeasible);

  return `
    <div class="card">
      <div class="card-head">
        <h2>Allocation plans</h2>
        ${badge(`${state.plans.length} generated`, 'accent')}
        <button class="btn btn-sm btn-outline" data-action="optimise">Re-run optimiser</button>
      </div>
      <p class="card-sub">Each plan is optimal for a different objective. Green marks the
        best value for that measure — no plan is best on every measure.</p>

      ${infeasible.map(infeasibleCard).join('')}

      <div class="grid grid-plans">
        ${feasible.map((p) => planCard(p, best, coincidesWith(p, feasible))).join('')}
      </div>

      ${feasible.length > 1 ? `
        <div class="divider"></div>
        <div class="row">
          <span class="small strong">Compare two plans:</span>
          <select class="select" id="diff-a" style="width:auto;min-width:190px">
            ${feasible.map((p) => `<option value="${esc(p.id)}">${esc(p.plan_name)}</option>`).join('')}
          </select>
          <span class="muted">vs</span>
          <select class="select" id="diff-b" style="width:auto;min-width:190px">
            ${feasible.map((p, i) => `<option value="${esc(p.id)}" ${i === feasible.length - 1 ? 'selected' : ''}>${esc(p.plan_name)}</option>`).join('')}
          </select>
          <button class="btn btn-outline" data-action="diff">Show differences</button>
        </div>
        <div id="diff-out"></div>` : ''}
    </div>

    ${selectedPlanPanel()}`;
}

function bestOf(plans) {
  if (!plans.length) return {};
  return {
    total: Math.min(...plans.map((p) => p.total_displacement_m)),
    max: Math.min(...plans.map((p) => p.max_displacement_m)),
    gini: Math.min(...plans.map((p) => p.fairness_gini)),
    pref: Math.max(...plans.map((p) => p.preference_satisfaction_pct)),
  };
}

/**
 * Find an earlier plan this one is numerically identical to.
 *
 * Objectives can genuinely coincide: if the cheapest allocation already gives
 * the lowest achievable worst case, the fairness plan is that same plan. Saying
 * so is more credible than showing two cards with matching numbers and letting
 * the reader assume something is broken.
 */
function coincidesWith(plan, plans) {
  const same = (a, b) => Math.abs(a - b) < 0.5;
  for (const other of plans) {
    if (other.id === plan.id) break;
    if (same(other.total_displacement_m, plan.total_displacement_m)
      && same(other.max_displacement_m, plan.max_displacement_m)
      && same(other.preference_satisfaction_pct, plan.preference_satisfaction_pct)) {
      return other.plan_name;
    }
  }
  return null;
}

function planCard(p, best, sameAs = null) {
  const mark = (value, target) => (Math.abs(value - target) < 1e-6 ? 'best' : '');
  const selected = p.id === state.selectedPlanId;
  return `
    <div class="plan-card ${selected ? 'selected' : ''}">
      <div class="between">
        <strong>${esc(p.plan_name)}</strong>
        ${statusBadge(p.status)}
      </div>
      <dl class="metrics">
        <dt>Total displacement</dt><dd class="${mark(p.total_displacement_m, best.total)}">${fmt.metres(p.total_displacement_m)}</dd>
        <dt>Worst single move</dt><dd class="${mark(p.max_displacement_m, best.max)}">${fmt.metres(p.max_displacement_m)}</dd>
        <dt>Median move</dt><dd>${fmt.metres(p.median_displacement_m)}</dd>
        <dt>Burden inequality</dt><dd class="${mark(p.fairness_gini, best.gini)}">${fmt.gini(p.fairness_gini)}</dd>
        <dt>Preferences met</dt><dd class="${mark(p.preference_satisfaction_pct, best.pref)}">${fmt.pct(p.preference_satisfaction_pct)}</dd>
        <dt>Unresolved</dt><dd>${p.unresolved_count}</dd>
        <dt>Capacity used</dt><dd>${fmt.pct(p.capacity_utilization_pct)}</dd>
      </dl>
      ${sameAs ? `<div class="alert alert-info" style="padding:8px 11px">
        <strong style="font-size:.78rem">Identical to ${esc(sameAs)}</strong>
        <span class="tiny">For this scenario both objectives reach the same
        allocation: the cheapest plan already achieves the lowest worst case any
        plan could. There is no trade-off to make between them here.</span>
      </div>` : ''}
      <div class="trade">${esc(p.trade_off_note)}</div>
      <div class="row">
        <button class="btn btn-sm ${selected ? 'btn-primary' : 'btn-outline'}"
                data-action="select" data-plan="${esc(p.id)}">
          ${selected ? 'Selected' : 'Select this plan'}
        </button>
      </div>
    </div>`;
}

function infeasibleCard(p) {
  const s = p.infeasibility_summary || {};
  const failed = s.outcome === 'SOLVER_ERROR';
  return `
    <div class="alert ${failed ? 'alert-warn' : 'alert-danger'}" style="margin-bottom:12px">
      <strong>${esc(s.reason || 'NO FEASIBLE ASSIGNMENT')} — ${esc(p.plan_name)}</strong>
      <div class="small" style="margin:4px 0">${esc(s.conflict_details || 'The constraints cannot all be satisfied.')}</div>
      ${(s.suggested_relaxations || []).length ? `
        <div class="tiny strong" style="margin-top:8px">WHAT WOULD MAKE IT POSSIBLE</div>
        <ul class="small" style="margin:4px 0 0;padding-left:18px">
          ${s.suggested_relaxations.map((r) => `<li>${esc(r)}</li>`).join('')}
        </ul>` : ''}
    </div>`;
}

/**
 * The result state when no allocation exists.
 *
 * Written to be read as an answer rather than a failure. The distinction the
 * page has to carry is that the optimiser finished and proved something: it did
 * not crash, time out, or give up. Every figure shown - the threshold, each
 * zone's real distance, the suggested relaxation - is a value the backend
 * computed from this scenario, and the page deliberately stops short of
 * changing anything. Deciding which constraint to move is the committee's.
 */
function noFeasibleAssignmentPanel(plans) {
  const errored = plans.find((p) => (p.infeasibility_summary || {}).outcome === 'SOLVER_ERROR');
  if (errored) return solverErrorPanel(errored);

  const s = plans[0].infeasibility_summary || {};
  const rows = s.candidate_breakdown || [];
  const rules = s.conflicting_rules || [];
  const threshold = s.distance_threshold_m;
  const nearest = rows.length ? rows[0] : null;

  return `
    <div class="card" id="no-feasible-assignment">
      <div class="card-head">
        <h2>No feasible assignment</h2>
        ${badge('proved, not failed', 'danger')}
      </div>

      <div class="alert alert-danger">
        <strong>The optimiser found that no valid allocation exists.</strong>
        <span class="small">${esc(s.conflict_details || '')}</span>
      </div>

      <p class="card-sub">
        This is a result, not an error. The solver ran to completion
        (<span class="mono">${esc(s.solver_status || 'OPTIMAL')}</span>) for each of the
        ${plans.length} objective${plans.length === 1 ? '' : 's'} and proved that any
        allocation satisfying these constraints would have to leave at least one trader
        unplaced. Rather than return an invalid plan, it returns none.
      </p>

      <div class="grid grid-kpi">
        ${kpi({
          label: 'Affected traders',
          value: String(s.displaced_vendor_count ?? '\u2014'),
          foot: 'all must be placed',
          tone: 'danger',
        })}
        ${kpi({
          label: 'Candidate zones evaluated',
          value: String(s.candidate_zones_evaluated ?? rows.length),
          foot: 'none eligible',
          tone: 'danger',
        })}
        ${kpi({
          label: 'Max relocation distance',
          value: threshold != null ? fmt.metres(threshold) : '\u2014',
          foot: s.distance_threshold_source || 'configured limit',
        })}
        ${kpi({
          label: 'Nearest alternative',
          value: nearest?.nearest_distance_m != null ? fmt.metres(nearest.nearest_distance_m) : '\u2014',
          foot: nearest ? `${nearest.zone_code} \u00b7 ${nearest.zone_name}` : '',
        })}
      </div>

      <div class="divider"></div>
      <div class="tiny muted strong" style="margin-bottom:6px">CONSTRAINTS THAT COLLIDE</div>
      <div class="row">${rules.map((r) => badge(ruleLabel(r), 'danger')).join(' ') || '\u2014'}</div>
      <p class="hint">Lifting any one of these would make the scenario solvable \u2014 that is
        what makes this a minimal explanation rather than a list of every rule applied.</p>

      <div class="divider"></div>
      <div class="tiny muted strong" style="margin-bottom:6px">CANDIDATE ZONES EVALUATED</div>
      <div class="table-wrap hide-sm">
        <table>
          <thead><tr><th>Zone</th><th class="num">Nearest trader</th>
            <th class="num">Free slots</th><th>Verdict</th><th>Why</th></tr></thead>
          <tbody>
            ${rows.map((r) => `
              <tr>
                <td><strong>${esc(r.zone_code)}</strong> <span class="muted">${esc(r.zone_name)}</span></td>
                <td class="num">${r.nearest_distance_m != null ? fmt.metres(r.nearest_distance_m) : '\u2014'}</td>
                <td class="num">${r.available_capacity}</td>
                <td>${r.verdict === 'ELIGIBLE' ? badge('eligible', 'ok') : badge('not eligible', 'danger')}</td>
                <td class="tiny muted">${esc(r.why)}</td>
              </tr>`).join('')}
          </tbody>
        </table>
      </div>
      <div class="card-list only-sm">
        ${rows.map((r) => `
          <div class="card-row">
            <div class="row-top"><strong>${esc(r.zone_code)} ${esc(r.zone_name)}</strong>
              ${r.verdict === 'ELIGIBLE' ? badge('eligible', 'ok') : badge('not eligible', 'danger')}</div>
            <dl>
              <dt>Nearest trader</dt><dd>${r.nearest_distance_m != null ? fmt.metres(r.nearest_distance_m) : '\u2014'}</dd>
              <dt>Free slots</dt><dd>${r.available_capacity}</dd>
              <dt>Why</dt><dd>${esc(r.why)}</dd>
            </dl>
          </div>`).join('')}
      </div>
      ${threshold != null ? `<p class="hint">Each distance is measured between the trader's
        present pitch and the zone centroid, then compared against the
        ${fmt.metres(threshold)} ${esc(s.distance_threshold_source || 'limit')} in force
        for this scenario.</p>` : ''}

      <div class="divider"></div>
      <div class="tiny muted strong" style="margin-bottom:6px">WHAT WOULD MAKE A PLAN POSSIBLE</div>
      <ul class="small" style="margin:0;padding-left:18px">
        ${(s.suggested_relaxations || []).map((r) => `<li>${esc(r)}</li>`).join('')}
      </ul>
      <div class="alert alert-info" style="margin-top:12px">
        <strong>Nothing has been changed.</strong>
        <span class="small">These are options, not actions. Relaxing a constraint has
        consequences for the traders it protects, so that decision stays with the
        committee.</span>
      </div>

      <div class="divider"></div>
      <div class="row">
        <button class="btn btn-outline" data-action="optimise">Re-run the optimiser</button>
        <span class="tiny muted">Re-running without changing a constraint reaches the
          same conclusion.</span>
      </div>
    </div>`;
}

/** A run that broke is not a finding about the city, and must not read like one. */
function solverErrorPanel(plan) {
  const s = plan.infeasibility_summary || {};
  return `
    <div class="card" id="optimisation-error">
      <div class="card-head"><h2>Optimisation error</h2>${badge('run failed', 'warn')}</div>
      <div class="alert alert-warn">
        <strong>The optimiser did not return a result.</strong>
        <span class="small">${esc(s.conflict_details || '')}</span>
      </div>
      <p class="card-sub">Solver status: <span class="mono">${esc(s.solver_status || 'unknown')}</span>.
        Nothing has been concluded about this scenario \u2014 the run itself failed, so the
        absence of a plan says nothing about whether one exists.</p>
      <button class="btn btn-primary" data-action="optimise">Run the optimiser again</button>
    </div>`;
}

function ruleLabel(rule) {
  const labels = {
    coverage: 'every trader must be placed',
    capacity: 'zone capacity limits',
    category_capacity: 'per-category sub-limits',
    distance_threshold: 'maximum relocation distance',
    objection_lock: 'zones locked by accepted objections',
    amenity_electricity: 'electricity requirement',
    amenity_water: 'water requirement',
    zone_closure: 'zones closed by this scenario',
    eligibility: 'zone eligibility rules',
  };
  return labels[rule] || rule;
}

function selectedPlanPanel() {
  const plan = state.plans.find((p) => p.id === state.selectedPlanId);
  if (!plan || !plan.is_feasible) return '';

  const canPublish = plan.status === 'draft';
  const canApprove = plan.status === 'proposed';

  return `
    <div class="card">
      <div class="card-head">
        <h2>${esc(plan.plan_name)}</h2>
        ${statusBadge(plan.status)}
      </div>
      <p class="card-sub">Open a row to see why that assignment holds, grounded in the
        distances and rule checks the system actually used.</p>
      <div id="assign-table">${loadingRow()}</div>
      <div class="divider"></div>
      <div class="row">
        <button class="btn ${canPublish ? 'btn-primary' : 'btn-outline'}" data-action="publish"
          ${canPublish ? '' : 'disabled'}>Share with vendors</button>
        <button class="btn ${canApprove ? 'btn-primary' : 'btn-outline'}" data-action="approve"
          ${canApprove ? '' : 'disabled'}>Approve final plan</button>
        <span class="tiny muted">
          ${canPublish ? 'Sharing lets affected traders see and respond to their allocation.'
            : canApprove ? 'Approval is final and issues bilingual notices.'
            : plan.status === 'approved' ? 'This plan is approved and notices have been issued.' : ''}
        </span>
      </div>
    </div>`;
}

function loadingRow() {
  return '<div class="skeleton" style="height:120px"></div>';
}

/* ---------------------------------------------------------------- actions */

function bindPlanActions(root, map) {
  root.addEventListener('click', async (event) => {
    const btn = event.target.closest('[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;

    if (action === 'optimise') {
      await withBusy(btn, 'Solving…', async () => {
        await post(`/scenarios/${state.scenarioId}/run-optimization`);
        await refreshPlans(root, map);
        toast('Optimiser finished. Compare the alternatives below.', 'ok');
      });
    }

    if (action === 'select') {
      state.selectedPlanId = btn.dataset.plan;
      await refreshPlans(root, map, { skipFetch: true });
    }

    if (action === 'publish') {
      await withBusy(btn, 'Sharing…', async () => {
        await post(`/plans/${state.selectedPlanId}/publish`);
        await refreshPlans(root, map);
        toast('Plan shared. Vendors can now see their proposed pitch.', 'ok');
      });
    }

    if (action === 'approve') {
      const ok = await confirmApproval();
      if (!ok) return;
      await withBusy(btn, 'Approving…', async () => {
        const notices = await post(`/plans/${state.selectedPlanId}/approve`);
        await refreshPlans(root, map);
        toast(`Approved. ${notices.length} bilingual notices issued.`, 'ok');
      });
    }

    if (action === 'diff') {
      const a = root.querySelector('#diff-a').value;
      const b = root.querySelector('#diff-b').value;
      if (a === b) { toast('Choose two different plans.', 'err'); return; }
      await withBusy(btn, 'Comparing…', async () => {
        const diff = await get(`/plans/${a}/diff/${b}`);
        root.querySelector('#diff-out').innerHTML = diffPanel(diff);
      });
    }

    if (action === 'explain') {
      await showExplanation(btn.dataset.plan, btn.dataset.assignment);
    }
  });

  loadAssignments(root);
}

async function refreshPlans(root, map, { skipFetch = false } = {}) {
  if (!skipFetch) {
    state.plans = await get(`/plans?scenario_id=${encodeURIComponent(state.scenarioId)}`);
    if (!state.plans.some((p) => p.id === state.selectedPlanId)) {
      state.selectedPlanId = state.plans[0]?.id ?? null;
    }
  }
  root.querySelector('#plans-region').innerHTML = plansRegion();
  await loadAssignments(root);
  drawAssignmentsOnMap(map);
}

async function loadAssignments(root) {
  const holder = root.querySelector('#assign-table');
  if (!holder || !state.selectedPlanId) return;
  try {
    const plan = await get(`/plans/${state.selectedPlanId}`);
    state.selectedPlanFull = plan;
    holder.innerHTML = assignmentsTable(plan);
  } catch (err) {
    holder.innerHTML = `<div class="alert alert-danger">${esc(err.message)}</div>`;
  }
}

function assignmentsTable(plan) {
  const rows = plan.assignments || [];
  if (!rows.length) return '<p class="muted small">This plan has no assignments.</p>';

  return `
    <div class="table-wrap hide-sm" style="max-height:420px;overflow-y:auto">
      <table>
        <thead><tr><th>Vendor</th><th>Trade</th><th>Proposed zone</th>
          <th class="num">Distance</th><th>Preference</th><th></th></tr></thead>
        <tbody>
          ${rows.map((a) => `
            <tr>
              <td><span class="mono">${esc(a.vendor_code)}</span> ${esc(a.vendor_name)}</td>
              <td class="tiny">${esc(fmt.category(a.vendor_category))}</td>
              <td>${a.assigned_zone_code
                    ? `<strong>${esc(a.assigned_zone_code)}</strong> <span class="muted">${esc(a.assigned_zone_name)}</span>`
                    : badge('unresolved', 'danger')}</td>
              <td class="num">${a.assigned_zone_id ? fmt.metres(a.displacement_distance_m) : '—'}</td>
              <td>${a.preference_rank === null || a.preference_rank === undefined
                    ? '<span class="tiny muted">not preferred</span>'
                    : badge(`choice ${a.preference_rank + 1}`, 'ok')}</td>
              <td>${a.assigned_zone_id ? `<button class="btn btn-sm btn-outline"
                    data-action="explain" data-plan="${esc(plan.id)}"
                    data-assignment="${esc(a.id)}">Why?</button>` : ''}</td>
            </tr>`).join('')}
        </tbody>
      </table>
    </div>

    <div class="card-list only-sm">
      ${rows.slice(0, 10).map((a) => `
        <div class="card-row">
          <div class="row-top">
            <strong>${esc(a.vendor_code)} ${esc(a.vendor_name)}</strong>
            ${a.assigned_zone_code ? badge(a.assigned_zone_code, 'accent') : badge('unresolved', 'danger')}
          </div>
          <dl><dt>Distance</dt><dd>${fmt.metres(a.displacement_distance_m)}</dd></dl>
          ${a.assigned_zone_id ? `<button class="btn btn-sm btn-outline btn-block" style="margin-top:8px"
            data-action="explain" data-plan="${esc(plan.id)}" data-assignment="${esc(a.id)}">Why this zone?</button>` : ''}
        </div>`).join('')}
      ${rows.length > 10 ? `<p class="tiny muted center">and ${rows.length - 10} more</p>` : ''}
    </div>`;
}

function drawAssignmentsOnMap(map) {
  const plan = state.selectedPlanFull;
  if (!plan || !state.detail) return;
  const vendorById = new Map(state.detail.affected_vendors.map((v) => [v.id, v]));
  const moves = (plan.assignments || [])
    .filter((a) => a.assigned_lat && vendorById.has(a.vendor_id))
    .map((a) => {
      const v = vendorById.get(a.vendor_id);
      return {
        from: [v.current_lat, v.current_lng],
        to: [a.assigned_lat, a.assigned_lng],
        label: `${a.vendor_code} → ${a.assigned_zone_code} (${fmt.metres(a.displacement_distance_m)})`,
      };
    });

  map.render({
    zones: state.zones,
    affectedZoneIds: state.detail.scenario.affected_zone_ids,
    candidateZoneIds: state.detail.candidate_zones.map((c) => c.zone_id),
    vendors: state.detail.affected_vendors,
    assignments: moves,
  });
}

function diffPanel(diff) {
  const arrow = (n) => (n > 0 ? `+${fmt.metres(n)}` : n < 0 ? `−${fmt.metres(Math.abs(n))}` : 'no change');
  return `
    <div class="alert alert-info" style="margin-top:12px">
      <strong>${esc(diff.before_plan.plan_name)} → ${esc(diff.after_plan.plan_name)}</strong>
      <div class="small">${esc(diff.narrative)}</div>
    </div>
    <div class="grid grid-kpi" style="margin-top:10px">
      <div class="kpi"><div class="label">Vendors moved</div><div class="value">${diff.moved.length}</div>
        <div class="foot">${diff.unchanged_count} unchanged</div></div>
      <div class="kpi"><div class="label">Total displacement</div><div class="value">${arrow(diff.total_displacement_delta_m)}</div></div>
      <div class="kpi"><div class="label">Worst single move</div><div class="value">${arrow(diff.max_displacement_delta_m)}</div></div>
      <div class="kpi"><div class="label">Preferences met</div><div class="value">${diff.preference_delta_pct > 0 ? '+' : ''}${diff.preference_delta_pct}%</div></div>
    </div>
    ${diff.moved.length ? `
      <div class="table-wrap" style="margin-top:10px">
        <table>
          <thead><tr><th>Vendor</th><th>From</th><th>To</th><th class="num">Before</th><th class="num">After</th></tr></thead>
          <tbody>
            ${diff.moved.map((m) => `
              <tr>
                <td><span class="mono">${esc(m.vendor_code)}</span> ${esc(m.vendor_name)}</td>
                <td>${badge(m.from_zone || '—')}</td>
                <td>${badge(m.to_zone || '—', 'accent')}</td>
                <td class="num">${fmt.metres(m.distance_before_m)}</td>
                <td class="num">${fmt.metres(m.distance_after_m)}</td>
              </tr>`).join('')}
          </tbody>
        </table>
      </div>` : ''}`;
}

async function showExplanation(planId, assignmentId) {
  const body = await get(`/plans/${planId}/assignments/${assignmentId}/explain`);
  const checks = body.rule_checks || [];
  const rejected = body.rejected_alternatives || [];

  await modal({
    title: `Why ${body.vendor_code} → ${body.assigned_zone_code}`,
    body: `
      <div class="stack">
        <div>
          <div class="tiny muted strong">EXPLANATION (ENGLISH)</div>
          <p style="margin:4px 0 0">${esc(body.explanation_en)}</p>
        </div>
        <div>
          <div class="tiny muted strong">விளக்கம் (தமிழ்)</div>
          <p class="ta" lang="ta" style="margin:4px 0 0">${esc(body.explanation_ta)}</p>
        </div>

        <div>
          <div class="tiny muted strong" style="margin-bottom:6px">RULE CHECKS THAT RAN</div>
          <div class="stack-sm">
            ${checks.map((c) => `
              <div class="row" style="gap:8px;flex-wrap:nowrap;align-items:flex-start">
                ${badge(c.passed ? 'pass' : 'fail', c.passed ? 'ok' : 'danger')}
                <span class="small">${esc(c.detail)}</span>
              </div>`).join('')}
          </div>
        </div>

        ${rejected.length ? `
          <div>
            <div class="tiny muted strong" style="margin-bottom:6px">WHY NOT ELSEWHERE</div>
            <div class="stack-sm">
              ${rejected.map((r) => `
                <div class="alert" style="padding:8px 11px">
                  <strong style="font-size:.8rem">${esc(r.zone_code)} — ${esc(r.zone_name)}</strong>
                  <span class="small">${esc(r.reason)}</span>
                </div>`).join('')}
            </div>
          </div>` : ''}

        <div class="alert alert-info">
          <strong>Grounded output</strong>
          <span class="small">Written from system data only${body.source === 'model'
            ? ', phrased by a language model and checked so every figure matches the record.'
            : ' using the deterministic template — no language model was involved.'}</span>
        </div>
      </div>`,
    footer: '<button class="btn btn-primary" data-close>Close</button>',
  });
}

async function confirmApproval() {
  const plan = state.plans.find((p) => p.id === state.selectedPlanId);
  const result = await modal({
    title: 'Approve this plan?',
    body: `
      <p>You are approving <strong>${esc(plan.plan_name)}</strong> for
      ${plan.affected_vendor_count} displaced traders.</p>
      <dl class="metrics" style="display:grid;grid-template-columns:1fr auto;gap:4px 12px;font-size:.85rem">
        <dt>Total displacement</dt><dd>${fmt.metres(plan.total_displacement_m)}</dd>
        <dt>Worst single move</dt><dd>${fmt.metres(plan.max_displacement_m)}</dd>
        <dt>Unresolved vendors</dt><dd>${plan.unresolved_count}</dd>
        <dt>Preferences met</dt><dd>${fmt.pct(plan.preference_satisfaction_pct)}</dd>
      </dl>
      <div class="alert alert-warn" style="margin-top:12px">
        <strong>This issues notices to every affected trader.</strong>
        <span class="small">A prototype record, not a legally binding order. The decision
        and its author are written to the audit trail.</span>
      </div>`,
    footer: `<button class="btn btn-outline" data-close>Cancel</button>
             <button class="btn btn-primary" data-confirm>Approve and issue notices</button>`,
    onMount(scrim, close) {
      scrim.querySelector('[data-confirm]').onclick = () => close(true);
    },
  });
  return result === true;
}
