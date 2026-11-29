import { apiJSON } from "$lib/api/index.js";
import { invalidateQueryKey } from "$lib/api/query-keys.js";
import type {
  InventoryGroup,
  InventoryItem,
  PurchaseReceipt,
  PurchaseRequest,
} from "./types.js";

export const inventoryApi = {
  async items(activeOnly = false): Promise<InventoryItem[]> {
    const params = activeOnly ? "?active_only=true" : "";
    const response = await apiJSON(`/api/inventory/items${params}`);
    return response.data as InventoryItem[];
  },

  async groups(): Promise<InventoryGroup[]> {
    const response = await apiJSON("/api/inventory/groups");
    return response.data as InventoryGroup[];
  },

  async saveGroup(payload: Partial<InventoryGroup>, id?: string): Promise<InventoryGroup> {
    const response = await apiJSON(
      id ? `/api/inventory/groups/${id}` : "/api/inventory/groups",
      { method: id ? "PUT" : "POST", body: JSON.stringify(payload) },
    );
    invalidateQueryKey(["inventory"]);
    return response.data as InventoryGroup;
  },

  async saveItem(payload: Partial<InventoryItem>, id?: string): Promise<InventoryItem> {
    const response = await apiJSON(
      id ? `/api/inventory/items/${id}` : "/api/inventory/items",
      { method: id ? "PUT" : "POST", body: JSON.stringify(payload) },
    );
    invalidateQueryKey(["inventory"]);
    return response.data as InventoryItem;
  },

  async setOpeningBalance(itemId: string, quantity: number, reason: string): Promise<InventoryItem> {
    const response = await apiJSON(`/api/inventory/items/${itemId}/opening-balance`, {
      method: "POST",
      body: JSON.stringify({ quantity, reason }),
    });
    invalidateQueryKey(["inventory"]);
    return response.data as InventoryItem;
  },

  async requests(): Promise<PurchaseRequest[]> {
    const response = await apiJSON("/api/inventory/purchase-requests");
    return response.data as PurchaseRequest[];
  },

  async saveRequest(payload: Record<string, unknown>, id?: string): Promise<PurchaseRequest> {
    const response = await apiJSON(
      id ? `/api/inventory/purchase-requests/${id}` : "/api/inventory/purchase-requests",
      { method: id ? "PUT" : "POST", body: JSON.stringify(payload) },
    );
    invalidateQueryKey(["inventory"]);
    return response.data as PurchaseRequest;
  },

  async requestAction(id: string, action: string, reason = ""): Promise<PurchaseRequest> {
    const response = await apiJSON(`/api/inventory/purchase-requests/${id}/action`, {
      method: "POST",
      body: JSON.stringify({ action, reason }),
    });
    invalidateQueryKey(["inventory"]);
    return response.data as PurchaseRequest;
  },

  async receipts(): Promise<PurchaseReceipt[]> {
    const response = await apiJSON("/api/inventory/receipts");
    return response.data as PurchaseReceipt[];
  },

  async saveReceipt(payload: Record<string, unknown>, id?: string): Promise<PurchaseReceipt> {
    const response = await apiJSON(
      id ? `/api/inventory/receipts/${id}` : "/api/inventory/receipts",
      { method: id ? "PUT" : "POST", body: JSON.stringify(payload) },
    );
    invalidateQueryKey(["inventory"]);
    return response.data as PurchaseReceipt;
  },

  async receiptAction(id: string, action: string, reason = ""): Promise<PurchaseReceipt> {
    const response = await apiJSON(`/api/inventory/receipts/${id}/action`, {
      method: "POST",
      body: JSON.stringify({ action, reason }),
    });
    invalidateQueryKey(["inventory"]);
    return response.data as PurchaseReceipt;
  },
};
