import type { components } from "$lib/api/schema";

type Schemas = components["schemas"];

export type AttendanceKind = Schemas["AttendanceRecordRead"]["kind"];
export type AttendanceStatus = Schemas["AttendanceRecordRead"]["status"];
export type AttendanceRecord = Schemas["AttendanceRecordRead"];
export type AttendanceRecordWithCorrection = Schemas["AttendanceRecordWithCorrection"];
export type AttendanceCorrectionRequest = Schemas["AttendanceCorrectionRead"];
export type AttendanceEmployeeGroup = Schemas["AttendanceEmployeeGroupRead"];
export type AttendancePeriodApprovalRow = Schemas["AttendancePeriodRowAdjustment"];

export interface AttendancePage {
  items: AttendanceRecord[];
  total: number;
  page: number;
  page_size: number;
}

export interface AttendanceEmployeePage {
  items: AttendanceEmployeeGroup[];
  total: number;
  page: number;
  page_size: number;
}
