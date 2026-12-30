import type { components } from '$lib/api/schema';
import type {
	AttendanceCorrectionRequest,
	AttendanceEmployeeGroup,
	AttendancePeriodApprovalRow,
	AttendanceRecordWithCorrection,
} from '$lib/attendance/types.js';

type Schemas = components['schemas'];

export type PayrollPeriodStatus = 'OPEN' | 'LOCKED' | 'IN_REVIEW' | 'APPROVED' | 'PAID';

export type PayrollPeriod = Schemas['PayrollPeriodRead'];
export type PayrollRunSummary = Schemas['PayrollRunSummary'];
export type PayrollDtrRow = Schemas['DtrDay'];
export type PayrollTaskRow = Schemas['RunTaskRow'];
export type PayrollRunDetail = Schemas['PayrollRunDetail'];
export type PayrollRunFinal = Schemas['FinalBody'];
export type PayrollEmployeeProfile = Schemas['PayProfileListItem'];
export type PayrollAdjustmentType = Schemas['AdjustmentIn']['adjustment_type'];
export type PayrollPeriodOverview = Schemas['PeriodOverviewRow'];
export type PayrollOverviewSummary = Schemas['PeriodOverviewSummary'];
export type PayrollPayslip = Schemas['PayslipListItem'];
export type PayrollSettings = Schemas['PayrollSettingsRead'];
export type PayrollTaskType = Schemas['PayrollTaskTypeListItem'];
export type PayrollSetupStatus = Schemas['PayrollSetupStatus'];
export type UserTaskRate = Schemas['UserTaskRateRead'];
export type EmployeeRateOptions = Schemas['RateOptions'];

export type PayrollAttendanceEmployee = AttendanceEmployeeGroup;
export type PayrollAttendanceCorrection = AttendanceCorrectionRequest;
export type PayrollAttendanceRecord = AttendanceRecordWithCorrection;
export type PayrollAttendanceAdjustment = AttendancePeriodApprovalRow;

export interface PayrollAttendanceEmployeePage {
	items: PayrollAttendanceEmployee[];
	total: number;
	page: number;
	page_size: number;
}

export interface PayrollPeriodsOverviewPage {
	items: PayrollPeriodOverview[];
	total: number;
	page: number;
	page_size: number;
	summary: PayrollOverviewSummary;
}
