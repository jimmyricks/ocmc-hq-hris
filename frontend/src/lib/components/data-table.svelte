<script lang="ts" generics="TData extends RowData">
  import type { Snippet } from "svelte";
  import {
    createSortedRowModel,
    createTable,
    FlexRender,
    renderComponent,
    rowSelectionFeature,
    rowSortingFeature,
    sortFns,
    tableFeatures,
    type ColumnDef,
    type RowData,
  } from "@tanstack/svelte-table";
  import * as Table from "$lib/components/ui/table/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import type { BadgeVariant } from "$lib/components/ui/badge/badge.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import { timeAgo as formatTimeAgo } from "$lib/timeago.js";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import TaskSelectCheckbox from "$lib/components/task-manager/project-task-table/task-select-checkbox.svelte";

  let {
    data,
    columns,
    caption,
    emptyText = "No records yet",
    emptyDescription = "Add a record to get started.",
    emptyCtaLabel,
    onEmptyCta,
    emptyCtaHref,
    size = "md",
    mobileColumns,
    hideMobileDetailLabels = false,
    mobileRowActions = true,
    mobileLayout = "default",
    rowAvatars,
    onRowClick,
    rowActions,
    rowActionsLabel = "Actions",
    timeAgo,
    selectable = false,
    rowKey,
    class: className,
  }: {
    data: TData[];
    columns: {
      id: string;
      label: string;
      value: (row: TData) => unknown;
      sortable?: boolean;
      badgeVariant?: (row: TData) => BadgeVariant | undefined;
      description?: (row: TData) => string;
    }[];
    caption: string;
    emptyText?: string;
    emptyDescription?: string;
    emptyCtaLabel?: string;
    onEmptyCta?: () => void;
    emptyCtaHref?: string;
    size?: "sm" | "md";
    mobileColumns?: string[];
    hideMobileDetailLabels?: boolean;
    mobileRowActions?: boolean;
    mobileLayout?: "default" | "stacked";
    rowAvatars?: (row: TData) => { id: string; name: string; avatar_url?: string | null }[];
    onRowClick?: (row: TData) => void;
    rowActions?: Snippet<[TData]>;
    rowActionsLabel?: string;
    timeAgo?: (row: TData) => string | Date | null | undefined;
    selectable?: boolean;
    rowKey?: (row: TData) => string;
    class?: string;
  } = $props();

  const features = tableFeatures({
    rowSelectionFeature,
    rowSortingFeature,
    sortedRowModel: createSortedRowModel(),
    sortFns,
  });
  const tableColumns = $derived.by(() => {
    const cols = columns.map(
      (column): ColumnDef<typeof features, TData> => ({
        id: column.id,
        header: column.label,
        accessorFn: column.value,
        enableSorting: column.sortable ?? false,
      }),
    );
    if (!selectable) return cols;
    const selectColumn: ColumnDef<typeof features, TData> = {
      id: "select",
      enableSorting: false,
      header: ({ table }) =>
        renderComponent(TaskSelectCheckbox, {
          checked: table.getIsAllPageRowsSelected(),
          indeterminate:
            table.getIsSomePageRowsSelected() &&
            !table.getIsAllPageRowsSelected(),
          onCheckedChange: (value: boolean) =>
            table.toggleAllPageRowsSelected(!!value),
          "aria-label": "Select all rows on this page",
        }),
      cell: ({ row }) =>
        renderComponent(TaskSelectCheckbox, {
          checked: row.getIsSelected(),
          onCheckedChange: (value: boolean) => row.toggleSelected(!!value),
          "aria-label": `Select row: ${String(columns[0]?.value(row.original) ?? row.id)}`,
        }),
    };
    return [selectColumn, ...cols];
  });
  const mobileDetails = $derived(
    columns.filter(
      (column, index) =>
        index > 0 &&
        (mobileColumns ? mobileColumns.includes(column.id) : index < 4),
    ),
  );
  const captionId = $props.id();
  // svelte-ignore state_referenced_locally
  const needsRowId = selectable || rowKey != null;
  const table = createTable({
    features,
    get columns() {
      return tableColumns;
    },
    get data() {
      return data;
    },
    ...(needsRowId
      ? {
          getRowId: (row: TData) =>
            rowKey?.(row) ?? String((row as { id?: unknown }).id ?? ""),
        }
      : {}),
  });

  function handleRowKeydown(event: KeyboardEvent, row: TData) {
    if (!onRowClick) return;
    if (event.key === " ") {
      event.preventDefault();
      return;
    }
    if (event.key !== "Enter" || event.repeat) return;
    event.preventDefault();
    onRowClick(row);
  }

  function handleRowKeyup(event: KeyboardEvent, row: TData) {
    if (!onRowClick || event.key !== " ") return;
    event.preventDefault();
    onRowClick(row);
  }

  function handleRowClick(event: MouseEvent, row: TData) {
    if (!onRowClick) return;
    if (
      event.target instanceof Element &&
      event.target.closest("a, button, input, select, textarea")
    ) {
      return;
    }

    const selection = window.getSelection();
    const rowElement = event.currentTarget as HTMLTableRowElement;
    if (
      selection &&
      !selection.isCollapsed &&
      rowElement.contains(selection.anchorNode) &&
      rowElement.contains(selection.focusNode)
    ) {
      return;
    }

    onRowClick(row);
  }
</script>

<DataTableFrame {caption} class={className}>
  <Table.Root class="min-w-max data-table-responsive">
    <Table.Caption id={captionId} class="sr-only">{caption}</Table.Caption>
    <Table.Header>
      {#each table.getHeaderGroups() as headerGroup (headerGroup.id)}
        <Table.Row>
          {#each headerGroup.headers as header (header.id)}
            {@const headerColumnIndex = columns.findIndex(
              (column) => column.id === header.column.id,
            )}
            <Table.Head
              scope="col"
              class={`text-sm font-medium leading-normal ${
                header.column.id === "select" ? "data-table-select-col " : ""
              }${headerColumnIndex === 0 ? "data-table-primary-col " : ""}${
                header.column.getCanSort()
                  ? size === "sm"
                    ? "py-1.5"
                    : "py-0"
                  : size === "sm"
                    ? "py-3"
                    : ""
              }`}
              aria-sort={header.column.getIsSorted() === "asc"
                ? "ascending"
                : header.column.getIsSorted() === "desc"
                  ? "descending"
                  : undefined}
            >
              {#if header.column.getCanSort()}
                <Button
                  variant="ghost"
                  size={size === "sm" ? "sm" : "default"}
                  class="w-full justify-start px-0 font-medium"
                  onclick={header.column.getToggleSortingHandler()}
                >
                  <FlexRender {header} />
                </Button>
              {:else if !header.isPlaceholder}
                <div class="flex items-center">
                  <FlexRender {header} />
                </div>
              {/if}
            </Table.Head>
          {/each}
          {#if rowActions}
            <Table.Head
              scope="col"
              class={`text-right text-sm font-medium leading-normal ${size === "sm" ? "py-3" : ""}`}
            >
              <span class="sr-only">{rowActionsLabel}</span>
            </Table.Head>
          {/if}
          {#if timeAgo}
            <Table.Head
              scope="col"
              class={`whitespace-nowrap text-right text-sm font-medium leading-normal ${size === "sm" ? "py-3" : ""}`}
            >
              <span class="sr-only">Updated</span>
            </Table.Head>
          {/if}
        </Table.Row>
      {/each}
    </Table.Header>
    <Table.Body>
      {#each table.getRowModel().rows as row (row.id)}
        <Table.Row
          class={onRowClick
            ? "cursor-pointer focus-visible:outline-2 focus-visible:outline-primary focus-visible:-outline-offset-2"
            : undefined}
          role={onRowClick ? "button" : undefined}
          tabindex={onRowClick ? 0 : undefined}
          onclick={(event) => handleRowClick(event, row.original)}
          onkeydown={(event) => handleRowKeydown(event, row.original)}
          onkeyup={(event) => handleRowKeyup(event, row.original)}
        >
          {#each row.getAllCells() as cell (cell.id)}
            {@const columnIndex = columns.findIndex(
              (column) => column.id === cell.column.id,
            )}
            {@const cellBadgeVariant = columnIndex >= 0
              ? columns[columnIndex]?.badgeVariant?.(row.original)
              : undefined}
            {@const cellDescription = columnIndex >= 0
              ? columns[columnIndex]?.description?.(row.original)
              : undefined}
            <Table.Cell
              class={cell.column.id === "select"
                ? "data-table-select-col"
                : columnIndex === 0
                  ? "data-table-primary-col"
                  : undefined}
            >
              {#if cell.column.id === "select"}
                <FlexRender {cell} />
              {:else if columnIndex === 0}
                <div
                  class="data-table-desktop-value truncate text-sm font-normal"
                  class:max-w-lg={cellDescription}
                >
                  <FlexRender {cell} />
                  {#if cellDescription}
                    <span class="text-foreground/60"> · {cellDescription}</span>
                  {/if}
                </div>
                {@const mobileDetailItems = mobileDetails
                  .map((detail) => ({
                    detail,
                    value: detail.value(row.original),
                    badgeVariant: detail.badgeVariant?.(row.original),
                  }))
                  .filter(
                    (item) =>
                      item.value !== null &&
                      item.value !== undefined &&
                      item.value !== "",
                  )}
                {@const primaryDetail = mobileDetailItems[0]}
                {@const secondaryDetails = mobileDetailItems.slice(1)}
                {@const mobileDescription = columns[0]?.description?.(
                  row.original,
                )}
                {@const showMobileActions = rowActions && mobileRowActions}
                {#if mobileLayout === "stacked"}
                  {@const stackPrimary = mobileDetailItems.find((item) => !item.badgeVariant) ?? primaryDetail}
                  {@const stackSecondary = mobileDetailItems.filter((item) => item !== stackPrimary)}
                  <div class="data-table-mobile-summary">
                    <div class="flex min-w-0 flex-1 flex-col gap-1">
                      <div class="flex min-w-0 items-center justify-between gap-3">
                        <div class="min-w-0 truncate text-base font-normal">
                          {String(columns[0]?.value(row.original) ?? "")}
                        </div>
                        {#if stackSecondary.length}
                          <div class="flex shrink-0 items-center gap-2">
                            {#each stackSecondary as item (item.detail.id)}
                              {#if item.badgeVariant}
                                <Badge variant={item.badgeVariant} class="font-normal">{String(item.value)}</Badge>
                              {:else}
                                <span class="text-sm font-normal">{String(item.value)}</span>
                              {/if}
                            {/each}
                          </div>
                        {/if}
                      </div>
                      {#if rowAvatars}
                        {@const avatars = rowAvatars(row.original)}
                        <div class="flex min-w-0 items-center justify-between gap-3 text-sm font-normal text-foreground/65">
                          <div class="flex min-w-0 items-center gap-2">
                            {#if avatars.length}
                              <Avatar.Group aria-label={`${avatars.length} employees`}>
                                {#each avatars.slice(0, 4) as person (person.id)}
                                  <Avatar.Root size="sm">
                                    {#if person.avatar_url}
                                      <Avatar.Image src={person.avatar_url} alt="" />
                                    {/if}
                                    <Avatar.Fallback seed={person.id}>
                                      {person.name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]?.toUpperCase()).join("") || "?"}
                                    </Avatar.Fallback>
                                  </Avatar.Root>
                                {/each}
                                {#if avatars.length > 4}
                                  <Avatar.GroupCount>+{avatars.length - 4}</Avatar.GroupCount>
                                {/if}
                              </Avatar.Group>
                            {/if}
                          </div>
                          {#if stackPrimary}
                            <span class="shrink-0 font-normal">{String(stackPrimary.value)}</span>
                          {/if}
                        </div>
                      {:else if stackPrimary || mobileDescription}
                        <div class="truncate text-sm font-normal text-foreground/65">
                          {#if stackPrimary}
                            <span class="font-normal">{String(stackPrimary?.value)}</span>
                          {/if}
                          {#if stackPrimary && mobileDescription} · {/if}
                          {mobileDescription ?? ""}
                        </div>
                      {/if}
                    </div>
                    {#if showMobileActions}
                      <div class="data-table-row-actions flex shrink-0 items-center gap-1">
                        {@render rowActions?.(row.original)}
                      </div>
                    {/if}
                  </div>
                {:else}
                <div class="data-table-mobile-summary">
                  <div class="flex min-w-0 flex-1 flex-col gap-0.5">
                    <div class="flex items-center gap-2">
                      <div class="min-w-0 truncate text-sm font-normal">
                        {#if hideMobileDetailLabels}
                          <span class="sr-only">{columns[0]?.label}: </span>
                        {/if}
                        {String(columns[0]?.value(row.original) ?? "")}
                      </div>
                      {#if primaryDetail}
                        <span class="shrink-0 text-sm font-normal">
                          {#if hideMobileDetailLabels}
                            <span class="sr-only">{primaryDetail.detail.label}: </span>
                          {:else}
                            <span class="text-foreground/65">{primaryDetail.detail.label}: </span>
                          {/if}
                          {#if primaryDetail.badgeVariant}
                            <Badge variant={primaryDetail.badgeVariant}>
                              {String(primaryDetail.value)}
                            </Badge>
                          {:else}
                            {String(primaryDetail.value)}
                          {/if}
                        </span>
                      {/if}
                    </div>
                    {#if mobileDescription || secondaryDetails.length}
                      <div
                        class="flex items-center justify-between gap-3 text-sm font-normal text-foreground/65"
                      >
                        <div class="min-w-0 truncate">
                          {mobileDescription ?? ""}
                        </div>
                        {#if secondaryDetails.length}
                          <div
                            class="flex shrink-0 flex-wrap items-center justify-end gap-x-3 gap-y-1 text-right"
                          >
                            {#each secondaryDetails as item (item.detail.id)}
                              <span>
                                {#if hideMobileDetailLabels}
                                  <span class="sr-only">{item.detail.label}: </span>
                                {:else}
                                  <span class="font-normal">{item.detail.label}: </span>
                                {/if}
                                {#if item.badgeVariant}
                                  <Badge variant={item.badgeVariant}>
                                    {String(item.value)}
                                  </Badge>
                                {:else}
                                  {String(item.value)}
                                {/if}
                              </span>
                            {/each}
                          </div>
                        {/if}
                      </div>
                    {/if}
                  </div>
                  {#if showMobileActions}
                    <div
                      class="data-table-row-actions flex shrink-0 items-center gap-1"
                    >
                      {@render rowActions?.(row.original)}
                    </div>
                  {/if}
                </div>
                {/if}
              {:else if cellBadgeVariant}
                <Badge variant={cellBadgeVariant}>
                  <FlexRender {cell} />
                </Badge>
              {:else}
                <FlexRender {cell} />
              {/if}
            </Table.Cell>
          {/each}
          {#if rowActions}
            <Table.Cell class="text-right">
              <div
                class="data-table-row-actions flex flex-wrap items-center justify-end gap-1 text-sm font-normal"
              >
                {@render rowActions(row.original)}
              </div>
            </Table.Cell>
          {/if}
          {#if timeAgo}
            <Table.Cell
              class="whitespace-nowrap text-right text-sm text-muted-foreground"
              title={formatTimeAgo(timeAgo(row.original)) ? String(timeAgo(row.original)) : undefined}
            >
              {formatTimeAgo(timeAgo(row.original))}
            </Table.Cell>
          {/if}
        </Table.Row>
      {:else}
        <Table.Row>
          <Table.Cell
            colspan={Math.max(
              columns.length + (selectable ? 1 : 0) + (rowActions ? 1 : 0) + (timeAgo ? 1 : 0),
              1,
            )}
            class="text-center"
          >
            <DataTableEmptyState
              title={emptyText}
              description={emptyDescription}
              ctaLabel={emptyCtaLabel}
              onCta={onEmptyCta}
              ctaHref={emptyCtaHref}
            />
          </Table.Cell>
        </Table.Row>
      {/each}
    </Table.Body>
  </Table.Root>
</DataTableFrame>

