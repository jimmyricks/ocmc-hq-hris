<script lang="ts">
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { createQuery } from "@tanstack/svelte-query";
  import { browser } from "$app/environment";
  import { toast } from "svelte-sonner";
  import { taskApi } from "$lib/task-manager/api.js";
  import { getTaskWorkflowProgress, transitionTask } from "$lib/api/workflow";
  import * as projectTasks from "$lib/api/project-tasks";
  import { useAppState } from "$lib/app-state.svelte.js";
  import {
    formatDueDate,
    initials,
    PRIORITY_META,
    priorityOf,
    stateLabel,
    statusSort,
    taskState,
    WORKFLOW_STATE_META,
    stateIcon,
    hasSubtasks,
    isApprovalTransition,
  } from "$lib/task-manager/utils.js";
  import type { Task, TaskType } from "$lib/task-manager/types.js";
  import { viewSettings } from "$lib/task-manager/view-settings.svelte.js";
  import * as DropdownMenu from "$lib/components/ui/dropdown-menu/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";

  import AlertTriangleIcon from "@lucide/svelte/icons/alert-triangle";
  import EllipsisIcon from "@lucide/svelte/icons/ellipsis";
  import ExternalLinkIcon from "@lucide/svelte/icons/external-link";
  import FileTextIcon from "@lucide/svelte/icons/file-text";

  type Props = {
    tasks: Task[];
    loading: boolean;
    taskTypes: TaskType[];
    onOpen: (task: Task) => void;
    onChanged?: () => void;
    onAdd?: () => void;
  };

  let { tasks, loading, taskTypes, onOpen, onChanged, onAdd }: Props = $props();
  const appState = useAppState();

  // A submission needs the drawer form when the task type collects pasted
  // text, or when a link-type task has no existing deliverable to reuse.
  function submissionNeedsInput(task: Task): boolean {
    const type = taskTypes.find((t) => t.id === task.task_type_id);
    const mode = type?.submission_mode ?? "link";
    if (mode === "none") return false;
    if (mode === "text") return true;
    return !task.deliverable?.deliverable_url;
  }

  async function submitForReview(task: Task) {
    const res = await projectTasks.listTaskAssignments(task.id);
    const active = (res.data ?? []).filter((a) => a.is_active !== false);
    const mine = active.find((a) => a.user_id === appState.user?.id);
    const assignment =
      mine ?? (appState.user?.is_superuser ? active[0] : undefined);
    if (!assignment) {
      throw new Error("Only the assignee can submit this task for review.");
    }
    await projectTasks.submitWork({ task_assignment_id: assignment.id });
  }

  async function approveLatestSubmission(task: Task) {
    const res = await projectTasks.listTaskSubmissions(task.id);
    const reviewable = [...(res.data ?? [])]
      .sort(
        (a, b) =>
          Date.parse(b.submitted_at ?? b.created_at ?? "") -
          Date.parse(a.submitted_at ?? a.created_at ?? ""),
      )
      .find((s) => s.status === "submitted" || s.status === "under_review");
    if (!reviewable) {
      throw new Error("There is no submitted work to review on this task yet.");
    }
    await projectTasks.approveSubmission(reviewable.id, { decision: "approved" });
  }

  type KanbanColumn = { slug: string; label: string; color?: string | null };
  type MoveTarget = { action: string; label: string };

  // Submit/approve can be applied directly — they need no extra input.
  // Revision and rejection require remarks, so those open the drawer form.
  const SUBMISSION_ACTIONS = new Set([
    "submit",
    "submit_for_review",
    "submit_for_approval",
  ]);
  const FORM_ACTIONS = new Set(["reject", "request_changes", "revise"]);

  // Every task in a project shares the workspace "task" workflow, so the
  // steps of any one task describe the board's columns.
  const stepsQuery = createQuery(() => ({
    queryKey: ["tasks", "kanban-steps", tasks[0]?.id ?? "empty"],
    queryFn: () => getTaskWorkflowProgress(tasks[0]!.id),
    enabled: browser && tasks.length > 0,
    staleTime: 5 * 60_000,
  }));

  const LEGACY_STATE_ALIASES: Record<string, string> = {
    draft: "to_do",
    draft_assigned: "to_do",
    pending: "in_progress",
    for_approval: "for_review",
    submitted: "for_review",
    needs_revision: "in_progress",
    done: "closed",
  };

  function stateSlug(task: Task): string {
    const slug = String(taskState(task))
      .toLowerCase()
      .trim()
      .replace(/\s+/g, "_");
    return LEGACY_STATE_ALIASES[slug] ?? slug;
  }

  const COLOR_VARS: Record<string, string> = {
    neutral: "var(--color-foreground)",
    primary: "var(--color-primary)",
    info: "var(--color-info)",
    warning: "var(--color-warning)",
    success: "var(--color-success)",
    error: "var(--color-destructive)",
  };

  function columnColor(column: KanbanColumn): string {
    const badgeColor = WORKFLOW_STATE_META[column.slug]?.color;
    if (badgeColor) return badgeColor;
    if (!column.color) return "var(--color-foreground)";
    return COLOR_VARS[column.color] ?? column.color;
  }

  const columns = $derived.by<KanbanColumn[]>(() => {
    const steps = stepsQuery.data?.data?.node?.steps ?? [];
    const cols: KanbanColumn[] = steps.map((step) => ({
      slug: step.slug,
      label: step.label,
      color: step.color,
    }));
    const known = new Set(cols.map((col) => col.slug));
    const extra = new Map<string, string>();
    for (const task of tasks) {
      const slug = stateSlug(task);
      if (!known.has(slug) && !extra.has(slug)) {
        extra.set(slug, stateLabel(task));
      }
    }
    const extras = [...extra.entries()]
      .map(([slug, label]) => ({ slug, label }))
      .sort((a, b) =>
        statusSort(a.slug as Parameters<typeof statusSort>[0], b.slug as Parameters<typeof statusSort>[0]),
      );
    const hidden = new Set(viewSettings.kanbanHidden);
    return [...cols, ...extras].filter((col) => !hidden.has(col.slug));
  });

  const grouped = $derived.by(() => {
    const map = new Map<string, Task[]>();
    for (const column of columns) map.set(column.slug, []);
    for (const task of tasks) {
      const slug = effectiveSlug(task);
      const list = map.get(slug) ?? [];
      list.push(task);
      map.set(slug, list);
    }
    return map;
  });

  let dragTask = $state<Task | null>(null);
  let dragActions = $state<Record<string, MoveTarget>>({});
  let dragTargets = $state<ReadonlySet<string>>(new Set());
  let dropTargetSlug = $state<string | null>(null);
  let movingTaskId = $state<string | null>(null);
  // Optimistic column placement shown right after a successful transition,
  // until the parent refetch delivers the updated task list.
  let optimisticSlugs = $state<Record<string, string>>({});
  // Valid workflow moves per task, fetched lazily when its action menu opens.
  // undefined = not fetched yet, null = fetch failed, object = slug -> move.
  let menuTargets = $state<Record<string, Record<string, MoveTarget> | null>>({});
  let menuLoading = $state<ReadonlySet<string>>(new Set());

  $effect(() => {
    void tasks;
    optimisticSlugs = {};
    menuTargets = {};
  });

  function effectiveSlug(task: Task): string {
    return optimisticSlugs[task.id] ?? stateSlug(task);
  }

  function resetDrag() {
    dragTask = null;
    dragTargets = new Set();
    dropTargetSlug = null;
  }

  function startDrag(event: DragEvent, task: Task) {
    if (movingTaskId) return;
    dragTask = task;
    dragActions = {};
    dragTargets = new Set();
    dropTargetSlug = null;
    event.dataTransfer?.setData("text/plain", task.id);
    if (event.dataTransfer) event.dataTransfer.effectAllowed = "move";
    const fromState = stateSlug(task);
    void taskApi
      .getAvailableWorkflowTransitions("task", fromState, task.id)
      .then((transitions) => {
        if (dragTask?.id !== task.id) return;
        const targets = new Set<string>();
        const actions: Record<string, MoveTarget> = {};
        for (const transition of transitions) {
          if (!transition.to_state || targets.has(transition.to_state)) continue;
          if (hasSubtasks(task) && isApprovalTransition(transition)) continue;
          targets.add(transition.to_state);
          actions[transition.to_state] = {
            action: transition.action_slug,
            label: transition.action_label || transition.action_slug,
          };
        }
        dragTargets = targets;
        dragActions = actions;
      })
      .catch(() => {});
  }

  function columnDragOver(event: DragEvent, slug: string) {
    if (!dragTask || !dragTargets.has(slug)) return;
    event.preventDefault();
    if (event.dataTransfer) event.dataTransfer.dropEffect = "move";
    dropTargetSlug = slug;
  }

  function columnDragLeave(event: DragEvent, slug: string) {
    const current = event.currentTarget as HTMLElement | null;
    if (
      dropTargetSlug === slug &&
      current &&
      !current.contains(event.relatedTarget as Node | null)
    ) {
      dropTargetSlug = null;
    }
  }

  function columnDrop(event: DragEvent, slug: string) {
    event.preventDefault();
    const task = dragTask;
    const known = dragActions[slug];
    resetDrag();
    if (!task) return;
    void moveTask(task, slug, known);
  }

  async function moveTask(
    task: Task,
    toSlug: string,
    known?: MoveTarget,
  ) {
    const fromSlug = stateSlug(task);
    if (fromSlug === toSlug || movingTaskId) return;
    movingTaskId = task.id;
    try {
      let target = known;
      if (!target) {
        const transitions = await taskApi.getAvailableWorkflowTransitions(
          "task",
          fromSlug,
          task.id,
        );
        const transition = transitions.find((t) => t.to_state === toSlug);
        if (!transition) {
          toast.error("This task can't move to that column.");
          return;
        }
        target = {
          action: transition.action_slug,
          label: transition.action_label || transition.action_slug,
        };
      }
      if (
        hasSubtasks(task) &&
        isApprovalTransition({ action_slug: target.action, to_state: toSlug })
      ) {
        return;
      }
      if (FORM_ACTIONS.has(target.action)) {
        onOpen(task);
        return;
      }
      if (SUBMISSION_ACTIONS.has(target.action)) {
        if (submissionNeedsInput(task)) {
          onOpen(task);
          return;
        }
        await submitForReview(task);
      } else if (target.action === "approve") {
        await approveLatestSubmission(task);
      } else {
        await transitionTask(task.id, target.action);
      }
      optimisticSlugs = { ...optimisticSlugs, [task.id]: toSlug };
      const { [task.id]: _stale, ...rest } = menuTargets;
      menuTargets = rest;
      toast.success(target.label || "Task moved");
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to move task");
    } finally {
      movingTaskId = null;
    }
  }

  async function loadMenuTargets(task: Task) {
    if (menuTargets[task.id] !== undefined) return;
    menuLoading = new Set(menuLoading).add(task.id);
    try {
      const transitions = await taskApi.getAvailableWorkflowTransitions(
        "task",
        stateSlug(task),
        task.id,
      );
      const targets: Record<string, MoveTarget> = {};
      for (const transition of transitions) {
        if (!transition.to_state || targets[transition.to_state]) continue;
        if (hasSubtasks(task) && isApprovalTransition(transition)) continue;
        targets[transition.to_state] = {
          action: transition.action_slug,
          label: transition.action_label || transition.action_slug,
        };
      }
      menuTargets = { ...menuTargets, [task.id]: targets };
    } catch {
      menuTargets = { ...menuTargets, [task.id]: null };
    } finally {
      const next = new Set(menuLoading);
      next.delete(task.id);
      menuLoading = next;
    }
  }

  function taskTypeName(task: Task): string {
    return (
      task.task_type_name ??
      taskTypes.find((type) => type.id === task.task_type_id)?.name ??
      ""
    );
  }

  function handleCardKeydown(event: KeyboardEvent, task: Task) {
    if (event.target !== event.currentTarget) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onOpen(task);
    }
  }
</script>

{#if loading && tasks.length === 0}
  <div class="kanban-board" aria-hidden="true">
    {#each Array.from({ length: 4 }) as _, index (index)}
      <div class="kanban-col">
        <Skeleton class="h-5 w-24"></Skeleton>
        <div class="flex flex-col gap-2">
          <Skeleton class="h-20 w-full rounded-xl"></Skeleton>
          <Skeleton class="h-20 w-full rounded-xl"></Skeleton>
        </div>
      </div>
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
  <div class="kanban-board" aria-label="Task board">
    {#each columns as column (column.slug)}
      {@const columnTasks = grouped.get(column.slug) ?? []}
      {@const ColumnIcon = stateIcon(column.slug)}
      <section
        class="kanban-col"
        class:kanban-col--drop={dropTargetSlug === column.slug}
        style:--kanban-col-color={columnColor(column)}
        aria-label="{column.label} column"
        ondragover={(event) => columnDragOver(event, column.slug)}
        ondragleave={(event) => columnDragLeave(event, column.slug)}
        ondrop={(event) => columnDrop(event, column.slug)}
      >
        <header class="flex items-center gap-2 px-1">
          {#if ColumnIcon}
            <ColumnIcon
              class="size-4 shrink-0"
              style="color: {columnColor(column)}"
              aria-hidden="true"
            />
          {:else}
            <span
              class="size-2.5 shrink-0 rounded-full"
              style:background-color={columnColor(column)}
              style:opacity={column.color && column.color !== "neutral"
                ? "1"
                : "0.4"}
              aria-hidden="true"
            ></span>
          {/if}
          <h3 class="min-w-0 flex-1 truncate text-sm font-semibold">
            {column.label}
          </h3>
          <Badge variant="muted">{columnTasks.length}</Badge>
        </header>
        <div class="kanban-col-dropzone flex flex-col gap-2">
          {#each columnTasks as task (task.id)}
            {@const priority = PRIORITY_META[priorityOf(task.priority)]}
            {@const due = formatDueDate(task.due_date)}
            {@const typeName = taskTypeName(task)}
            {@const deliverableUrl = task.deliverable?.deliverable_url}
            <!-- svelte-ignore a11y_no_noninteractive_element_to_interactive_role -->
            <article
              class="kanban-card"
              class:kanban-card--moving={movingTaskId === task.id}
              draggable={movingTaskId !== task.id}
              role="button"
              tabindex="0"
              aria-label={`Open Task Details: ${task.title}; assigned to ${task.assignee_name ?? "Unassigned"}`}
              onclick={() => onOpen(task)}
              onkeydown={(event) => handleCardKeydown(event, task)}
              ondragstart={(event) => startDrag(event, task)}
              ondragend={resetDrag}
            >
              <div class="flex items-start gap-2">
                <h4 class="min-w-0 flex-1 text-sm font-semibold leading-snug">
                  {task.title}
                </h4>
                <span
                  class="inline-flex shrink-0"
                  role="presentation"
                  onclick={(event) => event.stopPropagation()}
                >
                  <DropdownMenu.Root
                    onOpenChange={(open) => {
                      if (open) void loadMenuTargets(task);
                    }}
                  >
                    <DropdownMenu.Trigger>
                      {#snippet child({ props })}
                        <Button
                          {...props}
                          variant="ghost"
                          size="icon-xs"
                          class="-mr-1 -mt-1"
                          aria-label="Task actions"
                        >
                          <EllipsisIcon aria-hidden="true" />
                        </Button>
                      {/snippet}
                    </DropdownMenu.Trigger>
                    <DropdownMenu.Content align="end" class="w-52">
                      {#if menuLoading.has(task.id)}
                        <div class="px-2 py-1.5 text-xs text-foreground/60">
                          Loading moves…
                        </div>
                      {:else if menuTargets[task.id] !== undefined}
                        {@const targets = menuTargets[task.id] ?? {}}
                        {@const moves = columns.filter(
                          (target) =>
                            target.slug !== effectiveSlug(task) &&
                            targets[target.slug],
                        )}
                        {#each moves as target (target.slug)}
                          <DropdownMenu.Item
                            onclick={() =>
                              void moveTask(task, target.slug, targets[target.slug])}
                            disabled={movingTaskId === task.id}
                          >
                            Move to {target.label}
                          </DropdownMenu.Item>
                        {:else}
                          <div class="px-2 py-1.5 text-xs text-foreground/60">
                            No moves available
                          </div>
                        {/each}
                      {/if}
                    </DropdownMenu.Content>
                  </DropdownMenu.Root>
                </span>
              </div>
              <div class="flex flex-wrap items-center gap-1.5">
                <Badge variant={priority.badgeVariant}
                  >{priority.label}</Badge>
                {#if typeName}
                  <span class="min-w-0 truncate text-xs text-foreground/60"
                    >{typeName}</span
                  >
                {/if}
              </div>
              <div
                class="flex items-center justify-between gap-2 border-t border-border/60 pt-2"
              >
                <div class="flex min-w-0 items-center gap-1.5">
                  {#if task.assignee_name}
                    {@const assigneeAvatar = avatarUrlForUser(task.assignee_user_id)}
                    <Avatar.Root size="sm" aria-hidden="true">
                      {#if assigneeAvatar}
                        <Avatar.Image src={assigneeAvatar} alt={task.assignee_name} />
                      {/if}
                      <Avatar.Fallback seed={task.assignee_name}>{initials(task.assignee_name)}</Avatar.Fallback>
                    </Avatar.Root>
                    <span class="min-w-0 truncate text-xs text-foreground/70"
                      >{task.assignee_name}</span
                    >
                  {:else}
                    <span class="text-xs text-foreground/50">Unassigned</span>
                  {/if}
                </div>
                <div class="flex shrink-0 items-center gap-1.5">
                  {#if due?.isOverdue}
                    <span
                      class="inline-flex items-center gap-1 text-xs text-destructive"
                      title={due.absolute}
                    >
                      <AlertTriangleIcon class="size-3.5" aria-hidden="true" />
                      {due.relative}
                    </span>
                  {:else if task.due_date}
                    <span
                      class="text-xs text-foreground/60"
                      title={due.absolute}>{due.relative}</span
                    >
                  {/if}
                  {#if deliverableUrl}
                    <Button
                      variant="ghost"
                      size="icon-xs"
                      type="button"
                      class="text-destructive"
                      aria-label={`Open deliverable for ${task.title} in a new tab`}
                      onclick={(event) => {
                        event.stopPropagation();
                        window.open(
                          deliverableUrl,
                          "_blank",
                          "noopener,noreferrer",
                        );
                      }}
                    >
                      <ExternalLinkIcon class="size-3.5" aria-hidden="true" />
                    </Button>
                  {:else if task.deliverable?.has_deliverable}
                    <span
                      class="inline-flex items-center text-foreground/60"
                      title="Text Deliverable Submitted"
                    >
                      <FileTextIcon class="size-3.5" aria-hidden="true" />
                    </span>
                  {/if}
                </div>
              </div>
            </article>
          {/each}
          {#if columnTasks.length === 0}
            <div class="kanban-ghosts">
              {#each Array.from({ length: 2 }) as _, index (index)}
                <div class="kanban-card kanban-card--ghost" aria-hidden="true">
                  <div class="h-3.5 w-3/5 rounded bg-muted/60"></div>
                  <div class="h-3 w-2/5 rounded bg-muted/40"></div>
                  <div class="mt-1 flex items-center justify-between border-t border-border/60 pt-2">
                    <div class="h-3 w-1/4 rounded bg-muted/40"></div>
                    <div class="h-3 w-1/5 rounded bg-muted/40"></div>
                  </div>
                </div>
              {/each}
              <p class="kanban-empty-hint">Drop tasks here</p>
            </div>
          {/if}
        </div>
      </section>
    {/each}
  </div>
{/if}

<style>
  .kanban-board {
    display: flex;
    gap: 1rem;
    align-items: stretch;
    overflow-x: auto;
    overscroll-behavior-x: contain;
    padding-block-end: 0.5rem;
    scrollbar-width: thin;
  }

  .kanban-col {
    display: flex;
    flex: 0 0 17rem;
    flex-direction: column;
    gap: 0.5rem;
    min-width: 0;
    height: calc(100dvh - 14rem);
    min-height: 24rem;
    padding: 0.5rem;
    background-color: color-mix(
      in oklab,
      var(--kanban-col-color, var(--color-foreground)) 8%,
      transparent
    );
    border: 1px solid
      color-mix(
        in oklab,
        var(--kanban-col-color, var(--color-foreground)) 18%,
        transparent
      );
    border-radius: var(--radius-xl, 0.5rem);
  }

  .kanban-col-dropzone {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
    padding: 0.25rem;
    border-radius: var(--radius-xl, 0.5rem);
    transition: background-color 120ms ease;
    scrollbar-width: thin;
  }

  .kanban-col--drop .kanban-col-dropzone {
    background-color: color-mix(
      in oklab,
      var(--kanban-col-color, var(--color-primary)) 14%,
      transparent
    );
    outline: 2px dashed var(--kanban-col-color, var(--color-primary));
    outline-offset: -2px;
  }

  .kanban-card {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    padding: 0.75rem;
    background: var(--color-card);
    border: 1px solid var(--color-border);
    border-radius: var(--radius-xl, 0.5rem);
    cursor: grab;
    transition:
      border-color 120ms ease,
      box-shadow 120ms ease;
  }

  .kanban-card:hover {
    border-color: color-mix(in oklab, var(--color-primary) 45%, var(--color-border));
    box-shadow: 0 1px 3px rgb(0 0 0 / 0.08);
  }

  .kanban-card:active {
    cursor: grabbing;
  }

  .kanban-card--moving {
    opacity: 0.6;
  }

  .kanban-card--ghost {
    border-style: dashed;
    background: transparent;
    box-shadow: none;
    cursor: default;
  }

  .kanban-card--ghost:hover {
    border-color: var(--color-border);
    box-shadow: none;
  }

  .kanban-ghosts {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }

  .kanban-empty-hint {
    margin: 0;
    padding-block: 0.25rem;
    text-align: center;
    font-size: 0.75rem;
    color: color-mix(in oklab, var(--color-foreground) 50%, transparent);
  }

  @media (max-width: 40rem) {
    .kanban-col {
      flex-basis: 100%;
    }
  }
</style>
