<script lang="ts">
  import { Badge } from "$lib/components/ui/badge/index.js";
  import type { Task } from "$lib/task-manager/types.js";
  import TaskAssigneeAvatar from "./task-assignee-avatar.svelte";
  import TaskDueCell from "./task-due-cell.svelte";
  import TaskPriorityCell from "./task-priority-cell.svelte";
  import TaskStateCell from "./task-state-cell.svelte";

  let {
    task,
    typeName,
    onOpen,
  }: {
    task: Task;
    typeName?: string | null;
    onOpen: (task: Task) => void;
  } = $props();

  function handleOpenClick(event: MouseEvent) {
    event.stopPropagation();
    onOpen(task);
  }
</script>

<div class="task-desktop-title">
  <button
    type="button"
    class="block w-full truncate rounded-sm text-left text-sm font-medium focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
    aria-label={`Open task details for ${task.title ?? "Untitled task"}`}
    onclick={handleOpenClick}
  >
    {task.title}
  </button>
</div>

<div class="task-mobile-summary hidden items-center gap-3">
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
        aria-label={`Open task details for ${task.title ?? "Untitled task"}`}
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
