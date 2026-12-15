import { apiClient, unwrap } from '$lib/api/client';

export type AuditLogFilters = {
	reference_entity?: string;
	reference_id?: string;
	action?: string;
	actor_id?: string;
	date_from?: string;
	date_to?: string;
};

export type WorkflowLedgerFilters = {
	entity_type?: string;
	record_id?: string;
	action?: string;
	changed_by?: string;
	date_from?: string;
	date_to?: string;
};

export type ErrorLogFilters = {
	date_from?: string;
	date_to?: string;
};

function withoutBlank<T extends Record<string, string | undefined>>(filters: T): Partial<T> {
	return Object.fromEntries(
		Object.entries(filters).filter(([, value]) => value?.trim()),
	) as Partial<T>;
}

export interface PaginatedResult<T> {
	total: number;
	page: number;
	page_size: number;
	items: T[];
}

export const auditApi = {
	async getAuditLogs(filters: AuditLogFilters = {}, page = 1, page_size = 50) {
		const res = await apiClient
			.GET('/api/audit-ledger/audit-logs', { params: { query: { ...withoutBlank(filters), page, page_size } } })
			.then(unwrap);
		return res.data;
	},

	async getAuditLog(logId: string) {
		const res = await apiClient
			.GET('/api/audit-ledger/audit-logs/{log_id}', { params: { path: { log_id: logId } } })
			.then(unwrap);
		return res.data;
	},

	async getWorkflowLedger(filters: WorkflowLedgerFilters = {}, page = 1, page_size = 50) {
		const res = await apiClient
			.GET('/api/audit-ledger/workflow-ledger', { params: { query: { ...withoutBlank(filters), page, page_size } } })
			.then(unwrap);
		return res.data;
	},

	async getErrorLogs(filters: ErrorLogFilters = {}, page = 1, page_size = 50) {
		const res = await apiClient
			.GET('/api/audit-ledger/error-logs', { params: { query: { ...withoutBlank(filters), page, page_size } } })
			.then(unwrap);
		return res.data;
	},

	async getErrorLog(errorId: string) {
		const res = await apiClient
			.GET('/api/audit-ledger/error-logs/{error_id}', { params: { path: { error_id: errorId } } })
			.then(unwrap);
		return res.data;
	},
};
