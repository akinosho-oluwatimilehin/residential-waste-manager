export type UserRole = "resident" | "psp_manager" | "driver" | "admin";

export interface UserSummary {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  role: UserRole;
  is_active: boolean;
  estate_id: number | null;
  estate_name: string | null;
  zone_id: number | null;
  zone_name: string | null;
  zone_psp_id: number | null;
  zone_psp_name: string | null;
  unit_label: string | null;
  lat: string | null;
  lng: string | null;
  psp_id: number | null;
  psp_name: string | null;
}

export interface LGA {
  id: number;
  name: string;
  code: string;
}

export interface Zone {
  id: number;
  lga: number;
  lga_name: string;
  name: string;
  code: string;
  active_psp_id: number | null;
  active_psp_name: string | null;
}

export interface Estate {
  id: number;
  zone: number;
  zone_name: string;
  lga_name: string;
  name: string;
  address: string;
  center_lat: string;
  center_lng: string;
  is_gated: boolean;
  access_notes: string;
  active_psp_id: number | null;
  active_psp_name: string | null;
}

export interface PSPCompany {
  id: number;
  name: string;
  lawma_license_no: string;
  contact_phone: string;
  contact_email: string;
  depot_lat: string | null;
  depot_lng: string | null;
  is_active: boolean;
}

export interface PSPZoneAssignment {
  id: number;
  psp: number;
  psp_name: string;
  zone: number;
  zone_name: string;
  lga_name: string;
  effective_from: string;
  effective_to: string | null;
  is_active: boolean;
}

export interface PSPStaff {
  id: number;
  user: number;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  psp: number;
  psp_name: string;
  staff_role: "manager" | "driver";
  vehicle_plate: string;
  is_available: boolean;
}

export interface PickupRequest {
  id: number;
  resident: number;
  resident_name: string;
  unit_label: string;
  estate: number;
  estate_name: string;
  zone: number;
  zone_name: string;
  lga_name: string;
  psp: number | null;
  psp_name: string | null;
  waste_type: "general" | "recyclable" | "organic" | "bulky";
  bag_count_est: number;
  preferred_date: string;
  time_window: string;
  status: string;
  pickup_lat: string;
  pickup_lng: string;
  notes: string;
  created_at: string;
}

export interface DispatchStop {
  id: number;
  dispatch_run: number;
  pickup_request: number;
  stop_sequence: number;
  status: "pending" | "en_route" | "arrived" | "collected" | "skipped";
  driver_notes: string;
  estate_name: string;
  unit_label: string;
  resident_name: string;
  waste_type: string;
  bag_count_est: number;
  pickup_lat: string;
  pickup_lng: string;
  notes: string;
}

export interface RouteStep {
  leg_index: number;
  name: string;
  distance_m: number;
  duration_s: number;
  maneuver_type: string;
  modifier: string;
}

export interface DispatchRun {
  id: number;
  psp: number;
  psp_name: string;
  driver: number;
  driver_name: string;
  vehicle_plate: string;
  zone: number;
  zone_name: string;
  run_date: string;
  status: "planned" | "in_progress" | "completed" | "cancelled";
  route_geojson: { type: "LineString"; coordinates: [number, number][] } | null;
  route_steps: RouteStep[];
  total_distance_m: number;
  estimated_duration_s: number;
  current_lat: string | null;
  current_lng: string | null;
  location_source: string;
  location_updated_at: string | null;
  stops: DispatchStop[];
}

export interface Complaint {
  id: number;
  resident: number;
  resident_name: string;
  estate_name: string;
  pickup_request: number | null;
  zone: number;
  zone_name: string;
  psp: number | null;
  psp_name: string | null;
  category: "missed_pickup" | "late_collection" | "driver_conduct" | "billing_dispute" | "other";
  subject: string;
  description: string;
  status: "open" | "under_review" | "resolved" | "escalated" | "closed";
  resolution_notes: string;
  resolved_by_email: string | null;
  resolved_at: string | null;
  created_at: string;
}

export interface AuditLog {
  id: number;
  actor_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  changes_json: Record<string, unknown>;
  ip_address: string | null;
  created_at: string;
}

export interface MonitoringReport {
  total_pickups: number;
  completion_rate_pct: number;
  pickups_by_status: Record<string, number>;
  complaints_total: number;
  complaints_by_status: Record<string, number>;
  dispatch_runs_total: number;
  dispatch_runs_by_status: Record<string, number>;
  by_zone: Array<{
    zone_id: number;
    zone__name: string;
    total: number;
    collected: number;
    pending: number;
    skipped: number;
  }>;
  by_psp: Array<{
    psp_id: number | null;
    psp__name: string | null;
    total: number;
    collected: number;
    pending: number;
    skipped: number;
  }>;
}
