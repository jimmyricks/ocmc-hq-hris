import type {
	AttendanceCorrectionRequest,
	AttendanceEmployeeGroup,
	AttendancePeriodApprovalRow,
	AttendanceRecordWithCorrection,
} from '$lib/attendance/types.js';

export type PayrollPeriodStatus = 'OPEN' | 'LOCKED' | 'IN_REVIEW' | 'APPROVED' | 'PAID';
export type PayrollEntryStatus = 'draft' | 'under_review' | 'approved' | 'paid';

export interface PayrollPeriod {
	id: string;
	label: string;
	period_type?: string;
	start_date: string;
	end_date: string;
	cutoff?: string;
	status: PayrollPeriodStatus;
	pay_date?: string;
	locked_at?: string | null;
	approved_at?: string | null;
	paid_at?: string | null;
	is_auto_generated?: boolean;
	created_at?: string;
	updated_at?: string;
}

export interface PayrollRunSummary {
	id: string;
	payroll_period_id: string;
	employee_id: string;
	employee_name: string;
	is_monthly: boolean;
	is_task_based: boolean;
	status: 'DRAFT' | 'APPROVED';
	dtr_status: 'N/A' | 'PENDING' | 'APPROVED';
	tasks_pending_count: number;
	draft_net: number | string;
}

export interface PayrollDtrRow {
	work_date: string;
	punch_in: string | null;
	punch_out: string | null;
	worked_minutes: number;
	late_minutes: number;
	undertime_minutes: number;
	potential_overtime_minutes: number;
	absent: boolean;
	anomalies: string[];
}

export interface PayrollTaskRow {
	task_id: string;
	task_name: string;
	project_name: string | null;
	approved_by: string | null;
	approved_at: string | null;
	amount: number | string;
	included: boolean;
	included_by?: string | null;
	included_at?: string | null;
	carried_over?: boolean;
	inclusion_reason?: string | null;
}

export interface PayrollRunDetail {
	run: PayrollRunSummary;
	period: PayrollPeriod;
	timezone: string;
	employee: { id: string; full_name: string; is_monthly: boolean; is_task_based: boolean };
	summary: {
		gross_pay: number | string;
		total_deductions: number | string;
		net_pay: number | string;
		anomalies: Array<{ work_date: string; code: string }>;
	};
}

export interface PayrollRunFinal {
	run_status: 'DRAFT' | 'APPROVED';
	period_status: PayrollPeriodStatus;
	lines: Array<{
		id: string;
		line_type: 'earning' | 'deduction';
		source: string;
		description: string;
		amount: number | string;
		override_reason?: string | null;
	}>;
	gross_pay: number | string;
	total_deductions: number | string;
	net_pay: number | string;
	payslip?: { id: string; snapshot: Record<string, unknown> } | null;
}

export interface PayrollEmployeeProfile {
	id: string;
	username: string;
	email: string;
	full_name: string;
	is_monthly: boolean;
	is_task_based: boolean;
	base_rate: number | string | null;
	rate_divisor: number;
	hours_per_day: number | string;
	task_rate_count: number;
}

export interface PayrollPeriodOverview extends PayrollPeriod {
	run_count: number;
	task_count: number;
	review_run_count: number;
	awaiting_payment_run_count: number;
	paid_run_count: number;
	payroll_total: number | string;
	awaiting_payment_total: number | string;
	paid_total: number | string;
}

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

export interface PayrollOverviewSummary {
	period_count: number;
	open_period_count: number;
	paid_period_count: number;
	review_run_count: number;
	awaiting_payment_run_count: number;
	paid_run_count: number;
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

export interface PayrollPayslip {
	id: string;
	payroll_run_id: string;
	employee_id: string;
	payroll_period_id: string;
	period_label: string;
	period_start_date: string;
	period_end_date: string;
	period_status: PayrollPeriodStatus;
	status: 'approved' | 'paid';
	gross_pay: number | string;
	total_deductions: number | string;
	net_pay: number | string;
	snapshot: Record<string, unknown>;
	created_at?: string;
	line_items: Array<{
		id: string;
		line_type: 'earning' | 'deduction';
		source: string;
		description: string;
		amount: number | string;
		reference_type?: string | null;
		reference_id?: string | null;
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

export interface PayrollTaskType {
	id: string;
	name: string;
	description?: string | null;
	unit: string;
	requires_approval: boolean;
	submission_mode: 'link' | 'text';
	employee_rate_count: number;
}

export interface UserTaskRate {
	id: string;
	task_type_id: string;
	user_id: string;
	rate: number;
	is_assigned: boolean;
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
		name: string;
		unit: string | null;
	}>;
}
