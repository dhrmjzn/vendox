// SAMVADZONE Initial Seed Data (50+ Vendors, 12 Zones, Events, Notifications, Audit Logs)

const initialZones = [
  { id: "Z01", name: "Mada Street North", lat: 13.0335, lng: 80.2690, capacity: 40, occupied: 32, status: "safe", allowed: ["Flowers & Puja", "Traditional Sweets"], timeSlots: ["06:00-14:00", "14:00-22:00"] },
  { id: "Z02", name: "Flower Market West", lat: 13.0320, lng: 80.2675, capacity: 50, occupied: 46, status: "warning", allowed: ["Flowers & Puja", "Vegetables & Fruits"], timeSlots: ["05:00-13:00", "13:00-21:00"] },
  { id: "Z03", name: "Bazaar Road East", lat: 13.0350, lng: 80.2710, capacity: 35, occupied: 35, status: "full", allowed: ["Apparel & Garments", "Footwear"], timeSlots: ["09:00-17:00", "17:00-22:00"] },
  { id: "Z04", name: "Station Approach South", lat: 13.0310, lng: 80.2725, capacity: 60, occupied: 42, status: "safe", allowed: ["Food & Beverage", "Snacks & Tea"], timeSlots: ["07:00-15:00", "15:00-23:00"] },
  { id: "Z05", name: "Heritage Arcade", lat: 13.0365, lng: 80.2680, capacity: 30, occupied: 28, status: "warning", allowed: ["Handicrafts", "Souvenirs"], timeSlots: ["10:00-18:00", "18:00-22:00"] },
  { id: "Z06", name: "Bus Stand Complex", lat: 13.0295, lng: 80.2660, capacity: 45, occupied: 39, status: "safe", allowed: ["Food & Beverage", "Books & News"], timeSlots: ["06:00-14:00", "14:00-22:00"] },
  { id: "Z07", name: "Temple Square (Festival Hub)", lat: 13.0340, lng: 80.2685, capacity: 55, occupied: 52, status: "restricted", allowed: ["Flowers & Puja", "Food & Beverage", "Toys"], timeSlots: ["06:00-14:00", "14:00-23:00"] },
  { id: "Z08", name: "Suburban Arcade", lat: 13.0380, lng: 80.2730, capacity: 40, occupied: 22, status: "safe", allowed: ["Apparel & Garments", "Electronics Accessories"], timeSlots: ["09:00-21:00"] },
  { id: "Z09", name: "South Canal Bank", lat: 13.0280, lng: 80.2700, capacity: 30, occupied: 15, status: "safe", allowed: ["Vegetables & Fruits"], timeSlots: ["05:00-13:00"] },
  { id: "Z10", name: "Gandhi Park Outer", lat: 13.0390, lng: 80.2650, capacity: 45, occupied: 20, status: "safe", allowed: ["Food & Beverage", "Ice Creams & Snacks"], timeSlots: ["12:00-22:00"] },
  { id: "Z11", name: "North Bridge Promenade", lat: 13.0410, lng: 80.2695, capacity: 35, occupied: 12, status: "safe", allowed: ["Toys & Gifts", "Handicrafts"], timeSlots: ["10:00-22:00"] },
  { id: "Z12", name: "Central Exhibition Grounds (Relocation Site)", lat: 13.0375, lng: 80.2620, capacity: 80, occupied: 18, status: "safe", allowed: ["All Business Types"], timeSlots: ["04:00-12:00", "12:00-18:00", "17:00-23:00"] }
];

const businessTypesList = [
  "Flowers & Puja",
  "Food & Beverage",
  "Apparel & Garments",
  "Vegetables & Fruits",
  "Handicrafts",
  "Snacks & Tea",
  "Toys & Gifts"
];

// Generate 50 realistic vendors
function generateInitialVendors() {
  const vendors = [];
  const tamilFirstNames = ["Murugan", "Kannan", "Karthik", "Raman", "Velu", "Selvam", "Lakshmi", "Meena", "Saraswathi", "Anitha", "Ganesan", "Senthil", "Sundar", "Bhavani", "Dinesh", "Vijay", "Deepa", "Kavitha", "Rajesh", "Priya"];
  const tamilLastNames = ["Kumar", "Mani", "Nathan", "Rajan", "Devi", "Pillai", "Chettiar", "Gounder", "Naidu", "Subramanian"];

  for (let i = 1; i <= 50; i++) {
    const id = `V${1000 + i}`;
    const fn = tamilFirstNames[(i - 1) % tamilFirstNames.length];
    const ln = tamilLastNames[(i - 1) % tamilLastNames.length];
    const name = `${fn} ${ln}`;
    const phone = `+91 9840${String(100000 + i * 372).slice(-6)}`;
    const age = 28 + (i % 32);
    const bType = businessTypesList[(i - 1) % businessTypesList.length];
    
    // Assign vendors to initial zones. First 12 vendors go to Z07 (Temple Square)
    let zoneId = `Z${String(((i - 1) % 10) + 1).padStart(2, '0')}`;
    if (i <= 12) {
      zoneId = "Z07"; // Affected zone for Flagship Temple Festival Scenario
    }

    vendors.push({
      id: id,
      name: name,
      phone: phone,
      email: `${fn.toLowerCase()}.${ln.toLowerCase()}@vender.org`,
      age: age,
      businessType: bType,
      currentZone: zoneId,
      preferredZones: [zoneId === "Z07" ? "Z12" : "Z01", "Z04"],
      preferredTimeSlots: ["17:00-23:00", "09:00-17:00"],
      status: "Active",
      certificateStatus: "Valid",
      issueDate: "2024-01-15",
      qrCodeData: `SAMVADZONE-CERT-${id}-${bType.replace(/ /g, '_')}`,
      registrationDate: "2022-03-10",
      assignedTemporaryZone: null,
      assignmentStatus: "Normal" // Normal, Pending_Relocation, Relocated, Objected
    });
  }
  return vendors;
}

const initialEvents = [
  {
    id: "EVT-2026-001",
    name: "Kapaleeshwarar Temple Annual Chariot Festival",
    type: "Temple Festival",
    affectedZone: "Z07",
    startDate: "2026-08-25",
    endDate: "2026-08-25",
    startTime: "17:00",
    endTime: "23:00",
    reason: "Mass crowd gathering, security protocol & chariot procession route clearance.",
    temporaryRestriction: "Strict Vending Restriction",
    status: "Active",
    createdBy: "TVC Admin (Commissioner R. Sundaram)",
    createdAt: "2026-08-20 09:30 AM"
  },
  {
    id: "EVT-2026-002",
    name: "Bazaar Road Smart City Underground Cable Works",
    type: "Road Work",
    affectedZone: "Z03",
    startDate: "2026-09-01",
    endDate: "2026-09-03",
    startTime: "08:00",
    endTime: "18:00",
    reason: "TNEB high-voltage cable trenching.",
    temporaryRestriction: "Partial Relocation Required",
    status: "Upcoming",
    createdBy: "TVC Staff (Engineer M. Karthik)",
    createdAt: "2026-08-19 04:15 PM"
  }
];

const initialNotifications = [
  {
    id: "NOTIF-901",
    vendorId: "V1001",
    vendorName: "Murugan Kumar",
    title: "Temporary Relocation Notice / தற்காலிக இடமாற்ற அறிவிப்பு",
    message: "Temple Festival affects Zone Z07 on 25 Aug (5:00 PM - 11:00 PM). Assigned to Zone Z12 (Central Exhibition Grounds). / கோவில் திருவிழா காரணமாக 07 பகுதியில் இருந்து Z12 மண்டலத்திற்கு தற்காலிகமாக மாற்றப்பட்டுள்ளீர்கள்.",
    type: "Urgent",
    status: "Unread",
    date: "2026-08-20 10:00 AM",
    channel: "In-App & SMS"
  },
  {
    id: "NOTIF-902",
    vendorId: "V1002",
    vendorName: "Kannan Mani",
    title: "Temporary Relocation Notice / தற்காலிக இடமாற்ற அறிவிப்பு",
    message: "Temple Festival affects Zone Z07 on 25 Aug (5:00 PM - 11:00 PM). Assigned to Zone Z12 (Central Exhibition Grounds).",
    type: "Urgent",
    status: "Unread",
    date: "2026-08-20 10:00 AM",
    channel: "In-App & WhatsApp"
  }
];

const initialObjections = [
  {
    id: "OBJ-501",
    vendorId: "V1005",
    vendorName: "Velu Chettiar",
    eventId: "EVT-2026-001",
    originalZone: "Z07",
    recommendedZone: "Z12",
    reason: "Too far from customer base (4.2 km displacement)",
    comments: "My fresh flower business requires proximity to temple entry. Central Exhibition Grounds lacks foot traffic for morning buyers.",
    submittedDate: "2026-08-20 11:15 AM",
    status: "Pending Review"
  }
];

const initialAuditLogs = [
  {
    id: "LOG-1001",
    timestamp: "2026-08-20 09:30:12",
    user: "TVC Admin (Commissioner R. Sundaram)",
    action: "CREATE_EVENT",
    entity: "Event: EVT-2026-001",
    oldValue: "None",
    newValue: "Temple Festival restriction created for Zone Z07 (25 Aug 17:00-23:00)"
  },
  {
    id: "LOG-1002",
    timestamp: "2026-08-20 09:35:45",
    user: "TVC Relocation AI Engine v2.4",
    action: "DETECT_AFFECTED_VENDORS",
    entity: "Zone Z07",
    oldValue: "0 affected",
    newValue: "12 Vendors (V1001 to V1012) flagged for relocation"
  }
];
