// SAMVADZONE Smart Relocation Engine & Fairness Comparison Component

function renderRelocationEngine() {
  const plan = store.activeOptimizationPlan || store.runRelocationOptimization('MIN_DISTANCE');
  const metrics = plan.metrics;

  return `
    <div class="space-y-6">
      <!-- Title & Algorithm Controls -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
        <div>
          <h2 class="text-xl font-bold text-slate-900 flex items-center space-x-2">
            <svg class="w-6 h-6 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z"/></svg>
            <span>SMART RELOCATION ENGINE (OR-TOOLS OPTIMIZER)</span>
          </h2>
          <p class="text-xs text-slate-500 mt-1">Multi-objective constrained relocation optimization engine balancing vendor preference, distance & time-slot fairness.</p>
        </div>

        <div class="flex items-center space-x-3 bg-slate-100 p-1.5 rounded-xl text-xs font-semibold">
          <button onclick="switchOptimizationMode('MIN_DISTANCE')" class="px-3 py-1.5 rounded-lg transition ${plan.mode === 'MIN_DISTANCE' ? 'bg-indigo-600 text-white shadow' : 'text-slate-600 hover:text-slate-900'}">
            Min Total Distance
          </button>
          <button onclick="switchOptimizationMode('MIN_DISPLACEMENT')" class="px-3 py-1.5 rounded-lg transition ${plan.mode === 'MIN_DISPLACEMENT' ? 'bg-indigo-600 text-white shadow' : 'text-slate-600 hover:text-slate-900'}">
            Min Worst-Case Displacement
          </button>
        </div>
      </div>

      <!-- Relocation Pipeline Visual Steps -->
      <div class="grid grid-cols-2 md:grid-cols-7 gap-2 text-center text-xs">
        <div class="p-3 bg-white border border-indigo-200 rounded-xl shadow-sm">
          <span class="block text-[10px] text-indigo-500 font-bold uppercase">STEP 1</span>
          <span class="font-bold text-slate-800">12 Affected Vendors</span>
        </div>
        <div class="p-3 bg-white border border-slate-200 rounded-xl shadow-sm">
          <span class="block text-[10px] text-slate-400 font-bold uppercase">STEP 2</span>
          <span class="font-bold text-slate-800">Zone Z12 Capacity Check</span>
        </div>
        <div class="p-3 bg-white border border-slate-200 rounded-xl shadow-sm">
          <span class="block text-[10px] text-slate-400 font-bold uppercase">STEP 3</span>
          <span class="font-bold text-slate-800">Trade Compatibility</span>
        </div>
        <div class="p-3 bg-white border border-slate-200 rounded-xl shadow-sm">
          <span class="block text-[10px] text-slate-400 font-bold uppercase">STEP 4</span>
          <span class="font-bold text-slate-800">Vendor Preferences</span>
        </div>
        <div class="p-3 bg-white border border-slate-200 rounded-xl shadow-sm">
          <span class="block text-[10px] text-slate-400 font-bold uppercase">STEP 5</span>
          <span class="font-bold text-slate-800">Time-Slot Sharing</span>
        </div>
        <div class="p-3 bg-white border border-slate-200 rounded-xl shadow-sm">
          <span class="block text-[10px] text-slate-400 font-bold uppercase">STEP 6</span>
          <span class="font-bold text-slate-800">Legal Boundary Constraint</span>
        </div>
        <div class="p-3 bg-indigo-900 text-white rounded-xl shadow-md col-span-2 md:col-span-1">
          <span class="block text-[10px] text-indigo-200 font-bold uppercase">STEP 7</span>
          <span class="font-bold">Recommended Matrix</span>
        </div>
      </div>

      <!-- Optimization Metrics Summary Cards -->
      <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div class="p-4 bg-white rounded-xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium">Assigned Vendors</span>
          <span class="block text-2xl font-extrabold text-indigo-600 mt-1">${metrics.totalVendorsAssigned} / 12</span>
        </div>
        <div class="p-4 bg-white rounded-xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium">Total Relocation Dist.</span>
          <span class="block text-2xl font-extrabold text-slate-800 mt-1">${metrics.totalDistanceKm} km</span>
        </div>
        <div class="p-4 bg-white rounded-xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium">Average Displacement</span>
          <span class="block text-2xl font-extrabold text-emerald-600 mt-1">${metrics.averageDistanceKm} km</span>
        </div>
        <div class="p-4 bg-white rounded-xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium">Worst-Case Displacement</span>
          <span class="block text-2xl font-extrabold text-amber-600 mt-1">${metrics.worstCaseDisplacementKm} km</span>
        </div>
        <div class="p-4 bg-white rounded-xl border border-slate-200 shadow-sm">
          <span class="text-xs text-slate-500 font-medium">Infeasible Allocations</span>
          <span class="block text-2xl font-extrabold text-emerald-700 mt-1">${metrics.infeasibleVendorsCount} (0%)</span>
        </div>
      </div>

      <!-- Time-Slot Sharing & Assignments Table -->
      <div class="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
        <div class="p-5 border-b flex items-center justify-between">
          <h3 class="font-bold text-slate-900 text-sm">FAIRNESS & TIME-SLOT SHARING MATRIX (ZONE Z12)</h3>
          <span class="text-xs px-2.5 py-1 bg-indigo-50 text-indigo-700 rounded-full font-semibold">100% Compliant</span>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-50 text-slate-500 font-semibold border-b">
              <tr>
                <th class="p-3">Vendor ID</th>
                <th class="p-3">Vendor Name</th>
                <th class="p-3">Trade Category</th>
                <th class="p-3">Original Zone</th>
                <th class="p-3">Assigned Zone</th>
                <th class="p-3">Shared Time-Slot</th>
                <th class="p-3">Displacement</th>
                <th class="p-3">Fairness Score</th>
                <th class="p-3 text-right">AI Explainability</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
              ${plan.assignments.map(a => `
                <tr class="hover:bg-slate-50">
                  <td class="p-3 font-mono font-bold text-indigo-900">${a.vendorId}</td>
                  <td class="p-3 font-medium text-slate-900">${a.vendorName}</td>
                  <td class="p-3 text-slate-600">${a.businessType}</td>
                  <td class="p-3 font-semibold text-red-600 bg-red-50/50 rounded">${a.originalZone}</td>
                  <td class="p-3 font-semibold text-emerald-700 bg-emerald-50/50 rounded">${a.recommendedZone}</td>
                  <td class="p-3 font-medium text-indigo-700">${a.timeSlot}</td>
                  <td class="p-3 font-mono">${a.displacementKm} km</td>
                  <td class="p-3"><span class="px-2 py-0.5 bg-emerald-100 text-emerald-800 font-bold rounded">${a.fairnessScore}</span></td>
                  <td class="p-3 text-right">
                    <button onclick="showAIExplainabilityModal('${a.vendorId}')" class="px-2.5 py-1 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 font-medium rounded-lg transition">
                      Why this?
                    </button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}
