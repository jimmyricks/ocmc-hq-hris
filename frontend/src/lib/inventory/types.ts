export type InventoryGroup = {
  id: string;
  name: string;
  description?: string | null;
};

export type InventoryItem = {
  id: string;
  code: string;
  name: string;
  group_id: string;
  group_name: string | null;
  unit: string;
  on_hand: number;
  reorder_level: number;
  reorder_alert: boolean;
  is_active: boolean;
  opening_balance_recorded: boolean;
};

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

export type PurchaseRequest = {
  id: string;
  requester_id: string;
  status: string;
  progress: "awaiting_receipt" | "partially_received" | "fully_received";
  notes?: string | null;
  rejection_reason?: string | null;
  submitted_at?: string | null;
  approved_at?: string | null;
  lines: PurchaseRequestLine[];
};

export type PurchaseReceipt = {
  id: string;
  request_id: string;
  request_status: string | null;
  status: string;
  notes?: string | null;
  rejection_reason?: string | null;
  submitted_at?: string | null;
  confirmed_at?: string | null;
  lines: {
    id: string;
    request_line_id: string;
    item_id: string;
    item_name: string | null;
    quantity: number;
  }[];
};
