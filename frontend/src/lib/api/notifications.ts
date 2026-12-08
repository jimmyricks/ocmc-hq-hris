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
