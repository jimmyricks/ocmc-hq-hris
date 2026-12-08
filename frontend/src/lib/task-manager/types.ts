import type { components } from '$lib/api/schema';
import type { ProjectType } from './project-types.js';

export type { ProjectType } from './project-types.js';
export type ProjectStatus = 'active' | 'archived' | 'closed';
export type TaskStatus =
	| 'draft'
	| 'pending'
	| 'in_progress'
	| 'for_review'
	| 'for_approval'
	| 'submitted'
	| 'needs_revision'
	| 'approved'
	| 'closed'
	| 'cancelled'
	| (string & {});
export type Priority = 'low' | 'medium' | 'high' | 'urgent';

// workflow_state IS the task status (single field). See user-journey.md Journey 7.
export type WorkflowState = TaskStatus;

export type ApprovalDecision = 'approved' | 'rejected' | 'needs_revision';

export interface WorkflowTransition {
	action_slug: string;
	action_label: string;
	from_state?: string | null;
	to_state: string;
	to_state_label?: string;
	allowed_roles?: string[];
}

export type WorkflowProgress = components['schemas']['WorkflowProgressRead'];


export interface UserWorkspaceMembership {
	workspace_id: string;
	workspace_name: string;
	membership_role: 'member' | 'supervisor' | (string & {});
	is_home?: boolean;
}


export interface User {
	id: string;
	username?: string;
	email: string;
	full_name: string;
	first_name?: string;
	last_name?: string;
	contact_number?: string;
	department?: string;
	site?: string;
	employee_id?: string;
	is_active: boolean;
	is_superuser?: boolean;
	memberships?: UserWorkspaceMembership[];
	created_at?: string;
	updated_at?: string;
}

export type SubmissionMode = 'link' | 'text';






export type SubmissionStatus = 'draft' | 'submitted' | 'under_review' | 'needs_revision' | 'approved' | 'rejected';


// Member-safe current deliverable: latest submission link or text, else the task's link.

// Member-safe per-task summary returned by the deliverable endpoint.


export interface Comment {
	id: string;
	entity_name: string;
	record_id: string;
	parent_id?: string | null;
	body: string;
	author_id: string;
	author_username?: string;
	is_edited?: boolean;
	created_at?: string;
	updated_at?: string;
}

// Record types come from the generated API types.
export type Project = components['schemas']['ProjectRead'];
export type ProjectMember = components['schemas']['ProjectMemberListItem'];
export type TaskType = components['schemas']['TaskTypeListItem'];
export type TaskCategory = components['schemas']['TaskCategoryListItem'];
export type TaskAssignment = components['schemas']['TaskAssignmentRead'];
export type TaskLink = components['schemas']['TaskLinkRead'];
export type TaskSubmission = components['schemas']['TaskSubmissionRead'];
export type TaskApproval = components['schemas']['TaskApprovalRead'];
export type Task = components['schemas']['TaskListItem'];
export type TaskDeliverable = components['schemas']['TaskDeliverable'];
export type TaskSummary = components['schemas']['TaskSummaryRead'];
