import { apiClient, unwrap } from "./client";
import { apiFetch } from "$lib/api/index";
import { dispatchEntityInvalidation } from "$lib/entity-sync";
import type { components } from "./schema";

async function mutated<T>(request: Promise<T>): Promise<T> {
  const result = await request;
  dispatchEntityInvalidation("task");
  return result;
}

async function mutatedProjects<T>(request: Promise<T>): Promise<T> {
  const result = await request;
  dispatchEntityInvalidation("project");
  return result;
}

async function mutatedTaskTypes<T>(request: Promise<T>): Promise<T> {
  const result = await request;
  dispatchEntityInvalidation("task_type");
  return result;
}

export type TaskCreateBody = components["schemas"]["TaskCreate"];
export type TaskUpdateBody = components["schemas"]["TaskUpdate"];
export type TaskAssignmentCreateBody = components["schemas"]["TaskAssignmentCreate"];
export type TaskSubmissionCreateBody = components["schemas"]["TaskSubmissionCreate"];
export type TaskApprovalCreateBody = components["schemas"]["TaskApprovalCreate"];

export type TaskListQuery = {
  project_id?: string;
  states?: string[];
  task_type_ids?: string[];
  search?: string;
  page?: number;
  page_size?: number;
};

export type MyTasksQuery = TaskListQuery & {
  status?: "active" | "completed" | "all";
  assignee_ids?: string[];
};

export type TaskTypeCreateBody = components["schemas"]["TaskTypeCreate"];
export type TaskTypeUpdateBody = components["schemas"]["TaskTypeUpdate"];

export type ProjectCreateBody = components["schemas"]["ProjectCreate"];
export type ProjectUpdateBody = components["schemas"]["ProjectUpdate"];

function listProjects(query: { page?: number; page_size?: number } = {}) {
  return apiClient.GET("/api/project-tasks/projects", { params: { query } }).then(unwrap);
}

export async function listAllProjects() {
  const pageSize = 200;
  const first = await listProjects({ page: 1, page_size: pageSize });
  if (first.total <= first.data.length) return first.data;
  const pageCount = Math.ceil(first.total / pageSize);
  const remaining = await Promise.all(
    Array.from({ length: pageCount - 1 }, (_, index) =>
      listProjects({ page: index + 2, page_size: pageSize }),
    ),
  );
  return [first.data, ...remaining.map((page) => page.data)].flat();
}

export function createProject(body: ProjectCreateBody) {
  return mutatedProjects(apiClient.POST("/api/project-tasks/projects", { body }).then(unwrap));
}

export function updateProject(projectId: string, body: ProjectUpdateBody) {
  return mutatedProjects(
    apiClient
      .PATCH("/api/project-tasks/projects/{project_id}", { params: { path: { project_id: projectId } }, body })
      .then(unwrap),
  );
}

export type ProjectMemberCreateBody = components["schemas"]["ProjectMemberCreate"];

function listProjectMembers(projectId: string, query: { page?: number; page_size?: number } = {}) {
  return apiClient
    .GET("/api/project-tasks/projects/{project_id}/members", {
      params: { path: { project_id: projectId }, query },
    })
    .then(unwrap);
}

export async function listAllProjectMembers(projectId: string) {
  return (await listProjectMembers(projectId, { page_size: 200 })).data;
}

export function addProjectMember(projectId: string, body: ProjectMemberCreateBody) {
  return apiClient
    .POST("/api/project-tasks/projects/{project_id}/members", { params: { path: { project_id: projectId } }, body })
    .then(unwrap);
}

export function removeProjectMember(memberId: string) {
  return apiClient
    .DELETE("/api/project-tasks/project-members/{member_id}", { params: { path: { member_id: memberId } } })
    .then(unwrap);
}

export function listTaskAssignments(taskId: string) {
  return apiClient
    .GET("/api/project-tasks/tasks/{task_id}/assignments", { params: { path: { task_id: taskId } } })
    .then(unwrap);
}

export function listTaskSubmissions(taskId: string) {
  return apiClient
    .GET("/api/project-tasks/tasks/{task_id}/submissions", { params: { path: { task_id: taskId } } })
    .then(unwrap);
}

export function listTaskTypes(query: { page?: number; page_size?: number } = {}) {
  return apiClient.GET("/api/project-tasks/task-types", { params: { query } }).then(unwrap);
}

export function createTaskType(body: TaskTypeCreateBody) {
  return mutatedTaskTypes(apiClient.POST("/api/project-tasks/task-types", { body }).then(unwrap));
}

export function updateTaskType(taskTypeId: string, body: TaskTypeUpdateBody) {
  return mutatedTaskTypes(
    apiClient
      .PATCH("/api/project-tasks/task-types/{task_type_id}", { params: { path: { task_type_id: taskTypeId } }, body })
      .then(unwrap),
  );
}

export function deleteTaskType(taskTypeId: string) {
  return mutatedTaskTypes(
    mutated(
      apiClient
        .DELETE("/api/project-tasks/task-types/{task_type_id}", { params: { path: { task_type_id: taskTypeId } } })
        .then(unwrap),
    ),
  );
}

export function listTaskCategories(query: { page?: number; page_size?: number } = {}) {
  return apiClient.GET("/api/project-tasks/task-categories", { params: { query } }).then(unwrap);
}

export function listTasks(query: TaskListQuery = {}) {
  return apiClient.GET("/api/project-tasks/tasks", { params: { query } }).then(unwrap);
}

export async function listAllTasks(query: Omit<TaskListQuery, "page" | "page_size"> = {}) {
  const pageSize = 100;
  const first = await listTasks({ ...query, page: 1, page_size: pageSize });
  if (first.total <= first.data.length) return first.data;
  const pageCount = Math.ceil(first.total / pageSize);
  const remaining = await Promise.all(
    Array.from({ length: pageCount - 1 }, (_, index) =>
      listTasks({ ...query, page: index + 2, page_size: pageSize }),
    ),
  );
  return [first.data, ...remaining.map((page) => page.data)].flat();
}

export function listMyTasks(query: MyTasksQuery = {}) {
  return apiClient.GET("/api/project-tasks/my-tasks", { params: { query } }).then(unwrap);
}

export function getTask(taskId: string) {
  return apiClient
    .GET("/api/project-tasks/tasks/{task_id}", { params: { path: { task_id: taskId } } })
    .then(unwrap);
}

export type TaskActivityEntry = {
  id: string;
  previous_state: string | null;
  next_state: string;
  action: string | null;
  changed_by: string | null;
  actor_name: string;
  changed_at: string | null;
  notes: string | null;
};

export type TaskActivity = {
  entries: TaskActivityEntry[];
  revision_count: number;
};

export function getTaskActivity(taskId: string): Promise<TaskActivity> {
  return apiFetch(`/api/project-tasks/tasks/${encodeURIComponent(taskId)}/activity`).then(
    async (res) => {
      if (!res.ok) throw new Error(`Failed to load task activity (${res.status})`);
      const body = await res.json();
      return body.data as TaskActivity;
    },
  );
}

export function createTask(body: TaskCreateBody, options?: TaskMutationOptions) {
  return optionallyMutated(apiClient.POST("/api/project-tasks/tasks", { body }).then(unwrap), options);
}

type TaskMutationOptions = { invalidate?: boolean };

function optionallyMutated<T>(request: Promise<T>, options?: TaskMutationOptions) {
  return options?.invalidate === false ? request : mutated(request);
}

export function updateTask(taskId: string, body: TaskUpdateBody, options?: TaskMutationOptions) {
  return optionallyMutated(
    apiClient
      .PATCH("/api/project-tasks/tasks/{task_id}", { params: { path: { task_id: taskId } }, body })
      .then(unwrap),
    options,
  );
}

export function deleteTask(taskId: string) {
  return mutated(
    apiClient.DELETE("/api/project-tasks/tasks/{task_id}", { params: { path: { task_id: taskId } } }).then(unwrap),
  );
}

export function getTaskDeliverable(taskId: string) {
  return apiClient
    .GET("/api/project-tasks/tasks/{task_id}/deliverable", { params: { path: { task_id: taskId } } })
    .then(unwrap);
}

export function assignTask(taskId: string, body: TaskAssignmentCreateBody, options?: TaskMutationOptions) {
  return optionallyMutated(
    apiClient
      .POST("/api/project-tasks/tasks/{task_id}/assign", { params: { path: { task_id: taskId } }, body })
      .then(unwrap),
    options,
  );
}

// ---------------------------------------------------------------------------
// Subtasks (Album / EP)
// ---------------------------------------------------------------------------

export type SubtaskCreateBody = components["schemas"]["SubtaskCreate"];
export type SubtaskUpdateBody = components["schemas"]["SubtaskUpdate"];
export type SubtaskAssignee = components["schemas"]["SubtaskAssigneeRead"];
export type SubtaskRow = components["schemas"]["SubtaskRead"];

export async function listSubtasks(taskId: string): Promise<SubtaskRow[]> {
  const response = await apiClient
    .GET("/api/project-tasks/tasks/{task_id}/subtasks", {
      params: { path: { task_id: taskId } },
    })
    .then(unwrap);
  return response.data;
}

export function createSubtask(parentTaskId: string, body: SubtaskCreateBody, options?: TaskMutationOptions) {
  return optionallyMutated(
    apiClient
      .POST("/api/project-tasks/tasks/{task_id}/subtasks", {
        params: { path: { task_id: parentTaskId } },
        body,
      })
      .then(unwrap),
    options,
  );
}

export function updateSubtask(subtaskId: string, body: SubtaskUpdateBody, options?: TaskMutationOptions) {
  return optionallyMutated(
    apiClient
      .PATCH("/api/project-tasks/subtasks/{subtask_id}", {
        params: { path: { subtask_id: subtaskId } },
        body,
      })
      .then(unwrap),
    options,
  );
}

export async function quickAddSubtasks(parentTaskId: string, options?: TaskMutationOptions): Promise<SubtaskRow[]> {
  const request = apiClient
    .POST("/api/project-tasks/tasks/{task_id}/subtasks/quick-add", {
      params: { path: { task_id: parentTaskId } },
    })
    .then(unwrap)
    .then((response) => response.data);
  return optionallyMutated(request, options);
}

export function submitWork(body: TaskSubmissionCreateBody) {
  return mutated(apiClient.POST("/api/project-tasks/submissions", { body }).then(unwrap));
}

export function approveSubmission(submissionId: string, body: TaskApprovalCreateBody) {
  return mutated(
    apiClient
      .POST("/api/project-tasks/submissions/{submission_id}/approve", {
        params: { path: { submission_id: submissionId } },
        body,
      })
      .then(unwrap),
  );
}

export type BulkTaskAction = "start" | "submit" | "approve" | "delete";

export type BulkTaskResult = {
  task_id: string;
  ok: boolean;
  error?: string | null;
};

export type BulkTaskStatusResponse = {
  results: BulkTaskResult[];
  succeeded: number;
  failed: number;
};

export function bulkUpdateTaskStatus(
  taskIds: string[],
  action: BulkTaskAction,
): Promise<BulkTaskStatusResponse> {
  return mutated(
    apiClient
      .POST("/api/project-tasks/tasks/bulk-status", {
        body: { task_ids: taskIds, action },
      })
      .then(unwrap)
      .then((response) => (response as { data: BulkTaskStatusResponse }).data),
  ) as Promise<BulkTaskStatusResponse>;
}
