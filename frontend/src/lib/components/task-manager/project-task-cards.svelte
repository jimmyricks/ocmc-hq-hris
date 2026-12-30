<script lang="ts">
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import Pagination from "$lib/components/pagination.svelte";
  import type { Task } from "$lib/task-manager/types.js";
  import {
    PRIORITY_META,
    formatDueDate,
    priorityOf,
    stateBadge,
  } from "$lib/task-manager/utils.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";
  import { cn } from "$lib/utils.js";
  import CalendarClockIcon from "@lucide/svelte/icons/calendar-clock";
  import FolderIcon from "@lucide/svelte/icons/folder";
  import LinkIcon from "@lucide/svelte/icons/link";
  import MessageSquareIcon from "@lucide/svelte/icons/message-square";
  import TagIcon from "@lucide/svelte/icons/tag";

  type Props = {
    tasks: Task[];
    loading: boolean;
    showProject: boolean;
    canApprove: boolean;
    onOpen: (task: Task) => void;
    onChanged: () => void;
    onAdd?: () => void;
    page?: number;
    pageSize?: number;
    total?: number;
    onPageChange?: (page: number) => void;
    onPageSizeChange?: (pageSize: number) => void;
  };

  let {
    tasks,
    loading,
    showProject,
    canApprove,
    onOpen,
    onChanged,
    onAdd,
    page = 1,
    pageSize = 25,
    total = 0,
    onPageChange,
    onPageSizeChange,
  }: Props = $props();

  const BANNER_COLORS: Record<string, string> = {
    urgent: "var(--color-destructive)",
    high: "var(--color-warning)",
    medium: "var(--color-info)",
    low: "var(--color-success)",
  };

  const CARD =
    "relative grid p-1 content-start overflow-hidden rounded-[1.25rem] bg-(--banner) shadow-[0_1rem_2.25rem_-2.2rem_color-mix(in_oklab,var(--foreground)_38%,transparent),0_1px_0_color-mix(in_oklab,var(--foreground)_4%,transparent)] transition-[opacity] duration-[160ms] ease-[ease]";
  const DETAIL_ITEM =
    "flex min-w-0 items-center gap-[0.4rem] text-sm leading-[1.25] font-normal whitespace-nowrap text-muted-foreground [&_svg]:size-[0.95rem] [&_svg]:shrink-0 [&_svg]:text-[color-mix(in_oklab,var(--foreground)_62%,transparent)] [&_span]:truncate";

  function userInitials(name: string | null | undefined) {
    const initials = (name ?? "")
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join("");
    return initials || "OC";
  }

  function assigneeAvatar(task: Task) {
    return task.assignee_avatar_url ?? avatarUrlForUser(task.assignee_user_id);
  }
</script>

{#if loading}
  <div class="grid gap-3" aria-live="polite">
    {#each Array.from({ length: 6 }) as _, i (i)}
      <Skeleton class="h-40 w-full rounded-2xl" aria-hidden="true"></Skeleton>
    {/each}
  </div>
{:else if tasks.length === 0}
  <DataTableEmptyState
    title="No tasks yet"
    description="Add a task to get started."
    ctaLabel={onAdd ? "Add a task" : undefined}
    onCta={onAdd}
  />
{:else}
  <div class="task-cards">
    <div class="task-card-grid">
    {#each tasks as task (task.id)}
      {@const due = formatDueDate(task.due_date)}
      {@const priority = PRIORITY_META[priorityOf(task.priority)]}
      {@const state = stateBadge(task)}
      <article class={CARD} style:--banner={BANNER_COLORS[priorityOf(task.priority)]}>
        <div class="flex pb-1 items-center justify-between gap-2 px-3 text-sm font-medium text-white">
          <span class="flex min-w-0 items-center gap-[0.35rem] [&_svg]:size-[0.95rem] [&_svg]:shrink-0">
            {#if showProject && task.project_name}
              <FolderIcon aria-hidden="true" />
              <span class="truncate">{task.project_name}</span>
            {/if}
          </span>
          <span class={cn("shrink-0 font-semibold tracking-[0.04em] uppercase", !(showProject && task.project_name) && "mx-auto")}>{priority.label} priority</span>
        </div>

        <div class="grid gap-2 rounded-[1rem] bg-card px-[0.25rem] pt-[0.25rem] pb-[0.5rem]">
          <div class="grid gap-2 rounded-[0.75rem] border border-dashed border-foreground/[0.22] p-[0.5rem]">
            <h3 class="m-0 min-w-0 text-base leading-[1.25] font-normal tracking-[-0.02em]">
              <button
                type="button"
                class="m-0 cursor-pointer appearance-none border-0 bg-transparent p-0 text-start text-[inherit] [font:inherit] [overflow-wrap:anywhere] after:absolute after:inset-0 after:rounded-[inherit] after:content-[''] hover:text-primary focus-visible:rounded-[0.3rem] focus-visible:outline-2 focus-visible:outline-offset-[3px] focus-visible:outline-ring"
                onclick={() => onOpen(task)}
              >
                {task.title ?? "Untitled task"}
              </button>
            </h3>
            {#if task.description}
              <p class="m-0 line-clamp-2 text-sm leading-[1.4] text-muted-foreground">{task.description}</p>
            {/if}
            <div class="flex items-center justify-between gap-2">
              <Avatar.Root size="sm" title={task.assignee_name ?? "Unassigned"} aria-label={task.assignee_name ?? "Unassigned"}>
                {#if assigneeAvatar(task)}
                  <Avatar.Image src={assigneeAvatar(task)} alt="" />
                {/if}
                <Avatar.Fallback seed={task.assignee_user_id ?? task.assignee_name ?? "unassigned"}>
                  {userInitials(task.assignee_name)}
                </Avatar.Fallback>
              </Avatar.Root>
              {#if state}
                <Badge variant={state.badgeVariant}>{state.label}</Badge>
              {/if}
            </div>
          </div>

          <ul class="m-0 flex list-none flex-wrap items-center justify-between gap-x-4 gap-y-2 py-2 px-2">
            <li class={DETAIL_ITEM} title="Task type" aria-label={`Task type: ${task.task_type_name ?? "General"}`}>
              <TagIcon aria-hidden="true" />
              <span>{task.task_type_name ?? "General"}</span>
            </li>
            <li class={DETAIL_ITEM} title="Links" aria-label={`Links: ${task.links.length}`}>
              <LinkIcon aria-hidden="true" />
              <span>{task.links.length}</span>
            </li>
            <li class={DETAIL_ITEM} title="Comments" aria-label={`Comments: ${task.comment_count ?? 0}`}>
              <MessageSquareIcon aria-hidden="true" />
              <span>{task.comment_count ?? 0}</span>
            </li>
            <li
              class={cn(DETAIL_ITEM, "ms-auto", due.isOverdue && "text-destructive [&_svg]:text-destructive")}
              title="Due date"
              aria-label={`Due date: ${due.relative}`}
            >
              <CalendarClockIcon aria-hidden="true" />
              <span>{due.relative}</span>
            </li>
          </ul>
        </div>
      </article>
    {/each}
    </div>
  </div>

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
{/if}

<style>
  .task-cards {
    container-type: inline-size;
  }

  .task-card-grid {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 0.75rem;
  }

  @container (inline-size >= 50rem) {
    .task-card-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }

  @container (inline-size >= 70rem) {
    .task-card-grid {
      grid-template-columns: repeat(3, minmax(0, 1fr));
    }
  }

  @container (inline-size >= 100rem) {
    .task-card-grid {
      grid-template-columns: repeat(5, minmax(0, 1fr));
    }
  }
</style>
