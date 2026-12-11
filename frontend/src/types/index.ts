export interface Pod {
  id: number;
  name: string;
  pod_lead_employee_id: number | null;
  pod_lead_name?: string | null;
  description?: string | null;
  employee_count: number;
}

export interface Employee {
  id: number;
  employee_code: string;
  full_name: string;
  email: string;
  phone?: string | null;
  designation: string;
  pod_id: number | null;
  pod_name?: string | null;
  employment_status: string;
  joining_date: string;
  max_working_days_per_week: number;
  preferred_weekly_off: string;
  skills?: string | null;
  availability_status: string;
}

export interface Brand {
  id: number;
  name: string;
  description?: string | null;
  active_status: boolean;
}

export interface Process {
  id: number;
  name: string;
  code: string;
  description?: string | null;
  active_status: boolean;
}

export interface Assignment {
  id: number;
  employee_id: number;
  brand_id: number;
  process_id: number;
  start_date: string;
  end_date?: string | null;
  assignment_type: string;
  active_status: boolean;
  employee_name?: string;
  brand_name?: string;
  process_name?: string;
  process_code?: string;
}

export interface OperatingRule {
  id: number;
  brand_id: number;
  process_id: number;
  operating_type: string;
  sunday_working: boolean;
  public_holiday_working: boolean;
  min_staff_required: number;
  max_staff_required?: number | null;
  shift_start_time: string;
  shift_end_time: string;
  effective_from: string;
  effective_until?: string | null;
  brand_name?: string;
  process_name?: string;
  process_code?: string;
}

export interface AvailabilityRecord {
  id: number;
  employee_id: number;
  employee_name?: string;
  date: string;
  availability_type: string;
  reason?: string | null;
  approval_status: string;
  created_at: string;
}

export interface PublicHoliday {
  id: number;
  holiday_name: string;
  holiday_date: string;
  applicable_location: string;
  description?: string | null;
}

export interface RosterSummary {
  id: number;
  month: number;
  year: number;
  status: string;
  generated_at: string;
  last_updated_at: string;
  created_by: string;
  summary_notes?: string | null;
  total_entries: number;
  open_conflicts: number;
}

export interface RosterEntry {
  id: number;
  roster_id: number;
  employee_id: number;
  employee_name?: string;
  pod_id?: number | null;
  pod_name?: string | null;
  date: string;
  brand_id?: number | null;
  brand_name?: string | null;
  process_id?: number | null;
  process_name?: string | null;
  process_code?: string | null;
  shift_start?: string | null;
  shift_end?: string | null;
  assignment_status: string;
  is_manually_edited: boolean;
  notes?: string | null;
}

export interface ConflictItem {
  id: number;
  roster_id: number;
  date: string;
  employee_id?: number | null;
  employee_name?: string | null;
  brand_id?: number | null;
  brand_name?: string | null;
  process_id?: number | null;
  process_name?: string | null;
  conflict_type: string;
  severity: string;
  description: string;
  suggested_resolution: string;
  ai_explanation?: string | null;
  resolution_status: string;
}

export interface RosterDetail extends RosterSummary {
  entries: RosterEntry[];
  conflicts: ConflictItem[];
  stats: Record<string, number>;
}

