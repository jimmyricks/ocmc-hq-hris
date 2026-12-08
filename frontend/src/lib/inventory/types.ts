import type { components } from '$lib/api/schema';
export type InventoryGroup = components['schemas']['ItemGroupRead'];

export type InventoryItem = components['schemas']['ItemRead'];

export type PurchaseRequestLine = {
  id: string;
  item_id: string;
  item_name: string | null;
  item_code: string | null;
  unit: string | null;
  quantity: number;
  received_quantity: number;
  note?: string | null;
};

export type PurchaseRequest = components['schemas']['PurchaseRequestRead'];

export type PurchaseReceipt = components['schemas']['PurchaseReceiptRead'];
