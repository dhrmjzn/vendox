/**
 * Bilingual strings for the vendor portal.
 *
 * Tamil is the primary language here: this surface is for traders, and the
 * committee tools stay in English. Layouts are built against the Tamil string
 * because it typically runs longer than the English and is what breaks buttons.
 */

const STRINGS = {
  ta: {
    welcome: 'வணக்கம்',
    yourStatus: 'உங்கள் நிலை',
    currentSpot: 'தற்போதைய இடம்',
    proposedSpot: 'பரிந்துரைக்கப்பட்ட இடம்',
    distance: 'தூரம்',
    whyThis: 'ஏன் இந்த இடம்?',
    accept: 'ஏற்றுக்கொள்',
    requestChange: 'மாற்றம் கோரு',
    accepted: 'ஏற்றுக்கொள்ளப்பட்டது',
    objectionSent: 'உங்கள் கோரிக்கை அனுப்பப்பட்டது',
    underReview: 'குழு பரிசீலனையில் உள்ளது',
    objectionAccepted: 'கோரிக்கை ஏற்கப்பட்டது',
    objectionRejected: 'கோரிக்கை நிராகரிக்கப்பட்டது',
    noProposal: 'இப்போது உங்களுக்கு எந்த மாற்றமும் இல்லை',
    noProposalBody: 'ஒரு திட்டம் தயாரானதும் இங்கே தெரியும்.',
    notice: 'அதிகாரப்பூர்வ அறிவிப்பு',
    reason: 'காரணம்',
    comments: 'கூடுதல் விவரம் (விருப்பம்)',
    submit: 'அனுப்பு',
    cancel: 'ரத்து செய்',
    readAloud: 'படித்துக் காட்டு',
    signOut: 'வெளியேறு',
    myLocation: 'என் இடம்',
    home: 'முகப்பு',
    notices: 'அறிவிப்புகள்',
    step_notified: 'அறிவிப்பு வந்தது',
    step_review: 'நீங்கள் பார்க்கிறீர்கள்',
    step_decision: 'உங்கள் முடிவு',
    step_final: 'இறுதி அறிவிப்பு',
    reasons: {
      excessive_distance: 'மிகவும் தொலைவு',
      accessibility_issue: 'செல்வதற்கு சிரமம்',
      lack_of_amenities: 'தண்ணீர் / மின்சாரம் இல்லை',
      livelihood_conflict: 'வியாபாரத்திற்கு ஏற்றதல்ல',
      other: 'வேறு காரணம்',
    },
  },
  en: {
    welcome: 'Welcome',
    yourStatus: 'Your status',
    currentSpot: 'Your current spot',
    proposedSpot: 'Proposed new spot',
    distance: 'Distance',
    whyThis: 'Why this place?',
    accept: 'Accept',
    requestChange: 'Request a change',
    accepted: 'Accepted',
    objectionSent: 'Your request has been sent',
    underReview: 'The committee is reviewing it',
    objectionAccepted: 'Your request was accepted',
    objectionRejected: 'Your request was not accepted',
    noProposal: 'Nothing to review right now',
    noProposalBody: 'When a plan is ready for you, it will appear here.',
    notice: 'Official notice',
    reason: 'Reason',
    comments: 'Anything else to add (optional)',
    submit: 'Send',
    cancel: 'Cancel',
    readAloud: 'Read aloud',
    signOut: 'Sign out',
    myLocation: 'My spot',
    home: 'Home',
    notices: 'Notices',
    step_notified: 'You were notified',
    step_review: 'You review it',
    step_decision: 'Your decision',
    step_final: 'Final notice',
    reasons: {
      excessive_distance: 'Too far away',
      accessibility_issue: 'Hard for me to reach',
      lack_of_amenities: 'No water or electricity',
      livelihood_conflict: 'Not suitable for my trade',
      other: 'Another reason',
    },
  },
};

let current = 'ta';
const listeners = new Set();

export function getLang() { return current; }

export function setLang(lang) {
  if (!STRINGS[lang] || lang === current) return;
  current = lang;
  try { localStorage.setItem('sz_lang', lang); } catch { /* not essential */ }
  listeners.forEach((fn) => fn(lang));
}

export function onLangChange(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function restoreLang() {
  try {
    const saved = localStorage.getItem('sz_lang');
    if (saved && STRINGS[saved]) current = saved;
  } catch { /* default stands */ }
}

/** Translate a key. Dotted keys read into nested groups, e.g. reasons.other. */
export function t(key) {
  const path = key.split('.');
  let node = STRINGS[current];
  for (const part of path) {
    node = node?.[part];
    if (node === undefined) return key;
  }
  return node;
}

/** Pick the right half of a bilingual pair returned by the API. */
export function pick(record, base) {
  return record?.[`${base}_${current}`] ?? record?.[`${base}_en`] ?? '';
}

export function reasonOptions() {
  return Object.entries(STRINGS[current].reasons);
}
