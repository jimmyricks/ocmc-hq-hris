import type { BadgeVariant } from '$lib/components/ui/badge/badge.svelte';
import type { PayrollPeriodStatus } from './types.js';

/**
 * Canonical payroll-period status presentation. The variants map onto the same
 * global color tokens the project workflow states use (`warning` for review
 * states, matching the projects "For Review" color) so statuses look uniform
 * across the app.
 */
export const PAYROLL_PERIOD_STATUS_META: Record<
	PayrollPeriodStatus,
	{ label: string; badgeVariant: BadgeVariant }
> = {
	OPEN: { label: 'Open', badgeVariant: 'secondary' },
	LOCKED: { label: 'Locked', badgeVariant: 'warning' },
	IN_REVIEW: { label: 'In review', badgeVariant: 'warning' },
	APPROVED: { label: 'Approved', badgeVariant: 'secondary' },
	PAID: { label: 'Paid', badgeVariant: 'success' },
};

export function payrollPeriodStatusMeta(status: string): {
	label: string;
	badgeVariant: BadgeVariant;
} {
	return (
		PAYROLL_PERIOD_STATUS_META[status as PayrollPeriodStatus] ?? {
			label: status,
			badgeVariant: 'secondary',
		}
	);
}
