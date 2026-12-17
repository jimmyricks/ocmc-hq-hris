import { apiClient, unwrap } from "./client";

export interface AttendanceRecord {
  id: string;
  work_date: string;
  kind?: string | null;
  status: string;
  started_at: string;
  ended_at?: string | null;
  hours?: number | null;
}

export interface AttendanceToday {
  work_date: string;
  timezone: string;
  records: AttendanceRecord[];
}

export async function getAttendanceToday(): Promise<AttendanceToday> {
  const result = await apiClient.GET("/api/attendance/today").then(unwrap);
  return (result as { data?: AttendanceToday }).data as AttendanceToday;
}

export async function timeIn(): Promise<AttendanceRecord> {
  const result = await apiClient.POST("/api/attendance/time-in").then(unwrap);
  return (result as { data?: AttendanceRecord }).data as AttendanceRecord;
}

export async function timeOut(): Promise<AttendanceRecord> {
  const result = await apiClient.POST("/api/attendance/time-out").then(unwrap);
  return (result as { data?: AttendanceRecord }).data as AttendanceRecord;
}
