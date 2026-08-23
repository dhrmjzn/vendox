-- SamvadZone AI: Initial Database Schema Migration
-- Enables PostGIS and UUID extensions

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- PROFILES (Users linked to Supabase Auth)
CREATE TABLE IF NOT EXISTS profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('committee', 'vendor')),
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    preferred_language VARCHAR(5) DEFAULT 'en' CHECK (preferred_language IN ('en', 'ta')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ZONES (Vending areas with spatial boundaries and center points)
CREATE TABLE IF NOT EXISTS zones (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    boundary GEOMETRY(Polygon, 4326),
    center_location GEOMETRY(Point, 4326) NOT NULL,
    total_capacity INT NOT NULL CHECK (total_capacity >= 0),
    amenities JSONB DEFAULT '{"electricity": false, "water": false, "shade": true}'::jsonb,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ZONE CATEGORY CAPACITY (Max slots per vendor type per zone)
CREATE TABLE IF NOT EXISTS zone_capacity (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    zone_id UUID NOT NULL REFERENCES zones(id) ON DELETE CASCADE,
    vendor_category VARCHAR(50) NOT NULL,
    max_category_capacity INT NOT NULL CHECK (max_category_capacity >= 0),
    CONSTRAINT unq_zone_category UNIQUE(zone_id, vendor_category)
);

-- VENDORS (Registered street vendors)
CREATE TABLE IF NOT EXISTS vendors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    profile_id UUID REFERENCES profiles(id) ON DELETE SET NULL,
    vendor_code VARCHAR(20) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    category VARCHAR(50) NOT NULL, -- e.g. 'fruit_vegetable', 'prepared_food', 'textile', 'flowers'
    current_zone_id UUID REFERENCES zones(id),
    current_location GEOMETRY(Point, 4326) NOT NULL,
    requires_electricity BOOLEAN DEFAULT FALSE,
    requires_water BOOLEAN DEFAULT FALSE,
    max_relocation_dist_m INT DEFAULT 2000,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- SCENARIOS (Civic disruption events)
CREATE TABLE IF NOT EXISTS scenarios (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(150) NOT NULL,
    raw_description TEXT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'draft' 
        CHECK (status IN ('draft', 'extracted', 'analyzed', 'planned', 'approved', 'archived')),
    affected_zone_ids UUID[] DEFAULT '{}',
    affected_area GEOMETRY(Polygon, 4326),
    start_date DATE,
    end_date DATE,
    extracted_constraints JSONB DEFAULT '{}'::jsonb,
    created_by UUID REFERENCES profiles(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- SCENARIO VENDORS (Displaced vendors per scenario)
CREATE TABLE IF NOT EXISTS scenario_vendors (
    scenario_id UUID NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
    vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    displaced_from_zone_id UUID REFERENCES zones(id),
    PRIMARY KEY (scenario_id, vendor_id)
);

-- CANDIDATE ZONES (PostGIS spatial pre-filter results per vendor & scenario)
CREATE TABLE IF NOT EXISTS candidate_zones (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scenario_id UUID NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
    vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    zone_id UUID NOT NULL REFERENCES zones(id) ON DELETE CASCADE,
    distance_meters FLOAT NOT NULL,
    is_eligible BOOLEAN DEFAULT TRUE,
    ineligibility_reason TEXT,
    CONSTRAINT unq_scenario_vendor_zone UNIQUE(scenario_id, vendor_id, zone_id)
);

-- PLANS (Allocation optimization solutions)
CREATE TABLE IF NOT EXISTS plans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scenario_id UUID NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
    plan_name VARCHAR(100) NOT NULL, -- e.g. 'Min Total Distance', 'Equity Balanced', 'Preference Priority', 'Re-Optimized Plan'
    objective_type VARCHAR(50) NOT NULL,
    is_feasible BOOLEAN NOT NULL DEFAULT TRUE,
    total_displacement_m FLOAT DEFAULT 0,
    avg_displacement_m FLOAT DEFAULT 0,
    max_displacement_m FLOAT DEFAULT 0,
    unresolved_count INT DEFAULT 0,
    capacity_utilization_pct FLOAT DEFAULT 0,
    infeasibility_summary JSONB DEFAULT '{}'::jsonb,
    status VARCHAR(20) DEFAULT 'draft' CHECK (status IN ('draft', 'proposed', 'approved', 'superseded')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ASSIGNMENTS (Vendor to target zone mapping per plan)
CREATE TABLE IF NOT EXISTS assignments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
    vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    assigned_zone_id UUID REFERENCES zones(id),
    assigned_location GEOMETRY(Point, 4326),
    displacement_distance_m FLOAT NOT NULL,
    explanation_en TEXT,
    explanation_ta TEXT,
    CONSTRAINT unq_plan_vendor UNIQUE(plan_id, vendor_id)
);

-- OBJECTIONS (Vendor objections to proposed allocations)
CREATE TABLE IF NOT EXISTS objections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    assignment_id UUID NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
    vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    reason_category VARCHAR(50) NOT NULL CHECK (reason_category IN ('excessive_distance', 'lack_of_amenities', 'accessibility_issue', 'livelihood_conflict', 'other')),
    comments TEXT,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
    committee_response TEXT,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- NOTICES (Bilingual notices issued to vendors upon approval)
CREATE TABLE IF NOT EXISTS notices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    vendor_id UUID NOT NULL REFERENCES vendors(id) ON DELETE CASCADE,
    plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
    assignment_id UUID NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
    notice_code VARCHAR(30) UNIQUE NOT NULL,
    title_en VARCHAR(200) NOT NULL,
    title_ta VARCHAR(200) NOT NULL,
    content_en TEXT NOT NULL,
    content_ta TEXT NOT NULL,
    issued_at TIMESTAMPTZ DEFAULT NOW(),
    acknowledged_at TIMESTAMPTZ
);

-- AUDIT LOGS (Immutable record of system decision trail)
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    entity_type VARCHAR(50) NOT NULL,
    entity_id UUID NOT NULL,
    action VARCHAR(100) NOT NULL,
    performed_by UUID REFERENCES profiles(id),
    payload JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- SPATIAL GIST INDEXES
CREATE INDEX IF NOT EXISTS idx_zones_boundary ON zones USING GIST(boundary);
CREATE INDEX IF NOT EXISTS idx_zones_center ON zones USING GIST(center_location);
CREATE INDEX IF NOT EXISTS idx_vendors_location ON vendors USING GIST(current_location);
CREATE INDEX IF NOT EXISTS idx_scenarios_area ON scenarios USING GIST(affected_area);

-- REGULAR INDEXES
CREATE INDEX IF NOT EXISTS idx_vendors_profile ON vendors(profile_id);
CREATE INDEX IF NOT EXISTS idx_assignments_plan ON assignments(plan_id);
CREATE INDEX IF NOT EXISTS idx_assignments_vendor ON assignments(vendor_id);
CREATE INDEX IF NOT EXISTS idx_objections_vendor ON objections(vendor_id);
CREATE INDEX IF NOT EXISTS idx_objections_assignment ON objections(assignment_id);
