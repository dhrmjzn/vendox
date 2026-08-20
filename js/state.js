// SAMVADZONE Global State Engine & Mock Backend API Service Layer

class Store {
  constructor() {
    this.vendors = generateInitialVendors();
    this.zones = JSON.parse(JSON.stringify(initialZones));
    this.events = JSON.parse(JSON.stringify(initialEvents));
    this.notifications = JSON.parse(JSON.stringify(initialNotifications));
    this.objections = JSON.parse(JSON.stringify(initialObjections));
    this.auditLogs = JSON.parse(JSON.stringify(initialAuditLogs));
    
    this.currentRole = 'TVC_ADMIN'; // 'TVC_ADMIN', 'TVC_STAFF', 'VENDOR'
    this.selectedVendorId = 'V1001'; // Default vendor for Vendor Mobile View
    this.currentView = 'overview'; // active view ID
    this.activeOptimizationPlan = null;
    this.detectedAffectedVendors = [];
  }

  // --- Vendors ---
  getVendors() { return this.vendors; }
  getVendorById(id) { return this.vendors.find(v => v.id === id); }

  // --- Zones ---
  getZones() { return this.zones; }
  getZoneById(id) { return this.zones.find(z => z.id === id); }

  // --- Events ---
  getEvents() { return this.events; }

  // --- Core Hackathon Relocation Pipeline Methods ---

  // 1. Detect Affected Vendors
  detectAffectedVendors(eventId = "EVT-2026-001") {
    const event = this.events.find(e => e.id === eventId) || this.events[0];
    const affectedZoneId = event.affectedZone;

    this.detectedAffectedVendors = this.vendors.filter(v => v.currentZone === affectedZoneId);
    
    this.addAuditLog(
      "TVC Staff",
      "DETECT_AFFECTED_VENDORS",
      `Event ${eventId} / Zone ${affectedZoneId}`,
      "Unprocessed",
      `${this.detectedAffectedVendors.length} Vendors Detected (V1001-V1012)`
    );

    return {
      event,
      affectedCount: this.detectedAffectedVendors.length,
      vendors: this.detectedAffectedVendors
    };
  }

  // 2. Run OR-Tools Smart Relocation Optimization
  runRelocationOptimization(mode = 'MIN_DISTANCE') {
    const affected = this.detectedAffectedVendors.length > 0 ? this.detectedAffectedVendors : this.vendors.filter(v => v.currentZone === 'Z07');
    const destZone = this.zones.find(z => z.id === 'Z12');

    // Simulate OR-Tools mathematical optimization algorithm
    // Solves Min Sum(Distance_i) subject to Zone Capacity & Time Slots
    const assignments = affected.map((vendor, index) => {
      // Time-slot sharing logic: Split 12 vendors across 3 time slots in Zone Z12
      let slot = "17:00-23:00";
      if (index % 3 === 0) slot = "17:00-19:00 (Slot A)";
      else if (index % 3 === 1) slot = "19:00-21:00 (Slot B)";
      else slot = "21:00-23:00 (Slot C)";

      const dist = (0.8 + (index * 0.15)).toFixed(2); // Simulated distance in KM

      return {
        vendorId: vendor.id,
        vendorName: vendor.name,
        businessType: vendor.businessType,
        originalZone: vendor.currentZone,
        recommendedZone: 'Z12',
        timeSlot: slot,
        displacementKm: parseFloat(dist),
        status: 'Recommended',
        fairnessScore: (98.5 - (index * 0.4)).toFixed(1) + "%",
        whyRationale: `Zone Z12 has ${destZone.capacity - destZone.occupied} available spots; Business type '${vendor.businessType}' permitted; Preferred time matched; Distance minimized (${dist} km); No legal street boundary violated.`
      };
    });

    // Summary metrics
    const totalDist = assignments.reduce((acc, curr) => acc + curr.displacementKm, 0).toFixed(2);
    const avgDist = (totalDist / assignments.length).toFixed(2);
    const worstDist = Math.max(...assignments.map(a => a.displacementKm)).toFixed(2);

    this.activeOptimizationPlan = {
      mode: mode,
      timestamp: new Date().toISOString(),
      assignments: assignments,
      metrics: {
        totalVendorsAssigned: assignments.length,
        infeasibleVendorsCount: 0,
        totalDistanceKm: totalDist,
        averageDistanceKm: avgDist,
        worstCaseDisplacementKm: worstDist,
        zoneCapacityUtilized: `${destZone.occupied + assignments.length}/${destZone.capacity}`
      }
    };

    this.addAuditLog(
      "AI Optimization Service (OR-Tools Adapter)",
      "RUN_OPTIMIZATION",
      `Mode: ${mode}`,
      "None",
      `Generated relocation plan for ${assignments.length} vendors to Zone Z12 (Avg Dist: ${avgDist}km)`
    );

    return this.activeOptimizationPlan;
  }

  // 3. Dispatch Notifications
  dispatchNotifications() {
    if (!this.activeOptimizationPlan) {
      this.runRelocationOptimization();
    }

    const assignments = this.activeOptimizationPlan.assignments;
    assignments.forEach(assign => {
      const vendor = this.getVendorById(assign.vendorId);
      if (vendor) {
        vendor.assignmentStatus = 'Pending_Relocation';
        vendor.assignedTemporaryZone = 'Z12';

        // Add Notification
        this.notifications.unshift({
          id: `NOTIF-${Date.now()}-${assign.vendorId}`,
          vendorId: assign.vendorId,
          vendorName: assign.vendorName,
          title: "Temporary Relocation Notice / தற்காலிக இடமாற்ற அறிவிப்பு",
          message: `Temple Festival affects Zone Z07 on 25 Aug (5:00 PM - 11:00 PM). You are assigned to Zone Z12 (Central Exhibition Grounds) for time slot ${assign.timeSlot}.`,
          type: "Urgent",
          status: "Unread",
          date: new Date().toLocaleString(),
          channel: "In-App Push & WhatsApp"
        });
      }
    });

    this.addAuditLog(
      "TVC Admin",
      "DISPATCH_NOTIFICATIONS",
      "Notification Dispatch",
      "0 Sent",
      `${assignments.length} Notifications sent via Push/SMS/WhatsApp`
    );

    return true;
  }

  // 4. Vendor Accept Assignment
  acceptAssignment(vendorId) {
    const vendor = this.getVendorById(vendorId);
    if (vendor) {
      vendor.assignmentStatus = 'Accepted';
      this.addAuditLog(
        `Vendor (${vendor.name})`,
        "ACCEPT_RELOCATION",
        `Vendor ID: ${vendorId}`,
        "Pending_Relocation",
        "Accepted Zone Z12 Temporary Assignment"
      );
    }
  }

  // 5. Vendor Submit Objection
  submitObjection(vendorId, reason, comments) {
    const vendor = this.getVendorById(vendorId);
    if (vendor) {
      vendor.assignmentStatus = 'Objected';
      const objId = `OBJ-${Date.now()}`;
      this.objections.unshift({
        id: objId,
        vendorId: vendorId,
        vendorName: vendor.name,
        eventId: "EVT-2026-001",
        originalZone: vendor.currentZone,
        recommendedZone: "Z12",
        reason: reason,
        comments: comments,
        submittedDate: new Date().toLocaleString(),
        status: "Pending Review"
      });

      this.addAuditLog(
        `Vendor (${vendor.name})`,
        "RAISE_OBJECTION",
        `Objection ID: ${objId}`,
        "Accepted",
        `Raised Objection: ${reason}`
      );
    }
  }

  // 6. TVC Review & Resolve Objection
  resolveObjection(objectionId, newStatus, resolutionDetails) {
    const obj = this.objections.find(o => o.id === objectionId);
    if (obj) {
      obj.status = newStatus;
      obj.resolutionDetails = resolutionDetails;

      const vendor = this.getVendorById(obj.vendorId);
      if (vendor) {
        vendor.assignmentStatus = newStatus === 'Accepted' ? 'Reassigned' : 'Approved_Assignment';
      }

      this.addAuditLog(
        "TVC Admin",
        "RESOLVE_OBJECTION",
        `Objection: ${objectionId}`,
        "Pending Review",
        `Decision: ${newStatus} (${resolutionDetails})`
      );
    }
  }

  // 7. Add Audit Log
  addAuditLog(user, action, entity, oldValue, newValue) {
    this.auditLogs.unshift({
      id: `LOG-${Date.now()}`,
      timestamp: new Date().toISOString().replace('T', ' ').slice(0, 19),
      user: user,
      action: action,
      entity: entity,
      oldValue: oldValue,
      newValue: newValue
    });
  }

  // Reset Hackathon Demo State
  resetDemoState() {
    this.vendors = generateInitialVendors();
    this.zones = JSON.parse(JSON.stringify(initialZones));
    this.events = JSON.parse(JSON.stringify(initialEvents));
    this.notifications = JSON.parse(JSON.stringify(initialNotifications));
    this.objections = JSON.parse(JSON.stringify(initialObjections));
    this.auditLogs = JSON.parse(JSON.stringify(initialAuditLogs));
    this.activeOptimizationPlan = null;
    this.detectedAffectedVendors = [];
  }
}

const store = new Store();
