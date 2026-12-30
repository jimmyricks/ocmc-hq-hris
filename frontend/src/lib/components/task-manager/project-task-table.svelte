<script lang="ts">
  import {
    createTable,
    FlexRender,
    type RowSelectionState,
  } from "@tanstack/svelte-table";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import Pagination from "$lib/components/pagination.svelte";
  import { listSubtasks, type SubtaskRow } from "$lib/api/project-tasks.js";
  import type { Task, TaskTreeRow, TaskType } from "$lib/task-manager/types.js";
  import { viewSettings } from "$lib/task-manager/view-settings.svelte.js";
  import { cn } from "$lib/utils.js";
  import { toast } from "svelte-sonner";
  import { buildTaskTree } from "./project-task-table/task-tree.js";
  import { createProjectTaskColumns } from "./project-task-table/project-task-table-columns.js";
  import { features } from "./project-task-table/project-task-table-features.js";

  type Props = {
    tasks: Task[];
    loading: boolean;
    taskTypes: TaskType[];
    onOpen: (task: Task) => void;
    onAdd?: () => void;
    page?: number;
    pageSize?: number;
    total?: number;
    onPageChange?: (page: number) => void;
    onPageSizeChange?: (pageSize: number) => void;
    rowSelection?: RowSelectionState;
    selectMode?: boolean;
    onSelectionChange?: (tasks: Task[]) => void;
  };

  let {
    tasks,
    loading,
    taskTypes,
    onOpen,
    onAdd,
    page = 1,
    pageSize = 25,
    total = 0,
    onPageChange,
    onPageSizeChange,
    rowSelection = $bindable({}),
    selectMode = $bindable(false),
    onSelectionChange,
  }: Props = $props();

  let fetchedSubtasks = $state<Record<string, SubtaskRow[]>>({});
  let loadingSubtasks = $state<Record<string, boolean>>({});
  const treeTasks = $derived(buildTaskTree(tasks, fetchedSubtasks));

  async function loadSubtasks(task: TaskTreeRow) {
    const expectedCount = task.subtask_count ?? 0;
    const loadedCount = task.subRows?.length ?? 0;
    if (
      !expectedCount ||
      loadedCount >= expectedCount ||
      fetchedSubtasks[task.id] ||
      loadingSubtasks[task.id]
    ) {
      return;
    }

    loadingSubtasks[task.id] = true;
    try {
      fetchedSubtasks[task.id] = await listSubtasks(task.id);
    } catch {
      toast.error("Subtasks could not be loaded.");
    } finally {
      loadingSubtasks[task.id] = false;
    }
  }

  const columns = $derived(
    createProjectTaskColumns(taskTypes, onOpen, (task) => {
      void loadSubtasks(task);
    }),
  );
  function toggleSelectMode() {
    if (selectMode) rowSelection = {};
    selectMode = !selectMode;
  }

  const columnVisibility = $derived({
    select: selectMode,
    type: viewSettings.table.type,
    assignee: viewSettings.table.assignee,
    priority: viewSettings.table.priority,
    state: viewSettings.table.state,
    due: viewSettings.table.due,
    link: viewSettings.table.link,
  });

  const table = createTable({
    features,
    get data() {
      return treeTasks;
    },
    get columns() {
      return columns;
    },
    getRowId: (task) => task.id,
    getSubRows: (task) => task.subRows,
    getRowCanExpand: (row) =>
      (row.original.subtask_count ?? 0) > 0 || row.subRows.length > 0,
    autoResetExpanded: false,
    enableRowSelection: true,
    onRowSelectionChange: (updater) => {
      rowSelection =
        typeof updater === "function" ? updater(rowSelection) : updater;
    },
    state: {
      get columnVisibility() {
        return columnVisibility;
      },
      get rowSelection() {
        return rowSelection;
      },
    },
  });

  const visibleColumnCount = $derived(
    Math.max(table.getVisibleLeafColumns().length, 1),
  );

  // Row selection carries across expanding, collapsing, and lazy subtask
  // loads, so resolve selected rows through the table rather than the page's
  // task list, and report them upward for the bulk-actions menu.
  const selectedTasks = $derived(
    table.getSelectedRowModel().rows.map((row) => row.original),
  );

  $effect(() => {
    onSelectionChange?.(selectedTasks);
  });
</script>

<div class="flex flex-col gap-3">
  <div class="hidden justify-end min-[50rem]:flex">
    <Button
      variant="outline"
      size="sm"
      aria-pressed={selectMode}
      onclick={toggleSelectMode}
    >
      {selectMode ? "Cancel" : "Select"}
    </Button>
  </div>
  <DataTableFrame caption="Project Tasks" class="task-table-scroll">
    <Table.Root class="min-w-max task-table">
      <Table.Caption class="sr-only">Project Tasks for the Current Filter</Table.Caption>
      <Table.Header>
        {#each table.getHeaderGroups() as headerGroup (headerGroup.id)}
          <Table.Row>
            {#each headerGroup.headers as header (header.id)}
              <Table.Head
                scope="col"
                colspan={header.colSpan}
                data-column-id={header.column.id}
              >
                {#if !header.isPlaceholder}
                  <FlexRender {header} />
                {/if}
              </Table.Head>
            {/each}
          </Table.Row>
        {/each}
      </Table.Header>
      <Table.Body>
        {#if loading}
          {#each Array.from({ length: 5 }) as _, rowIndex (rowIndex)}
            <Table.Row>
              {#each table.getVisibleLeafColumns() as column (column.id)}
                <Table.Cell
                  data-column-id={column.id}
                  class={cn(
                    column.id === "task" && "task-title-cell",
                  )}
                >
                  {#if column.id === "task"}
                    <div class="task-desktop-title">
                      <Skeleton class="h-4 w-full max-w-32" aria-hidden="true"></Skeleton>
                    </div>
                    <div class="task-mobile-summary hidden items-center gap-3">
                      <Skeleton class="size-8 shrink-0 rounded-full" aria-hidden="true"></Skeleton>
                      <div class="flex min-w-0 flex-1 flex-col gap-2">
                        <div class="flex min-w-0 items-center gap-2">
                          <Skeleton class="h-5 w-16 rounded-full" aria-hidden="true"></Skeleton>
                          <Skeleton class="h-4 min-w-0 flex-1" aria-hidden="true"></Skeleton>
                          <Skeleton class="h-4 w-14 shrink-0" aria-hidden="true"></Skeleton>
                        </div>
                        <div class="flex items-center gap-2">
                          <Skeleton class="h-5 w-16 rounded-full" aria-hidden="true"></Skeleton>
                          <Skeleton class="h-5 w-20 rounded-full" aria-hidden="true"></Skeleton>
                        </div>
                      </div>
                    </div>
                  {:else if column.id === "select"}
                    <Skeleton class="size-4" aria-hidden="true"></Skeleton>
                  {:else}
                    <Skeleton class="h-4 w-full max-w-32" aria-hidden="true"></Skeleton>
                  {/if}
                </Table.Cell>
              {/each}
            </Table.Row>
          {/each}
        {:else}
          {#each table.getRowModel().rows as row (row.id)}
            {@const task = row.original}
            <Table.Row
              class={cn(
                "cursor-pointer hover:bg-muted/55",
                row.depth > 0 && "bg-muted/25",
              )}
              data-state={row.getIsSelected() && "selected"}
              onclick={() => (selectMode ? row.toggleSelected() : onOpen(task))}
            >
              {#each row.getVisibleCells() as cell (cell.id)}
                <Table.Cell
                  data-column-id={cell.column.id}
                  class={cn(
                    cell.column.id === "task" && "task-title-cell max-w-72",
                    cell.column.id === "type" && "max-w-40",
                    cell.column.id === "updated" &&
                      "whitespace-nowrap text-right text-muted-foreground",
                  )}
                >
                  <FlexRender {cell} />
                </Table.Cell>
              {/each}
            </Table.Row>
            {#if row.depth === 0 && row.getIsExpanded() && loadingSubtasks[task.id] && !(task.subRows?.length)}
              <Table.Row class="bg-muted/20">
                <Table.Cell
                  colspan={visibleColumnCount}
                  data-column-id="task"
                  class="py-3 pl-12 text-sm text-muted-foreground"
                  aria-live="polite"
                >
                  Loading subtasks…
                </Table.Cell>
              </Table.Row>
            {/if}
          {:else}
            <Table.Row>
              <Table.Cell
                colspan={visibleColumnCount}
                class="p-8"
                data-column-id="task"
              >
                <DataTableEmptyState
                  title="No tasks yet"
                  description="Add a task to get started."
                  ctaLabel={onAdd ? "Add a task" : undefined}
                  onCta={onAdd}
                />
              </Table.Cell>
            </Table.Row>
          {/each}
        {/if}
      </Table.Body>
    </Table.Root>
  </DataTableFrame>
  {#if onPageChange && total > 0}
    <Pagination
      size="sm"
      hideSummaryOnMobile
      {page}
      {pageSize}
      {total}
      {loading}
      pageSizeOptions={[10, 25, 50, 100]}
      onchange={onPageChange}
      onpagesizechange={onPageSizeChange}
    />
  {/if}
</div>

<style>
  @container data-table (inline-size < 40rem) {
    :global(.task-table) {
      inline-size: 100%;
      min-inline-size: 100%;
      table-layout: fixed;
    }

    :global(.task-table th[data-column-id="task"]) {
      inline-size: auto;
    }

    :global(.task-table th[data-column-id="select"]),
    :global(.task-table td[data-column-id="select"]) {
      inline-size: 1.625rem;
      padding-inline: 0.5rem 0;
    }

    :global(.task-table td[data-column-id="select"] + td.task-title-cell) {
      padding-inline-start: 0.5rem;
    }

    :global(.task-desktop-title) {
      display: none;
    }

    :global(.task-table th:not([data-column-id="task"], [data-column-id="select"])),
    :global(.task-table td:not([data-column-id="task"], [data-column-id="select"])) {
      display: none;
    }

    :global(.task-table td.task-title-cell) {
      padding: 0.75rem 1rem;
      white-space: normal;
    }

    :global(.task-mobile-summary) {
      display: flex;
    }
    :global(.task-mobile-summary [data-slot="badge"]) {
      font-weight: 400;
    }
  }
</style>
