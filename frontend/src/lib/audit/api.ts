import { apiClient, unwrap } from '$lib/api/client';

export type AuditLogFilters = {
	reference_entity?: string;
	reference_id?: string;
	action?: string;
	actor_id?: string;
	date_from?: string;
	date_to?: string;
};

export type LedgerFilters = {
	user_id?: string;
	entry_type?: string;
	reference_entity?: string;
	period_from?: string;
	period_to?: string;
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

	async getLedger(filters: LedgerFilters = {}, page = 1, page_size = 50) {
		const res = await apiClient
			.GET('/api/audit-ledger/ledger', { params: { query: { ...withoutBlank(filters), page, page_size } } })
			.then(unwrap);
		return res.data;
	},
};
