import { apiClient, unwrap } from "$lib/api/client";
import type { components } from "$lib/api/schema";
import { dispatchEntityInvalidation } from "$lib/entity-sync.js";

type ItemWrite = components["schemas"]["ItemWrite"];
type ItemGroupWrite = components["schemas"]["ItemGroupWrite"];
type PurchaseRequestWrite = components["schemas"]["PurchaseRequestWrite"];
type PurchaseReceiptWrite = components["schemas"]["PurchaseReceiptWrite"];

export const inventoryApi = {
  async items(activeOnly = false) {
    const res = await apiClient
      .GET("/api/inventory/items", { params: { query: { active_only: activeOnly } } })
      .then(unwrap);
    return res.data;
  },

  async searchItems(search: string, pageSize = 5) {
    const res = await apiClient
      .GET("/api/inventory/items", {
        params: {
          query: {
            active_only: true,
            search: search.trim() || undefined,
            page: 1,
            page_size: pageSize,
          },
        },
      })
      .then(unwrap);
    return res.data ?? [];
  },

  async groups() {
    return (await apiClient.GET("/api/inventory/groups").then(unwrap)).data;
  },

  async saveGroup(payload: ItemGroupWrite, id?: string) {
    const res = id
      ? await apiClient
          .PUT("/api/inventory/groups/{group_id}", { params: { path: { group_id: id } }, body: payload })
          .then(unwrap)
      : await apiClient.POST("/api/inventory/groups", { body: payload }).then(unwrap);
    dispatchEntityInvalidation("inventory_item");
    return res.data;
  },

  async saveItem(payload: ItemWrite, id?: string) {
    const res = id
      ? await apiClient
          .PUT("/api/inventory/items/{item_id}", { params: { path: { item_id: id } }, body: payload })
          .then(unwrap)
      : await apiClient.POST("/api/inventory/items", { body: payload }).then(unwrap);
    dispatchEntityInvalidation("inventory_item");
    return res.data;
  },

  async setOpeningBalance(itemId: string, quantity: number, reason: string) {
    const res = await apiClient
      .POST("/api/inventory/items/{item_id}/opening-balance", {
        params: { path: { item_id: itemId } },
        body: { quantity, reason },
      })
      .then(unwrap);
    dispatchEntityInvalidation("inventory_item");
    return res.data;
  },

  async requests() {
    return (await apiClient.GET("/api/inventory/purchase-requests").then(unwrap)).data;
  },

  async saveRequest(payload: PurchaseRequestWrite, id?: string) {
    const res = id
      ? await apiClient
          .PUT("/api/inventory/purchase-requests/{request_id}", { params: { path: { request_id: id } }, body: payload })
          .then(unwrap)
      : await apiClient.POST("/api/inventory/purchase-requests", { body: payload }).then(unwrap);
    dispatchEntityInvalidation("inventory_item");
    return res.data;
  },

  async requestAction(id: string, action: string, reason = "") {
    const res = await apiClient
      .POST("/api/inventory/purchase-requests/{request_id}/action", {
        params: { path: { request_id: id } },
        body: { action, reason },
      })
      .then(unwrap);
    dispatchEntityInvalidation("inventory_item");
    return res.data;
  },

  async receipts() {
    return (await apiClient.GET("/api/inventory/receipts").then(unwrap)).data;
  },

  async saveReceipt(payload: PurchaseReceiptWrite, id?: string) {
    const res = id
      ? await apiClient
          .PUT("/api/inventory/receipts/{receipt_id}", { params: { path: { receipt_id: id } }, body: payload })
          .then(unwrap)
      : await apiClient.POST("/api/inventory/receipts", { body: payload }).then(unwrap);
    dispatchEntityInvalidation("inventory_item");
    return res.data;
  },

  async receiptAction(id: string, action: string, reason = "") {
    const res = await apiClient
      .POST("/api/inventory/receipts/{receipt_id}/action", {
        params: { path: { receipt_id: id } },
        body: { action, reason },
      })
      .then(unwrap);
    dispatchEntityInvalidation("inventory_item");
    return res.data;
  },
};
