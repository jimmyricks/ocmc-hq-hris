import { apiClient, unwrap } from "./client";
import { invalidateQueryKey } from "./query-keys";

export function getTaskWorkflowProgress(taskId: string) {
  return apiClient
    .GET("/api/workflow/tasks/{task_id}/progress", { params: { path: { task_id: taskId } } })
    .then(unwrap);
}

export async function transitionTask(taskId: string, action: string) {
  const result = await apiClient
    .POST("/api/workflow/tasks/{task_id}/transition", {
      params: { path: { task_id: taskId } },
      body: { action },
    })
    .then(unwrap);
  invalidateQueryKey(["tasks"]);
  return result;
}
