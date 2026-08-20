// SAMVADZONE Digital Certificate & QR Verification Component

function renderQRVerification(vendorId = 'V1001') {
  const vendor = store.getVendorById(vendorId) || store.getVendors()[0];

  return `
    <div class="max-w-4xl mx-auto p-4 space-y-6">
      <!-- Legal Disclaimer Banner -->
      <div class="p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-start space-x-3 text-amber-800 text-sm">
        <svg class="w-5 h-5 text-amber-600 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>
        <div>
          <strong class="font-semibold text-amber-900">DEMO / PROJECT CERTIFICATE NOTICE:</strong>
          <p class="mt-0.5 text-xs text-amber-700">This digital certificate is generated for hackathon demonstration and prototype testing purposes only. It is strictly not an official government licence or statutory document.</p>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- Certificate Card -->
        <div class="bg-white border-2 border-indigo-900/20 rounded-2xl p-6 shadow-xl relative overflow-hidden">
          <div class="absolute top-0 right-0 w-32 h-32 bg-indigo-50 rounded-bl-full -z-0 opacity-60"></div>
          
          <div class="relative z-10 flex items-center justify-between border-b pb-4 mb-4">
            <div>
              <span class="text-xs font-bold tracking-wider text-indigo-900 uppercase">TOWN VENDING COMMITTEE (TVC)</span>
              <h2 class="text-lg font-extrabold text-slate-900">DIGITAL VENDING CERTIFICATE</h2>
              <span class="inline-block mt-1 px-2 py-0.5 text-[10px] font-bold bg-amber-100 text-amber-800 rounded border border-amber-300">DEMO / PROJECT CERTIFICATE</span>
            </div>
            <div class="w-12 h-12 bg-indigo-900 text-white font-black text-xs rounded-xl flex items-center justify-center text-center shadow-md">
              TVC<br/>AUTH
            </div>
          </div>

          <div class="relative z-10 grid grid-cols-2 gap-4 text-xs">
            <div>
              <span class="text-slate-400 block font-medium">VENDOR ID</span>
              <span class="font-bold text-slate-800 text-sm">${vendor.id}</span>
            </div>
            <div>
              <span class="text-slate-400 block font-medium">FULL NAME</span>
              <span class="font-bold text-slate-800 text-sm">${vendor.name}</span>
            </div>
            <div>
              <span class="text-slate-400 block font-medium">BUSINESS CATEGORY</span>
              <span class="font-semibold text-slate-700">${vendor.businessType}</span>
            </div>
            <div>
              <span class="text-slate-400 block font-medium">ASSIGNED ZONE</span>
              <span class="font-semibold text-indigo-700">${vendor.currentZone}</span>
            </div>
            <div>
              <span class="text-slate-400 block font-medium">STATUS</span>
              <span class="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-bold bg-emerald-100 text-emerald-800">
                ● ${vendor.certificateStatus}
              </span>
            </div>
            <div>
              <span class="text-slate-400 block font-medium">ISSUE DATE</span>
              <span class="font-medium text-slate-700">${vendor.issueDate}</span>
            </div>
          </div>

          <!-- Simulated QR Code SVG -->
          <div class="relative z-10 mt-6 pt-4 border-t flex items-center justify-between">
            <div class="text-[11px] text-slate-500 space-y-1">
              <p>Cryptographically Verified Record</p>
              <p class="font-mono text-[10px] text-slate-400">${vendor.qrCodeData}</p>
            </div>
            <div class="p-2 bg-white border rounded-xl shadow-inner text-center">
              <!-- SVG QR Representation -->
              <svg class="w-20 h-20 text-slate-900" viewBox="0 0 100 100" fill="currentColor">
                <rect x="0" y="0" width="30" height="30" fill="black"/>
                <rect x="5" y="5" width="20" height="20" fill="white"/>
                <rect x="10" y="10" width="10" height="10" fill="black"/>
                
                <rect x="70" y="0" width="30" height="30" fill="black"/>
                <rect x="75" y="5" width="20" height="20" fill="white"/>
                <rect x="80" y="10" width="10" height="10" fill="black"/>
                
                <rect x="0" y="70" width="30" height="30" fill="black"/>
                <rect x="5" y="75" width="20" height="20" fill="white"/>
                <rect x="10" y="80" width="10" height="10" fill="black"/>
                
                <rect x="40" y="40" width="20" height="20" fill="black"/>
                <rect x="40" y="10" width="10" height="20" fill="black"/>
                <rect x="70" y="40" width="20" height="10" fill="black"/>
                <rect x="40" y="70" width="20" height="20" fill="black"/>
                <rect x="70" y="70" width="15" height="15" fill="black"/>
              </svg>
            </div>
          </div>
        </div>

        <!-- Live Scanner Simulator -->
        <div class="bg-slate-900 text-white rounded-2xl p-6 shadow-xl flex flex-col justify-between">
          <div>
            <div class="flex items-center space-x-2 text-indigo-400 font-bold text-sm mb-4">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v1m6 11h2m-6 0h-2v4m0-11v3m0 0h.01M12 12h4.01M16 20h4M4 12h4m12 0h.01M5 8h2a1 1 0 001-1V5a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1zm12 0h2a1 1 0 001-1V5a1 1 0 00-1-1h-2a1 1 0 00-1 1v2a1 1 0 001 1zM5 20h2a1 1 0 001-1v-2a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1z"/></svg>
              <span>FIELD OFFICER QR VERIFICATION SCANNER</span>
            </div>
            
            <p class="text-xs text-slate-300 mb-4">Select a Vendor to test live QR Verification status by TVC Field Officers:</p>

            <select id="qr-vendor-select" class="w-full bg-slate-800 border border-slate-700 rounded-xl p-3 text-sm text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 mb-6">
              ${store.getVendors().slice(0, 15).map(v => `<option value="${v.id}" ${v.id === vendor.id ? 'selected' : ''}>${v.id} - ${v.name} (${v.currentZone})</option>`).join('')}
            </select>

            <!-- Verification Status Display -->
            <div id="qr-verification-result" class="p-4 bg-emerald-950/80 border border-emerald-500/40 rounded-xl flex items-center space-x-4">
              <div class="w-12 h-12 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold text-xl">
                ✓
              </div>
              <div>
                <h4 class="font-bold text-emerald-300 text-sm">VENDOR VERIFIED / சரிபார்க்கப்பட்டது</h4>
                <p class="text-xs text-emerald-200 mt-0.5">Authentic Record for <strong>${vendor.name}</strong> (${vendor.id})</p>
                <p class="text-[11px] text-emerald-400/80 mt-1">Zone: ${vendor.currentZone} | Trade: ${vendor.businessType}</p>
              </div>
            </div>
          </div>

          <div class="mt-6 pt-4 border-t border-slate-800 text-[11px] text-slate-400 flex justify-between items-center">
            <span>TVC Security Hash: OK</span>
            <span class="text-indigo-400">Scan Timestamp: Just now</span>
          </div>
        </div>
      </div>
    </div>
  `;
}
