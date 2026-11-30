import {
	apiJSON,
	listEntity,
	listFilteredPage,
	toPaginatedResult,
	type PaginatedResult,
} from '$lib/api/index.js';
import { invalidateQueryKey } from '$lib/api/query-keys.js';
import type { TaskType } from '$lib/task-manager/types.js';
import type {
	EmployeeRateOptions,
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
	PayrollSettings,
	UserTaskRate
} from './types.js';

export const payrollApi = {
	async getEmployeeRates(): Promise<UserTaskRate[]> {
		const res = await apiJSON('/api/payroll/rates?page=1&page_size=200');
		return (res.data ?? []) as UserTaskRate[];
	},

	async getEmployeeRatesPage(
		page = 1,
		pageSize = 50,
		search = '',
		workspaceIds: string[] = [],
	): Promise<PaginatedResult<UserTaskRate>> {
		const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
		if (search.trim()) params.set('search', search.trim());
		for (const workspaceId of workspaceIds) params.append('workspace_id', workspaceId);
		const res = await apiJSON(`/api/payroll/rates?${params}`);
		return toPaginatedResult<UserTaskRate>(res, page, pageSize);
	},

	async getTaskTypesPage(
		page = 1,
		pageSize = 50,
		search = '',
		workspaceIds: string[] = [],
	): Promise<PaginatedResult<TaskType>> {
		const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
		if (search.trim()) params.set('search', search.trim());
		for (const workspaceId of workspaceIds) params.append('workspace_id', workspaceId);
		const res = await apiJSON(`/api/payroll/task-types?${params}`);
		return toPaginatedResult<TaskType>(res, page, pageSize);
	},

	async getEmployeeRateOptions(workspaceId?: string): Promise<EmployeeRateOptions> {
		const query = workspaceId
			? `?workspace_id=${encodeURIComponent(workspaceId)}`
			: '';
		const res = await apiJSON(`/api/payroll/rate-options${query}`);
		return res.data as EmployeeRateOptions;
	},

	async saveEmployeeRate(
		payload: Omit<UserTaskRate, 'id' | 'created_at' | 'updated_at'>,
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
		entry_count: number;
		approved_submission_count: number;
		payroll_total: number;
		invoice_total: number;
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

	async getPeriods(): Promise<PayrollPeriod[]> {
		const firstPage = await this.getPeriodsPage(1, 100);
		const pages = await Promise.all(
			Array.from(
				{ length: Math.max(0, Math.ceil(firstPage.total / firstPage.page_size) - 1) },
				(_, index) => this.getPeriodsPage(index + 2, 100),
			),
		);
		return [...firstPage.items, ...pages.flatMap((page) => page.items)];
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

	async generate(periodId: string): Promise<{ count: number; entries: PayrollEntry[] }> {
		const res = await apiJSON('/api/payroll/periods/generate', {
			method: 'POST',
			body: JSON.stringify({ payroll_period_id: periodId }),
		});
		invalidateQueryKey(['payroll']);
		return res.data as { count: number; entries: PayrollEntry[] };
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
