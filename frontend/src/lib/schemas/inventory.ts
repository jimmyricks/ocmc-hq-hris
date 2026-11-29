import { z } from "zod";

export const inventoryItemSchema = z.object({
  code: z.string().trim().min(1, "Enter an item code.").max(64),
  name: z.string().trim().min(1, "Enter an item name.").max(200),
  group_id: z.string().min(1, "Choose an item group."),
  unit: z.string().trim().min(1, "Enter a unit.").max(32),
  reorder_level: z.coerce.number().int().min(0, "Reorder level cannot be negative."),
});

export const inventoryRequestSchema = z.object({
  notes: z.string().max(2000),
  lines: z
    .array(
      z.object({
        item_id: z.string().min(1, "Choose an item."),
        quantity: z.coerce.number().int().min(1, "Quantity must be at least one."),
        note: z.string().max(500),
      }),
    )
    .min(1, "Add at least one requested item."),
});

export const inventoryReceiptSchema = z.object({
  notes: z.string().max(2000),
  lines: z
    .array(
      z.object({
        request_line_id: z.string().min(1),
        quantity: z.coerce.number().int().min(1, "Quantity must be at least one."),
      }),
    )
    .min(1, "Add at least one received item."),
});
