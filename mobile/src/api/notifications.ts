import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

export type NotificationInboxItem = components["schemas"]["NotificationInboxItemRead"];
export type NotificationInbox = components["schemas"]["NotificationInboxRead"];
export type NotificationReadStateResult = components["schemas"]["NotificationReadStateResult"];
export type NotificationTarget = components["schemas"]["NotificationTargetRead"];
export type NotificationCategory = "project" | "task" | "activity" | "payroll";

export async function listMyNotifications(options: {
  cursor?: string;
  limit?: number;
  category?: NotificationCategory;
} = {}): Promise<NotificationInbox> {
  const response = await apiClient
    .GET("/api/notifications/me", {
      params: {
        query: {
          ...(options.cursor ? { cursor: options.cursor } : {}),
          ...(options.limit ? { limit: options.limit } : {}),
          ...(options.category ? { category: options.category } : {}),
        },
      },
    })
    .then(unwrap);
  return response.data as NotificationInbox;
}

export async function markNotificationsRead(ids: string[]): Promise<NotificationReadStateResult> {
  const response = await apiClient
    .POST("/api/notifications/me/mark-read", { body: { ids } })
    .then(unwrap);
  return response.data as NotificationReadStateResult;
}

export async function markNotificationsUnread(ids: string[]): Promise<NotificationReadStateResult> {
  const response = await apiClient
    .POST("/api/notifications/me/mark-unread", { body: { ids } })
    .then(unwrap);
  return response.data as NotificationReadStateResult;
}

export async function getNotificationTarget(notificationId: string): Promise<NotificationTarget> {
  const response = await apiClient
    .GET("/api/notifications/{notification_id}/target", {
      params: { path: { notification_id: notificationId } },
    })
    .then(unwrap);
  return response.data as NotificationTarget;
}
