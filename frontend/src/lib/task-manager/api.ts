import { lookupUsers } from '$lib/api/users';
import type { ApprovalDecision, Comment, Project, ProjectMember, Task, TaskAssignment, TaskApproval, TaskCategory, TaskLink, TaskSubmission, TaskSummary, TaskType, User, WorkflowProgress, WorkflowTransition } from './types.js';
import {
	apiJSON,
	listEntity,
	listFiltered,
	listFilteredPage,
	getEntityRecord,
	saveEntity,
	deleteEntity,
	toPaginatedResult,
	type EntityFilter,
	type PaginatedResult,
} from '$lib/api/index.js';
import { invalidateQueryKey } from '$lib/api/query-keys.js';

export const taskApi = {
	async getCurrentUser(): Promise<User> {
		const res = await apiJSON('/api/profile');
		return res.data as User;
	},

	async getUsers(): Promise<User[]> {
		return lookupUsers();
	},

	async getProjects(): Promise<Project[]> {
		const res = await listEntity('project', 1, 100);
		return (res.data ?? []) as Project[];
	},

	async getProject(id: string): Promise<Project | undefined> {
		const res = await getEntityRecord('project', id);
		return res.data as Project | undefined;
	},

	async getAllProjectsWithMeta(): Promise<Project[]> {
		return this.getProjects();
	},

	async getTaskTypes(): Promise<TaskType[]> {
		const res = await listEntity('task_type', 1, 100);
		return (res.data ?? []) as TaskType[];
	},

	async getTaskCategories(): Promise<TaskCategory[]> {
		const res = await listEntity('task_category', 1, 100);
		return (res.data ?? []) as TaskCategory[];
	},

	async getEligibility(): Promise<Array<{ user_id: string; task_type_id: string }>> {
		const res = await apiJSON('/api/project-tasks/eligibility');
		return res.data ?? [];
	},

	async deleteTask(id: string): Promise<void> {
		await deleteEntity('task', id);
		invalidateQueryKey(['tasks']);
	},

	// --- Project members (security boundary: only members can be assigned tasks) ---
	async getProjectMembers(projectId: string): Promise<ProjectMember[]> {
		const res = await listFiltered('project_member', [
			{ field: 'project_id', op: 'eq', value: projectId },
		], 1, 100);
		return (res.data ?? []) as ProjectMember[];
	},

	async getProjectMemberCandidates(projectId: string): Promise<User[]> {
		const res = await apiJSON(`/api/project-tasks/projects/${projectId}/member-candidates`);
		return (res.data ?? []) as User[];
	},

	async addProjectMember(projectId: string, userId: string, role?: string): Promise<ProjectMember> {
		const res = await saveEntity('project_member', {
			project_id: projectId,
			user_id: userId,
			role: role ?? 'member',
		});
		return res.data as ProjectMember;
	},

	async removeProjectMember(memberId: string): Promise<void> {
		await deleteEntity('project_member', memberId);
	},

	// --- Comments (per-task conversation thread) ---
	async getComments(taskId: string): Promise<Comment[]> {
		const res = await apiJSON(`/api/features/comments/task/${taskId}`);
		return (res.data ?? []) as Comment[];
	},

	async addComment(taskId: string, body: string): Promise<Comment> {
		const res = await apiJSON(`/api/features/comments/task/${taskId}`, {
			method: 'POST',
			body: JSON.stringify({ body }),
		});
		return res.data as Comment;
	},

	async updateComment(taskId: string, commentId: string, body: string): Promise<Comment> {
		const res = await apiJSON(`/api/features/comments/task/${taskId}/${commentId}`, {
			method: 'PUT',
			body: JSON.stringify({ body }),
		});
		return res.data as Comment;
	},

	async deleteComment(taskId: string, commentId: string): Promise<void> {
		await apiJSON(`/api/features/comments/task/${taskId}/${commentId}`, { method: 'DELETE' });
	},

	async getTaskAssignments(taskId: string): Promise<TaskAssignment[]> {
		const res = await apiJSON(`/api/project-tasks/tasks/${taskId}/assignments`);
		// Backend wraps paginated result: { data: { data: [...], total, page, page_size } }
		const inner = res.data;
		if (Array.isArray(inner)) return inner as TaskAssignment[];
		if (inner && Array.isArray(inner.data)) return inner.data as TaskAssignment[];
		return [];
	},

	async getSubmissionsForAssignment(assignmentId: string): Promise<TaskSubmission[]> {
		const res = await listFiltered('task_submission', [{ field: 'task_assignment_id', op: 'eq', value: assignmentId }], 1, 100);
		return (res.data ?? []) as TaskSubmission[];
	},

	async getSubmissionsForTask(taskId: string): Promise<TaskSubmission[]> {
		const assignments = await this.getTaskAssignments(taskId);
		const all: TaskSubmission[] = [];
		for (const a of assignments) {
			const subs = await this.getSubmissionsForAssignment(a.id);
			all.push(...subs);
		}
		return all.sort((a, b) => (b.version ?? 0) - (a.version ?? 0));
	},

	async getTaskLinks(taskId: string): Promise<TaskLink[]> {
		const res = await listFiltered('task_link', [{ field: 'task_id', op: 'eq', value: taskId }], 1, 100);
		return (res.data ?? []) as TaskLink[];
	},

	// --- Workflow engine ---
	async getWorkflowProgress(entity: string, recordId: string): Promise<WorkflowProgress> {
		const res = await apiJSON(`/api/entity/${entity}/${recordId}/workflow-progress`);
		return res.data as WorkflowProgress;
	},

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

	async executeWorkflowTransition(entity: string, payload: {
		record_id: string;
		action: string;
	}): Promise<any> {
		const res = await apiJSON(`/api/entity/${entity}/workflow`, {
			method: 'POST',
			body: JSON.stringify(payload),
		});
		return res.data;
	},
};

// No-op helpers kept for backwards compatibility while the UI is migrated.
