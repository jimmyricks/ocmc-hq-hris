import { apiClient, unwrap } from "./client";
import type { components } from "./schema";

export type NotificationCatalogEntry = components["schemas"]["NotificationCatalogEntryRead"];
export type NotificationSubscription = components["schemas"]["NotificationSubscriptionRead"];

export function listNotificationCatalog() {
  return apiClient.GET("/api/notifications/catalog").then(unwrap);
}

export function listMyNotificationSubscriptions() {
  return apiClient.GET("/api/notifications/subscriptions/me").then(unwrap);
}

export function subscribeNotification(catalogId: string) {
  return apiClient
    .POST("/api/notifications/subscriptions/me", { body: { catalog_id: catalogId } })
    .then(unwrap);
}

export function unsubscribeNotification(subscriptionId: string) {
  return apiClient
    .DELETE("/api/notifications/subscriptions/me/{subscription_id}", {
      params: { path: { subscription_id: subscriptionId } },
    })
    .then(unwrap);
}

export type NotificationInboxItem = components["schemas"]["NotificationInboxItemRead"];
export type NotificationInbox = components["schemas"]["NotificationInboxRead"];
export type NotificationReadStateResult = components["schemas"]["NotificationReadStateResult"];
export type NotificationTarget = components["schemas"]["NotificationTargetRead"];

export async function listMyNotifications(options: { cursor?: string; limit?: number } = {}) {
  const response = await apiClient
    .GET("/api/notifications/me", {
      params: {
        query: {
          ...(options.cursor ? { cursor: options.cursor } : {}),
          ...(options.limit ? { limit: options.limit } : {}),
        },
      },
    })
    .then(unwrap);
  return response.data as NotificationInbox;
}

export async function markNotificationsRead(ids: string[]) {
  const response = await apiClient
    .POST("/api/notifications/me/mark-read", { body: { ids } })
    .then(unwrap);
  return response.data as NotificationReadStateResult;
}

export async function markNotificationsUnread(ids: string[]) {
  const response = await apiClient
    .POST("/api/notifications/me/mark-unread", { body: { ids } })
    .then(unwrap);
  return response.data as NotificationReadStateResult;
}

export async function getNotificationTarget(notificationId: string) {
  const response = await apiClient
    .GET("/api/notifications/{notification_id}/target", {
      params: { path: { notification_id: notificationId } },
    })
    .then(unwrap);
  return response.data as NotificationTarget;
}
