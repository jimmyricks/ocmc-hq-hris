<script lang="ts">
  import ChevronRightIcon from "@lucide/svelte/icons/chevron-right";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import type { Task } from "$lib/task-manager/types.js";
  import { cn } from "$lib/utils.js";
  import TaskAssigneeAvatar from "./task-assignee-avatar.svelte";
  import TaskDueCell from "./task-due-cell.svelte";
  import TaskPriorityCell from "./task-priority-cell.svelte";
  import TaskStateCell from "./task-state-cell.svelte";

  let {
    task,
    typeName,
    depth = 0,
    expandable = false,
    expanded = false,
    onToggleExpand,
    onOpen,
  }: {
    task: Task;
    typeName?: string | null;
    depth?: number;
    expandable?: boolean;
    expanded?: boolean;
    onToggleExpand?: () => void;
    onOpen: (task: Task) => void;
  } = $props();

  const taskTitle = $derived(task.title ?? "Untitled task");
  const indent = $derived(depth ? `${depth * 1.5}rem` : undefined);
  const mobileIndent = $derived(depth ? `${depth * 1}rem` : undefined);

  function handleOpenClick(event: MouseEvent) {
    event.stopPropagation();
    onOpen(task);
  }

  function handleToggleClick(event: MouseEvent) {
    event.stopPropagation();
    onToggleExpand?.();
  }
</script>

{#snippet expander()}
  {#if expandable}
    <Button
      type="button"
      variant="ghost"
      size="icon-sm"
      class="-ml-1 shrink-0"
      aria-expanded={expanded}
      aria-label={`${expanded ? "Collapse" : "Expand"} subtasks for ${taskTitle}`}
      onclick={handleToggleClick}
    >
      <ChevronRightIcon
        class={cn("size-4 transition-transform", expanded && "rotate-90")}
        aria-hidden="true"
      />
    </Button>
  {/if}
{/snippet}

<div class="task-desktop-title">
  <div
    class="flex min-w-0 items-center gap-1"
    style:padding-inline-start={indent}
  >
    {@render expander()}
    <button
      type="button"
      class="min-w-0 flex-1 truncate rounded-sm text-left text-sm font-medium focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      aria-label={`Open task details for ${taskTitle}`}
      onclick={handleOpenClick}
    >
      {task.title}
    </button>
  </div>
</div>

<div
  class="task-mobile-summary hidden items-center gap-3"
  style:padding-inline-start={mobileIndent}
>
  {@render expander()}
  {#if task.assignee_name}
    <TaskAssigneeAvatar name={task.assignee_name} userId={task.assignee_user_id} />
  {/if}
  <div class="flex min-w-0 flex-1 flex-col gap-2 text-sm">
    <div class="flex min-w-0 items-center gap-2">
      {#if typeName}
        <Badge variant="muted" class="max-w-28 truncate">{typeName}</Badge>
      {/if}
      <button
        type="button"
        class="task-mobile-title min-w-0 flex-1 truncate rounded-sm text-left font-medium focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        aria-label={`Open task details for ${taskTitle}`}
        onclick={handleOpenClick}
      >
        {task.title}
      </button>
      <TaskDueCell
        dueDate={task.due_date}
        emptyLabel="No due date"
        class="shrink-0 text-right"
      />
    </div>
    <div class="task-mobile-secondary flex flex-wrap items-center gap-2">
      <TaskPriorityCell priority={task.priority} />
      <TaskStateCell
        workflowState={task.workflow_state}
        status={task.status}
      />
    </div>
  </div>
</div>
