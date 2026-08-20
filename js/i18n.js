// SAMVADZONE Internationalization Engine (English & Tamil)
const translations = {
  en: {
    appTitle: "SAMVADZONE",
    tagline: "Smart, Legal & Fair Street-Vendor Daily Management & Relocation Platform",
    subTagline: "Helping Town Vending Committees (TVCs) manage vendors, respond to public events, and recommend fair temporary relocation.",
    roleAdmin: "TVC Admin",
    roleStaff: "TVC Staff",
    roleVendor: "Vendor (Mobile View)",
    langToggle: "தமிழ்",
    demoModeBtn: "Hackathon Demo Simulator",
    resetDemo: "Reset Demo State",
    
    // Nav Items
    navOverview: "Overview",
    navVendors: "Vendor Management",
    navZones: "Zone Management",
    navEvents: "Events & Restrictions",
    navRelocation: "Smart Relocation Engine",
    navMap: "GIS Map View",
    navNotifications: "Notification Center",
    navObjections: "Objections Review",
    navApprovals: "TVC Approval Workflow",
    navAnalytics: "Analytics & Reports",
    navAudit: "Audit Trail Log",
    navNotice: "Bilingual Notice Generator",
    navQR: "QR Certificate Verification",
    navAI: "AI Assistant & Explainability",
    navSettings: "Settings / Language",

    // Dashboard Cards
    totalVendors: "Total Registered Vendors",
    activeVendors: "Active Vendors Today",
    availableCapacity: "Available Zone Capacity",
    activeEvents: "Active Public Events",
    affectedVendors: "Vendors Affected by Restrictions",
    pendingObjections: "Pending Vendor Objections",
    pendingApprovals: "Pending TVC Approvals",
    infeasibleVendors: "Infeasible Allocations",

    // Statuses
    statusActive: "Active",
    statusRestricted: "Restricted",
    statusSafe: "Safe Capacity",
    statusWarning: "Near Capacity (>85%)",
    statusFull: "Full Capacity (100%)",
    statusPending: "Pending Review",
    statusAccepted: "Accepted",
    statusObjected: "Objection Raised",
    statusApproved: "Approved by TVC",

    // Buttons & Actions
    btnCreateEvent: "+ Create Restriction Event",
    btnRunRelocation: "Run AI Relocation Engine",
    btnSendNotifications: "Dispatch Notifications",
    btnAcceptAssignment: "Accept Assignment",
    btnRaiseObjection: "Raise Objection",
    btnApprove: "Approve Plan",
    btnGenerateNotice: "Generate Official Notice",
    btnPrintNotice: "Print / Save PDF",
    btnVerifyQR: "Scan QR Code",
    btnAskAI: "Ask AI Assistant",

    // Flagship Demo Banner
    demoBarTitle: "🏆 HACKATHON DEMO SIMULATOR FLOW:",
    step1: "1. Create Festival Event",
    step2: "2. Auto-Detect Affected (12)",
    step3: "3. Run AI Relocation",
    step4: "4. Send Notifications",
    step5: "5. Vendor Mobile Action",
    step6: "6. TVC Review & Approval",
    step7: "7. Bilingual Notice",

    // Notice Generator Text
    officialNoticeTitle: "TOWN VENDING COMMITTEE (TVC) OFFICIAL NOTICE",
    noticeRef: "Ref No: TVC/TEMPLE-FEST/2026/087",
    noticeDate: "Date: 25 August 2026",
    tamilNoticeSample: "கோவில் திருவிழா காரணமாக 07 பகுதியில் விற்பனை நடவடிக்கை மாலை 5:00 மணி முதல் 11:00 மணி வரை தற்காலிகமாக கட்டுப்படுத்தப்பட்டுள்ளது.",
    englishNoticeSample: "Street vending activities in Zone Z07 are temporarily restricted on 25 August 2026 from 5:00 PM to 11:00 PM due to the Temple Festival. Affected vendors are relocated to Zone Z12 as per TVC Resolution #402."
  },
  ta: {
    appTitle: "சம்வாட் ஜோன் (SAMVADZONE)",
    tagline: "தெரு வியாபாரிகள் தினசரி மேலாண்மை மற்றும் நியாயமான தற்காலிக இடமாற்ற தளம்",
    subTagline: "நகர விற்பனை குழுக்கள் (TVC) வியாபாரிகளை நிர்வகிக்கவும், நிகழ்ச்சிகளின் போது தற்காலிக இடமாற்றங்களை மேற்கொள்ளவும் உதவுகிறது.",
    roleAdmin: "TVC நிர்வாகி",
    roleStaff: "TVC பணியாளர்",
    roleVendor: "வியாபாரி (கைபேசி வடிவம்)",
    langToggle: "English",
    demoModeBtn: "ஹேக்கத்தான் செயல்முறை விளக்கம்",
    resetDemo: "நிலையை மீட்டமை",

    // Nav Items
    navOverview: "முகப்பு மேலோட்டம்",
    navVendors: "வியாபாரிகள் மேலாண்மை",
    navZones: "விற்பனை மண்டலங்கள்",
    navEvents: "நிகழ்ச்சிகள் & கட்டுப்பாடுகள்",
    navRelocation: "ஸ்மார்ட் இடமாற்ற எஞ்சின்",
    navMap: "வரைபடம் (GIS Map)",
    navNotifications: "அறிவிப்பு மையம்",
    navObjections: "எதிர்ப்பு முறையீடுகள்",
    navApprovals: "TVC ஒப்புதல் பணிப்பாய்வு",
    navAnalytics: "பகுப்பாய்வு அறிக்கைகள்",
    navAudit: "தணிக்கை பதிவு",
    navNotice: "இருமொழி அறிவிப்பு தயாரிப்பி",
    navQR: "QR சான்றிதழ் சரிபார்ப்பு",
    navAI: "செயற்கை நுண்ணறிவு உதவி",
    navSettings: "அமைப்புகள் / மொழி",

    // Dashboard Cards
    totalVendors: "மொத்த பதிவுசெய்த வியாபாரிகள்",
    activeVendors: "இன்று இயங்கும் வியாபாரிகள்",
    availableCapacity: "கிடைக்கும் மண்டல கொள்ளளவு",
    activeEvents: "செயலில் உள்ள நிகழ்ச்சிகள்",
    affectedVendors: "பாதிக்கப்பட்ட வியாபாரிகள்",
    pendingObjections: "நிலுவையில் உள்ள ஆட்சேபனைகள்",
    pendingApprovals: "TVC ஒப்புதலுக்கு காத்திருப்பவை",
    infeasibleVendors: "இடமாற்றம் செய்ய முடியாதவை",

    // Statuses
    statusActive: "செயலில் உள்ளது",
    statusRestricted: "கட்டுப்படுத்தப்பட்டது",
    statusSafe: "பாதுகாப்பான கொள்ளளவு",
    statusWarning: "நிறையும் நிலையில் (>85%)",
    statusFull: "முழு கொள்ளளவு (100%)",
    statusPending: "பரிசீலனையில் உள்ளது",
    statusAccepted: "ஏற்றுக்கொள்ளப்பட்டது",
    statusObjected: "ஆட்சேபனை தெரிவிக்கப்பட்டது",
    statusApproved: "TVC ஆல் அங்கீகரிக்கப்பட்டது",

    // Buttons & Actions
    btnCreateEvent: "+ கட்டுப்பாட்டு நிகழ்வை உருவாக்கு",
    btnRunRelocation: "AI இடமாற்றத்தை இயக்கு",
    btnSendNotifications: "அறிவிப்புகளை அனுப்பு",
    btnAcceptAssignment: "இடத்தை ஏற்றுக்கொள்",
    btnRaiseObjection: "ஆட்சேபனை தெரிவி",
    btnApprove: "திட்டத்திற்கு ஒப்புதல் அளி",
    btnGenerateNotice: "அதிகாரப்பூர்வ அறிவிப்பை உருவாக்கு",
    btnPrintNotice: "அச்சிடுக / PDF சேமி",
    btnVerifyQR: "QR குறியீட்டை சரிபார்",
    btnAskAI: "AI உதவியாளரிடம் கேள்",

    // Flagship Demo Banner
    demoBarTitle: "🏆 ஹேக்கத்தான் செயல்முறை படிநிலைகள்:",
    step1: "1. விழாவை உருவாக்கு",
    step2: "2. பாதிக்கப்பட்டவர்களை கண்டறி (12)",
    step3: "3. AI இடமாற்றம் இயக்கு",
    step4: "4. அறிவிப்புகளை அனுப்பு",
    step5: "5. வியாபாரி பதில் அளித்தல்",
    step6: "6. TVC பரிசீலனை & ஒப்புதல்",
    step7: "7. இருமொழி அறிவிப்பு",

    // Notice Generator Text
    officialNoticeTitle: "நகர விற்பனை குழு (TVC) அதிகாரப்பூர்வ அறிவிப்பு",
    noticeRef: "குறிப்பு எண்: TVC/TEMPLE-FEST/2026/087",
    noticeDate: "நாள்: 25 ஆகஸ்ட் 2026",
    tamilNoticeSample: "கோவில் திருவிழா காரணமாக 07 பகுதியில் விற்பனை நடவடிக்கை மாலை 5:00 மணி முதல் 11:00 மணி வரை தற்காலிகமாக கட்டுப்படுத்தப்பட்டுள்ளது.",
    englishNoticeSample: "Street vending activities in Zone Z07 are temporarily restricted on 25 August 2026 from 5:00 PM to 11:00 PM due to the Temple Festival. Affected vendors are relocated to Zone Z12 as per TVC Resolution #402."
  }
};

let currentLang = 'en';

function setLanguage(lang) {
  currentLang = lang;
  document.documentElement.lang = lang;
  document.querySelectorAll('[data-i18n]').forEach(elem => {
    const key = elem.getAttribute('data-i18n');
    if (translations[lang] && translations[lang][key]) {
      elem.textContent = translations[lang][key];
    }
  });
  // Trigger custom event for dynamic components
  window.dispatchEvent(new CustomEvent('languageChanged', { detail: { lang } }));
}

function t(key) {
  return (translations[currentLang] && translations[currentLang][key]) || (translations['en'][key] || key);
}
