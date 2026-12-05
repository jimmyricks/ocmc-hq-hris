<script lang="ts" generics="TData extends RowData">
  import type { Snippet } from "svelte";
  import {
    createSortedRowModel,
    createTable,
    FlexRender,
    rowSortingFeature,
    sortFns,
    tableFeatures,
    type ColumnDef,
    type RowData,
  } from "@tanstack/svelte-table";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";

  let {
    data,
    columns,
    caption,
    emptyText = "No records yet",
    emptyDescription = "Add a record to get started.",
    size = "md",
    mobileColumns,
    hideMobileDetailLabels = false,
    onRowClick,
    rowActions,
    rowActionsLabel = "Actions",
    class: className,
  }: {
    data: TData[];
    columns: {
      id: string;
      label: string;
      value: (row: TData) => unknown;
      sortable?: boolean;
      badgeClass?: (row: TData) => string;
      description?: (row: TData) => string;
    }[];
    caption: string;
    emptyText?: string;
    emptyDescription?: string;
    size?: "sm" | "md";
    mobileColumns?: string[];
    hideMobileDetailLabels?: boolean;
    onRowClick?: (row: TData) => void;
    rowActions?: Snippet<[TData]>;
    rowActionsLabel?: string;
    class?: string;
  } = $props();

  const features = tableFeatures({
    rowSortingFeature,
    sortedRowModel: createSortedRowModel(),
    sortFns,
  });
  const tableColumns = $derived(
    columns.map(
      (column): ColumnDef<typeof features, TData> => ({
        id: column.id,
        header: column.label,
        accessorFn: column.value,
        enableSorting: column.sortable ?? false,
      }),
    ),
  );
  const mobileDetails = $derived(
    columns.filter(
      (column, index) =>
        index > 0 &&
        (mobileColumns ? mobileColumns.includes(column.id) : index < 4),
    ),
  );
  const captionId = $props.id();
  const table = createTable({
    features,
    get columns() {
      return tableColumns;
    },
    get data() {
      return data;
    },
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
  <table class="table table-zebra min-w-max data-table-responsive">
    <caption id={captionId} class="sr-only">{caption}</caption>
    <thead>
      {#each table.getHeaderGroups() as headerGroup (headerGroup.id)}
        <tr>
          {#each headerGroup.headers as header (header.id)}
            <th
              scope="col"
              class={`text-sm font-semibold leading-normal ${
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
                <button
                  type="button"
                  class={size === "sm"
                    ? "flex min-h-8 w-full items-center justify-start text-start text-sm font-semibold leading-normal focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                    : "flex min-h-11 w-full items-center text-start text-sm font-semibold leading-normal focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"}
                  onclick={header.column.getToggleSortingHandler()}
                >
                  <FlexRender {header} />
                </button>
              {:else if !header.isPlaceholder}
                <div class="flex items-center">
                  <FlexRender {header} />
                </div>
              {/if}
            </th>
          {/each}
          {#if rowActions}
            <th
              scope="col"
              class={`text-right text-sm font-semibold leading-normal ${size === "sm" ? "py-3" : ""}`}
            >
              {rowActionsLabel}
            </th>
          {/if}
        </tr>
      {/each}
    </thead>
    <tbody class="text-sm font-normal leading-normal">
      {#each table.getRowModel().rows as row (row.id)}
        <tr
          class:cursor-pointer={Boolean(onRowClick)}
          class:data-table-row-clickable={Boolean(onRowClick)}
          role={onRowClick ? "button" : undefined}
          tabindex={onRowClick ? 0 : undefined}
          onclick={(event) => handleRowClick(event, row.original)}
          onkeydown={(event) => handleRowKeydown(event, row.original)}
          onkeyup={(event) => handleRowKeyup(event, row.original)}
        >
          {#each row.getAllCells() as cell, index (cell.id)}
            {@const cellBadgeClass = columns[index]?.badgeClass?.(row.original)}
            {@const cellDescription = columns[index]?.description?.(
              row.original,
            )}
            <td>
              {#if index === 0}
                <div class="data-table-desktop-value text-sm font-normal">
                  <FlexRender {cell} />
                  {#if cellDescription}
                    <div
                      class="max-w-lg truncate text-sm font-normal text-base-content/60"
                    >
                      {cellDescription}
                    </div>
                  {/if}
                </div>
                <div class="data-table-mobile-summary">
                  <div class="break-words text-sm font-normal">
                    {#if hideMobileDetailLabels}
                      <span class="sr-only">{columns[0]?.label}: </span>
                    {/if}
                    {String(columns[0]?.value(row.original) ?? "")}
                  </div>
                  {#if columns[0]?.description}
                    <div class="text-sm font-normal text-base-content/65">
                      {columns[0].description(row.original)}
                    </div>
                  {/if}
                  {#if mobileDetails.length}
                    <div
                      class="flex flex-wrap gap-x-3 gap-y-1 text-sm font-normal text-base-content/65"
                    >
                      {#each mobileDetails as detail (detail.id)}
                        {@const value = detail.value(row.original)}
                        {@const detailBadgeClass = detail.badgeClass?.(row.original)}
                        {#if value !== null && value !== undefined && value !== ""}
                          <span>
                            {#if hideMobileDetailLabels}
                              <span class="sr-only">{detail.label}: </span>
                            {:else}
                              <span class="font-normal">{detail.label}: </span>
                            {/if}
                            {#if detailBadgeClass}
                              <span
                                class={`badge text-sm font-normal ${detailBadgeClass}`}
                              >
                                {String(value)}
                              </span>
                            {:else}
                              {String(value)}
                            {/if}
                          </span>
                        {/if}
                      {/each}
                    </div>
                  {/if}
                  {#if rowActions}
                    <div
                      class="data-table-row-actions flex flex-wrap items-center gap-1 text-sm font-normal"
                    >
                      {@render rowActions(row.original)}
                    </div>
                  {/if}
                </div>
              {:else if cellBadgeClass}
                <div class={`badge text-sm font-normal ${cellBadgeClass}`}>
                  <FlexRender {cell} />
                </div>
              {:else}
                <FlexRender {cell} />
              {/if}
            </td>
          {/each}
          {#if rowActions}
            <td class="text-right">
              <div
                class="data-table-row-actions flex flex-wrap items-center justify-end gap-1 text-sm font-normal"
              >
                {@render rowActions(row.original)}
              </div>
            </td>
          {/if}
        </tr>
      {:else}
        <tr>
          <td
            colspan={Math.max(columns.length + (rowActions ? 1 : 0), 1)}
            class="text-center"
          >
            <DataTableEmptyState
              title={emptyText}
              description={emptyDescription}
            />
          </td>
        </tr>
      {/each}
    </tbody>
  </table>
</DataTableFrame>

<style>
  .data-table-row-clickable:hover {
    background: color-mix(in oklab, var(--color-base-200) 55%, transparent);
  }

  .data-table-row-clickable:focus-visible {
    outline: 2px solid var(--color-primary);
    outline-offset: -2px;
  }

  .data-table-row-actions :global(a),
  .data-table-row-actions :global(button) {
    font-size: 0.875rem;
    font-weight: 400;
  }

</style>
