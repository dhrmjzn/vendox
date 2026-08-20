// SAMVADZONE Bilingual Notice Generator (Tamil + English Side-by-Side)

function renderBilingualNoticeGenerator(eventId = 'EVT-2026-001') {
  const event = store.getEvents().find(e => e.id === eventId) || store.getEvents()[0];

  return `
    <div class="max-w-4xl mx-auto space-y-6">
      <!-- Toolbar Controls -->
      <div class="flex items-center justify-between bg-white p-4 rounded-xl shadow-sm border border-slate-200">
        <div>
          <h3 class="font-bold text-slate-900 text-base">BILINGUAL OFFICIAL NOTICE GENERATOR</h3>
          <p class="text-xs text-slate-500">Tamil (தமிழ்) & English side-by-side statutory relocation order preview.</p>
        </div>
        <div class="flex items-center space-x-3">
          <button onclick="window.print()" class="px-4 py-2 bg-indigo-900 hover:bg-indigo-800 text-white font-semibold text-xs rounded-xl shadow transition flex items-center space-x-2">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z"/></svg>
            <span>Print / Save PDF Notice</span>
          </button>
        </div>
      </div>

      <!-- Printable Notice Document -->
      <div id="printable-notice" class="bg-white border-2 border-slate-900 p-8 rounded-2xl shadow-xl space-y-6">
        <!-- Header -->
        <div class="text-center border-b-2 border-slate-900 pb-6">
          <div class="inline-block p-2 bg-indigo-900 text-white font-black text-xs rounded-lg mb-2">
            GREATER CHENNAI TOWN VENDING COMMITTEE (TVC)
          </div>
          <h1 class="text-xl font-extrabold text-slate-900 tracking-wide uppercase">TEMPORARY RESTRICTION & FAIR RELOCATION NOTICE</h1>
          <h2 class="text-base font-bold text-indigo-900 font-serif mt-0.5">தற்காலிக தடையாணை மற்றும் நியாயமான இடமாற்ற அறிவிக்கை</h2>
          <div class="flex justify-between items-center text-xs font-mono text-slate-600 mt-4 px-2">
            <span>Ref: TVC/RELOC/2026/087</span>
            <span>Issued: 20 August 2026</span>
            <span>Authority: Street Vendors Act Sec 18</span>
          </div>
        </div>

        <!-- Event & Restricted Zone Details Table -->
        <div class="grid grid-cols-2 md:grid-cols-4 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs">
          <div>
            <span class="text-slate-400 font-bold block">EVENT NAME</span>
            <span class="font-bold text-slate-900">${event.name}</span>
          </div>
          <div>
            <span class="text-slate-400 font-bold block">RESTRICTED ZONE</span>
            <span class="font-bold text-red-700">${event.affectedZone} (Temple Square)</span>
          </div>
          <div>
            <span class="text-slate-400 font-bold block">DATE & DURATION</span>
            <span class="font-bold text-slate-900">${event.startDate} | ${event.startTime} - ${event.endTime}</span>
          </div>
          <div>
            <span class="text-slate-400 font-bold block">DESTINATION ZONE</span>
            <span class="font-bold text-emerald-700">Zone Z12 (Exhibition Grounds)</span>
          </div>
        </div>

        <!-- Side by Side Bilingual Content -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2">
          <!-- Tamil Column -->
          <div class="p-4 bg-indigo-50/50 rounded-xl border border-indigo-100 space-y-3 font-serif">
            <h3 class="font-bold text-indigo-900 text-sm border-b border-indigo-200 pb-1">தமிழ் (Tamil Statutory Notice)</h3>
            <p class="text-xs text-slate-800 leading-relaxed font-medium">
              கோவில் திருவிழா காரணமாக <strong>மண்டலம் 07 (Zone Z07 - Kapaleeshwarar Temple Square)</strong> பகுதியில் தெரு விற்பனை நடவடிக்கை 25 ஆகஸ்ட் 2026 அன்று மாலை 5:00 மணி முதல் 11:00 மணி வரை தற்காலிகமாக கட்டுப்படுத்தப்பட்டுள்ளது.
            </p>
            <p class="text-xs text-slate-800 leading-relaxed">
              பாதிக்கப்பட்ட வியாபாரிகளுக்கு <strong>மண்டலம் 12 (Zone Z12 - Central Exhibition Grounds)</strong> பகுதியில் மாற்று இடம் ஒதுக்கப்பட்டுள்ளது. TVC தீர்மானம் #402 இன் படி இந்த முடிவு எடுக்கப்பட்டுள்ளது.
            </p>
            <div class="text-[11px] text-slate-600 bg-white p-2.5 rounded border border-indigo-100 space-y-1">
              <p><strong>வியாபாரி கடமைகள்:</strong></p>
              <ul class="list-disc pl-4 space-y-0.5">
                <li>ஒதுக்கப்பட்ட நேர இடைவெளியில் மட்டும் வியாபாரம் செய்ய வேண்டும்.</li>
                <li>ஆட்சேபனைகளை 24 மணி நேரத்திற்குள் செயலி மூலம் சமர்ப்பிக்கலாம்.</li>
              </ul>
            </div>
          </div>

          <!-- English Column -->
          <div class="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
            <h3 class="font-bold text-slate-900 text-sm border-b border-slate-200 pb-1">English (Official Translation)</h3>
            <p class="text-xs text-slate-800 leading-relaxed font-medium">
              Street vending activities in <strong>Zone Z07 (Temple Square)</strong> are temporarily restricted on 25 August 2026 from 5:00 PM to 11:00 PM due to the annual Temple Festival procession.
            </p>
            <p class="text-xs text-slate-800 leading-relaxed">
              All 12 affected registered vendors are hereby allocated temporary spaces in <strong>Zone Z12 (Central Exhibition Grounds)</strong> under time-sharing protocols as per TVC Resolution #402.
            </p>
            <div class="text-[11px] text-slate-600 bg-white p-2.5 rounded border border-slate-200 space-y-1">
              <p><strong>Vendor Instructions:</strong></p>
              <ul class="list-disc pl-4 space-y-0.5">
                <li>Vending permitted only within assigned time-slot window.</li>
                <li>Objections may be raised via TVC Vendor Portal within 24 hours.</li>
              </ul>
            </div>
          </div>
        </div>

        <!-- Official Signatures -->
        <div class="pt-8 flex items-center justify-between border-t text-xs text-slate-700">
          <div class="text-center">
            <div class="w-32 h-10 border-b border-dashed border-slate-400 mb-1 flex items-end justify-center font-serif text-[11px] text-slate-400">
              [Digital Signature]
            </div>
            <p class="font-bold text-slate-900">R. Sundaram, IAS</p>
            <p class="text-[10px] text-slate-500">Member Secretary, TVC Committee</p>
          </div>
          
          <div class="text-right">
            <div class="p-2 bg-slate-100 rounded-lg text-[10px] font-mono text-slate-500 border inline-block">
              HASH: 8f9a7c3b2e11d04
            </div>
            <p class="text-[10px] text-slate-400 mt-1">Generated by SAMVADZONE AI Core</p>
          </div>
        </div>
      </div>
    </div>
  `;
}
