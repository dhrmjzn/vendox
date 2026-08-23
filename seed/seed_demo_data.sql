-- SamvadZone AI: Demo Seed Data Script (Chennai Grid)
-- Seed Zones, Category Capacities, Profiles, and 25 Synthetic Vendors

-- 1. SEED ZONES (Chennai Vending Areas)
INSERT INTO zones (id, code, name, boundary, center_location, total_capacity, amenities) VALUES
(
    '11111111-1111-1111-1111-111111111111',
    'Z-01',
    'Commercial Road Market',
    ST_GeomFromText('POLYGON((80.2700 13.0800, 80.2750 13.0800, 80.2750 13.0850, 80.2700 13.0850, 80.2700 13.0800))', 4326),
    ST_GeomFromText('POINT(80.2725 13.0825)', 4326),
    20,
    '{"electricity": true, "water": true, "shade": true}'::jsonb
),
(
    '22222222-2222-2222-2222-222222222222',
    'Z-02',
    'Station Market Promenade',
    ST_GeomFromText('POLYGON((80.2780 13.0810, 80.2830 13.0810, 80.2830 13.0860, 80.2780 13.0860, 80.2780 13.0810))', 4326),
    ST_GeomFromText('POINT(80.2805 13.0835)', 4326),
    15,
    '{"electricity": true, "water": false, "shade": true}'::jsonb
),
(
    '33333333-3333-3333-3333-333333333333',
    'Z-03',
    'Park Plaza Arcade',
    ST_GeomFromText('POLYGON((80.2650 13.0870, 80.2700 13.0870, 80.2700 13.0920, 80.2650 13.0920, 80.2650 13.0870))', 4326),
    ST_GeomFromText('POINT(80.2675 13.0895)', 4326),
    18,
    '{"electricity": false, "water": false, "shade": true}'::jsonb
),
(
    '44444444-4444-4444-4444-444444444444',
    'Z-04',
    'Harbour Square Complex',
    ST_GeomFromText('POLYGON((80.2850 13.0880, 80.2900 13.0880, 80.2900 13.0930, 80.2850 13.0930, 80.2850 13.0880))', 4326),
    ST_GeomFromText('POINT(80.2875 13.0905)', 4326),
    12,
    '{"electricity": true, "water": true, "shade": false}'::jsonb
),
(
    '55555555-5555-5555-5555-555555555555',
    'Z-05',
    'Metro Hub Plaza',
    ST_GeomFromText('POLYGON((80.2600 13.0780, 80.2660 13.0780, 80.2660 13.0840, 80.2600 13.0840, 80.2600 13.0780))', 4326),
    ST_GeomFromText('POINT(80.2630 13.0810)', 4326),
    25,
    '{"electricity": true, "water": true, "shade": true}'::jsonb
)
ON CONFLICT (code) DO NOTHING;

-- 2. ZONE CATEGORY CAPACITIES
INSERT INTO zone_capacity (zone_id, vendor_category, max_category_capacity) VALUES
('11111111-1111-1111-1111-111111111111', 'fruit_vegetable', 8),
('11111111-1111-1111-1111-111111111111', 'prepared_food', 6),
('11111111-1111-1111-1111-111111111111', 'textile', 6),

('22222222-2222-2222-2222-222222222222', 'fruit_vegetable', 5),
('22222222-2222-2222-2222-222222222222', 'prepared_food', 4),
('22222222-2222-2222-2222-222222222222', 'textile', 6),

('33333333-3333-3333-3333-333333333333', 'fruit_vegetable', 6),
('33333333-3333-3333-3333-333333333333', 'flowers', 6),
('33333333-3333-3333-3333-333333333333', 'textile', 6),

('44444444-4444-4444-4444-444444444444', 'prepared_food', 5),
('44444444-4444-4444-4444-444444444444', 'fruit_vegetable', 4),
('44444444-4444-4444-4444-444444444444', 'flowers', 3),

('55555555-5555-5555-5555-555555555555', 'fruit_vegetable', 10),
('55555555-5555-5555-5555-555555555555', 'prepared_food', 8),
('55555555-5555-5555-5555-555555555555', 'textile', 7)
ON CONFLICT (zone_id, vendor_category) DO NOTHING;

-- 3. PROFILES (1 Committee Member, Vendors)
INSERT INTO profiles (id, role, full_name, phone, preferred_language) VALUES
('a1111111-aaaa-aaaa-aaaa-a11111111111', 'committee', 'Officer R. Sundaram (TVC Chair)', '+919876543210', 'en'),
('b2222222-bbbb-bbbb-bbbb-b22222222222', 'vendor', 'Priya Subramanian', '+919876543211', 'ta')
ON CONFLICT (id) DO NOTHING;

-- 4. VENDORS (25 Synthetic Vendors in Zone 1 Commercial Rd)
INSERT INTO vendors (id, profile_id, vendor_code, full_name, category, current_zone_id, current_location, requires_electricity, requires_water, max_relocation_dist_m) VALUES
('v0010000-0000-0000-0000-000000000001', 'b2222222-bbbb-bbbb-bbbb-b22222222222', 'V-101', 'Priya Subramanian', 'fruit_vegetable', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2710 13.0815)', 4326), false, false, 1500),
('v0020000-0000-0000-0000-000000000002', NULL, 'V-102', 'Karthik Raja', 'fruit_vegetable', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2712 13.0818)', 4326), false, false, 1500),
('v0030000-0000-0000-0000-000000000003', NULL, 'V-103', 'M. Anbazhagan', 'prepared_food', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2715 13.0820)', 4326), true, true, 1200),
('v0040000-0000-0000-0000-000000000004', NULL, 'V-104', 'S. Meenakshi', 'flowers', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2718 13.0822)', 4326), false, true, 1000),
('v0050000-0000-0000-0000-000000000005', NULL, 'V-105', 'R. Velu', 'textile', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2720 13.0825)', 4326), false, false, 2000),
('v0060000-0000-0000-0000-000000000006', NULL, 'V-106', 'D. Vijay', 'fruit_vegetable', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2722 13.0828)', 4326), false, false, 1500),
('v0070000-0000-0000-0000-000000000007', NULL, 'V-107', 'G. Kavitha', 'prepared_food', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2725 13.0830)', 4326), true, false, 1200),
('v0080000-0000-0000-0000-000000000008', NULL, 'V-108', 'K. Murugan', 'textile', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2728 13.0832)', 4326), false, false, 1800),
('v0090000-0000-0000-0000-000000000009', NULL, 'V-109', 'S. Lakshmi', 'flowers', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2730 13.0835)', 4326), false, true, 1000),
('v0100000-0000-0000-0000-000000000010', NULL, 'V-110', 'P. Ramesh', 'fruit_vegetable', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2732 13.0838)', 4326), false, false, 1500),
('v0110000-0000-0000-0000-000000000011', NULL, 'V-111', 'T. Selvi', 'prepared_food', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2735 13.0840)', 4326), true, true, 1200),
('v0120000-0000-0000-0000-000000000012', NULL, 'V-112', 'A. Mohammed', 'textile', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2738 13.0842)', 4326), false, false, 2000),
('v0130000-0000-0000-0000-000000000013', NULL, 'V-113', 'R. Deepa', 'fruit_vegetable', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2740 13.0844)', 4326), false, false, 1500),
('v0140000-0000-0000-0000-000000000014', NULL, 'V-114', 'N. Kumar', 'prepared_food', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2742 13.0846)', 4326), true, false, 1200),
('v0150000-0000-0000-0000-000000000015', NULL, 'V-115', 'M. Saravanan', 'flowers', '11111111-1111-1111-1111-111111111111', ST_GeomFromText('POINT(80.2744 13.0848)', 4326), false, true, 1000)
ON CONFLICT (vendor_code) DO NOTHING;
