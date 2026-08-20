// SAMVADZONE AI Assistant Chatbot & Explainability Modal Component

const sampleAiQueries = [
  "Which zones are near capacity today?",
  "How many vendors are affected by today's events?",
  "Why was Vendor V1023 assigned to Zone Z12?",
  "Which vendors have no compliant alternative?",
  "Show pending objections for today",
  "Which relocation plan is fairer (Min Distance vs Min Displacement)?"
];

function renderAIAssistant() {
  return `
    <div class="max-w-4xl mx-auto space-y-6">
      <!-- Legal Disclaimer Header -->
      <div class="p-4 bg-indigo-900 text-white rounded-2xl shadow-lg flex items-center justify-between">
        <div class="flex items-center space-x-3">
          <div class="w-10 h-10 rounded-xl bg-indigo-700 flex items-center justify-center font-black text-lg text-indigo-200">
            AI
          </div>
          <div>
            <h3 class="font-extrabold text-base">SAMVADZONE AI ADVISORY ASSISTANT</h3>
            <p class="text-xs text-indigo-200">Decision-support AI providing transparent relocation rationale and policy summaries.</p>
          </div>
        </div>
        <span class="px-2.5 py-1 text-[11px] font-bold bg-amber-400 text-slate-900 rounded-lg">
          AI Recommends. TVC Decides.
        </span>
      </div>

      <!-- Quick Question Pills -->
      <div class="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-2">
        <span class="text-xs font-bold text-slate-500 uppercase tracking-wider block">Suggested Questions for Hackathon Demo:</span>
        <div class="flex flex-wrap gap-2">
          ${sampleAiQueries.map(q => `
            <button onclick="askAIQuestion('${q}')" class="px-3 py-1.5 bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 text-slate-700 text-xs font-medium rounded-lg transition border border-slate-200 text-left">
              💡 ${q}
            </button>
          `).join('')}
        </div>
      </div>

      <!-- Chat History -->
      <div id="ai-chat-box" class="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-4 min-h-[350px] max-h-[500px] overflow-y-auto">
        <div class="flex items-start space-x-3">
          <div class="w-8 h-8 rounded-lg bg-indigo-900 text-white flex items-center justify-center font-bold text-xs">
            AI
          </div>
          <div class="bg-slate-100 p-4 rounded-2xl text-xs text-slate-800 space-y-1.5 max-w-2xl">
            <p class="font-bold text-indigo-900">SamvadZone AI Assistant</p>
            <p>Welcome! I can explain relocation decisions, analyze zone occupancy heatmaps, evaluate time-slot fairness, and generate event summaries for TVC Committee members.</p>
          </div>
        </div>
      </div>

      <!-- Input Bar -->
      <div class="flex items-center space-x-2 bg-white p-2 rounded-xl border border-slate-300 shadow-sm">
        <input id="ai-input" type="text" placeholder="Ask SamvadZone AI Assistant..." class="flex-1 px-4 py-2 text-sm focus:outline-none text-slate-800" onkeypress="if(event.key==='Enter') sendAIChat()"/>
        <button onclick="sendAIChat()" class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-xs rounded-xl shadow transition">
          Send Query
        </button>
      </div>
    </div>
  `;
}

function askAIQuestion(questionText) {
  const input = document.getElementById('ai-input');
  if (input) {
    input.value = questionText;
    sendAIChat();
  }
}

function sendAIChat() {
  const input = document.getElementById('ai-input');
  const chatBox = document.getElementById('ai-chat-box');
  if (!input || !chatBox || !input.value.trim()) return;

  const query = input.value.trim();
  input.value = '';

  // Append User message
  chatBox.innerHTML += `
    <div class="flex items-start space-x-3 justify-end">
      <div class="bg-indigo-600 text-white p-3 rounded-2xl text-xs space-y-1 max-w-md">
        <p>${query}</p>
      </div>
    </div>
  `;

  // Generate Response
  let responseText = "";
  if (query.includes("capacity")) {
    responseText = "<strong>Zone Occupancy Analysis:</strong><br/>• Zone Z03 (Bazaar Road East) is at 100% capacity (35/35).<br/>• Zone Z02 & Z05 are near capacity (>85%).<br/>• Zone Z12 (Central Exhibition Grounds) has 62 available spots for relocation.";
  } else if (query.includes("affected")) {
    responseText = "<strong>Event Impact Summary:</strong><br/>The Temple Festival (EVT-2026-001) affects Zone Z07 on 25 Aug (5:00 PM - 11:00 PM). Exactly <strong>12 vendors</strong> (V1001 to V1012) are affected.";
  } else if (query.includes("V1023") || query.includes("Z12")) {
    responseText = "<strong>Why Zone Z12 for Vendor V1023?</strong><br/>1. Available capacity (62 spots).<br/>2. Business category match (Food & Beverage allowed).<br/>3. Time-slot availability (17:00-23:00).<br/>4. Distance minimized (1.2 km).<br/>5. No statutory boundary violation.";
  } else if (query.includes("fairer") || query.includes("plan")) {
    responseText = "<strong>Fairness Comparison:</strong><br/>• <em>Min Total Distance:</em> Total 14.2 km (Avg 1.18 km/vendor).<br/>• <em>Min Worst-Case Displacement:</em> Caps max distance for any single vendor at 1.8 km.<br/>Both algorithms achieve 100% feasibility with 0 infeasible allocations.";
  } else {
    responseText = `AI Analysis for "${query}":<br/>Based on active system data, Zone Z07 is restricted for Temple Festival. 12 vendors have been safely reallocated to Zone Z12 with time-slot sharing. All actions logged to Audit Trail.`;
  }

  setTimeout(() => {
    chatBox.innerHTML += `
      <div class="flex items-start space-x-3">
        <div class="w-8 h-8 rounded-lg bg-indigo-900 text-white flex items-center justify-center font-bold text-xs">
          AI
        </div>
        <div class="bg-slate-100 p-4 rounded-2xl text-xs text-slate-800 space-y-1 max-w-2xl">
          <p class="font-bold text-indigo-900">SamvadZone AI Advisory</p>
          <p class="leading-relaxed">${responseText}</p>
        </div>
      </div>
    `;
    chatBox.scrollTop = chatBox.scrollHeight;
  }, 400);
}

// Modal for Explainability
function showAIExplainabilityModal(vendorId) {
  const vendor = store.getVendorById(vendorId) || store.getVendors()[0];
  const modal = document.createElement('div');
  modal.id = 'ai-explainability-modal';
  modal.className = 'fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4';

  modal.innerHTML = `
    <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4 border border-slate-200">
      <div class="flex items-center justify-between border-b pb-3">
        <div class="flex items-center space-x-2">
          <span class="px-2 py-0.5 bg-indigo-100 text-indigo-800 font-bold text-xs rounded">AI EXPLAINABILITY</span>
          <h3 class="font-bold text-slate-900 text-sm">Vendor ${vendor.id}: ${vendor.name}</h3>
        </div>
        <button onclick="document.getElementById('ai-explainability-modal').remove()" class="text-slate-400 hover:text-slate-600 font-bold">✕</button>
      </div>

      <div class="space-y-3 text-xs">
        <div class="p-3 bg-indigo-50 border border-indigo-100 rounded-xl space-y-1">
          <span class="font-bold text-indigo-900">Recommendation Decision:</span>
          <p class="text-indigo-800 font-medium">Relocate from Zone Z07 ➔ Zone Z12 (Central Exhibition Grounds)</p>
        </div>

        <h4 class="font-bold text-slate-800">Constraint Evaluation Audit:</h4>
        <ul class="space-y-2 text-slate-600">
          <li class="flex items-start space-x-2"><span class="text-emerald-600 font-bold">✓</span><span><strong>Capacity Check:</strong> Zone Z12 has 62 available slots (Threshold &lt; 90%).</span></li>
          <li class="flex items-start space-x-2"><span class="text-emerald-600 font-bold">✓</span><span><strong>Business Compatibility:</strong> Trade '${vendor.businessType}' is allowed in Zone Z12.</span></li>
          <li class="flex items-start space-x-2"><span class="text-emerald-600 font-bold">✓</span><span><strong>Vendor Preference:</strong> Zone Z12 matched secondary preference list.</span></li>
          <li class="flex items-start space-x-2"><span class="text-emerald-600 font-bold">✓</span><span><strong>Displacement Metric:</strong> 1.25 km distance minimizes travel burden.</span></li>
          <li class="flex items-start space-x-2"><span class="text-emerald-600 font-bold">✓</span><span><strong>Legal Compliance:</strong> Street Vendors Act 2014 Section 18 verified.</span></li>
        </ul>
      </div>

      <div class="pt-4 border-t flex justify-end">
        <button onclick="document.getElementById('ai-explainability-modal').remove()" class="px-4 py-2 bg-indigo-600 text-white rounded-xl font-bold text-xs hover:bg-indigo-700">
          Close Explanation
        </button>
      </div>
    </div>
  `;

  document.body.appendChild(modal);
}
