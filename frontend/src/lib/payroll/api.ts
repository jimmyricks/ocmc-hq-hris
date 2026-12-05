import {
	apiJSON,
	listEntity,
	listFilteredPage,
	toPaginatedResult,
	type PaginatedResult,
} from '$lib/api/index.js';
import { invalidateQueryKey } from '$lib/api/query-keys.js';
import type {
	EmployeeRateOptions,
	PayrollTaskType,
	PayrollEntry,
	PayrollInvoice,
	PayrollLineItem,
	PayrollOverviewSummary,
	PayrollPeriod,
	PayrollAttendanceAdjustment,
	PayrollAttendanceCorrection,
	PayrollAttendanceEmployeePage,
	PayrollAttendanceRecord,
	PayrollPeriodOverview,
	PayrollPeriodsOverviewPage,
	PayrollPreview,
	PayrollDtrRow,
	PayrollRunDetail,
	PayrollRunFinal,
	PayrollRunSummary,
	PayrollTaskRow,
	PayrollEmployeeProfile,
	PayrollPayslip,
	PayrollSettings,
	UserTaskRate
} from './types.js';

export const payrollApi = {
	async getEmployeeRates(): Promise<UserTaskRate[]> {
		const res = await apiJSON('/api/payroll/rates?page=1&page_size=200');
		return (res.data ?? []) as UserTaskRate[];
	},

	async getTaskTypesPage(
		page = 1,
		pageSize = 50,
		search = '',
	): Promise<PaginatedResult<PayrollTaskType>> {
		const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
		if (search.trim()) params.set('search', search.trim());
		const res = await apiJSON(`/api/payroll/task-types?${params}`);
		return toPaginatedResult<PayrollTaskType>(res, page, pageSize);
	},

	async getEmployeeRateOptions(workspaceId?: string): Promise<EmployeeRateOptions> {
		const query = workspaceId
			? `?workspace_id=${encodeURIComponent(workspaceId)}`
			: '';
		const res = await apiJSON(`/api/payroll/rate-options${query}`);
		return res.data as EmployeeRateOptions;
	},

	async saveEmployeeRate(
		payload: Pick<UserTaskRate, 'user_id' | 'task_type_id' | 'rate' | 'is_assigned'>,
		id?: string
	): Promise<UserTaskRate> {
		const res = await apiJSON(id ? `/api/payroll/rates/${id}` : '/api/payroll/rates', {
			method: id ? 'PUT' : 'POST',
			body: JSON.stringify(payload)
		});
		invalidateQueryKey(['payroll']);
		return res.data as UserTaskRate;
	},

	async deleteEmployeeRate(id: string): Promise<void> {
		await apiJSON(`/api/payroll/rates/${id}`, { method: 'DELETE' });
		invalidateQueryKey(['payroll']);
	},

	async getHrSummary(): Promise<{
		period_count: number;
		run_count: number;
		approved_submission_count: number;
		payroll_total: number;
		payslip_total: number;
	}> {
		const res = await apiJSON('/api/payroll/hr/summary');
		return res.data;
	},

	async getPeriodsOverviewPage(
		page = 1,
		pageSize = 25,
		statuses: string[] = [],
		periodMonth = '',
	): Promise<PayrollPeriodsOverviewPage> {
		const params = new URLSearchParams({
			page: String(page),
			page_size: String(pageSize),
		});
		for (const status of statuses) params.append('status', status);
		if (periodMonth) params.set('period_month', periodMonth);
		const response = await apiJSON(`/api/payroll/hr/periods/overview?${params}`);
		return {
			items: response.data as PayrollPeriodOverview[],
			total: Number(response.total ?? 0),
			page: Number(response.page ?? page),
			page_size: Number(response.page_size ?? pageSize),
			summary: response.summary as PayrollOverviewSummary,
		};
	},

	async getPayrollPreview(periodId: string): Promise<PayrollPreview> {
		const response = await apiJSON(
			`/api/payroll/periods/${encodeURIComponent(periodId)}/preview`,
		);
		return response.data as PayrollPreview;
	},

	async getMyInvoicesPage(
		page = 1,
		pageSize = 25,
	): Promise<PaginatedResult<PayrollInvoice>> {
		const params = new URLSearchParams({
			page: String(page),
			page_size: String(pageSize),
		});
		const response = await apiJSON(`/api/payroll/my-invoices?${params}`);
		return toPaginatedResult<PayrollInvoice>(response, page, pageSize);
	},

	async getMyInvoices(): Promise<PayrollInvoice[]> {
		const firstPage = await this.getMyInvoicesPage(1, 100);
		const pages = await Promise.all(
			Array.from(
				{ length: Math.max(0, Math.ceil(firstPage.total / firstPage.page_size) - 1) },
				(_, index) => this.getMyInvoicesPage(index + 2, 100),
			),
		);
		return [...firstPage.items, ...pages.flatMap((page) => page.items)];
	},

	async getMyPayslipsPage(page = 1, pageSize = 25): Promise<PaginatedResult<PayrollPayslip>> {
		const params = new URLSearchParams({
			page: String(page),
			page_size: String(pageSize),
		});
		const response = await apiJSON(`/api/payroll/my-payslips?${params}`);
		return toPaginatedResult<PayrollPayslip>(response, page, pageSize);
	},

	async getMyPayslips(): Promise<PayrollPayslip[]> {
		const firstPage = await this.getMyPayslipsPage(1, 100);
		const pages = await Promise.all(
			Array.from(
				{ length: Math.max(0, Math.ceil(firstPage.total / firstPage.page_size) - 1) },
				(_, index) => this.getMyPayslipsPage(index + 2, 100),
			),
		);
		return [...firstPage.items, ...pages.flatMap((page) => page.items)];
	},

	async getPeriods(): Promise<PayrollPeriod[]> {
		const res = await apiJSON('/api/payroll/periods');
		return (res.data ?? []) as PayrollPeriod[];
	},

	async getPeriodsPage(page = 1, pageSize = 50): Promise<PaginatedResult<PayrollPeriod>> {
		const res = await listFilteredPage<PayrollPeriod>('payroll_period', [], page, pageSize, {
			sortField: 'start_date',
			sortOrder: 'desc',
		});
		return res;
	},

	async getPeriod(periodId: string): Promise<PayrollPeriod> {
		const res = await apiJSON(`/api/payroll/periods/${encodeURIComponent(periodId)}`);
		return res.data as PayrollPeriod;
	},

	async getEntriesForPeriod(periodId: string): Promise<PayrollEntry[]> {
		const firstPage = await this.getEntriesForPeriodPage(periodId, 1, 100);
		const pages = await Promise.all(
			Array.from(
				{ length: Math.max(0, Math.ceil(firstPage.total / firstPage.page_size) - 1) },
				(_, index) => this.getEntriesForPeriodPage(periodId, index + 2, 100),
			),
		);
		return [...firstPage.items, ...pages.flatMap((page) => page.items)];
	},

	async getEntriesForPeriodPage(
		periodId: string,
		page = 1,
		pageSize = 50,
	): Promise<PaginatedResult<PayrollEntry>> {
		const params = new URLSearchParams({
			page: String(page),
			page_size: String(pageSize),
		});
		const response = await apiJSON(
			`/api/payroll/periods/${encodeURIComponent(periodId)}/entries?${params}`,
		);
		return toPaginatedResult<PayrollEntry>(response, page, pageSize);
	},

	async getPeriodAttendanceEmployees(
		periodId: string,
		page = 1,
		pageSize = 25,
	): Promise<PayrollAttendanceEmployeePage> {
		const params = new URLSearchParams({
			page: String(page),
			page_size: String(pageSize),
		});
		const response = await apiJSON(
			`/api/payroll/periods/${encodeURIComponent(periodId)}/employees?${params}`,
		);
		return {
			items: response.data ?? [],
			total: Number(response.total ?? 0),
			page: Number(response.page ?? page),
			page_size: Number(response.page_size ?? pageSize),
		};
	},

	async getEmployeePeriodAttendance(
		periodId: string,
		userId: string,
	): Promise<PayrollAttendanceRecord[]> {
		const response = await apiJSON(
			`/api/payroll/periods/${encodeURIComponent(periodId)}/employees/${encodeURIComponent(userId)}/attendance`,
		);
		return response.data ?? [];
	},

	async approveEmployeePeriodAttendance(
		periodId: string,
		userId: string,
		records: PayrollAttendanceAdjustment[],
		reason: string,
	): Promise<{
		approved_count: number;
		approved_dtr_count: number;
		approved_correction_count: number;
		records: PayrollAttendanceRecord[];
	}> {
		const response = await apiJSON(
			`/api/payroll/periods/${encodeURIComponent(periodId)}/employees/` +
				`${encodeURIComponent(userId)}/attendance/approve`,
			{
				method: 'POST',
				body: JSON.stringify({ records, reason }),
			},
		);
		invalidateQueryKey(['payroll']);
		invalidateQueryKey(['attendance']);
		return response.data;
	},

	async reviewAttendanceCorrection(
		correctionId: string,
		decision: 'approved' | 'rejected',
		note?: string,
	): Promise<PayrollAttendanceCorrection> {
		const response = await apiJSON(
			`/api/payroll/attendance/corrections/${encodeURIComponent(correctionId)}/decision`,
			{
				method: 'POST',
				body: JSON.stringify({ decision, note }),
			},
		);
		invalidateQueryKey(['payroll']);
		invalidateQueryKey(['attendance']);
		return response.data;
	},

	async getEntryForPeriod(periodId: string, entryId: string): Promise<PayrollEntry> {
		const response = await apiJSON(
			`/api/payroll/periods/${encodeURIComponent(periodId)}/entries/${encodeURIComponent(entryId)}`,
		);
		return response.data as PayrollEntry;
	},

	async getLineItemsForEntry(entryId: string): Promise<PayrollLineItem[]> {
		const response = await apiJSON(
			`/api/payroll/entries/${encodeURIComponent(entryId)}/line-items`,
		);
		return response.data as PayrollLineItem[];
	},

	async getSettings(): Promise<PayrollSettings | null> {
		const res = await listEntity('payroll_settings', 1, 10);
		return (res.data?.[0] as PayrollSettings) ?? null;
	},

	async saveSettings(data: Partial<PayrollSettings>, id?: string): Promise<PayrollSettings> {
		const body = JSON.stringify({ data });
		const res = id
			? await apiJSON(`/api/entity/payroll_settings/${id}`, { method: 'PUT', body })
			: await apiJSON('/api/entity/payroll_settings', { method: 'POST', body });
		invalidateQueryKey(['payroll']);
		return res.data as PayrollSettings;
	},

	async createPeriod(payload: {
		label?: string;
		period_type?: string;
		start_date: string;
		end_date: string;
		cutoff?: string;
	}): Promise<PayrollPeriod> {
		const res = await apiJSON('/api/payroll/periods', {
			method: 'POST',
			body: JSON.stringify(payload),
		});
		invalidateQueryKey(['payroll']);
		return res.data as PayrollPeriod;
	},

	async generate(periodId: string): Promise<{ count: number; runs: PayrollRunSummary[] }> {
		const res = await apiJSON('/api/payroll/periods/generate', {
			method: 'POST',
			body: JSON.stringify({ payroll_period_id: periodId }),
		});
		invalidateQueryKey(['payroll']);
		return res.data as { count: number; runs: PayrollRunSummary[] };
	},

	async lockPeriod(periodId: string): Promise<{ count: number; runs: PayrollRunSummary[] }> {
		const res = await apiJSON(`/api/payroll/periods/${encodeURIComponent(periodId)}/lock`, {
			method: 'POST',
		});
		invalidateQueryKey(['payroll']);
		return res.data;
	},

	async getRuns(periodId: string): Promise<PayrollRunSummary[]> {
		const res = await apiJSON(`/api/payroll/periods/${encodeURIComponent(periodId)}/runs`);
		return res.data ?? [];
	},

	async getRun(runId: string): Promise<PayrollRunDetail> {
		const res = await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}`);
		return res.data;
	},

	async getRunDtr(runId: string): Promise<{ dtr_status: string; rows: PayrollDtrRow[]; anomalies: Array<{ work_date: string; code: string }> }> {
		const res = await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/dtr`);
		return res.data;
	},

	async addDtrAdjustment(runId: string, payload: {
		work_date: string; adjustment_type: string; minutes?: number; punch_in?: string; punch_out?: string; reason: string;
	}): Promise<void> {
		await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/dtr/adjustments`, {
			method: 'POST', body: JSON.stringify(payload),
		});
		invalidateQueryKey(['payroll']);
	},

	async approveRunDtr(
		runId: string,
		acknowledgeAnomalies = false,
		acknowledgementReason?: string,
	): Promise<void> {
		await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/dtr/approve`, {
			method: 'POST',
			body: JSON.stringify({
				acknowledge_anomalies: acknowledgeAnomalies,
				acknowledgement_reason: acknowledgementReason?.trim() || undefined,
			}),
		});
		invalidateQueryKey(['payroll']);
	},

	async getRunTasks(runId: string): Promise<PayrollTaskRow[]> {
		const res = await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/tasks`);
		return res.data ?? [];
	},

	async setRunTasks(runId: string, tasks: Array<{ task_id: string; included: boolean; reason?: string }>): Promise<void> {
		await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/tasks`, {
			method: 'PUT', body: JSON.stringify({ tasks }),
		});
		invalidateQueryKey(['payroll']);
	},

	async getRunFinal(runId: string): Promise<PayrollRunFinal> {
		const res = await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/final`);
		return res.data;
	},

	async addRunOverride(runId: string, payload: {
		line_type: 'earning' | 'deduction'; description: string; amount: string; reason: string;
	}): Promise<void> {
		await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/lines`, {
			method: 'POST', body: JSON.stringify(payload),
		});
		invalidateQueryKey(['payroll']);
	},

	async updateRunOverride(runId: string, lineId: string, payload: {
		description: string; amount: string; reason: string;
	}): Promise<void> {
		await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/lines/${encodeURIComponent(lineId)}`, {
			method: 'PUT', body: JSON.stringify(payload),
		});
		invalidateQueryKey(['payroll']);
	},

	async approveRun(runId: string): Promise<void> {
		await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/approve`, { method: 'POST' });
		invalidateQueryKey(['payroll']);
	},

	async markPeriodPaid(periodId: string): Promise<PayrollPeriod> {
		const res = await apiJSON(`/api/payroll/periods/${encodeURIComponent(periodId)}/mark-paid`, {
			method: 'POST',
		});
		invalidateQueryKey(['payroll']);
		return res.data;
	},

	async getEmployeePayProfilesPage(
		page = 1,
		pageSize = 50,
		search = '',
	): Promise<PaginatedResult<PayrollEmployeeProfile>> {
		const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
		if (search.trim()) params.set('search', search.trim());
		const res = await apiJSON(`/api/payroll/employees?${params}`);
		return toPaginatedResult<PayrollEmployeeProfile>(res, page, pageSize);
	},

	async getEmployeeTaskRates(userId: string): Promise<UserTaskRate[]> {
		const res = await apiJSON(`/api/payroll/rates?user_id=${encodeURIComponent(userId)}&page_size=200`);
		return (res.data ?? []) as UserTaskRate[];
	},

	async updateEmployeeProfile(
		employeeId: string,
		profile: {
			is_monthly: boolean;
			is_task_based: boolean;
			base_rate: string | null;
			rate_divisor: number;
			hours_per_day: string;
		},
	): Promise<PayrollEmployeeProfile> {
		const res = await apiJSON(
			`/api/payroll/employees/${encodeURIComponent(employeeId)}/profile`,
			{ method: 'PUT', body: JSON.stringify(profile) },
		);
		invalidateQueryKey(['payroll']);
		return res.data;
	},

	async carryOverTask(runId: string, taskId: string, reason: string): Promise<void> {
		await apiJSON(`/api/payroll/runs/${encodeURIComponent(runId)}/tasks/carry-over`, {
			method: 'POST', body: JSON.stringify({ task_id: taskId, reason }),
		});
		invalidateQueryKey(['payroll']);
	},

	async approvePeriod(periodId: string): Promise<PayrollPeriod> {
		const res = await apiJSON(`/api/payroll/periods/${encodeURIComponent(periodId)}/approve`, {
			method: 'POST',
		});
		invalidateQueryKey(['payroll']);
		return res.data as PayrollPeriod;
	},

	async adjustEntryRates(
		entryId: string,
		changes: Array<{ line_item_id: string; rate: string }>,
		reason: string,
	): Promise<PayrollEntry> {
		const res = await apiJSON(`/api/payroll/entries/${encodeURIComponent(entryId)}/rates`, {
			method: 'PUT',
			body: JSON.stringify({ changes, reason }),
		});
		invalidateQueryKey(['payroll']);
		return res.data as PayrollEntry;
	},

	async approveEntry(entryId: string): Promise<PayrollEntry> {
		const res = await apiJSON(`/api/payroll/entries/${entryId}/approve`, { method: 'POST' });
		invalidateQueryKey(['payroll']);
		return res.data as PayrollEntry;
	},

	async payEntry(entryId: string): Promise<PayrollEntry> {
		const res = await apiJSON(`/api/payroll/entries/${entryId}/pay`, { method: 'POST' });
		invalidateQueryKey(['payroll']);
		return res.data as PayrollEntry;
	},
};
