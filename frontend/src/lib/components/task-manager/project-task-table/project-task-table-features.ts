import {
  columnVisibilityFeature,
  rowSelectionFeature,
  tableFeatures,
} from "@tanstack/svelte-table";

export const features = tableFeatures({
  columnVisibilityFeature,
  rowSelectionFeature,
});

export type ProjectTaskTableFeatures = typeof features;
