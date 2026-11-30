export type AttendanceKind = "regular" | "overtime";
export type AttendanceStatus = "open" | "pending" | "approved" | "rejected";

export interface AttendanceCorrectionRequest {
  id: string;
  attendance_record_id: string;
  user_id: string;
  employee_name: string | null;
  work_date: string;
  status: "pending" | "approved" | "rejected";
  reason: string;
  started_at: string;
  ended_at: string;
  timezone: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_note: string | null;
}

export interface AttendanceRecord {
  id: string;
  user_id: string;
  employee_name: string | null;
  work_date: string;
  kind: AttendanceKind;
  status: AttendanceStatus;
  missed_punch: boolean;
  started_at: string;
  ended_at: string | null;
  hours: number | null;
  elapsed_hours: number | null;
  timezone: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_note: string | null;
  pending_correction?: AttendanceCorrectionRequest | null;
}

export interface AttendancePage {
  items: AttendanceRecord[];
  total: number;
  page: number;
  page_size: number;
}

export interface AttendanceEmployeeGroup {
  user_id: string;
  employee_name: string;
  record_count: number;
  pending_count: number;
  correction_count: number;
}

export interface AttendanceEmployeePage {
  items: AttendanceEmployeeGroup[];
  total: number;
  page: number;
  page_size: number;
}

export interface AttendancePeriodApprovalRow {
  record_id: string;
  started_at: string;
  ended_at: string;
}
