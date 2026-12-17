import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

export type Task = components["schemas"]["TaskListItem"];
export type TaskDetail = components["schemas"]["TaskRead"];
export type TaskListPage = components["schemas"]["TaskListPage"];
export type TaskCreateBody = components["schemas"]["TaskCreate"];
export type TaskUpdateBody = components["schemas"]["TaskUpdate"];
export type TaskAssignment = components["schemas"]["TaskAssignmentRead"];
export type TaskSubmission = components["schemas"]["TaskSubmissionRead"];
export type TaskSubmissionCreateBody = components["schemas"]["TaskSubmissionCreate"];
export type TaskApprovalCreateBody = components["schemas"]["TaskApprovalCreate"];
export type TaskDeliverable = components["schemas"]["TaskDeliverable"];
export type TaskType = components["schemas"]["TaskTypeListItem"];
export type TaskCategory = components["schemas"]["TaskCategoryListItem"];
export type ProjectMember = components["schemas"]["ProjectMemberListItem"];
export type WorkflowProgress = components["schemas"]["WorkflowProgressRead"];
export type WorkflowNextAction = components["schemas"]["WorkflowNextActionRead"];
export type ApprovalDecision = TaskApprovalCreateBody["decision"];

export interface TaskActivityEntry {
  id: string;
  previous_state: string | null;
  next_state: string;
  action: string | null;
  changed_by: string | null;
  actor_name: string;
  changed_at: string | null;
  notes: string | null;
}

export interface TaskActivity {
  entries: TaskActivityEntry[];
  revision_count: number;
}

export interface TaskListQuery {
  project_id?: string;
  states?: string[];
  search?: string;
  page?: number;
  page_size?: number;
}

export async function listTasks(query: TaskListQuery = {}): Promise<TaskListPage> {
  const result = await apiClient.GET("/api/project-tasks/tasks", {
    params: { query },
  });
  return unwrap(result);
}

// Kanban needs every matching task, not just the current page — same
// approach as the web page (pages of 100, capped at 10 requests).
export async function listAllTasks(query: Omit<TaskListQuery, "page" | "page_size"> = {}): Promise<Task[]> {
  const pageSize = 100;
  const all: Task[] = [];
  for (let page = 1; page <= 10; page += 1) {
    const res = await listTasks({ ...query, page, page_size: pageSize });
    all.push(...res.data);
    if (res.data.length < pageSize || all.length >= res.total) break;
  }
  return all;
}

export async function getTask(taskId: string): Promise<TaskDetail> {
  const result = await apiClient.GET("/api/project-tasks/tasks/{task_id}", {
    params: { path: { task_id: taskId } },
  });
  const envelope = unwrap(result);
  return envelope.data;
}

export async function createTask(body: TaskCreateBody): Promise<TaskDetail> {
  const result = await apiClient.POST("/api/project-tasks/tasks", { body });
  const envelope = unwrap(result);
  return envelope.data;
}

export async function updateTask(taskId: string, body: TaskUpdateBody): Promise<TaskDetail> {
  const result = await apiClient.PATCH("/api/project-tasks/tasks/{task_id}", {
    params: { path: { task_id: taskId } },
    body,
  });
  const envelope = unwrap(result);
  return envelope.data;
}

export async function deleteTask(taskId: string): Promise<void> {
  const result = await apiClient.DELETE("/api/project-tasks/tasks/{task_id}", {
    params: { path: { task_id: taskId } },
  });
  unwrap(result);
}

export async function listTaskAssignments(taskId: string): Promise<TaskAssignment[]> {
  const result = await apiClient.GET("/api/project-tasks/tasks/{task_id}/assignments", {
    params: { path: { task_id: taskId } },
  });
  return unwrap(result).data;
}

export async function assignTask(taskId: string, userId: string): Promise<void> {
  const result = await apiClient.POST("/api/project-tasks/tasks/{task_id}/assign", {
    params: { path: { task_id: taskId } },
    body: { user_id: userId },
  });
  unwrap(result);
}

export async function listTaskSubmissions(taskId: string): Promise<TaskSubmission[]> {
  const result = await apiClient.GET("/api/project-tasks/tasks/{task_id}/submissions", {
    params: { path: { task_id: taskId } },
  });
  return unwrap(result).data;
}

export async function submitWork(body: TaskSubmissionCreateBody): Promise<void> {
  const result = await apiClient.POST("/api/project-tasks/submissions", { body });
  unwrap(result);
}

export async function approveSubmission(submissionId: string, body: TaskApprovalCreateBody): Promise<void> {
  const result = await apiClient.POST("/api/project-tasks/submissions/{submission_id}/approve", {
    params: { path: { submission_id: submissionId } },
    body,
  });
  unwrap(result);
}

export async function getTaskDeliverable(taskId: string): Promise<TaskDeliverable> {
  const result = await apiClient.GET("/api/project-tasks/tasks/{task_id}/deliverable", {
    params: { path: { task_id: taskId } },
  });
  return unwrap(result).data;
}

// The activity endpoint returns untyped JSON in the OpenAPI schema, so the
// envelope is unpacked by hand — same shapes as the web client.
export async function getTaskActivity(taskId: string): Promise<TaskActivity> {
  const res = await apiClient.GET("/api/project-tasks/tasks/{task_id}/activity", {
    params: { path: { task_id: taskId } },
  });
  const body = unwrap(res) as { data: TaskActivity };
  return body.data;
}

export async function listTaskTypes(): Promise<TaskType[]> {
  const result = await apiClient.GET("/api/project-tasks/task-types", {
    params: { query: { page_size: 100 } },
  });
  return unwrap(result).data;
}

export async function listTaskCategories(): Promise<TaskCategory[]> {
  const result = await apiClient.GET("/api/project-tasks/task-categories", {
    params: { query: { page_size: 100 } },
  });
  return unwrap(result).data;
}

export async function listProjectMembers(projectId: string): Promise<ProjectMember[]> {
  const result = await apiClient.GET("/api/project-tasks/projects/{project_id}/members", {
    params: { path: { project_id: projectId }, query: { page_size: 200 } },
  });
  return unwrap(result).data;
}

export async function addProjectMember(
  projectId: string,
  body: { user_id: string; role?: "manager" | "member" },
): Promise<ProjectMember> {
  const result = await apiClient.POST("/api/project-tasks/projects/{project_id}/members", {
    params: { path: { project_id: projectId } },
    body: { user_id: body.user_id, role: body.role ?? "member" },
  });
  return unwrap(result).data;
}

// Eligible (user, task type) pairs — used to filter task types per assignee,
// mirroring taskApi.getEligibility() in the web client.
export interface EligibilityRow {
  user_id: string;
  task_type_id: string;
}

export async function listEligibility(): Promise<EligibilityRow[]> {
  const result = await apiClient.GET("/api/project-tasks/eligibility");
  const body = unwrap(result) as { data: EligibilityRow[] } | EligibilityRow[];
  return Array.isArray(body) ? body : (body.data ?? []);
}

export async function getTaskWorkflowProgress(taskId: string): Promise<WorkflowProgress | null> {
  const result = await apiClient.GET("/api/workflow/tasks/{task_id}/progress", {
    params: { path: { task_id: taskId } },
  });
  const envelope = unwrap(result) as { data?: WorkflowProgress };
  return envelope.data ?? null;
}

export async function transitionTask(taskId: string, action: string): Promise<void> {
  const result = await apiClient.POST("/api/workflow/tasks/{task_id}/transition", {
    params: { path: { task_id: taskId } },
    body: { action },
  });
  unwrap(result);
}
