import type { components } from '$lib/api/schema';
export type AuditLog = components['schemas']['AuditLogRead'];
export type WorkflowLedgerEntry = components['schemas']['WorkflowLedgerRead'];
export type ErrorLogEntry = components['schemas']['ErrorLogSummary'];
export type ErrorLogDetail = components['schemas']['ErrorLogRead'];
export type Ledger = components['schemas']['LedgerRead'];
