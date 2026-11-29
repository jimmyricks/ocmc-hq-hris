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
    mobileColumns,
    onRowClick,
    rowActions,
    rowActionsLabel = "Actions",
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
    mobileColumns?: string[];
    onRowClick?: (row: TData) => void;
    rowActions?: Snippet<[TData]>;
    rowActionsLabel?: string;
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
        enableSorting: column.sortable ?? true,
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
    if (!onRowClick || (event.key !== "Enter" && event.key !== " ")) return;
    event.preventDefault();
    onRowClick(row);
  }
</script>

<DataTableFrame {caption}>
  <table class="table table-zebra min-w-max data-table-responsive">
    <caption id={captionId} class="sr-only">{caption}</caption>
    <thead>
      {#each table.getHeaderGroups() as headerGroup (headerGroup.id)}
        <tr>
          {#each headerGroup.headers as header (header.id)}
            <th
              scope="col"
              aria-sort={
                header.column.getIsSorted() === "asc"
                  ? "ascending"
                  : header.column.getIsSorted() === "desc"
                    ? "descending"
                    : undefined
              }
            >
              {#if header.column.getCanSort()}
                <button
                  type="button"
                  class="min-h-11 w-full text-start"
                  onclick={header.column.getToggleSortingHandler()}
                >
                  <FlexRender {header} />
                </button>
              {:else if !header.isPlaceholder}
                <FlexRender {header} />
              {/if}
            </th>
          {/each}
          {#if rowActions}
            <th scope="col" class="text-right">
              <span class="sr-only">{rowActionsLabel}</span>
            </th>
          {/if}
        </tr>
      {/each}
    </thead>
    <tbody>
      {#each table.getRowModel().rows as row (row.id)}
        <tr
          class:cursor-pointer={Boolean(onRowClick)}
          role={onRowClick ? "button" : undefined}
          tabindex={onRowClick ? 0 : undefined}
          onclick={() => onRowClick?.(row.original)}
          onkeydown={(event) => handleRowKeydown(event, row.original)}
        >
          {#each row.getAllCells() as cell, index (cell.id)}
            {@const cellBadgeClass = columns[index]?.badgeClass?.(row.original)}
            {@const cellDescription = columns[index]?.description?.(row.original)}
            <td>
              {#if index === 0}
                <div class="data-table-desktop-value">
                  <FlexRender {cell} />
                  {#if cellDescription}
                    <div class="max-w-lg truncate text-sm text-base-content/60">
                      {cellDescription}
                    </div>
                  {/if}
                </div>
                <div class="data-table-mobile-summary">
                  <div class="break-words font-medium">
                    {String(columns[0]?.value(row.original) ?? "")}
                  </div>
                  {#if mobileDetails.length}
                    <div class="flex flex-wrap gap-x-3 gap-y-1 text-sm text-base-content/65">
                      {#each mobileDetails as detail (detail.id)}
                        {@const value = detail.value(row.original)}
                        {#if value !== null && value !== undefined && value !== ""}
                          <span>
                            <span class="font-light">{detail.label}</span>
                            {String(value)}
                          </span>
                        {/if}
                      {/each}
                    </div>
                  {/if}
                  {#if rowActions}
                    <div class="flex flex-wrap items-center gap-1">
                      {@render rowActions(row.original)}
                    </div>
                  {/if}
                </div>
              {:else if cellBadgeClass}
                <div class={`badge ${cellBadgeClass}`}>
                  <FlexRender {cell} />
                </div>
              {:else}
                <FlexRender {cell} />
              {/if}
            </td>
          {/each}
          {#if rowActions}
            <td class="text-right">
              <div class="flex flex-wrap items-center justify-end gap-1">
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
