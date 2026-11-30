import type {
	AttendanceCorrectionRequest,
	AttendanceEmployeeGroup,
	AttendancePeriodApprovalRow,
	AttendanceRecord,
} from '$lib/attendance/types.js';

export type PayrollPeriodStatus = 'open' | 'closed' | 'paid';
export type PayrollEntryStatus = 'draft' | 'under_review' | 'approved' | 'paid';

export interface PayrollPeriod {
	id: string;
	label: string;
	period_type?: string;
	start_date: string;
	end_date: string;
	cutoff?: string;
	status: PayrollPeriodStatus;
	is_auto_generated?: boolean;
	created_at?: string;
	updated_at?: string;
}

export interface PayrollPeriodOverview extends PayrollPeriod {
	entry_count: number;
	task_count: number;
	review_entry_count: number;
	awaiting_payment_entry_count: number;
	paid_entry_count: number;
	payroll_total: number | string;
	awaiting_payment_total: number | string;
	paid_total: number | string;
}

export type PayrollAttendanceEmployee = AttendanceEmployeeGroup;
export type PayrollAttendanceCorrection = AttendanceCorrectionRequest;
export type PayrollAttendanceRecord = AttendanceRecord;
export type PayrollAttendanceAdjustment = AttendancePeriodApprovalRow;

export interface PayrollAttendanceEmployeePage {
	items: PayrollAttendanceEmployee[];
	total: number;
	page: number;
	page_size: number;
}

export interface PayrollOverviewSummary {
	period_count: number;
	open_period_count: number;
	paid_period_count: number;
	review_entry_count: number;
	awaiting_payment_entry_count: number;
	paid_entry_count: number;
	payroll_total: number | string;
	awaiting_payment_total: number | string;
	paid_total: number | string;
}

export interface PayrollPeriodsOverviewPage {
	items: PayrollPeriodOverview[];
	total: number;
	page: number;
	page_size: number;
	summary: PayrollOverviewSummary;
}

export interface PayrollPreviewEntry {
	user_id: string;
	employee_name: string;
	task_count: number;
	total_amount: number | string;
	tasks: Array<{
		submission_id: string;
		task_title: string;
		rate: number | string;
		quantity: number | string;
		amount: number | string;
	}>;
}

export interface PayrollPreviewBlocker {
	code: string;
	message: string;
	submission_id?: string;
	task_title?: string;
	employee_name?: string;
	records?: Array<{ id: string; task_title: string }>;
}

export interface PayrollPreview {
	period_id: string;
	period_label: string;
	start_date: string;
	end_date: string;
	employee_count: number;
	task_count: number;
	total_amount: number | string;
	entries: PayrollPreviewEntry[];
	blockers: PayrollPreviewBlocker[];
	can_generate: boolean;
}

export interface PayrollEntry {
	id: string;
	payroll_period_id: string;
	user_id: string;
	total_tasks?: number;
	total_amount?: number;
	status: PayrollEntryStatus;
	generated_at?: string;
	approved_by?: string;
	approved_at?: string;
	created_at?: string;
	updated_at?: string;
}

export interface PayrollLineItem {
	id: string;
	payroll_entry_id: string;
	idx?: number;
	task_submission_id: string;
	task_title?: string | null;
	task_type_name?: string | null;
	submission_notes?: string | null;
	rate?: number;
	quantity?: number;
	amount?: number;
	adjustment_reason?: string | null;
	created_at?: string;
	updated_at?: string;
}

export interface PayrollInvoice {
	id: string;
	invoice_number: string;
	payroll_entry_id: string;
	payroll_period_id: string;
	user_id: string;
	total_tasks: number;
	total_amount: number;
	currency: string;
	status: 'issued' | 'paid' | 'void';
	issued_at?: string;
	paid_at?: string;
	period_label?: string;
	period_start_date?: string;
	period_end_date?: string;
	line_items: Array<PayrollLineItem & {
		task_title: string;
		task_type_name?: string;
		submission_notes?: string;
	}>;
}

export interface PayrollSettings {
	id?: string;
	currency: string;
	cutoff_rule: string;
	auto_approve_threshold?: number;
	require_hr_approval: boolean;
	notify_users_on_payment: boolean;
	default_period_start_day: number;
	default_period_end_day: number;
	created_at?: string;
	updated_at?: string;
}

export interface UserTaskRate {
	id: string;
	workspace_id: string;
	task_type_id: string;
	user_id: string;
	rate: number;
	created_at?: string;
	updated_at?: string;
}

export interface EmployeeRateOptions {
	workspaces: Array<{ id: string; name: string }>;
	users: Array<{
		id: string;
		full_name: string;
		email: string;
		workspace_ids: string[];
	}>;
	task_types: Array<{
		id: string;
		workspace_id: string;
		name: string;
		unit_rate: number | null;
		unit: string | null;
	}>;
}
