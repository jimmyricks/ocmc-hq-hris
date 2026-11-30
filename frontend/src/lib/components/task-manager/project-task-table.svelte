<script lang="ts">
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import { Avatar, AvatarFallback } from "$lib/components/ui/avatar/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import Pagination from "$lib/components/pagination.svelte";
  import type { Task, TaskSummary, TaskType } from "$lib/task-manager/types.js";
  import {
    formatDueDate,
    initials,
    PRIORITY_META,
    stateBadge,
  } from "$lib/task-manager/utils.js";

  import AlertTriangleIcon from "@lucide/svelte/icons/alert-triangle";
  import ArrowUpRightIcon from "@lucide/svelte/icons/arrow-up-right";
  import ExternalLinkIcon from "@lucide/svelte/icons/external-link";
  import FileTextIcon from "@lucide/svelte/icons/file-text";

  type Props = {
    tasks: Task[];
    loading: boolean;
    taskTypes: TaskType[];
    summaries?: Record<string, TaskSummary>;
    onOpen: (task: Task) => void;
    page?: number;
    pageSize?: number;
    total?: number;
    onPageChange?: (page: number) => void;
    onPageSizeChange?: (pageSize: number) => void;
  };

  let {
    tasks,
    loading,
    taskTypes,
    summaries = {},
    onOpen,
    page = 1,
    pageSize = 25,
    total = 0,
    onPageChange,
    onPageSizeChange,
  }: Props = $props();

  function handleRowKeydown(event: KeyboardEvent, task: Task) {
    if (event.target !== event.currentTarget) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onOpen(task);
    }
  }
</script>

<div class="flex flex-col gap-3">
  <DataTableFrame caption="Project Tasks" class="task-table-scroll">
    <table class="table table-zebra min-w-max task-table">
      <caption class="sr-only">Project Tasks for the Current Filter</caption>
      <thead class="text-sm font-semibold leading-normal">
        <tr>
          <th scope="col"><div class="flex items-center">Task</div></th>
          <th scope="col"><div class="flex items-center">Type</div></th>
          <th scope="col"><div class="flex items-center">Assignee</div></th>
          <th scope="col"><div class="flex items-center">Priority</div></th>
          <th scope="col"><div class="flex items-center">State</div></th>
          <th scope="col"><div class="flex items-center">Due</div></th>
          <th scope="col">Link</th>
          <th scope="col" class="details-column">
            <span class="sr-only">Details</span>
          </th>
        </tr>
      </thead>
      <tbody class="text-base leading-normal">
        {#if loading}
          {#each Array.from({ length: 5 }) as _, rowIndex (rowIndex)}
            <tr>
              <td class="task-title-cell">
                <div class="task-desktop-title">
                  <Skeleton class="h-4 w-full max-w-32" />
                </div>
                <div class="task-mobile-summary hidden items-center gap-3">
                  <div class="flex min-w-0 flex-1 flex-col gap-2 text-base">
                    <div class="flex min-w-0 flex-nowrap items-baseline gap-1">
                      <Skeleton class="h-4 w-12" />
                      <Skeleton class="h-4 w-2/3" />
                      <Skeleton class="h-5 w-12" />
                    </div>
                    <div
                      class="task-mobile-secondary flex items-center gap-3 border"
                    >
                      <Skeleton class="h-4 w-24" />
                      <Skeleton class="h-5 w-16" />
                    </div>
                  </div>
                  <Skeleton class="size-10 shrink-0 rounded-full" />
                </div>
              </td>
              {#each Array.from({ length: 7 }) as _, columnIndex (columnIndex)}
                <td><Skeleton class="h-4 w-full max-w-32" /></td>
              {/each}
            </tr>
          {/each}
        {:else if tasks.length === 0}
          <tr>
            <td colspan={8} class="empty-cell">
              <DataTableEmptyState
                title="No tasks yet"
                description="Add a task to get started."
              />
            </td>
          </tr>
        {:else}
          {#each tasks as task (task.id)}
            {@const badge = stateBadge({
              workflow_state: task.workflow_state,
              status: task.status,
            })}
            {@const priority = PRIORITY_META[task.priority]}
            {@const due = formatDueDate(task.due_date)}
            {@const summary = summaries[task.id]}
            {@const taskTypeName =
              taskTypes.find((type) => type.id === task.task_type_id)?.name ??
              "—"}
            {@const deliverableUrl = summary?.deliverable_url}
            {@const linkCount = deliverableUrl ? 1 : 0}
            <tr
              class="task-data-row"
              role="button"
              tabindex="0"
              aria-label={`Open Task Details: ${task.title}; assigned to ${summary?.assignee_name ?? "Unassigned"}`}
              onclick={() => onOpen(task)}
              onkeydown={(event) => handleRowKeydown(event, task)}
            >
              <td class="task-title-cell">
                <div class="task-desktop-title">
                  <span class="block truncate font-medium">{task.title}</span>
                  {#if task.task_key}
                    <span class="font-mono text-base text-base-content/60">
                      {task.task_key}
                    </span>
                  {/if}
                </div>
                <div class="task-mobile-summary hidden items-center gap-3">
                  <div class="flex min-w-0 flex-1 flex-col gap-2 text-base">
                    <div class="flex min-w-0 flex-nowrap items-baseline gap-1">
                      <span
                        class="task-mobile-type shrink-0 font-light text-base uppercase"
                        >[{taskTypeName}]</span
                      >
                      <span
                        class="task-mobile-title min-w-0 break-words font-medium"
                      >
                        {task.title}
                      </span>
                      <div
                        class={`badge badge-sm badge-soft text-base ${priority.badgeClass} shrink-0`}
                      >
                        <span class="sr-only">Priority: </span>
                        {priority.label}
                      </div>
                    </div>
                    <div class="task-mobile-secondary flex items-center gap-3">
                      {#if due?.isOverdue}
                        <span class="inline-flex items-center gap-1 text-error">
                          <span class="sr-only">Deadline: </span>
                          <AlertTriangleIcon
                            class="size-3.5"
                            aria-hidden="true"
                          />
                          {due.relative}
                        </span>
                      {:else}
                        <span class="text-base-content/70 italic font-light">
                          <span class="sr-only">Deadline: </span>
                          {due.relative}
                        </span>
                      {/if}
                      <div
                        class={`badge badge-sm badge-soft text-base ${badge.badgeClass} task-mobile-status shrink-0 gap-1`}
                      >
                        <span class="sr-only">Status: </span>
                        {badge.label}
                      </div>
                    </div>
                  </div>
                  <Avatar class="size-10" aria-hidden="true">
                    <AvatarFallback>
                      {summary?.assignee_name
                        ? initials(summary.assignee_name)
                        : "—"}
                    </AvatarFallback>
                  </Avatar>
                </div>
              </td>
              <td>
                <span class="block truncate">{taskTypeName}</span>
              </td>
              <td>
                {#if summary?.assignee_name}
                  <div class="flex min-w-0 items-center gap-2">
                    <Avatar aria-hidden="true">
                      <AvatarFallback>
                        {initials(summary.assignee_name)}
                      </AvatarFallback>
                    </Avatar>
                    <span class="min-w-0 truncate">
                      {summary.assignee_name}
                    </span>
                  </div>
                {:else}
                  <span class="text-base-content/60">Unassigned</span>
                {/if}
              </td>
              <td>
                <div class={`badge badge-soft text-base ${priority.badgeClass}`}>
                  {priority.label}
                </div>
              </td>
              <td>
                <div class={`badge badge-soft text-base ${badge.badgeClass}`}>
                  {badge.label}
                </div>
              </td>
              <td>
                {#if due?.isOverdue}
                  <span class="inline-flex items-center gap-1 text-error">
                    <AlertTriangleIcon class="size-3.5" />
                    {due.relative}
                  </span>
                {:else if task.due_date}
                  <span>{due?.relative}</span>
                {:else}
                  <span class="text-base-content/60">—</span>
                {/if}
              </td>
              <td>
                {#if deliverableUrl}
                  <button
                    type="button"
                    class="btn btn-sm btn-soft gap-2"
                    aria-label={`Open ${linkCount} link for ${task.title} in a new tab`}
                    onclick={(event) => {
                      event.stopPropagation();
                      window.open(
                        deliverableUrl,
                        "_blank",
                        "noopener,noreferrer",
                      );
                    }}
                  >
                    <div class="badge badge-sm rounded-full text-base">{linkCount}</div>
                    <ExternalLinkIcon class="size-4" aria-hidden="true" />
                  </button>
                {:else if summary?.has_deliverable}
                  <span
                    class="inline-flex items-center text-base-content/70"
                    title="Text Deliverable Submitted"
                  >
                    <FileTextIcon class="size-4" />
                  </span>
                {:else}
                  <span class="text-base-content/40">—</span>
                {/if}
              </td>
              <td class="details-column">
                <ArrowUpRightIcon
                  class="size-4 text-base-content/60"
                  aria-hidden="true"
                />
              </td>
            </tr>
          {/each}
        {/if}
      </tbody>
    </table>
  </DataTableFrame>
  {#if onPageChange}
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
  .task-data-row:hover {
    background: color-mix(in oklab, var(--color-base-200) 55%, transparent);
  }

  .task-data-row {
    cursor: pointer;
  }

  .details-column {
    white-space: nowrap;
  }

  .empty-cell {
    padding: 2rem 1rem !important;
  }

  @container data-table (inline-size < 40rem) {
    .task-table {
      inline-size: 100%;
      min-inline-size: 100%;
      table-layout: fixed;
    }

    .task-table th:first-child {
      inline-size: 100%;
    }

    .task-desktop-title {
      display: none;
    }

    .task-table th:not(:first-child),
    .task-table td:not(:first-child) {
      display: none;
    }

    .task-table td.task-title-cell {
      padding: 1rem;
      white-space: normal;
    }

    .task-mobile-summary {
      display: flex;
    }
  }
</style>
