import ListTodoIcon from '$lib/components/icons/hero/queue-list.svelte';
import HourglassIcon from '$lib/components/icons/hero/clock.svelte';
import EyeIcon from '$lib/components/icons/hero/eye.svelte';
import BadgeCheckIcon from '$lib/components/icons/hero/check-badge.svelte';
import LockIcon from '$lib/components/icons/hero/lock-closed.svelte';
import XIcon from '$lib/components/icons/hero/x-mark.svelte';

import type { Priority, TaskStatus, WorkflowState, SubmissionMode } from './types.js';
import type { BadgeVariant } from '$lib/components/ui/badge/badge.svelte';

export const STATUS_META: Record<
	string,
	{ label: string; badgeVariant: BadgeVariant; color: string }
> = {
	to_do: { label: 'To Do', badgeVariant: 'muted', color: 'var(--color-foreground)' },
	in_progress: { label: 'In Progress', badgeVariant: 'soft', color: 'var(--color-primary)' },
	for_review: { label: 'For Review', badgeVariant: 'warning', color: 'var(--color-warning)' },
	approved: { label: 'Approved', badgeVariant: 'success', color: 'var(--color-success)' },
	closed: { label: 'Closed', badgeVariant: 'success', color: 'var(--color-success)' },
	cancelled: { label: 'Cancelled', badgeVariant: 'muted', color: 'var(--color-foreground)' },
	draft: { label: 'To Do', badgeVariant: 'muted', color: 'var(--color-foreground)' },
	pending: { label: 'In Progress', badgeVariant: 'soft', color: 'var(--color-primary)' },
	for_approval: { label: 'For Review', badgeVariant: 'warning', color: 'var(--color-warning)' },
	submitted: { label: 'For Review', badgeVariant: 'warning', color: 'var(--color-warning)' },
	needs_revision: { label: 'In Progress', badgeVariant: 'soft', color: 'var(--color-primary)' },
	done: { label: 'Closed', badgeVariant: 'success', color: 'var(--color-success)' },
};

// workflow_state IS the task status. See user-journey.md Journey 7.
export const WORKFLOW_STATE_META: Record<
	string,
	{ label: string; badgeVariant: BadgeVariant; color: string }
> = {
	to_do: { label: 'To Do', badgeVariant: 'muted', color: 'var(--color-foreground)' },
	in_progress: { label: 'In Progress', badgeVariant: 'soft', color: 'var(--color-primary)' },
	for_review: { label: 'For Review', badgeVariant: 'warning', color: 'var(--color-warning)' },
	approved: { label: 'Approved', badgeVariant: 'success', color: 'var(--color-success)' },
	closed: { label: 'Closed', badgeVariant: 'success', color: 'var(--color-success)' },
	draft: { label: 'To Do', badgeVariant: 'muted', color: 'var(--color-foreground)' },
	draft_assigned: { label: 'To Do', badgeVariant: 'muted', color: 'var(--color-foreground)' },
	pending: { label: 'In Progress', badgeVariant: 'soft', color: 'var(--color-primary)' },
	for_approval: { label: 'For Review', badgeVariant: 'warning', color: 'var(--color-warning)' },
	needs_revision: { label: 'In Progress', badgeVariant: 'soft', color: 'var(--color-primary)' },
};

// Map a task record to its effective workflow state, falling back to legacy `status`.
export function taskState(task: { workflow_state?: string | null; status?: string | null }): WorkflowState | TaskStatus {
	const state = task.workflow_state ?? task.status ?? 'to_do';
	return state === 'submitted' ? 'for_review' : state;
}

export function submissionModeOf(value: string | null | undefined): SubmissionMode {
	return value === 'text' || value === 'none' ? value : 'link';
}

// subtask_count is being added to the API ahead of generated type regeneration.
// Read it through a narrow compatibility shape instead of editing schema.d.ts.
export function subtaskCountOf(task: unknown): number | null {
	const count = (task as { subtask_count?: unknown } | null)?.subtask_count;
	return typeof count === 'number' && Number.isFinite(count) ? count : null;
}

export function hasSubtasks(task: unknown, fallbackCount = 0): boolean {
	const count = subtaskCountOf(task);
	return count === null ? fallbackCount > 0 : count > 0;
}

export function isApprovalTransition(transition: {
	action_slug?: string | null;
	to_state?: string | null;
}): boolean {
	return transition.action_slug === 'approve' || transition.to_state === 'approved';
}

export function priorityOf(value: string | null | undefined): Priority {
	switch (value) {
		case 'low':
		case 'medium':
		case 'high':
		case 'urgent':
			return value;
		default:
			return 'medium';
	}
}

export function stateLabel(task: { workflow_state?: string | null; status?: string | null }): string {
	const state = taskState(task);
	if (state in WORKFLOW_STATE_META) {
		return WORKFLOW_STATE_META[state as WorkflowState].label;
	}
	return STATUS_META[state as TaskStatus]?.label ?? String(state);
}

export function stateBadge(task: { workflow_state?: string | null; status?: string | null }): {
	label: string;
	badgeVariant: BadgeVariant;
	color: string;
} {
	const state = taskState(task);
	if (state in WORKFLOW_STATE_META) {
		return WORKFLOW_STATE_META[state as WorkflowState];
	}
	const meta = STATUS_META[state as TaskStatus];
	return meta ?? { label: String(state), badgeVariant: 'secondary', color: 'var(--color-foreground)' };
}

export const PRIORITY_META: Record<Priority, { label: string; badgeVariant: BadgeVariant; color: string }> = {
	urgent: { label: 'Urgent', badgeVariant: 'destructive', color: 'var(--color-destructive)' },
	high: { label: 'High', badgeVariant: 'warning', color: 'var(--color-warning)' },
	medium: { label: 'Medium', badgeVariant: 'info', color: 'var(--color-info)' },
	low: { label: 'Low', badgeVariant: 'soft', color: 'var(--color-primary)' },
};

export function prioritySort(a: Priority, b: Priority): number {
	const order: Priority[] = ['urgent', 'high', 'medium', 'low'];
	return order.indexOf(a) - order.indexOf(b);
}

export function statusSort(a: TaskStatus, b: TaskStatus): number {
	const order = [
		'to_do',
		'in_progress',
		'for_review',
		'approved',
		'closed',
		'cancelled',
		'draft',
		'draft_assigned',
		'pending',
		'for_approval',
		'submitted',
		'needs_revision',
		'done',
	];
	return order.indexOf(a) - order.indexOf(b);
}

export function initials(name: string): string {
	return name
		.split(' ')
		.map((p) => p[0])
		.filter(Boolean)
		.slice(0, 2)
		.join('')
		.toUpperCase();
}

export function formatDueDate(iso: string | null | undefined): {
	relative: string;
	absolute: string;
	isOverdue: boolean;
} {
	if (!iso) {
		return { relative: 'No due date', absolute: '', isOverdue: false };
	}
	const date = new Date(iso);
	const now = new Date();
	now.setHours(0, 0, 0, 0);
	const target = new Date(date);
	target.setHours(0, 0, 0, 0);

	const diffDays = Math.round((target.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));

	let relative = '';
	if (diffDays === 0) relative = 'Today';
	else if (diffDays === 1) relative = 'Tomorrow';
	else if (diffDays === -1) relative = 'Yesterday';
	else if (diffDays > 1 && diffDays <= 6) {
		relative = date.toLocaleDateString('en-US', { weekday: 'long' });
	} else if (diffDays < -1 && diffDays >= -6) {
		relative = `${Math.abs(diffDays)} days ago`;
	} else {
		relative = date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
	}

	const absolute = date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
	const isOverdue = diffDays < 0;

	return { relative: relative || absolute, absolute, isOverdue };
}

export function formatTimestamp(iso: string): string {
	const date = new Date(iso);
	return date.toLocaleString('en-US', {
		month: 'short',
		day: 'numeric',
		hour: 'numeric',
		minute: '2-digit',
	});
}

/**
 * Compact relative time formatter, e.g. "3m", "4h", "1w", "2y".
 * Falls back to absolute short date for anything older than a year.
 */
export function timeAgo(iso: string | null | undefined): string {
	if (!iso) return '';
	const date = new Date(iso);
	const now = Date.now();
	const seconds = Math.round((now - date.getTime()) / 1000);

	if (seconds < 45) return 'now';
	const minutes = Math.round(seconds / 60);
	if (minutes < 60) return `${minutes}m`;
	const hours = Math.round(minutes / 60);
	if (hours < 24) return `${hours}h`;
	const days = Math.round(hours / 24);
	if (days < 7) return `${days}d`;
	const weeks = Math.round(days / 7);
	if (weeks < 5) return `${weeks}w`;
	const months = Math.round(days / 30);
	if (months < 12) return `${months}mo`;
	const years = Math.floor(days / 365);
	if (years >= 1) return `${years}y`;
	return shortDate(iso);
}

export function shortDate(iso: string): string {
	return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

export function todayISO(): string {
	return new Date().toISOString().split('T')[0];
}

export function addDays(days: number): string {
	const d = new Date();
	d.setDate(d.getDate() + days);
	return d.toISOString().split('T')[0];
}

// Canonical workflow-state icons (legacy states fold into their canonical shape).
export const STATE_ICONS: Record<string, typeof HourglassIcon> = {
	to_do: ListTodoIcon,
	in_progress: HourglassIcon,
	for_review: EyeIcon,
	approved: BadgeCheckIcon,
	closed: LockIcon,
	cancelled: XIcon,
	draft: ListTodoIcon,
	draft_assigned: ListTodoIcon,
	pending: HourglassIcon,
	for_approval: EyeIcon,
	submitted: EyeIcon,
	needs_revision: HourglassIcon,
	done: LockIcon,
};

export function stateIcon(state: string | null | undefined) {
	return (state && STATE_ICONS[state]) || null;
}
