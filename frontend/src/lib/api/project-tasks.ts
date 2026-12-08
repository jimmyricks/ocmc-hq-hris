import { apiClient, unwrap } from "./client";
import { invalidateQueryKey } from "./query-keys";
import type { components } from "./schema";

async function mutated<T>(request: Promise<T>): Promise<T> {
  const result = await request;
  invalidateQueryKey(["tasks"]);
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
  search?: string;
  page?: number;
  page_size?: number;
};

export type MyTasksQuery = TaskListQuery & {
  status?: "active" | "completed" | "all";
  assignee_ids?: string[];
};

export type ProjectCreateBody = components["schemas"]["ProjectCreate"];
export type ProjectUpdateBody = components["schemas"]["ProjectUpdate"];

export function listProjects(query: { page?: number; page_size?: number } = {}) {
  return apiClient.GET("/api/project-tasks/projects", { params: { query } }).then(unwrap);
}

export async function listAllProjects() {
  return (await listProjects({ page_size: 100 })).data;
}

export function getProject(projectId: string) {
  return apiClient
    .GET("/api/project-tasks/projects/{project_id}", { params: { path: { project_id: projectId } } })
    .then(unwrap);
}

export function createProject(body: ProjectCreateBody) {
  return apiClient.POST("/api/project-tasks/projects", { body }).then(unwrap);
}

export function updateProject(projectId: string, body: ProjectUpdateBody) {
  return apiClient
    .PATCH("/api/project-tasks/projects/{project_id}", { params: { path: { project_id: projectId } }, body })
    .then(unwrap);
}

export function listTasks(query: TaskListQuery = {}) {
  return apiClient.GET("/api/project-tasks/tasks", { params: { query } }).then(unwrap);
}

export function listMyTasks(query: MyTasksQuery = {}) {
  return apiClient.GET("/api/project-tasks/my-tasks", { params: { query } }).then(unwrap);
}

export function getTask(taskId: string) {
  return apiClient
    .GET("/api/project-tasks/tasks/{task_id}", { params: { path: { task_id: taskId } } })
    .then(unwrap);
}

export function createTask(body: TaskCreateBody) {
  return mutated(apiClient.POST("/api/project-tasks/tasks", { body }).then(unwrap));
}

export function updateTask(taskId: string, body: TaskUpdateBody) {
  return mutated(
    apiClient
      .PATCH("/api/project-tasks/tasks/{task_id}", { params: { path: { task_id: taskId } }, body })
      .then(unwrap),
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

export function assignTask(taskId: string, body: TaskAssignmentCreateBody) {
  return mutated(
    apiClient
      .POST("/api/project-tasks/tasks/{task_id}/assign", { params: { path: { task_id: taskId } }, body })
      .then(unwrap),
  );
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
