import { lookupUsers } from '$lib/api/users';
import type { ApprovalDecision, Project, ProjectMember, Task, TaskAssignment, TaskApproval, TaskCategory, TaskLink, TaskSubmission, TaskSummary, TaskType, User, WorkflowTransition } from './types.js';
import { apiJSON } from '$lib/api/index.js';

export const taskApi = {
	async getCurrentUser(): Promise<User> {
		const res = await apiJSON('/api/profile');
		return res.data as User;
	},

	async getUsers(): Promise<User[]> {
		return lookupUsers();
	},

	async getEligibility(): Promise<Array<{ user_id: string; task_type_id: string }>> {
		const res = await apiJSON('/api/project-tasks/eligibility');
		return res.data ?? [];
	},

	// --- Project members (security boundary: only members can be assigned tasks) ---
	async getProjectMemberCandidates(projectId: string): Promise<User[]> {
		const res = await apiJSON(`/api/project-tasks/projects/${projectId}/member-candidates`);
		return (res.data ?? []) as User[];
	},

	// --- Workflow engine ---
	async getAvailableWorkflowTransitions(
		entity: string,
		state: string,
		recordId?: string,
	): Promise<WorkflowTransition[]> {
		const params = new URLSearchParams({ current_state: state });
		if (recordId) params.set('record_id', recordId);
		const res = await apiJSON(`/api/workflow/${entity}/transitions?${params}`);
		return ((res.data ?? []) as Array<WorkflowTransition & {
			to_state_slug?: string;
			to_state_label?: string;
		}>).map((transition) => ({
			...transition,
			to_state: transition.to_state ?? transition.to_state_slug ?? '',
			to_state_label: transition.to_state_label ?? transition.to_state_slug,
		}));
	},
};

// No-op helpers kept for backwards compatibility while the UI is migrated.
