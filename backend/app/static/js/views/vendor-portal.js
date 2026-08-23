/**
 * Vendor portal.
 *
 * A different product from the committee console, not a narrower version of it.
 * One question per screenful, Tamil first, large targets, and no jargon: a
 * trader should never need to know what an optimiser is to answer "is this
 * pitch workable for me?".
 */

import { get, post } from '../api.js';
import { getLang, pick, reasonOptions, setLang, t } from '../i18n.js';
import { ZoneMap } from '../map.js';
import { esc, fmt, modal, toast, withBusy } from '../ui.js';

function progress(portal) {
  const hasProposal = Boolean(portal.proposed_assignment);
  const objection = portal.objection;
  const decided = portal.accepted || (objection && objection.status !== 'pending');

  const steps = [
    { key: 'step_notified', done: hasProposal },
    { key: 'step_review', done: hasProposal },
    {
      key: 'step_decision',
      done: decided,
      now: hasProposal && !decided,
      sub: portal.accepted ? t('accepted')
        : objection?.status === 'pending' ? t('underReview')
        : objection?.status === 'accepted' ? t('objectionAccepted')
        : objection?.status === 'rejected' ? t('objectionRejected') : '',
    },
    { key: 'step_final', done: Boolean(portal.notice) },
  ];

  return `
    <div class="card">
      ${steps.map((s) => `
        <div class="v-step">
          <div class="ico ${s.done ? 'done' : s.now ? 'now' : ''}" aria-hidden="true">
            ${s.done ? '✓' : s.now ? '•' : '○'}
          </div>
          <div>
            <div class="lbl">${esc(t(s.key))}</div>
            ${s.sub ? `<div class="sub">${esc(s.sub)}</div>` : ''}
          </div>
        </div>`).join('')}
    </div>`;
}

function proposalCard(portal) {
  const a = portal.proposed_assignment;
  if (!a) {
    return `
      <div class="card">
        <div class="state">
          <div class="glyph" aria-hidden="true">◇</div>
          <h3>${esc(t('noProposal'))}</h3>
          <p>${esc(t('noProposalBody'))}</p>
        </div>
      </div>`;
  }

  return `
    <div class="card">
      <div class="tiny muted strong">${esc(t('currentSpot')).toUpperCase()}</div>
      <div style="font-size:1.05rem;font-weight:650">${esc(portal.current_zone_name)}</div>

      <div class="divider"></div>

      <div class="tiny muted strong">${esc(t('proposedSpot')).toUpperCase()}</div>
      <div style="font-size:1.2rem;font-weight:700;color:var(--accent)">
        ${esc(a.assigned_zone_name || '—')}
      </div>
      <div class="tiny muted">${esc(a.assigned_zone_code || '')}</div>

      <div class="row" style="margin-top:14px;gap:18px">
        <div>
          <div class="tiny muted">${esc(t('distance'))}</div>
          <div class="v-big-num">${fmt.metres(a.displacement_distance_m)}</div>
        </div>
      </div>

      <div class="divider"></div>
      <button class="btn btn-outline btn-block" data-why>${esc(t('whyThis'))}</button>
    </div>`;
}

function actionsCard(portal) {
  if (!portal.proposed_assignment) return '';

  if (portal.accepted) {
    return `<div class="alert alert-ok"><strong>${esc(t('accepted'))}</strong>
      <span class="small">${esc(fmt.when(portal.accepted_at))}</span></div>`;
  }

  const objection = portal.objection;
  if (objection && objection.status === 'pending') {
    return `<div class="alert alert-warn">
      <strong>${esc(t('objectionSent'))}</strong>
      <span class="small">${esc(t('underReview'))}</span>
      ${objection.comments ? `<p class="small" style="margin:6px 0 0">“${esc(objection.comments)}”</p>` : ''}
    </div>`;
  }

  if (objection && objection.status !== 'pending') {
    const ok = objection.status === 'accepted';
    return `
      <div class="alert ${ok ? 'alert-ok' : 'alert-danger'}">
        <strong>${esc(ok ? t('objectionAccepted') : t('objectionRejected'))}</strong>
        ${objection.committee_response ? `<p class="small" style="margin:6px 0 0">${esc(objection.committee_response)}</p>` : ''}
      </div>
      ${!ok ? `<div class="v-actions"><button class="btn btn-primary btn-lg btn-block" data-accept>
        ${esc(t('accept'))}</button></div>` : ''}`;
  }

  return `
    <div class="v-actions">
      <button class="btn btn-primary btn-lg btn-block" data-accept>✓ ${esc(t('accept'))}</button>
      <button class="btn btn-outline btn-lg btn-block" data-object>${esc(t('requestChange'))}</button>
    </div>`;
}

function noticeCard(portal) {
  const n = portal.notice;
  if (!n) return '';
  return `
    <div class="card">
      <div class="between">
        <strong>${esc(t('notice'))}</strong>
        <span class="mono tiny">${esc(n.notice_code)}</span>
      </div>
      <div class="divider"></div>
      <h3>${esc(pick(n, 'title'))}</h3>
      <p class="small ${getLang() === 'ta' ? 'ta' : ''}" ${getLang() === 'ta' ? 'lang="ta"' : ''}
         style="margin-top:8px">${esc(pick(n, 'content'))}</p>
      <button class="btn btn-outline btn-block" data-speak>🔊 ${esc(t('readAloud'))}</button>
      <p class="tiny muted center" style="margin:8px 0 0">
        Prototype record · not a legally binding order</p>
    </div>`;
}

export async function vendorPortalView() {
  const portal = await get('/vendors/portal/me');
  const zones = await get('/zones/occupancy').catch(() => []);

  const html = `
    <div class="vendor-shell stack">
      <div class="v-hero">
        <div class="between">
          <div>
            <h1>${esc(t('welcome'))}, ${esc(portal.vendor.full_name)}</h1>
            <p>${esc(portal.vendor.vendor_code)} · ${esc(fmt.category(portal.vendor.category))}</p>
          </div>
          <div class="lang-toggle" role="group" aria-label="Language">
            <button data-lang="ta" aria-pressed="${getLang() === 'ta'}">தமிழ்</button>
            <button data-lang="en" aria-pressed="${getLang() === 'en'}">EN</button>
          </div>
        </div>
      </div>

      ${progress(portal)}
      ${proposalCard(portal)}
      ${actionsCard(portal)}
      ${portal.proposed_assignment ? `
        <div class="card" style="padding:0;overflow:hidden">
          <div id="v-map" class="map-frame short" style="border:0;border-radius:0"></div>
        </div>` : ''}
      ${noticeCard(portal)}
    </div>`;

  return {
    html,
    mount(root) {
      let map = null;
      if (portal.proposed_assignment) {
        map = new ZoneMap('v-map');
        const a = portal.proposed_assignment;
        map.render({
          zones: zones.filter((z) => z.id === a.assigned_zone_id || z.id === portal.vendor.current_zone_id),
          affectedZoneIds: [portal.vendor.current_zone_id],
          candidateZoneIds: [a.assigned_zone_id],
          vendors: [{
            current_lat: portal.vendor.current_lat,
            current_lng: portal.vendor.current_lng,
            vendor_code: portal.vendor.vendor_code,
            full_name: portal.vendor.full_name,
            category: portal.vendor.category,
            max_relocation_dist_m: portal.vendor.max_relocation_dist_m,
          }],
          assignments: a.assigned_lat ? [{
            from: [portal.vendor.current_lat, portal.vendor.current_lng],
            to: [a.assigned_lat, a.assigned_lng],
            label: `${fmt.metres(a.displacement_distance_m)}`,
          }] : [],
        });
      }

      root.querySelectorAll('[data-lang]').forEach((b) => {
        b.onclick = () => { setLang(b.dataset.lang); location.reload(); };
      });

      root.querySelector('[data-why]')?.addEventListener('click', async (e) => {
        await withBusy(e.currentTarget, '…', async () => {
          const a = portal.proposed_assignment;
          const body = await get(`/plans/${a.plan_id || portal.plan_id}/assignments/${a.id}/explain`)
            .catch(() => null);
          await modal({
            title: t('whyThis'),
            body: body ? `
              <p class="${getLang() === 'ta' ? 'ta' : ''}" ${getLang() === 'ta' ? 'lang="ta"' : ''}>
                ${esc(getLang() === 'ta' ? body.explanation_ta : body.explanation_en)}</p>
              <div class="divider"></div>
              <div class="stack-sm">
                ${(body.rule_checks || []).map((c) => `
                  <div class="row" style="gap:8px;flex-wrap:nowrap;align-items:flex-start">
                    <span class="badge badge-ok">✓</span><span class="small">${esc(c.detail)}</span>
                  </div>`).join('')}
              </div>`
              : `<p>${esc(portal.proposed_assignment[getLang() === 'ta' ? 'explanation_ta' : 'explanation_en'] || '')}</p>`,
            footer: `<button class="btn btn-primary" data-close>${esc(t('cancel'))}</button>`,
          });
        });
      });

      root.querySelector('[data-accept]')?.addEventListener('click', async (e) => {
        await withBusy(e.currentTarget, '…', async () => {
          const res = await post('/vendors/portal/me/accept');
          toast(getLang() === 'ta' ? res.message_ta : res.message_en, 'ok');
          setTimeout(() => location.reload(), 900);
        });
      });

      root.querySelector('[data-object]')?.addEventListener('click', () => openObjection(portal));

      root.querySelector('[data-speak]')?.addEventListener('click', () => {
        const n = portal.notice;
        if (!n || !window.speechSynthesis) {
          toast('Read-aloud is not available on this device.', 'err');
          return;
        }
        const utter = new SpeechSynthesisUtterance(pick(n, 'content'));
        const wanted = getLang() === 'ta' ? 'ta' : 'en';
        const voice = speechSynthesis.getVoices().find((v) => v.lang?.toLowerCase().startsWith(wanted));
        if (voice) utter.voice = voice;
        else if (wanted === 'ta') {
          toast('No Tamil voice is installed on this device.', 'err');
          return;
        }
        speechSynthesis.cancel();
        speechSynthesis.speak(utter);
      });

      return () => map?.destroy();
    },
  };
}

async function openObjection(portal) {
  const choice = await modal({
    title: t('requestChange'),
    body: `
      <div class="field">
        <label for="obj-reason">${esc(t('reason'))}</label>
        <select id="obj-reason" class="select">
          ${reasonOptions().map(([value, label]) =>
            `<option value="${esc(value)}">${esc(label)}</option>`).join('')}
        </select>
      </div>
      <div class="field">
        <label for="obj-note">${esc(t('comments'))}</label>
        <textarea id="obj-note" class="textarea" rows="3"></textarea>
      </div>`,
    footer: `<button class="btn btn-outline" data-close>${esc(t('cancel'))}</button>
             <button class="btn btn-primary" data-confirm>${esc(t('submit'))}</button>`,
    onMount(scrim, close) {
      scrim.querySelector('[data-confirm]').onclick = () => close({
        reason_category: scrim.querySelector('#obj-reason').value,
        comments: scrim.querySelector('#obj-note').value.trim() || null,
      });
    },
  });

  if (!choice) return;
  try {
    await post('/objections/submit', {
      assignment_id: portal.proposed_assignment.id,
      reason_category: choice.reason_category,
      comments: choice.comments,
    });
    toast(t('objectionSent'), 'ok');
    setTimeout(() => location.reload(), 900);
  } catch (err) {
    toast(err.message, 'err');
  }
}
