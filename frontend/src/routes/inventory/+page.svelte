<script lang="ts">
  import { createQuery } from "@tanstack/svelte-query";
  import { defaults, superForm } from "sveltekit-superforms/client";
  import { zod4Client } from "sveltekit-superforms/adapters";
  import { goto } from "$app/navigation";
  import { page } from "$app/state";
  import { onMount } from "svelte";
  import { getToken } from "$lib/auth";
  import { toast } from "$lib/notifications";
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

  import * as Select from "$lib/components/ui/select/index.js";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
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
  const workspaceContext = $derived(appState.workspaceContext);
  const isAdmin = $derived(appState.isSystemAdmin);
  const canAccessInventory = $derived(
    isAdmin ||
      Boolean(
        workspaceContext?.workspaces.some((workspace) => workspace.can_manage),
      ),
  );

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
    queryKey: queryKeys.inventory.overview(
      user?.id ?? "anonymous",
      workspaceContext?.active_workspace_id ?? "global",
    ),
    queryFn: async () => {
      const [items, groups, requests, receipts] = await Promise.all([
        inventoryApi.items(),
        inventoryApi.groups(),
        inventoryApi.requests(),
        inventoryApi.receipts(),
      ]);
      return { items, groups, requests, receipts };
    },
    enabled: Boolean(getToken()) && canAccessInventory,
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
      badgeClass: (request: PurchaseRequest) => statusBadgeClass(request.status),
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
      badgeClass: (request: PurchaseRequest) => statusBadgeClass(request.progress),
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
    if (!canAccessInventory) {
      void goto("/dashboard");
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

  async function saveItem(event: SubmitEvent) {
    event.preventDefault();
    const validation = inventoryItemSchema.safeParse(itemForm);
    if (!validation.success) {
      toast.error(validation.error.issues[0]?.message ?? "Check the item details.");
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

  function statusBadgeClass(status: string | null | undefined): string {
    if (status && ["approved", "confirmed", "fully_received"].includes(status)) {
      return "badge-soft badge-success";
    }
    if (status && ["pending_approval", "pending_confirmation", "partially_received"].includes(status)) {
      return "badge-soft badge-warning";
    }
    if (status === "rejected") return "badge-soft badge-error";
    return "badge-soft badge-secondary";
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

<div class="flex w-full min-w-0 flex-col gap-5">
  <header class="flex flex-wrap items-center justify-between gap-3">
    <h1 class="text-2xl font-semibold tracking-tight">
      {view === "items" ? "Items" : view === "requests" ? "Purchase Requests" : "Inventory"}
    </h1>
    {#if view === "items" && isAdmin}
      <div class="flex flex-wrap items-center gap-2">
        <button type="button" onclick={openGroup} class="btn btn-outline border-base-300 btn-sm">Add Group</button>
        <button type="button" onclick={newItem} class="btn btn-primary btn-sm"><PlusIcon size={16} /> Add Item</button>
      </div>
    {:else if view === "requests"}
      <button type="button" onclick={newRequest} class="btn btn-primary btn-sm">
        <PlusIcon size={16} />
        New Request
      </button>
    {/if}
  </header>

  {#if error}
    <div role="alert" class="rounded-lg border border-error/30 bg-error/10 p-4 text-sm">
      {error}
      <button type="button" class="btn btn-outline border-base-300 btn-sm ml-3" onclick={loadData}>Retry</button>
    </div>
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
      <section class="card bg-base-100 shadow-sm"><div class="px-5 pb-5 py-10 text-center text-sm text-base-content/60">Loading items…</div></section>
    {:else}
      <DataTable
        data={visibleItems}
        columns={itemColumns}
        mobileColumns={["code", "group", "status"]}
        caption="Inventory Items"
        emptyText={items.length ? "No items match your search." : "No items yet"}
        emptyDescription={items.length
          ? "Try a different search term."
          : "Add an item to start tracking inventory."}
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
      <section class="card bg-base-100 shadow-sm"><div class="px-5 pb-5 py-10 text-center text-sm text-base-content/60">Loading inventory…</div></section>
    {:else}
      <DataTable
        data={visibleStock}
        columns={stockColumns}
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
      <section class="card bg-base-100 shadow-sm"><div class="px-5 pb-5 py-10 text-center text-sm text-base-content/60">Loading purchase requests…</div></section>
    {:else}
      <DataTable
        data={visibleRequests}
        columns={requestColumns}
        caption="Purchase Requests"
        emptyText={requests.length
          ? "No matching purchase requests"
          : "No purchase requests"}
        emptyDescription={requests.length
          ? "Try a different search or filter."
          : "Purchase requests you create will appear here."}
        onRowClick={openRequest}
      />
    {/if}
  {/if}
</div>

<div class="drawer drawer-end">
  <input
    id="inventory-record-drawer"
    type="checkbox"
    class="drawer-toggle"
    bind:checked={panelOpen}
  />
  <div class="drawer-side z-50">
    <label
      for="inventory-record-drawer"
      aria-label="Close Inventory Details"
      class="drawer-overlay"
    ></label>
    <div
      class="relative flex h-full min-h-full w-screen flex-col bg-base-100 text-base-content shadow-xl sm:w-[42rem]"
    >
      <div class="min-h-0 flex-1 overflow-y-auto p-5">
      <div class="flex items-start justify-between gap-4 border-b border-base-300 pb-5">
        <header>
          <h2 class="text-lg font-semibold tracking-tight">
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
          </h2>
        </header>
        <button type="button" aria-label="Close Details" onclick={closePanel} class="btn btn-ghost btn-sm btn-square">
          <XIcon size={16} aria-hidden="true" />
        </button>
      </div>

      <div class="min-h-0 space-y-5 pt-5">
        {#if panel === "item"}
          <form class="space-y-5" onsubmit={saveItem}>
            <div class="flex min-w-0 flex-col gap-4 grid gap-4">
              <div class="fieldset min-w-0">
                <label class="label font-semibold text-base-content" for="item-code">Item Code</label>
                <input id="item-code" class="input border-base-300 w-full input-sm" bind:value={itemForm.code} disabled={!isAdmin || itemMode !== "edit"} required />
              </div>
              <div class="fieldset min-w-0">
                <label class="label font-semibold text-base-content" for="item-name">Name</label>
                <input id="item-name" class="input border-base-300 w-full input-sm" bind:value={itemForm.name} disabled={!isAdmin || itemMode !== "edit"} required />
              </div>
              <div class="fieldset min-w-0">
                <label class="label font-semibold text-base-content" for="item-group">Group</label>
                <Select.Root
                  type="single"
                  value={itemForm.group_id}
                  disabled={!isAdmin || itemMode !== "edit"}
                  onValueChange={(value) => (itemForm.group_id = value)}
                >
                  <Select.Trigger id="item-group">{groups.find((group) => group.id === itemForm.group_id)?.name ?? "Choose a group"}</Select.Trigger>
                  <Select.Content>
                    {#each groups as group (group.id)}
                      <Select.Item value={group.id} label={group.name ?? ""}>{group.name}</Select.Item>
                    {/each}
                  </Select.Content>
                </Select.Root>
                {#if isAdmin && itemMode === "edit"}
                  <button type="button" class="btn btn-ghost btn-sm w-fit px-0" onclick={openGroup}>Add Group</button>
                {/if}
              </div>
              <div class="fieldset min-w-0">
                <label class="label font-semibold text-base-content" for="item-unit">Unit</label>
                <input id="item-unit" class="input border-base-300 w-full input-sm" bind:value={itemForm.unit} disabled={!isAdmin || itemMode !== "edit"} required />
              </div>
              <div class="fieldset min-w-0">
                <label class="label font-semibold text-base-content" for="item-reorder-level">Reorder Level</label>
                <input
                  id="item-reorder-level"
                  type="number"
                  min="0"
                  step="1"
                  class="input border-base-300 w-full input-sm"
                  bind:value={itemForm.reorder_level}
                  disabled={!isAdmin || itemMode !== "edit"}
                  required
                />
                <p class="label text-xs whitespace-normal">Show an alert at or below this stock level.</p>
              </div>
              {#if selectedItem}
                <div class="fieldset min-w-0">
                  <label class="label font-semibold text-base-content" for="item-on-hand">On Hand</label>
                  <input id="item-on-hand" class="input border-base-300 w-full input-sm" value={`${selectedItem.on_hand} ${selectedItem.unit}`} disabled />
                </div>
              {/if}
              {#if isAdmin && itemMode === "edit"}
                <label class="flex items-center justify-between gap-4 rounded-lg border border-base-300 px-3 py-2.5 text-sm">
                  <span>Available for New Requests</span>
                  <input type="checkbox" role="switch" aria-checked={itemForm.is_active} class="toggle toggle-primary" bind:checked={itemForm.is_active} aria-label="Available for New Requests" />
                </label>
              {:else}
                <div class="flex items-center justify-between text-sm">
                  <span class="text-base-content/60">Status</span>
                  <div class={`badge badge-soft ${itemForm.is_active ? "badge-success" : "badge-secondary"}`}>{itemForm.is_active ? "Active" : "Inactive"}</div>
                </div>
              {/if}
            </div>
            {#if isAdmin}
              <div class="flex flex-wrap justify-between gap-2 border-t border-base-300 pt-4">
                {#if selectedItem && !selectedItem.opening_balance_recorded}
                  <button type="button" onclick={() => openOpeningBalance(selectedItem)} class="btn btn-outline border-base-300 btn-sm">Set Opening Balance</button>
                {:else}
                  <span></span>
                {/if}
                <div class="flex gap-2">
                  {#if itemMode === "edit"}
                    <button type="button" onclick={() => selectedItem ? (itemMode = "details") : closePanel()} class="btn btn-ghost btn-sm">Cancel</button>
                    <button type="submit" disabled={saving || groups.length === 0} class="btn btn-primary btn-sm">Save Item</button>
                  {:else}
                    <button type="button" onclick={() => (itemMode = "edit")} class="btn btn-primary btn-sm">Edit Item</button>
                  {/if}
                </div>
              </div>
            {/if}
          </form>
        {:else if panel === "group"}
          <form class="space-y-5" onsubmit={saveGroup}>
            <div class="flex min-w-0 flex-col gap-4 grid gap-4">
              <div class="fieldset min-w-0"><label class="label font-semibold text-base-content" for="group-name">Name</label><input id="group-name" class="input border-base-300 w-full input-sm" bind:value={groupForm.name} required /></div>
              <div class="fieldset min-w-0"><label class="label font-semibold text-base-content" for="group-description">Description</label><textarea id="group-description" class="textarea border-base-300 w-full textarea-sm" bind:value={groupForm.description} rows={3}></textarea></div>
            </div>
            <div class="flex justify-end gap-2 border-t border-base-300 pt-4">
              <button type="button" onclick={() => (panel = "item")} class="btn btn-ghost btn-sm">Cancel</button>
              <button type="submit" disabled={saving} class="btn btn-primary btn-sm">Save Group</button>
            </div>
          </form>
        {:else if panel === "opening"}
          <form class="space-y-5" onsubmit={saveOpeningBalance}>
            <p class="text-sm font-medium">{selectedItem?.name}</p>
            <div class="flex min-w-0 flex-col gap-4 grid gap-4">
              <div class="fieldset min-w-0"><label class="label font-semibold text-base-content" for="opening-quantity">Quantity</label><input id="opening-quantity" type="number" min="0" step="1" class="input border-base-300 w-full input-sm" bind:value={openingForm.quantity} required /></div>
              <div class="fieldset min-w-0"><label class="label font-semibold text-base-content" for="opening-reason">Reason</label><textarea id="opening-reason" class="textarea border-base-300 w-full textarea-sm" bind:value={openingForm.reason} rows={3}></textarea></div>
            </div>
            <div class="flex justify-end gap-2 border-t border-base-300 pt-4">
              <button type="button" onclick={() => (panel = "item")} class="btn btn-ghost btn-sm">Cancel</button>
              <button type="submit" disabled={saving} class="btn btn-primary btn-sm">Record Balance</button>
            </div>
          </form>
        {:else if panel === "request-form"}
          <form class="space-y-5" onsubmit={saveRequest}>
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="request-notes">Notes</label>
              <textarea id="request-notes" class="textarea border-base-300 w-full textarea-sm" bind:value={requestForm.notes} rows={3}></textarea>
            </div>
            <div class="fieldset min-w-0">
              <span class="label font-semibold text-base-content">Requested Items</span>
              <div class="grid gap-3">
                {#each requestLines as line, index (index)}
                  <div class="grid gap-3 rounded-lg border border-base-300 p-4 sm:grid-cols-[1fr_8rem_auto]">
                    <div class="fieldset min-w-0">
                      <label class="label font-semibold text-base-content" for={`request-line-${index}-item`}>Item</label>
                      <LookupCombobox
                        id={`request-line-${index}-item`}
                        bind:value={line.item_id}
                        selectedLabel={items.find((item) => item.id === line.item_id)?.name ?? ""}
                        fetchOptions={searchRequestItems}
                        placeholder="Search items..."
                        ariaLabel="Request item"
                      />
                    </div>
                    <div class="fieldset min-w-0"><label class="label font-semibold text-base-content" for={`request-line-${index}-quantity`}>Quantity</label><input id={`request-line-${index}-quantity`} type="number" min="1" step="1" class="input border-base-300 w-full input-sm" bind:value={line.quantity} required /></div>
                    <button type="button" class="btn btn-ghost btn-sm self-end" disabled={requestLines.length === 1} onclick={() => (requestLines = requestLines.filter((_, row) => row !== index))}>Remove</button>
                  </div>
                {/each}
                <button type="button" class="btn btn-outline border-base-300 btn-sm w-fit" onclick={() => (requestLines = [...requestLines, { item_id: "", quantity: 1, note: "" }])}><PlusIcon size={15} /> Add Item</button>
              </div>
            </div>
            <div class="flex justify-end gap-2 border-t border-base-300 pt-4">
              <button type="button" onclick={closePanel} class="btn btn-ghost btn-sm">Cancel</button>
              <button type="submit" disabled={saving} class="btn btn-primary btn-sm">Save Draft</button>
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
                  <div class={`badge ${statusBadgeClass(selectedRequest.status)}`}>{label(selectedRequest.status)}</div>
                  <div class={`badge ${statusBadgeClass(selectedRequest.progress)}`}>{label(selectedRequest.progress)}</div>
                </div>
                <div class="flex flex-wrap gap-2">
                  {#if selectedRequest.status === "draft" && selectedRequest.requester_id === user?.id}
                    <button type="button" onclick={() => editRequest(selectedRequest)} class="btn btn-outline border-base-300 btn-sm">Edit</button>
                    <button type="button" onclick={() => runRequestAction("submit_for_approval")} class="btn btn-primary btn-sm">Submit</button>
                  {/if}
                  {#if isAdmin && selectedRequest.status === "pending_approval"}
                    <button type="button" onclick={() => runRequestAction("reject")} class="btn btn-outline border-base-300 btn-sm">Reject</button>
                    <button type="button" onclick={() => runRequestAction("approve")} class="btn btn-primary btn-sm">Approve</button>
                  {/if}
                </div>
              </div>
              <div class="flex min-w-0 flex-col gap-4 grid gap-4 sm:grid-cols-2">
                <div class="fieldset min-w-0"><span class="label font-semibold text-base-content">Requester</span><p class="text-sm">{selectedRequest.requester_id}</p></div>
                <div class="fieldset min-w-0"><span class="label font-semibold text-base-content">Submitted</span><p class="text-sm">{selectedRequest.submitted_at ? new Date(selectedRequest.submitted_at).toLocaleString() : "—"}</p></div>
                {#if selectedRequest.notes}<div class="fieldset min-w-0 sm:col-span-2"><span class="label font-semibold text-base-content">Notes</span><p class="whitespace-pre-wrap text-sm">{selectedRequest.notes}</p></div>{/if}
                {#if selectedRequest.rejection_reason}<div class="fieldset min-w-0 sm:col-span-2"><span class="label font-semibold text-base-content">Rejection Reason</span><p class="text-sm">{selectedRequest.rejection_reason}</p></div>{/if}
              </div>
              <div>
                <h3 class="mb-2 text-sm font-semibold">Requested Items</h3>
                <DataTableFrame caption="Requested Items">
                  <table class="table table-zebra data-table-responsive">
                    <caption class="px-3 py-2 text-left text-xs text-base-content/60 sr-only">Requested Items</caption>
                    <thead class="bg-base-200 text-xs font-semibold uppercase tracking-normal text-base-content/60"><tr><th class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60">Item</th><th class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60">Requested</th><th class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60">Received</th></tr></thead>
                    <tbody>
                      {#each selectedRequest.lines as line (line.id)}
                        <tr class="border-base-300 hover:bg-base-200/50">
                          <td class="px-3 py-2.5 align-middle">
                            <span class="data-table-desktop-value">{line.item_name ?? line.item_code}</span>
                            <div class="data-table-mobile-summary">
                              <span class="font-medium">{line.item_name ?? line.item_code}</span>
                              <div class="flex flex-wrap gap-x-3 text-sm text-base-content/65">
                                <span>Requested {line.quantity} {line.unit}</span>
                                <span>Received {line.received_quantity} {line.unit}</span>
                              </div>
                            </div>
                          </td>
                          <td class="px-3 py-2.5 align-middle">{line.quantity} {line.unit}</td>
                          <td class="px-3 py-2.5 align-middle">{line.received_quantity} {line.unit}</td>
                        </tr>
                      {:else}
                        <tr class="border-base-300 hover:bg-base-200/50">
                          <td colspan={3} class="px-3 py-2.5 align-middle text-center">
                            <DataTableEmptyState
                              title="No requested items"
                              description="This request does not contain any items."
                            />
                          </td>
                        </tr>
                      {/each}
                    </tbody>
                  </table>
                </DataTableFrame>
              </div>
              {#if isAdmin && selectedRequest.status === "approved" && selectedRequest.progress !== "fully_received"}
                <button type="button" onclick={() => newReceipt(selectedRequest)} class="btn btn-primary btn-sm"><PlusIcon size={16} /> Create Receipt</button>
              {/if}
            </div>
          {:else}
            <div class="mt-5 space-y-4">
              {#if isAdmin && selectedRequest.status === "approved" && selectedRequest.progress !== "fully_received"}
                <div class="flex justify-end"><button type="button" onclick={() => newReceipt(selectedRequest)} class="btn btn-primary btn-sm"><PlusIcon size={15} /> New Receipt</button></div>
              {/if}
              {#if selectedRequestReceipts.length}
                <div class="grid gap-2">
                  {#each selectedRequestReceipts as receipt (receipt.id)}
                    <button type="button" class="btn btn-outline border-base-300 btn-sm h-auto w-full justify-between gap-4 px-4 py-3 text-left" onclick={() => openReceipt(receipt)}>
                      <span>
                        <span class="block font-medium">Receipt {receipt.id.slice(0, 8)}</span>
                        <span class="text-sm text-base-content/60">{receipt.lines.map((line) => `${line.item_name ?? "Item"} · ${line.quantity}`).join(", ")}</span>
                      </span>
                      <div class="flex items-center gap-2"><div class={`badge ${statusBadgeClass(receipt.status)}`}>{label(receipt.status)}</div><ChevronRightIcon size={16} aria-hidden="true" /></div>
                    </button>
                  {/each}
                </div>
              {:else}
                <div class="grid justify-items-center gap-3 p-9 text-center">
                  <div class="grid justify-items-center gap-1">
                    <div><PackageCheckIcon size={20} /></div>
                    <h3 class="m-0 text-base font-semibold">No receipts</h3>
                    <p class="m-0 max-w-md text-sm leading-5 text-base-content/60">Receipts for this request will appear here.</p>
                  </div>
                </div>
              {/if}
            </div>
          {/if}
        {:else if panel === "receipt-form" && selectedRequest}
          <form class="space-y-5" onsubmit={saveReceipt}>
            <p class="text-sm text-base-content/60">Request {selectedRequest.id.slice(0, 8)}</p>
            <div class="fieldset min-w-0">
              <span class="label font-semibold text-base-content">Received Quantities</span>
              <div class="grid gap-3">
                {#each receiptLines as line, index (line.request_line_id)}
                  <div class="grid items-end gap-3 rounded-lg border border-base-300 p-4 sm:grid-cols-[1fr_8rem]">
                    <p class="text-sm font-medium">{line.item_name}</p>
                    <div class="fieldset min-w-0"><label class="label font-semibold text-base-content" for={`receipt-line-${index}-quantity`}>Quantity</label><input id={`receipt-line-${index}-quantity`} type="number" min="1" step="1" class="input border-base-300 w-full input-sm" bind:value={line.quantity} required /></div>
                  </div>
                {/each}
              </div>
            </div>
            <div class="fieldset min-w-0"><label class="label font-semibold text-base-content" for="receipt-notes">Notes</label><textarea id="receipt-notes" class="textarea border-base-300 w-full textarea-sm" bind:value={receiptForm.notes} rows={2}></textarea></div>
            <div class="flex justify-end gap-2 border-t border-base-300 pt-4">
              <button type="button" onclick={() => (panel = "request-detail")} class="btn btn-ghost btn-sm">Cancel</button>
              <button type="submit" disabled={saving || receiptLines.length === 0} class="btn btn-primary btn-sm">Submit Receipt</button>
            </div>
          </form>
        {:else if panel === "receipt-detail" && selectedReceipt}
          <div class="space-y-5">
            <button type="button" class="btn btn-ghost btn-sm px-0" onclick={() => (panel = "request-detail")}>
              <ChevronLeftIcon size={16} /> Back to Request
            </button>
            <div class="flex items-center justify-between gap-3">
              <div class={`badge ${statusBadgeClass(selectedReceipt.status)}`}>{label(selectedReceipt.status)}</div>
              <span class="text-sm text-base-content/60">Request {(selectedReceipt.request_id ?? "").slice(0, 8)}</span>
            </div>
            {#if selectedReceipt.notes}<p class="whitespace-pre-wrap text-sm">{selectedReceipt.notes}</p>{/if}
            <DataTableFrame caption="Receipt Items">
              <table class="table table-zebra data-table-responsive">
                <caption class="px-3 py-2 text-left text-xs text-base-content/60 sr-only">Receipt Items</caption>
                <thead class="bg-base-200 text-xs font-semibold uppercase tracking-normal text-base-content/60"><tr><th class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60">Item</th><th class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60">Received</th></tr></thead>
                <tbody>
                  {#each selectedReceipt.lines as line (line.id)}
                    <tr class="border-base-300 hover:bg-base-200/50">
                      <td class="px-3 py-2.5 align-middle">
                        <span class="data-table-desktop-value">{line.item_name ?? "Item"}</span>
                        <div class="data-table-mobile-summary">
                          <span class="font-medium">{line.item_name ?? "Item"}</span>
                          <span class="text-sm text-base-content/65">Received {line.quantity}</span>
                        </div>
                      </td>
                      <td class="px-3 py-2.5 align-middle">{line.quantity}</td>
                    </tr>
                  {:else}
                    <tr class="border-base-300 hover:bg-base-200/50">
                      <td colspan={2} class="px-3 py-2.5 align-middle text-center">
                        <DataTableEmptyState
                          title="No received items"
                          description="No items have been recorded for this receipt."
                        />
                      </td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </DataTableFrame>
            {#if isAdmin && selectedReceipt.status === "pending_confirmation"}
              <div class="flex justify-end gap-2 border-t border-base-300 pt-4">
                <button type="button" onclick={() => runReceiptAction("reject_receipt")} class="btn btn-outline border-base-300 btn-sm">Reject</button>
                <button type="button" onclick={() => runReceiptAction("confirm_receipt")} class="btn btn-primary btn-sm">Confirm Receipt</button>
              </div>
            {/if}
          </div>
        {/if}
      </div>
    </div>
    </div>
  </div>
</div>
