import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

export type Comment = components["schemas"]["CommentRead"];

export async function listTaskComments(taskId: string): Promise<Comment[]> {
  const res = await apiClient.GET("/api/features/comments/task/{task_id}", {
    params: { path: { task_id: taskId } },
  });
  return unwrap(res).data;
}

export async function addTaskComment(taskId: string, body: string): Promise<Comment> {
  const res = await apiClient.POST("/api/features/comments/task/{task_id}", {
    params: { path: { task_id: taskId } },
    body: { body },
  });
  return unwrap(res).data;
}

export async function updateTaskComment(taskId: string, commentId: string, body: string): Promise<Comment> {
  const res = await apiClient.PUT("/api/features/comments/task/{task_id}/{comment_id}", {
    params: { path: { task_id: taskId, comment_id: commentId } },
    body: { body },
  });
  return unwrap(res).data;
}

export async function deleteTaskComment(taskId: string, commentId: string): Promise<void> {
  const res = await apiClient.DELETE("/api/features/comments/task/{task_id}/{comment_id}", {
    params: { path: { task_id: taskId, comment_id: commentId } },
  });
  unwrap(res);
}
