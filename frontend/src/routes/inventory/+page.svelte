<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import type { BadgeVariant } from "$lib/components/ui/badge/badge.svelte";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { createQuery } from "@tanstack/svelte-query";
  import { defaults, superForm } from "sveltekit-superforms/client";
  import { zod4Client } from "sveltekit-superforms/adapters";
  import { goto } from "$app/navigation";
  import { page } from "$app/state";
  import { onMount } from "svelte";
  import { getToken } from "$lib/auth";
  import { toast } from "svelte-sonner";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { inventoryApi } from "$lib/inventory/api.js";
  import {
    inventoryItemSchema,
    inventoryReceiptSchema,
    inventoryRequestSchema,
  } from "$lib/schemas/inventory.js";
  import { queryKeys } from "$lib/api/query-keys.js";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import type {
    InventoryGroup,
    InventoryItem,
    PurchaseReceipt,
    PurchaseRequest,
  } from "$lib/inventory/types.js";

  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import * as Sheet from "$lib/components/ui/sheet/index.js";
  import { Switch } from "$lib/components/ui/switch/index.js";
  import LookupCombobox, {
    type LookupOption,
  } from "$lib/components/lookup-combobox.svelte";

  import BoxesIcon from "@lucide/svelte/icons/boxes";
  import ChevronLeftIcon from "@lucide/svelte/icons/chevron-left";
  import ChevronRightIcon from "@lucide/svelte/icons/chevron-right";
  import PackageCheckIcon from "@lucide/svelte/icons/package-check";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import XIcon from "@lucide/svelte/icons/x";

  type Panel =
    | "item"
    | "group"
    | "opening"
    | "request-form"
    | "request-detail"
    | "receipt-form"
    | "receipt-detail";

  const appState = useAppState();
  const user = $derived(appState.user);
  const isAdmin = $derived(appState.isSystemAdmin);
  let view = $state("items");
  let loading = $state(true);
  let saving = $state(false);
  let error = $state("");
  let items = $state<InventoryItem[]>([]);
  let groups = $state<InventoryGroup[]>([]);
  let requests = $state<PurchaseRequest[]>([]);
  let receipts = $state<PurchaseReceipt[]>([]);
  let search = $state("");
  let itemGroupFilters = $state<string[]>([]);
  let itemStatusFilters = $state<string[]>([]);
  let stockStatusFilters = $state<string[]>([]);
  let requestStatusFilters = $state<string[]>([]);
  let requestProgressFilters = $state<string[]>([]);
  let panelOpen = $state(false);
  let panel = $state<Panel>("item");
  let itemMode = $state<"details" | "edit">("details");
  let requestPane = $state("details");
  let itemId = $state("");
  let requestId = $state("");
  let receiptId = $state("");
  let requestEditingId = $state("");
  let itemForm = $state({
    code: "",
    name: "",
    group_id: "",
    unit: "each",
    reorder_level: 0,
    is_active: true,
  });
  let groupForm = $state({ name: "", description: "" });
  let requestForm = $state({ notes: "" });
  let requestLines = $state<{ item_id: string; quantity: number; note: string }[]>([]);
  let receiptForm = $state({ notes: "" });
  let receiptLines = $state<{ request_line_id: string; quantity: number; item_name: string }[]>([]);
  let openingForm = $state({ quantity: 0, reason: "" });

  const selectedItem = $derived(items.find((item) => item.id === itemId) ?? null);
  const selectedRequest = $derived(requests.find((request) => request.id === requestId) ?? null);
  const selectedReceipt = $derived(receipts.find((receipt) => receipt.id === receiptId) ?? null);
  const selectedRequestReceipts = $derived(
    receipts.filter((receipt) => receipt.request_id === requestId),
  );
  const visibleItems = $derived(
    items.filter((item) =>
      `${item.code} ${item.name} ${item.group_name ?? ""}`.toLowerCase().includes(search.toLowerCase()) &&
      (!itemGroupFilters.length || itemGroupFilters.includes(item.group_id ?? "")) &&
      (!itemStatusFilters.length || itemStatusFilters.includes(item.is_active ? "active" : "inactive")),
    ),
  );
  const visibleStock = $derived(
    items.filter((item) =>
      `${item.code} ${item.name} ${item.group_name ?? ""}`.toLowerCase().includes(search.toLowerCase()) &&
      (!itemGroupFilters.length || itemGroupFilters.includes(item.group_id ?? "")) &&
      (!stockStatusFilters.length || stockStatusFilters.includes(item.reorder_alert ? "reorder" : "stocked")),
    ),
  );
  const visibleRequests = $derived(
    requests.filter((request) =>
      `${request.id} ${request.status} ${request.lines.map((line) => line.item_name).join(" ")}`.toLowerCase().includes(search.toLowerCase()) &&
      (!requestStatusFilters.length || requestStatusFilters.includes(request.status ?? "")) &&
      (!requestProgressFilters.length || requestProgressFilters.includes(request.progress ?? "")),
    ),
  );
  const groupFilterOptions = $derived(
    groups.map((group) => ({ value: group.id, label: group.name ?? "" })),
  );
  const itemStatusOptions = [
    { value: "active", label: "Active" },
    { value: "inactive", label: "Inactive" },
  ];
  const stockStatusOptions = [
    { value: "reorder", label: "Reorder needed" },
    { value: "stocked", label: "Stocked" },
  ];
  const requestStatusOptions = $derived(
    [...new Set(requests.map((request) => request.status ?? ""))].map((value) => ({
      value,
      label: label(value),
    })),
  );
  const requestProgressOptions = $derived(
    [...new Set(requests.map((request) => request.progress ?? ""))].map((value) => ({
      value,
      label: label(value),
    })),
  );

  function updateFilters(
    selected: string[],
    value: string,
    checked: boolean,
  ): string[] {
    return checked
      ? [...selected, value]
      : selected.filter((item) => item !== value);
  }
  const inventoryQuery = createQuery(() => ({
    queryKey: queryKeys.inventory.overview(user?.id ?? "anonymous"),
    queryFn: async () => {
      const [items, groups, requests, receipts] = await Promise.all([
        inventoryApi.items(),
        inventoryApi.groups(),
        inventoryApi.requests(),
        inventoryApi.receipts(),
      ]);
      return { items, groups, requests, receipts };
    },
    enabled: Boolean(getToken()),
  }));
  const itemColumns = [
    { id: "name", label: "Item", value: (item: InventoryItem) => item.name, sortable: false },
    { id: "code", label: "Code", value: (item: InventoryItem) => item.code, sortable: false },
    {
      id: "group",
      label: "Group",
      value: (item: InventoryItem) => item.group_name ?? "—",
      sortable: false,
    },
    { id: "unit", label: "Unit", value: (item: InventoryItem) => item.unit, sortable: false },
    {
      id: "reorder-level",
      label: "Reorder At",
      value: (item: InventoryItem) => `${item.reorder_level} ${item.unit}`,
      sortable: false,
    },
    {
      id: "status",
      label: "Status",
      value: (item: InventoryItem) => item.is_active ? "Active" : "Inactive",
      sortable: false,
    },
  ];
  const stockColumns = [
    { id: "name", label: "Item", value: (item: InventoryItem) => item.name, sortable: false },
    {
      id: "group",
      label: "Group",
      value: (item: InventoryItem) => item.group_name ?? "—",
      sortable: false,
    },
    {
      id: "on-hand",
      label: "On Hand",
      value: (item: InventoryItem) => `${item.on_hand} ${item.unit}`,
      sortable: false,
    },
    {
      id: "reorder",
      label: "Reorder",
      value: (item: InventoryItem) => item.reorder_alert ? "Reorder needed" : "Stocked",
      sortable: false,
    },
  ];
  const requestColumns = [
    {
      id: "request",
      label: "Request",
      value: (request: PurchaseRequest) => `Request ${request.id.slice(0, 8)}`,
      description: (request: PurchaseRequest) =>
        request.lines.map((line) => `${line.item_name ?? line.item_code} · ${line.quantity}`).join(", "),
      sortable: false,
    },
    {
      id: "status",
      label: "Status",
      value: (request: PurchaseRequest) => label(request.status),
      badgeVariant: (request: PurchaseRequest) => statusBadgeVariant(request.status),
      sortable: false,
    },
    {
      id: "items",
      label: "Items",
      value: (request: PurchaseRequest) => request.lines.length,
      sortable: false,
    },
    {
      id: "progress",
      label: "Receipt Progress",
      value: (request: PurchaseRequest) => label(request.progress),
      badgeVariant: (request: PurchaseRequest) => statusBadgeVariant(request.progress),
      sortable: false,
    },
  ];
  const requestAdapter = zod4Client(inventoryRequestSchema);
  const requestSuperform = superForm(defaults({ notes: "", lines: [] }, requestAdapter), {
    id: "inventory-request-form",
    SPA: true,
    validators: requestAdapter,
    validationMethod: "onsubmit",
  });
  const receiptAdapter = zod4Client(inventoryReceiptSchema);
  const receiptSuperform = superForm(defaults({ notes: "", lines: [] }, receiptAdapter), {
    id: "inventory-receipt-form",
    SPA: true,
    validators: receiptAdapter,
    validationMethod: "onsubmit",
  });

  $effect(() => {
    const currentView = page.url.searchParams.get("view");
    if (currentView === "items" || currentView === "inventory" || currentView === "requests") {
      view = currentView;
    }
  });

  onMount(() => {
    if (!getToken()) {
      void goto("/login");
      return;
    }
  });

  $effect(() => {
    if (inventoryQuery.data) {
      items = inventoryQuery.data.items;
      groups = inventoryQuery.data.groups;
      requests = inventoryQuery.data.requests;
      receipts = inventoryQuery.data.receipts;
    }
    loading = inventoryQuery.isPending || inventoryQuery.isFetching;
    if (inventoryQuery.isError) {
      error =
        inventoryQuery.error instanceof Error
          ? inventoryQuery.error.message
          : "Unable to load inventory";
    }
  });

  function handleDrawerKeydown(event: KeyboardEvent) {
    if (event.key === "Escape" && panelOpen) panelOpen = false;
  }

  async function loadData() {
    error = "";
    const result = await inventoryQuery.refetch();
    if (result.error) {
      error =
        result.error instanceof Error
          ? result.error.message
          : "Unable to load inventory";
    }
  }

  function firstValidationMessage(value: unknown): string | undefined {
    if (typeof value === "string") return value;
    if (Array.isArray(value)) {
      for (const entry of value) {
        const message = firstValidationMessage(entry);
        if (message) return message;
      }
    } else if (value && typeof value === "object") {
      for (const entry of Object.values(value)) {
        const message = firstValidationMessage(entry);
        if (message) return message;
      }
    }
    return undefined;
  }

  function showPanel(nextPanel: Panel) {
    panel = nextPanel;
    panelOpen = true;
  }

  function openItem(item: InventoryItem) {
    itemId = item.id;
    itemForm = {
      code: item.code ?? "",
      name: item.name ?? "",
      group_id: item.group_id ?? "",
      unit: item.unit ?? "",
      reorder_level: item.reorder_level ?? 0,
      is_active: item.is_active ?? false,
    };
    itemMode = "details";
    showPanel("item");
  }

  function newItem() {
    itemId = "";
    itemForm = {
      code: "",
      name: "",
      group_id: groups[0]?.id ?? "",
      unit: "each",
      reorder_level: 0,
      is_active: true,
    };
    itemMode = "edit";
    showPanel("item");
  }

  function openGroup() {
    groupForm = { name: "", description: "" };
    showPanel("group");
  }

  function openRequest(request: PurchaseRequest) {
    requestId = request.id;
    requestPane = "details";
    showPanel("request-detail");
  }

  async function searchRequestItems(search: string): Promise<LookupOption[]> {
    const results = await inventoryApi.searchItems(search, 5);
    return results.map((item) => ({
      id: item.id,
      label: item.name ?? item.code ?? "Item",
      description: item.code ?? undefined,
    }));
  }

  function newRequest() {
    requestEditingId = "";
    requestId = "";
    requestForm = { notes: "" };
    requestLines = [{ item_id: "", quantity: 1, note: "" }];
    showPanel("request-form");
  }

  function editRequest(request: PurchaseRequest) {
    requestEditingId = request.id;
    requestId = request.id;
    requestForm = { notes: request.notes ?? "" };
    requestLines = request.lines.map((line) => ({
      item_id: line.item_id ?? "",
      quantity: line.quantity ?? 0,
      note: line.note ?? "",
    }));
    showPanel("request-form");
  }

  function newReceipt(request: PurchaseRequest) {
    requestId = request.id;
    receiptForm = { notes: "" };
    receiptLines = request.lines
      .map((line) => ({
        request_line_id: line.id,
        quantity: Math.max((line.quantity ?? 0) - line.received_quantity, 0),
        item_name: line.item_name ?? line.item_code ?? "Item",
      }))
      .filter((line) => line.quantity > 0);
    showPanel("receipt-form");
  }

  function openReceipt(receipt: PurchaseReceipt) {
    receiptId = receipt.id;
    showPanel("receipt-detail");
  }

  function openOpeningBalance(item: InventoryItem) {
    itemId = item.id;
    openingForm = { quantity: 0, reason: "" };
    showPanel("opening");
  }

  const itemFormErrors = createFormErrors();

  async function saveItem(event: SubmitEvent) {
    event.preventDefault();
    itemFormErrors.clearAll();
    const validation = inventoryItemSchema.safeParse(itemForm);
    if (!validation.success) {
      itemFormErrors.applyZodIssues(validation.error.issues);
      return;
    }
    saving = true;
    try {
      const item = await inventoryApi.saveItem(itemForm, itemId || undefined);
      itemId = item.id;
      itemMode = "details";
      await loadData();
      toast.success("Item saved");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Unable to save item");
    } finally {
      saving = false;
    }
  }

  async function saveGroup(event: SubmitEvent) {
    event.preventDefault();
    saving = true;
    try {
      const group = await inventoryApi.saveGroup(groupForm);
      groups = [...groups, group].sort((a, b) => (a.name ?? "").localeCompare(b.name ?? ""));
      itemForm.group_id = group.id;
      panel = "item";
      toast.success("Group saved");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Unable to save group");
    } finally {
      saving = false;
    }
  }

  async function saveOpeningBalance(event: SubmitEvent) {
    event.preventDefault();
    if (!itemId) return;
    saving = true;
    try {
      await inventoryApi.setOpeningBalance(
        itemId,
        Number(openingForm.quantity),
        openingForm.reason,
      );
      await loadData();
      panel = "item";
      toast.success("Opening balance recorded");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Unable to record balance");
    } finally {
      saving = false;
    }
  }

  async function saveRequest(event: SubmitEvent) {
    event.preventDefault();
    requestSuperform.form.set({ ...requestForm, lines: requestLines });
    const validation = await requestSuperform.validateForm({ update: true });
    if (!validation.valid) {
      toast.error(
        firstValidationMessage(validation.errors) ?? "Check the request details.",
      );
      return;
    }
    saving = true;
    try {
      const request = await inventoryApi.saveRequest(
        validation.data,
        requestEditingId || undefined,
      );
      requestId = request.id;
      requestEditingId = "";
      await loadData();
      panel = "request-detail";
      requestPane = "details";
      toast.success("Draft saved");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Unable to save request");
    } finally {
      saving = false;
    }
  }

  async function runRequestAction(action: string) {
    if (!requestId) return;
    try {
      const updated = await inventoryApi.requestAction(requestId, action);
      requests = requests.map((request) => request.id === updated.id ? updated : request);
      toast.success(action === "approve" ? "Request approved" : action === "reject" ? "Request rejected" : "Request submitted");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Unable to update request");
    }
  }

  async function saveReceipt(event: SubmitEvent) {
    event.preventDefault();
    if (!requestId) return;
    const receiptData = {
      notes: receiptForm.notes,
      lines: receiptLines.map(({ request_line_id, quantity }) => ({
        request_line_id,
        quantity,
      })),
    };
    receiptSuperform.form.set(receiptData);
    const validation = await receiptSuperform.validateForm({ update: true });
    if (!validation.valid) {
      toast.error(
        firstValidationMessage(validation.errors) ?? "Check the receipt details.",
      );
      return;
    }
    saving = true;
    try {
      const receipt = await inventoryApi.saveReceipt({
        request_id: requestId,
        ...validation.data,
      });
      await inventoryApi.receiptAction(receipt.id, "submit_receipt");
      await loadData();
      panel = "request-detail";
      requestPane = "receipts";
      toast.success("Receipt submitted");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Unable to save receipt");
    } finally {
      saving = false;
    }
  }

  async function runReceiptAction(action: string) {
    if (!receiptId) return;
    try {
      await inventoryApi.receiptAction(receiptId, action);
      await loadData();
      toast.success(action === "confirm_receipt" ? "Receipt confirmed; stock updated" : "Receipt rejected");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Unable to update receipt");
    }
  }

  function statusBadgeVariant(status: string | null | undefined): BadgeVariant {
    if (status && ["approved", "confirmed", "fully_received"].includes(status)) {
      return "success";
    }
    if (status && ["pending_approval", "pending_confirmation", "partially_received"].includes(status)) {
      return "warning";
    }
    if (status === "rejected") return "destructive";
    return "secondary";
  }

  function label(value: string | null | undefined) {
    return (value ?? "").replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
  }

  function closePanel() {
    panelOpen = false;
  }
</script>

<svelte:head>
  <title>{view === "items" ? "Items" : view === "requests" ? "Purchase Requests" : "Inventory"} · OCMC HQ</title>
</svelte:head>

<svelte:window onkeydown={handleDrawerKeydown} />

<div class="page-canvas" data-layout-label="Inventory canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
  <div class="flex w-full min-w-0 flex-col gap-5">
  <PageHeader
    title={view === "items" ? "Items" : view === "requests" ? "Purchase Requests" : "Inventory"}
  >
    {#if view === "items" && isAdmin}
      <Button variant="outline" size="sm" type="button" onclick={openGroup}>Add Group</Button>
      <Button size="sm" type="button" onclick={newItem}><PlusIcon size={16} /> Add Item</Button>
    {:else if view === "requests"}
      <Button size="sm" type="button" onclick={newRequest}>
        <PlusIcon size={16} />
        New Request
      </Button>
    {/if}
  </PageHeader>

  {#if error}
    <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
      {error}
      <Button variant="outline" size="sm" type="button" class="ml-3" onclick={loadData}>Retry</Button>
    </Alert.Root>
  {/if}

  {#if view === "items"}
    <DataTableToolbar
      label="Filter Inventory Items"
      searchLabel="Search Items"
      placeholder="Search items..."
      value={search}
      onsearch={(value) => (search = value)}
    >
      <DataTableFilter
        label="Group"
        options={groupFilterOptions}
        selected={itemGroupFilters}
        onchange={(value, checked) =>
          (itemGroupFilters = updateFilters(itemGroupFilters, value, checked))}
      />
      <DataTableFilter
        label="Status"
        options={itemStatusOptions}
        selected={itemStatusFilters}
        onchange={(value, checked) =>
          (itemStatusFilters = updateFilters(itemStatusFilters, value, checked))}
      />
    </DataTableToolbar>
    {#if loading}
      <Card.Root role="region" class="py-0"><div class="px-5 py-10 text-center text-sm text-foreground/60">Loading items…</div></Card.Root>
    {:else}
      <DataTable
        data={visibleItems}
        columns={itemColumns}
        timeAgo={(row) => row.updated_at}
        mobileColumns={["code", "group", "status"]}
        caption="Inventory Items"
        emptyText={items.length ? "No items match your search." : "No items yet"}
        emptyDescription={items.length
          ? "Try a different search term."
          : "Add an item to start tracking inventory."}
        emptyCtaLabel={items.length ? undefined : "Add Item"}
        onEmptyCta={newItem}
        onRowClick={openItem}
      />
    {/if}
  {:else if view === "inventory"}
    <DataTableToolbar
      label="Filter Inventory"
      searchLabel="Search Inventory"
      placeholder="Search inventory..."
      value={search}
      onsearch={(value) => (search = value)}
    >
      <DataTableFilter
        label="Group"
        options={groupFilterOptions}
        selected={itemGroupFilters}
        onchange={(value, checked) =>
          (itemGroupFilters = updateFilters(itemGroupFilters, value, checked))}
      />
      <DataTableFilter
        label="Stock"
        options={stockStatusOptions}
        selected={stockStatusFilters}
        onchange={(value, checked) =>
          (stockStatusFilters = updateFilters(stockStatusFilters, value, checked))}
      />
    </DataTableToolbar>
    {#if loading}
      <Card.Root role="region" class="py-0"><div class="px-5 py-10 text-center text-sm text-foreground/60">Loading inventory…</div></Card.Root>
    {:else}
      <DataTable
        data={visibleStock}
        columns={stockColumns}
        timeAgo={(row) => row.updated_at}
        mobileColumns={["group", "on-hand", "reorder"]}
        caption="Inventory Stock"
        emptyText={items.length
          ? "No inventory matches your search."
          : "No inventory yet"}
        emptyDescription={items.length
          ? "Try a different search term."
          : "Opening balances and confirmed receipts update this list."}
        onRowClick={openItem}
      />
    {/if}
  {:else}
    <DataTableToolbar
      label="Filter Purchase Requests"
      searchLabel="Search Purchase Requests"
      placeholder="Search requests..."
      value={search}
      onsearch={(value) => (search = value)}
    >
      <DataTableFilter
        label="Status"
        options={requestStatusOptions}
        selected={requestStatusFilters}
        onchange={(value, checked) =>
          (requestStatusFilters = updateFilters(requestStatusFilters, value, checked))}
      />
      <DataTableFilter
        label="Receipt"
        options={requestProgressOptions}
        selected={requestProgressFilters}
        onchange={(value, checked) =>
          (requestProgressFilters = updateFilters(requestProgressFilters, value, checked))}
      />
    </DataTableToolbar>
    {#if loading}
      <Card.Root role="region" class="py-0"><div class="px-5 py-10 text-center text-sm text-foreground/60">Loading purchase requests…</div></Card.Root>
    {:else}
      <DataTable
        data={visibleRequests}
        columns={requestColumns}
        timeAgo={(row) => row.updated_at}
        caption="Purchase Requests"
        emptyText={requests.length
          ? "No matching purchase requests"
          : "No purchase requests"}
        emptyDescription={requests.length
          ? "Try a different search or filter."
          : "Purchase requests you create will appear here."}
        emptyCtaLabel={requests.length ? undefined : "New Request"}
        onEmptyCta={newRequest}
        onRowClick={openRequest}
      />
    {/if}
  {/if}
  </div>
  </div>
</div>

<Sheet.Root bind:open={panelOpen}>
  <Sheet.Content
    side="right"
    showCloseButton={false}
    class="w-screen gap-0 p-0 sm:max-w-2xl"
    aria-describedby={undefined}
  >
    <div class="min-h-0 flex-1 overflow-y-auto p-5">
      <div class="flex items-start justify-between gap-4 border-b border-border pb-5">
        <header>
          <Sheet.Title class="text-lg font-semibold tracking-tight">
            {panel === "item"
              ? itemId ? (itemMode === "edit" ? "Edit item" : "Item details") : "New item"
              : panel === "group"
                ? "New item group"
                : panel === "opening"
                  ? "Opening balance"
                  : panel === "request-form"
                    ? requestEditingId ? "Edit purchase request" : "New purchase request"
                    : panel === "request-detail"
                      ? `Request ${selectedRequest?.id.slice(0, 8) ?? ""}`
                      : panel === "receipt-form"
                        ? "New receipt"
                        : `Receipt ${selectedReceipt?.id.slice(0, 8) ?? ""}`}
          </Sheet.Title>
        </header>
        <Button variant="ghost" size="icon-sm" type="button" aria-label="Close Details" onclick={closePanel}>
          <XIcon size={16} aria-hidden="true" />
        </Button>
      </div>

      <div class="min-h-0 space-y-5 pt-5">
        {#if panel === "item"}
          <form class="space-y-5" onsubmit={saveItem} novalidate>
            <div class="min-w-0 flex-col gap-4 grid">
              <Field.Field data-invalid={!!itemFormErrors.errors.code || undefined}>
                <Field.Label for="item-code">Item Code</Field.Label>
                <Input id="item-code" bind:value={itemForm.code} disabled={!isAdmin || itemMode !== "edit"} required maxlength={64} aria-invalid={!!itemFormErrors.errors.code || undefined} />
                <FormError errors={itemFormErrors.errors} field="code" />
              </Field.Field>
              <Field.Field data-invalid={!!itemFormErrors.errors.name || undefined}>
                <Field.Label for="item-name">Name</Field.Label>
                <Input id="item-name" bind:value={itemForm.name} disabled={!isAdmin || itemMode !== "edit"} required maxlength={200} aria-invalid={!!itemFormErrors.errors.name || undefined} />
                <FormError errors={itemFormErrors.errors} field="name" />
              </Field.Field>
              <Field.Field>
                <Field.Label for="item-group">Group</Field.Label>
                <Select.Root
                  type="single"
                  value={itemForm.group_id}
                  disabled={!isAdmin || itemMode !== "edit"}
                  onValueChange={(v) => (itemForm.group_id = v)}
                  items={groups.map((group) => ({ value: group.id, label: group.name ?? "" }))}
                >
                  <Select.Trigger id="item-group" size="sm" class="w-full min-w-0">
                    <Select.Value placeholder="Choose a group" />
                  </Select.Trigger>
                  <Select.Content>
                    {#each groups as group (group.id)}
                      <Select.Item value={group.id} label={group.name ?? ""}>{group.name}</Select.Item>
                    {/each}
                  </Select.Content>
                </Select.Root>
                <FormError errors={itemFormErrors.errors} field="group_id" />
                {#if isAdmin && itemMode === "edit"}
                  <Button variant="ghost" size="sm" type="button" class="w-fit px-0" onclick={openGroup}>Add Group</Button>
                {/if}
              </Field.Field>
              <Field.Field data-invalid={!!itemFormErrors.errors.unit || undefined}>
                <Field.Label for="item-unit">Unit</Field.Label>
                <Input id="item-unit" bind:value={itemForm.unit} disabled={!isAdmin || itemMode !== "edit"} required maxlength={32} aria-invalid={!!itemFormErrors.errors.unit || undefined} />
                <FormError errors={itemFormErrors.errors} field="unit" />
              </Field.Field>
              <Field.Field>
                <Field.Label for="item-reorder-level">Reorder Level</Field.Label>
                <Input
                  id="item-reorder-level"
                  type="number"
                  min="0"
                  step="1"
                  bind:value={itemForm.reorder_level}
                  disabled={!isAdmin || itemMode !== "edit"}
                  required
                  aria-invalid={!!itemFormErrors.errors.reorder_level || undefined}
                />
                <FormError errors={itemFormErrors.errors} field="reorder_level" />
                <p class="font-medium text-foreground text-xs whitespace-normal">Show an alert at or below this stock level.</p>
              </Field.Field>
              {#if selectedItem}
                <Field.Field>
                  <Field.Label for="item-on-hand">On Hand</Field.Label>
                  <Input id="item-on-hand" value={`${selectedItem.on_hand} ${selectedItem.unit}`} disabled />
                </Field.Field>
              {/if}
              {#if isAdmin && itemMode === "edit"}
                <Field.Label class="flex items-center justify-between gap-4 rounded-lg border border-border px-3 py-2.5 text-sm">
                  <span>Available for New Requests</span>
                  <Switch bind:checked={itemForm.is_active} aria-label="Available for New Requests" />
                </Field.Label>
              {:else}
                <div class="flex items-center justify-between text-sm">
                  <span class="text-foreground/60">Status</span>
                  <Badge variant={itemForm.is_active ? "success" : "secondary"}>{itemForm.is_active ? "Active" : "Inactive"}</Badge>
                </div>
              {/if}
            </div>
            {#if isAdmin}
              <div class="flex flex-wrap justify-between gap-2 border-t border-border pt-4">
                {#if selectedItem && !selectedItem.opening_balance_recorded}
                  <Button variant="outline" size="sm" type="button" onclick={() => openOpeningBalance(selectedItem)}>Set Opening Balance</Button>
                {:else}
                  <span></span>
                {/if}
                <div class="flex gap-2">
                  {#if itemMode === "edit"}
                    <Button variant="ghost" size="sm" type="button" onclick={() => selectedItem ? (itemMode = "details") : closePanel()}>Cancel</Button>
                    <Button size="sm" type="submit" disabled={saving || groups.length === 0}>Save Item</Button>
                  {:else}
                    <Button size="sm" type="button" onclick={() => (itemMode = "edit")}>Edit Item</Button>
                  {/if}
                </div>
              </div>
            {/if}
          </form>
        {:else if panel === "group"}
          <form class="space-y-5" onsubmit={saveGroup} novalidate>
            <div class="min-w-0 flex-col gap-4 grid">
              <Field.Field><Field.Label for="group-name">Name</Field.Label><Input id="group-name" bind:value={groupForm.name} required /></Field.Field>
              <Field.Field><Field.Label for="group-description">Description</Field.Label><Textarea id="group-description" class="min-h-12" bind:value={groupForm.description} rows={3}></Textarea></Field.Field>
            </div>
            <div class="flex justify-end gap-2 border-t border-border pt-4">
              <Button variant="ghost" size="sm" type="button" onclick={() => (panel = "item")}>Cancel</Button>
              <Button size="sm" type="submit" disabled={saving}>Save Group</Button>
            </div>
          </form>
        {:else if panel === "opening"}
          <form class="space-y-5" onsubmit={saveOpeningBalance} novalidate>
            <p class="text-sm font-medium">{selectedItem?.name}</p>
            <div class="min-w-0 flex-col gap-4 grid">
              <Field.Field><Field.Label for="opening-quantity">Quantity</Field.Label><Input id="opening-quantity" type="number" min="0" step="1" bind:value={openingForm.quantity} required /></Field.Field>
              <Field.Field><Field.Label for="opening-reason">Reason</Field.Label><Textarea id="opening-reason" class="min-h-12" bind:value={openingForm.reason} rows={3}></Textarea></Field.Field>
            </div>
            <div class="flex justify-end gap-2 border-t border-border pt-4">
              <Button variant="ghost" size="sm" type="button" onclick={() => (panel = "item")}>Cancel</Button>
              <Button size="sm" type="submit" disabled={saving}>Record Balance</Button>
            </div>
          </form>
        {:else if panel === "request-form"}
          <form class="space-y-5" onsubmit={saveRequest} novalidate>
            <Field.Field>
              <Field.Label for="request-notes">Notes</Field.Label>
              <Textarea id="request-notes" class="min-h-12" bind:value={requestForm.notes} rows={3}></Textarea>
            </Field.Field>
            <Field.Set>
              <Field.Legend variant="label">Requested Items</Field.Legend>
              <div class="grid gap-3">
                {#each requestLines as line, index (index)}
                  <div class="grid gap-3 rounded-lg border border-border p-4 sm:grid-cols-[1fr_8rem_auto]">
                    <Field.Field>
                      <Field.Label for={`request-line-${index}-item`}>Item</Field.Label>
                      <LookupCombobox
                        id={`request-line-${index}-item`}
                        bind:value={line.item_id}
                        selectedLabel={items.find((item) => item.id === line.item_id)?.name ?? ""}
                        fetchOptions={searchRequestItems}
                        placeholder="Search items..."
                        ariaLabel="Request item"
                      />
                    </Field.Field>
                    <Field.Field><Field.Label for={`request-line-${index}-quantity`}>Quantity</Field.Label><Input id={`request-line-${index}-quantity`} type="number" min="1" step="1" bind:value={line.quantity} required /></Field.Field>
                    <Button variant="ghost" size="sm" type="button" class="self-end" disabled={requestLines.length === 1} onclick={() => (requestLines = requestLines.filter((_, row) => row !== index))}>Remove</Button>
                  </div>
                {/each}
                <Button variant="outline" size="sm" type="button" class="w-fit" onclick={() => (requestLines = [...requestLines, { item_id: "", quantity: 1, note: "" }])}><PlusIcon size={15} /> Add Item</Button>
              </div>
            </Field.Set>
            <div class="flex justify-end gap-2 border-t border-border pt-4">
              <Button variant="ghost" size="sm" type="button" onclick={closePanel}>Cancel</Button>
              <Button size="sm" type="submit" disabled={saving}>Save Draft</Button>
            </div>
          </form>
        {:else if panel === "request-detail" && selectedRequest}
          <Tabs.Root bind:value={requestPane}>
            <Tabs.List class="w-fit">
              <Tabs.Trigger value="details">Details</Tabs.Trigger>
              <Tabs.Trigger value="receipts">Receipts</Tabs.Trigger>
            </Tabs.List>
          </Tabs.Root>
          {#if requestPane === "details"}
            <div class="mt-5 space-y-5">
              <div class="flex flex-wrap items-center justify-between gap-3">
                <div class="flex items-center gap-2">
                  <Badge variant={statusBadgeVariant(selectedRequest.status)}>{label(selectedRequest.status)}</Badge>
                  <Badge variant={statusBadgeVariant(selectedRequest.progress)}>{label(selectedRequest.progress)}</Badge>
                </div>
                <div class="flex flex-wrap gap-2">
                  {#if selectedRequest.status === "draft" && selectedRequest.requester_id === user?.id}
                    <Button variant="outline" size="sm" type="button" onclick={() => editRequest(selectedRequest)}>Edit</Button>
                    <Button size="sm" type="button" onclick={() => runRequestAction("submit_for_approval")}>Submit</Button>
                  {/if}
                  {#if isAdmin && selectedRequest.status === "pending_approval"}
                    <Button variant="outline" size="sm" type="button" onclick={() => runRequestAction("reject")}>Reject</Button>
                    <Button size="sm" type="button" onclick={() => runRequestAction("approve")}>Approve</Button>
                  {/if}
                </div>
              </div>
              <div class="min-w-0 flex-col gap-4 grid sm:grid-cols-2">
                <Field.Field><span class="text-sm text-foreground font-semibold">Requester</span><p class="text-sm">{selectedRequest.requester_id}</p></Field.Field>
                <Field.Field><span class="text-sm text-foreground font-semibold">Submitted</span><p class="text-sm">{selectedRequest.submitted_at ? new Date(selectedRequest.submitted_at).toLocaleString() : "—"}</p></Field.Field>
                {#if selectedRequest.notes}<Field.Field class="sm:col-span-2"><span class="text-sm text-foreground font-semibold">Notes</span><p class="whitespace-pre-wrap text-sm">{selectedRequest.notes}</p></Field.Field>{/if}
                {#if selectedRequest.rejection_reason}<Field.Field class="sm:col-span-2"><span class="text-sm text-foreground font-semibold">Rejection Reason</span><p class="text-sm">{selectedRequest.rejection_reason}</p></Field.Field>{/if}
              </div>
              <div>
                <h3 class="mb-2 text-sm font-semibold">Requested Items</h3>
                <DataTableFrame caption="Requested Items">
                  <Table.Root class="data-table-responsive">
                    <Table.Caption class="px-3 py-2 text-left text-xs text-foreground/60 sr-only">Requested Items</Table.Caption>
                    <Table.Header><Table.Row><Table.Head>Item</Table.Head><Table.Head>Requested</Table.Head><Table.Head>Received</Table.Head></Table.Row></Table.Header>
                    <Table.Body>
                      {#each selectedRequest.lines as line (line.id)}
                        <Table.Row>
                          <Table.Cell>
                            <span class="data-table-desktop-value">{line.item_name ?? line.item_code}</span>
                            <div class="data-table-mobile-summary">
                              <span class="font-medium">{line.item_name ?? line.item_code}</span>
                              <div class="flex flex-wrap gap-x-3 text-sm text-foreground/65">
                                <span>Requested {line.quantity} {line.unit}</span>
                                <span>Received {line.received_quantity} {line.unit}</span>
                              </div>
                            </div>
                          </Table.Cell>
                          <Table.Cell>{line.quantity} {line.unit}</Table.Cell>
                          <Table.Cell>{line.received_quantity} {line.unit}</Table.Cell>
                        </Table.Row>
                      {:else}
                        <Table.Row>
                          <Table.Cell colspan={3} class="text-center">
                            <DataTableEmptyState
                              title="No requested items"
                              description="This request does not contain any items."
                            />
                          </Table.Cell>
                        </Table.Row>
                      {/each}
                    </Table.Body>
                  </Table.Root>
                </DataTableFrame>
              </div>
              {#if isAdmin && selectedRequest.status === "approved" && selectedRequest.progress !== "fully_received"}
                <Button size="sm" type="button" onclick={() => newReceipt(selectedRequest)}><PlusIcon size={16} /> Create Receipt</Button>
              {/if}
            </div>
          {:else}
            <div class="mt-5 space-y-4">
              {#if isAdmin && selectedRequest.status === "approved" && selectedRequest.progress !== "fully_received"}
                <div class="flex justify-end"><Button size="sm" type="button" onclick={() => newReceipt(selectedRequest)}><PlusIcon size={15} /> New Receipt</Button></div>
              {/if}
              {#if selectedRequestReceipts.length}
                <div class="grid gap-2">
                  {#each selectedRequestReceipts as receipt (receipt.id)}
                    <Button variant="outline" size="sm" type="button" class="h-auto w-full justify-between gap-4 px-4 py-3 text-left" onclick={() => openReceipt(receipt)}>
                      <span>
                        <span class="block font-medium">Receipt {receipt.id.slice(0, 8)}</span>
                        <span class="text-sm text-foreground/60">{receipt.lines.map((line) => `${line.item_name ?? "Item"} · ${line.quantity}`).join(", ")}</span>
                      </span>
                      <div class="flex items-center gap-2"><Badge variant={statusBadgeVariant(receipt.status)}>{label(receipt.status)}</Badge><ChevronRightIcon size={16} aria-hidden="true" /></div>
                    </Button>
                  {/each}
                </div>
              {:else}
                <Empty.Root class="p-9">
                  <Empty.Header>
                    <Empty.Media variant="icon">
                      <PackageCheckIcon />
                    </Empty.Media>
                    <Empty.Title>No receipts</Empty.Title>
                    <Empty.Description>Receipts for this request will appear here.</Empty.Description>
                  </Empty.Header>
                </Empty.Root>
              {/if}
            </div>
          {/if}
        {:else if panel === "receipt-form" && selectedRequest}
          <form class="space-y-5" onsubmit={saveReceipt} novalidate>
            <p class="text-sm text-foreground/60">Request {selectedRequest.id.slice(0, 8)}</p>
            <Field.Set>
              <Field.Legend variant="label">Received Quantities</Field.Legend>
              <div class="grid gap-3">
                {#each receiptLines as line, index (line.request_line_id)}
                  <div class="grid items-end gap-3 rounded-lg border border-border p-4 sm:grid-cols-[1fr_8rem]">
                    <p class="text-sm font-medium">{line.item_name}</p>
                    <Field.Field><Field.Label for={`receipt-line-${index}-quantity`}>Quantity</Field.Label><Input id={`receipt-line-${index}-quantity`} type="number" min="1" step="1" bind:value={line.quantity} required /></Field.Field>
                  </div>
                {/each}
              </div>
            </Field.Set>
            <Field.Field><Field.Label for="receipt-notes">Notes</Field.Label><Textarea id="receipt-notes" class="min-h-12" bind:value={receiptForm.notes} rows={2}></Textarea></Field.Field>
            <div class="flex justify-end gap-2 border-t border-border pt-4">
              <Button variant="ghost" size="sm" type="button" onclick={() => (panel = "request-detail")}>Cancel</Button>
              <Button size="sm" type="submit" disabled={saving || receiptLines.length === 0}>Submit Receipt</Button>
            </div>
          </form>
        {:else if panel === "receipt-detail" && selectedReceipt}
          <div class="space-y-5">
            <Button variant="ghost" size="sm" type="button" class="px-0" onclick={() => (panel = "request-detail")}>
              <ChevronLeftIcon size={16} /> Back to Request
            </Button>
            <div class="flex items-center justify-between gap-3">
              <Badge variant={statusBadgeVariant(selectedReceipt.status)}>{label(selectedReceipt.status)}</Badge>
              <span class="text-sm text-foreground/60">Request {(selectedReceipt.request_id ?? "").slice(0, 8)}</span>
            </div>
            {#if selectedReceipt.notes}<p class="whitespace-pre-wrap text-sm">{selectedReceipt.notes}</p>{/if}
            <DataTableFrame caption="Receipt Items">
              <Table.Root class="data-table-responsive">
                <Table.Caption class="px-3 py-2 text-left text-xs text-foreground/60 sr-only">Receipt Items</Table.Caption>
                <Table.Header><Table.Row><Table.Head>Item</Table.Head><Table.Head>Received</Table.Head></Table.Row></Table.Header>
                <Table.Body>
                  {#each selectedReceipt.lines as line (line.id)}
                    <Table.Row>
                      <Table.Cell>
                        <span class="data-table-desktop-value">{line.item_name ?? "Item"}</span>
                        <div class="data-table-mobile-summary">
                          <span class="font-medium">{line.item_name ?? "Item"}</span>
                          <span class="text-sm text-foreground/65">Received {line.quantity}</span>
                        </div>
                      </Table.Cell>
                      <Table.Cell>{line.quantity}</Table.Cell>
                    </Table.Row>
                  {:else}
                    <Table.Row>
                      <Table.Cell colspan={2} class="text-center">
                        <DataTableEmptyState
                          title="No received items"
                          description="No items have been recorded for this receipt."
                        />
                      </Table.Cell>
                    </Table.Row>
                  {/each}
                </Table.Body>
              </Table.Root>
            </DataTableFrame>
            {#if isAdmin && selectedReceipt.status === "pending_confirmation"}
              <div class="flex justify-end gap-2 border-t border-border pt-4">
                <Button variant="outline" size="sm" type="button" onclick={() => runReceiptAction("reject_receipt")}>Reject</Button>
                <Button size="sm" type="button" onclick={() => runReceiptAction("confirm_receipt")}>Confirm Receipt</Button>
              </div>
            {/if}
          </div>
        {/if}
      </div>
    </div>
  </Sheet.Content>
</Sheet.Root>
