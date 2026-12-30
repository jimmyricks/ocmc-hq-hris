import { ApiError, type PaginatedResult } from '$lib/api/index.js';
import { apiClient, unwrap } from '$lib/api/client';
import { dispatchEntityInvalidation } from '$lib/entity-sync.js';
import type { components } from '$lib/api/schema';

type Schemas = components['schemas'];
type ListBody<T> = { data: T[]; total?: number | null; page?: number | null; page_size?: number | null };

function toPage<T>(body: ListBody<T>, page: number, pageSize: number): PaginatedResult<T> {
	return {
		items: body.data,
		total: Number(body.total ?? 0),
		page: Number(body.page ?? page),
		page_size: Number(body.page_size ?? pageSize),
	};
}

function requireData<T>(body: { data?: T | null }): T {
	if (body.data == null) throw new ApiError('Payroll response was empty.', 502);
	return body.data;
}

async function allPages<T>(
	first: (page: number) => Promise<PaginatedResult<T>>,
): Promise<T[]> {
	const firstPage = await first(1);
	const pages = await Promise.all(
		Array.from(
			{ length: Math.max(0, Math.ceil(firstPage.total / firstPage.page_size) - 1) },
			(_, index) => first(index + 2),
		),
	);
	return [...firstPage.items, ...pages.flatMap((page) => page.items)];
}

export const payrollApi = {
	async getEmployeeRates(): Promise<Schemas['UserTaskRateRead'][]> {
		const body = await apiClient
			.GET('/api/payroll/rates', { params: { query: { page: 1, page_size: 200 } } })
			.then(unwrap);
		return body.data;
	},

	async getTaskTypesPage(
		page = 1,
		pageSize = 50,
		search = '',
		filters: {
			requiresApproval?: boolean;
			submissionMode?: string;
			unit?: string;
			projectType?: string;
		} = {},
	): Promise<
		PaginatedResult<Schemas['PayrollTaskTypeListItem']> & {
			summary: Schemas['PayrollTaskTypeCatalogSummary'];
		}
	> {
		const body = await apiClient
			.GET('/api/payroll/task-types', {
				params: {
					query: {
						page,
						page_size: pageSize,
						search: search.trim() || undefined,
						requires_approval: filters.requiresApproval,
						submission_mode: filters.submissionMode || undefined,
						unit: filters.unit || undefined,
						project_type: filters.projectType || undefined,
					},
				},
			})
			.then(unwrap);
		return { ...toPage(body, page, pageSize), summary: body.summary };
	},

	async getSetupStatus(): Promise<Schemas['PayrollSetupStatus']> {
		const body = await apiClient.GET('/api/payroll/setup-status').then(unwrap);
		return requireData(body);
	},

	async getEmployeeRateOptions(workspaceId?: string): Promise<Schemas['RateOptions']> {
		const body = await apiClient
			.GET('/api/payroll/rate-options', {
				params: { query: { workspace_id: workspaceId } },
			})
			.then(unwrap);
		return requireData(body);
	},

	async saveEmployeeRate(
		payload: Schemas['EmployeeRateRequest'],
		id?: string,
	): Promise<Schemas['UserTaskRateRead']> {
		const body = id
			? await apiClient
					.PUT('/api/payroll/rates/{rate_id}', { params: { path: { rate_id: id } }, body: payload })
					.then(unwrap)
			: await apiClient.POST('/api/payroll/rates', { body: payload }).then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return requireData(body);
	},

	async deleteEmployeeRate(id: string): Promise<void> {
		await apiClient
			.DELETE('/api/payroll/rates/{rate_id}', { params: { path: { rate_id: id } } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async getHrSummary(): Promise<Schemas['HrPayrollSummary']> {
		return requireData(await apiClient.GET('/api/payroll/hr/summary').then(unwrap));
	},

	async getPeriodsOverviewPage(
		page = 1,
		pageSize = 25,
		statuses: string[] = [],
		periodMonth = '',
	): Promise<Schemas['PeriodsOverviewPage'] & { items: Schemas['PeriodsOverviewPage']['data'] }> {
		const body = await apiClient
			.GET('/api/payroll/hr/periods/overview', {
				params: {
					query: {
						page,
						page_size: pageSize,
						status: statuses.length ? statuses : undefined,
						period_month: periodMonth || undefined,
					},
				},
			})
			.then(unwrap);
		return { ...body, items: body.data };
	},

	async getMyPayslipsPage(page = 1, pageSize = 25): Promise<PaginatedResult<Schemas['PayslipListItem']>> {
		const body = await apiClient
			.GET('/api/payroll/my-payslips', { params: { query: { page, page_size: pageSize } } })
			.then(unwrap);
		return toPage(body, page, pageSize);
	},

	async getMyPayslips(): Promise<Schemas['PayslipListItem'][]> {
		return allPages((page) => this.getMyPayslipsPage(page, 100));
	},

	async getPeriods(): Promise<Schemas['PayrollPeriodRead'][]> {
		const body = await apiClient.GET('/api/payroll/periods').then(unwrap);
		return body.data ?? [];
	},

	async getPeriodsPage(page = 1, pageSize = 50): Promise<PaginatedResult<Schemas['PayrollPeriodRead']>> {
		const body = await apiClient
			.GET('/api/payroll/periods', { params: { query: { page, page_size: pageSize } } })
			.then(unwrap);
		return toPage(body, page, pageSize);
	},

	async getPeriod(periodId: string): Promise<Schemas['PayrollPeriodRead']> {
		const body = await apiClient
			.GET('/api/payroll/periods/{period_id}', { params: { path: { period_id: periodId } } })
			.then(unwrap);
		return requireData(body);
	},

	async getPeriodAttendanceEmployees(
		periodId: string,
		page = 1,
		pageSize = 25,
	): Promise<PaginatedResult<Schemas['AttendanceEmployeeGroupRead']>> {
		const body = await apiClient
			.GET('/api/payroll/periods/{payroll_period_id}/employees', {
				params: { path: { payroll_period_id: periodId }, query: { page, page_size: pageSize } },
			})
			.then(unwrap);
		return toPage(body, page, pageSize);
	},

	async getEmployeePeriodAttendance(
		periodId: string,
		userId: string,
	): Promise<Schemas['AttendanceRecordWithCorrection'][]> {
		const body = await apiClient
			.GET('/api/payroll/periods/{payroll_period_id}/employees/{user_id}/attendance', {
				params: { path: { payroll_period_id: periodId, user_id: userId } },
			})
			.then(unwrap);
		return body.data ?? [];
	},

	async approveEmployeePeriodAttendance(
		periodId: string,
		userId: string,
		records: Schemas['AttendancePeriodRowAdjustment'][],
		reason: string,
	): Promise<Schemas['AttendancePeriodApprovalResult']> {
		const body = await apiClient
			.POST('/api/payroll/periods/{payroll_period_id}/employees/{user_id}/attendance/approve', {
				params: { path: { payroll_period_id: periodId, user_id: userId } },
				body: { records, reason },
			})
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		dispatchEntityInvalidation("attendance_record");
		return requireData(body);
	},

	async reviewAttendanceCorrection(
		correctionId: string,
		decision: 'approved' | 'rejected',
		note?: string,
	): Promise<Schemas['AttendanceCorrectionRead']> {
		const body = await apiClient
			.POST('/api/payroll/attendance/corrections/{correction_id}/decision', {
				params: { path: { correction_id: correctionId } },
				body: { decision, note },
			})
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		dispatchEntityInvalidation("attendance_record");
		return requireData(body);
	},

	async getSettings(): Promise<Schemas['PayrollSettingsRead'] | null> {
		const body = await apiClient.GET('/api/payroll/settings').then(unwrap);
		return body.data ?? null;
	},

	async saveSettings(data: Schemas['PayrollSettingsUpdate']): Promise<Schemas['PayrollSettingsRead']> {
		const body = await apiClient.PUT('/api/payroll/settings', { body: data }).then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return body.data;
	},

	async createPeriod(
		payload: Omit<Schemas['CreatePayrollPeriodRequest'], 'period_type'> & { period_type?: string },
	): Promise<Schemas['PayrollPeriodRead']> {
		const body = await apiClient
			.POST('/api/payroll/periods', { body: { period_type: 'bi_monthly', ...payload } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return body.data;
	},

	async generate(periodId: string): Promise<Schemas['PayrollRunLockBody']> {
		const body = await apiClient
			.POST('/api/payroll/periods/generate', { body: { payroll_period_id: periodId } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return body.data;
	},

	async lockPeriod(periodId: string): Promise<Schemas['PayrollRunLockBody']> {
		const body = await apiClient
			.POST('/api/payroll/periods/{period_id}/lock', { params: { path: { period_id: periodId } } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return requireData(body);
	},

	async getRuns(periodId: string): Promise<Schemas['PayrollRunSummary'][]> {
		const body = await apiClient
			.GET('/api/payroll/periods/{period_id}/runs', { params: { path: { period_id: periodId } } })
			.then(unwrap);
		return body.data ?? [];
	},

	async getRun(runId: string): Promise<Schemas['PayrollRunDetail']> {
		const body = await apiClient
			.GET('/api/payroll/runs/{run_id}', { params: { path: { run_id: runId } } })
			.then(unwrap);
		return requireData(body);
	},

	async getRunDtr(runId: string): Promise<Schemas['DtrBody']> {
		const body = await apiClient
			.GET('/api/payroll/runs/{run_id}/dtr', { params: { path: { run_id: runId } } })
			.then(unwrap);
		return requireData(body);
	},

	async addDtrAdjustment(runId: string, payload: Schemas['AdjustmentIn']): Promise<void> {
		await apiClient
			.POST('/api/payroll/runs/{run_id}/dtr/adjustments', {
				params: { path: { run_id: runId } },
				body: payload,
			})
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async approveRunDtr(runId: string, acknowledgeAnomalies = false, acknowledgementReason?: string): Promise<void> {
		await apiClient
			.POST('/api/payroll/runs/{run_id}/dtr/approve', {
				params: { path: { run_id: runId } },
				body: {
					acknowledge_anomalies: acknowledgeAnomalies,
					acknowledgement_reason: acknowledgementReason?.trim() || undefined,
				},
			})
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async getRunTasks(runId: string): Promise<Schemas['RunTaskRow'][]> {
		const body = await apiClient
			.GET('/api/payroll/runs/{run_id}/tasks', { params: { path: { run_id: runId } } })
			.then(unwrap);
		return body.data ?? [];
	},

	async setRunTasks(runId: string, tasks: Schemas['TaskToggle'][]): Promise<void> {
		await apiClient
			.PUT('/api/payroll/runs/{run_id}/tasks', { params: { path: { run_id: runId } }, body: { tasks } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async getRunFinal(runId: string): Promise<Schemas['FinalBody']> {
		const body = await apiClient
			.GET('/api/payroll/runs/{run_id}/final', { params: { path: { run_id: runId } } })
			.then(unwrap);
		return requireData(body);
	},

	async addRunOverride(runId: string, payload: Schemas['OverrideIn']): Promise<void> {
		await apiClient
			.POST('/api/payroll/runs/{run_id}/lines', { params: { path: { run_id: runId } }, body: payload })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async updateRunOverride(runId: string, lineId: string, payload: Schemas['OverrideUpdateIn']): Promise<void> {
		await apiClient
			.PUT('/api/payroll/runs/{run_id}/lines/{line_id}', {
				params: { path: { run_id: runId, line_id: lineId } },
				body: payload,
			})
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async approveRun(runId: string): Promise<void> {
		await apiClient
			.POST('/api/payroll/runs/{run_id}/approve', { params: { path: { run_id: runId } } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async markPeriodPaid(periodId: string): Promise<Schemas['PayrollPeriodRead']> {
		const body = await apiClient
			.POST('/api/payroll/periods/{period_id}/mark-paid', { params: { path: { period_id: periodId } } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return requireData(body);
	},

	async getEmployeePayProfilesPage(
		page = 1,
		pageSize = 50,
		search = '',
		filters: { payTypes?: string[]; taskRates?: string[] } = {},
	): Promise<PaginatedResult<Schemas['PayProfileListItem']>> {
		const body = await apiClient
			.GET('/api/payroll/employees', {
				params: {
					query: {
						page,
						page_size: pageSize,
						search: search.trim() || undefined,
						pay_types: filters.payTypes?.length ? filters.payTypes : undefined,
						task_rates: filters.taskRates?.length ? filters.taskRates : undefined,
					},
				},
			})
			.then(unwrap);
		return toPage(body, page, pageSize);
	},

	async getEmployeeTaskRates(userId: string): Promise<Schemas['UserTaskRateRead'][]> {
		const body = await apiClient
			.GET('/api/payroll/rates', { params: { query: { user_id: userId, page_size: 200 } } })
			.then(unwrap);
		return body.data ?? [];
	},

	async updateEmployeeProfile(
		employeeId: string,
		profile: Schemas['EmployeeProfileIn'],
	): Promise<Schemas['PayProfile']> {
		const body = await apiClient
			.PUT('/api/payroll/employees/{employee_id}/profile', {
				params: { path: { employee_id: employeeId } },
				body: profile,
			})
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return requireData(body);
	},

	async carryOverTask(runId: string, taskId: string, reason: string): Promise<void> {
		await apiClient
			.POST('/api/payroll/runs/{run_id}/tasks/carry-over', {
				params: { path: { run_id: runId } },
				body: { task_id: taskId, reason },
			})
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
	},

	async rerunPeriod(periodId: string): Promise<{ new_runs: number; new_tasks: number; recomputed_runs: number }> {
		const body = await apiClient
			.POST('/api/payroll/periods/{period_id}/rerun', { params: { path: { period_id: periodId } } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return requireData(body);
	},

	async approvePeriod(periodId: string): Promise<Schemas['PayrollPeriodRead']> {
		const body = await apiClient
			.POST('/api/payroll/periods/{period_id}/approve', { params: { path: { period_id: periodId } } })
			.then(unwrap);
		dispatchEntityInvalidation("payroll_period");
		return body.data;
	},
};
