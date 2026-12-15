<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Progress } from "$lib/components/ui/progress/index.js";
  import { onMount } from "svelte";
  import { browser } from "$app/environment";
  import { goto } from "$app/navigation";
  import { attendanceApi } from "$lib/attendance/api";
  import {
    formatAttendanceDateTime,
  } from "$lib/attendance/format";
  import type { AttendanceRecord } from "$lib/attendance/types";
  import { getToken, getUser, isProjectManager } from "$lib/auth";
  import { toast } from "svelte-sonner";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import TaskDetailModal from "$lib/components/task-manager/task-detail-modal.svelte";
  import OnboardingCard from "$lib/components/onboarding-card.svelte";
  import { listAllProjects, listMyTasks, listTasks } from "$lib/api/project-tasks";
  import type { Project, Task } from "$lib/task-manager/types.js";
  import {
    formatDueDate,
    PRIORITY_META,
    priorityOf,
    stateBadge,
    taskState,
  } from "$lib/task-manager/utils.js";

  import ArrowUpRightIcon from "@lucide/svelte/icons/arrow-up-right";
  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import CheckCircle2Icon from "@lucide/svelte/icons/check-circle-2";
  import ChevronRightIcon from "@lucide/svelte/icons/chevron-right";
  import ClipboardCheckIcon from "@lucide/svelte/icons/clipboard-check";
  import LogInIcon from "@lucide/svelte/icons/log-in";
  import LogOutIcon from "@lucide/svelte/icons/log-out";
  import TriangleAlertIcon from "@lucide/svelte/icons/triangle-alert";

  let projects = $state<Project[]>([]);
  let tasks = $state<Task[]>([]);
  let myTaskIds = $state<string[]>([]);
  let loading = $state(true);
  let currentUser = $state(getUser());
  let detailOpen = $state(false);
  let detailTaskId = $state<string | null>(null);
  let loadError = $state("");
  let attendanceRecords = $state<AttendanceRecord[]>([]);
  let attendanceLoading = $state(true);
  let attendanceSaving = $state(false);
  let timeDialogOpen = $state(false);
  let now = $state(new Date());
  const appState = useAppState();
  const regularAttendance = $derived(
    attendanceRecords.find((record) => record.kind === "regular"),
  );
  const openAttendanceRecord = $derived(
    attendanceRecords.find((record) => record.status === "open"),
  );
  const clockedIn = $derived(openAttendanceRecord?.kind === "regular");
  const dayComplete = $derived(
    Boolean(regularAttendance?.ended_at) && !clockedIn,
  );
  const punchDirection = $derived<"time-in" | "time-out" | null>(
    clockedIn ? "time-out" : regularAttendance ? null : "time-in",
  );

  let isPM = $derived(isProjectManager(currentUser));
  let assignedTaskIds = $derived(new Set(myTaskIds));
  let myTasks = $derived(
    tasks.filter((task) => {
      const state = taskState(task);
      return (
        assignedTaskIds.has(task.id) &&
        ["to_do", "in_progress", "for_review"].includes(state)
      );
    }),
  );
  let reviewTasks = $derived(
    tasks.filter((task) => taskState(task) === "for_review"),
  );
  let activeProjects = $derived(
    projects.filter((project) => project.status !== "closed"),
  );

  type AttentionItem = {
    task: Task;
    reason: "review" | "overdue" | "due_soon" | "open";
  };

  let attentionItems = $derived.by((): AttentionItem[] => {
    const items = new Map<string, AttentionItem>();
    if (isPM) {
      for (const task of reviewTasks) {
        items.set(task.id, { task, reason: "review" });
      }
    }
    const urgency = (task: Task) => {
      const due = task.due_date ? new Date(task.due_date).getTime() : Infinity;
      return due;
    };
    const sortedMine = [...myTasks].sort(
      (a, b) => urgency(a) - urgency(b),
    );
    for (const task of sortedMine) {
      if (items.has(task.id)) continue;
      const due = formatDueDate(task.due_date);
      items.set(task.id, {
        task,
        reason: due.isOverdue ? "overdue" : task.due_date ? "due_soon" : "open",
      });
    }
    return [...items.values()].slice(0, 8);
  });

  let projectsWithProgress = $derived(
    activeProjects.slice(0, 6).map((project) => {
      const projectTasks = tasks.filter(
        (task) => task.project_id === project.id,
      );
      const completed = projectTasks.filter((task) =>
        ["approved", "closed"].includes(taskState(task)),
      ).length;
      return {
        project,
        total: projectTasks.length,
        progress: projectTasks.length
          ? Math.round((completed / projectTasks.length) * 100)
          : 0,
      };
    }),
  );

  let dateLabel = $derived(
    new Intl.DateTimeFormat("en-US", {
      weekday: "long",
      month: "long",
      day: "numeric",
    }).format(new Date()),
  );
  let timeLabel = $derived(
    new Intl.DateTimeFormat("en-US", {
      hour: "numeric",
      minute: "2-digit",
    }).format(now),
  );
  const REASON_META: Record<AttentionItem["reason"], { label: string; className: string }> = {
    review: { label: "Needs review", className: "text-warning" },
    overdue: { label: "Overdue", className: "text-destructive" },
    due_soon: { label: "Due soon", className: "text-foreground/60" },
    open: { label: "Open", className: "text-foreground/60" },
  };

  function projectName(id: string | null | undefined) {
    return (
      projects.find((project) => project.id === id)?.name ??
      "Unassigned project"
    );
  }

  function openTask(task: Task) {
    detailTaskId = task.id;
    detailOpen = true;
  }

  async function loadAttendance() {
    attendanceLoading = true;
    try {
      attendanceRecords = (await attendanceApi.getToday()).records;
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "DTR could not load.",
      );
    } finally {
      attendanceLoading = false;
    }
  }

  async function punchAttendance(direction: "time-in" | "time-out") {
    if (attendanceSaving) return false;
    attendanceSaving = true;
    try {
      await attendanceApi.punch(direction);
      toast.success(
        direction === "time-in"
          ? "Time-in recorded."
          : "Time-out recorded and sent to HR.",
      );
      await loadAttendance();
      return true;
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "DTR could not be saved.",
      );
      return false;
    } finally {
      attendanceSaving = false;
    }
  }

  async function confirmPunch() {
    if (!punchDirection) return;
    const ok = await punchAttendance(punchDirection);
    if (ok) timeDialogOpen = false;
  }

  onMount(() => {
    void loadAttendance();
    return subscribeEntityInvalidation(
      (entity) =>
        entity.startsWith("task") ||
        entity === "project" ||
        entity === "oc_comment" ||
        entity.startsWith("attendance"),
      () => {
        void load(true);
        void loadAttendance();
      },
      600,
    );
  });

  $effect(() => {
    if (!timeDialogOpen) return;
    now = new Date();
    const interval = setInterval(() => (now = new Date()), 1000);
    return () => clearInterval(interval);
  });

  $effect(() => {
    if (!browser) return;
    if (!getToken()) {
      goto("/login");
      return;
    }
    const user = getUser();
    currentUser = user;
    if (user && !user.is_superuser && user.roles.length === 0) {
      return;
    }
    load();
  });

  async function load(silent = false) {
    if (!silent) loading = true;
    loadError = "";
    try {
      await appState.ensureBoot();
      const user = getUser();
      const canReadProjects = appState.can("project", "can_read");
      const canReadTasks = appState.can("task", "can_read");
      const [projectData, taskData, myTaskIdList] = await Promise.all([
        canReadProjects ? listAllProjects() : Promise.resolve([] as Project[]),
        canReadTasks
          ? listTasks({ page_size: 100 }).then((res) => res.data)
          : Promise.resolve([] as Task[]),
        user && canReadTasks
          ? listMyTasks({ status: "all", page_size: 100 })
              .then((res) => res.data.map((task) => task.id))
              .catch(() => [] as string[])
          : Promise.resolve([] as string[]),
      ]);
      projects = projectData;
      tasks = taskData;
      myTaskIds = myTaskIdList;
    } catch (error) {
      console.error("Failed to load dashboard:", error);
      loadError = "We couldn't load your operations data. Please try again.";
    } finally {
      loading = false;
    }
  }
</script>

<svelte:head>
  <title>Overview · OCMC HQ</title>
  <meta
    name="description"
    content="Your operations hub: tasks, projects, approvals and payroll at a glance."
  />
</svelte:head>

<div class="dashboard flex flex-col gap-6 sm:gap-8">
  <PageHeader>
    {#snippet title()}
      Queue for this week<span class="greeting-mark">.</span>
    {/snippet}
    {#snippet above()}
      <p class="text-sm font-medium tracking-normal text-foreground/60">
        {dateLabel}
      </p>
    {/snippet}
    {#if punchDirection}
      <Button
        variant={clockedIn ? "secondary" : "default"}
        size="sm"
        disabled={attendanceSaving || attendanceLoading || dayComplete}
        onclick={() => (timeDialogOpen = true)}
      >
        {#if clockedIn}
          <LogOutIcon data-icon="inline-start" />
          Time Out
        {:else}
          <LogInIcon data-icon="inline-start" />
          Time In
        {/if}
      </Button>
    {:else if dayComplete}
      <Badge variant="secondary">
        <CheckCircle2Icon />
        Timed out for today
      </Badge>
    {/if}
  </PageHeader>

  {#if loadError}
    <Alert.Root variant="destructive">
      {loadError}
    </Alert.Root>
  {/if}

  <OnboardingCard />

  <div class="flex min-w-0 flex-col gap-5">
      <Card.Root role="region" class="py-0">
        <Card.Header
          class="flex p-5 flex-row items-center justify-between gap-3 px-5 py-4 sm:px-6"
        >
          <div class="flex items-center gap-2">
            <Card.Title>Needs attention</Card.Title>
            {#if !loading && attentionItems.length > 0}
              <Badge variant="secondary">{attentionItems.length}</Badge>
            {/if}
          </div>
          <Button variant="secondary" size="sm" href="/project/all">
            All Tasks
            <ArrowUpRightIcon data-icon="inline-end" />
          </Button>
        </Card.Header>
        <Card.Content class="p-0">
          {#if loading}
            <div class="flex flex-col gap-2 p-5 sm:px-6">
              {#each Array.from({ length: 4 }) as _, i (i)}
                <Skeleton class="h-14 w-full" aria-hidden="true"></Skeleton>
              {/each}
            </div>
          {:else if attentionItems.length === 0}
            <Empty.Root class="border-0 px-6 py-14">
              <Empty.Header>
                <Empty.Media variant="icon">
                  <CheckCircle2Icon aria-hidden="true" />
                </Empty.Media>
                <Empty.Title>You're all clear</Empty.Title>
                <Empty.Description>
                  Tasks needing your attention will appear here.
                </Empty.Description>
              </Empty.Header>
            </Empty.Root>
          {:else}
            <Item.Group class="gap-0 divide-y divide-border/70">
              {#each attentionItems as item (item.task.id)}
                {@const task = item.task}
                {@const badge = stateBadge({
                  workflow_state: task.workflow_state,
                  status: task.status,
                })}
                {@const due = formatDueDate(task.due_date)}
                {@const reason = REASON_META[item.reason]}
                <Item.Root
                  role="listitem"
                  class="w-full rounded-none px-5 py-4 text-left hover:bg-muted/60 sm:px-6"
                >
                  {#snippet child({ props })}
                    <button type="button" {...props} onclick={() => openTask(task)}>
                      <Item.Media class="self-start pt-1.5">
                        <span
                          class="priority-mark"
                          style="--priority: {PRIORITY_META[priorityOf(task.priority)]?.color ??
                            'var(--color-foreground)'}"
                          aria-label="{task.priority} priority"
                        ></span>
                      </Item.Media>
                      <Item.Content class="min-w-0">
                        <Item.Title class="w-full truncate">
                          {task.title}
                        </Item.Title>
                        <Item.Description class="truncate">
                          {projectName(task.project_id)}
                        </Item.Description>
                      </Item.Content>
                      <Item.Actions class="ml-auto hidden shrink-0 flex-col items-end gap-1 sm:flex">
                        <span class="flex items-center gap-1.5">
                          {#if item.reason === "review"}
                            <ClipboardCheckIcon class="size-3.5 {reason.className}" aria-hidden="true" />
                          {:else if item.reason === "overdue"}
                            <TriangleAlertIcon class="size-3.5 {reason.className}" aria-hidden="true" />
                          {:else}
                            <CalendarDaysIcon class="size-3.5 {reason.className}" aria-hidden="true" />
                          {/if}
                          <span class="text-xs font-medium {reason.className}">
                            {reason.label}
                          </span>
                        </span>
                        <span
                          class="text-xs font-medium {due.isOverdue
                            ? 'text-destructive'
                            : 'text-foreground/60'}"
                        >
                          {due.relative}
                        </span>
                        <Badge variant={badge.badgeVariant}>
                          {badge.label}
                        </Badge>
                      </Item.Actions>
                      <Item.Actions class="shrink-0">
                        <ChevronRightIcon
                          class="size-4 text-foreground/40"
                          aria-hidden="true"
                        />
                      </Item.Actions>
                    </button>
                  {/snippet}
                </Item.Root>
              {/each}
            </Item.Group>
          {/if}
        </Card.Content>
      </Card.Root>

      <Card.Root role="region" class="py-0">
        <Card.Header
          class="flex p-5 flex-row items-center justify-between gap-3 px-5 py-4 sm:px-6"
        >
          <Card.Title>Projects</Card.Title>
          <Button variant="secondary" size="sm" href="/project/all">
            Browse Projects
            <ArrowUpRightIcon data-icon="inline-end" />
          </Button>
        </Card.Header>
        <Card.Content class="px-5 pb-5">
          {#if loading}
            <div class="grid gap-3 sm:grid-cols-2">
              {#each Array.from({ length: 4 }) as _, i (i)}
                <Skeleton class="h-20 w-full rounded-xl" aria-hidden="true"></Skeleton>
              {/each}
            </div>
          {:else if projectsWithProgress.length === 0}
            <Empty.Root class="border">
              <Empty.Header>
                <Empty.Title>No active projects yet</Empty.Title>
              </Empty.Header>
            </Empty.Root>
          {:else}
            <Item.Group class="gap-3 sm:grid sm:grid-cols-2 xl:grid-cols-3 sm:gap-3">
              {#each projectsWithProgress as entry (entry.project.id)}
                {@const project = entry.project}
                <Item.Root
                  variant="outline"
                  role="listitem"
                  class="h-full rounded-xl px-4 py-3.5 transition hover:border-primary/40"
                >
                  {#snippet child({ props })}
                    <a href="/project/{project.id}" {...props} class="h-full">
                      <Item.Media class="self-start pt-1">
                        <span
                          class="size-2.5 rounded-full"
                          style="background-color: {project.color ||
                            'var(--color-foreground)'}"
                        ></span>
                      </Item.Media>
                      <Item.Content class="min-w-0 gap-1.5">
                        <Item.Title class="w-full truncate">
                          {project.name}
                        </Item.Title>
                        <Item.Description>
                          {entry.total} {entry.total === 1 ? "task" : "tasks"}
                        </Item.Description>
                        <div class="mt-1 flex items-center gap-2">
                          <Progress value={entry.progress} class="h-1.5 flex-1" />
                          <span class="text-xs font-semibold tabular-nums">
                            {entry.progress}%
                          </span>
                        </div>
                      </Item.Content>
                    </a>
                  {/snippet}
                </Item.Root>
              {/each}
            </Item.Group>
          {/if}
        </Card.Content>
      </Card.Root>
  </div>
</div>

<Dialog.Root bind:open={timeDialogOpen}>
  <Dialog.Content class="sm:max-w-sm">
    <Dialog.Header>
      <Dialog.Title>
        {punchDirection === "time-out" ? "Time out" : "Time in"}
      </Dialog.Title>
      <Dialog.Description>
        {dateLabel} · {timeLabel}
      </Dialog.Description>
    </Dialog.Header>
    <div class="flex flex-col items-center gap-1 py-2 text-center">
      <span class="text-4xl font-bold tabular-nums tracking-tight">{timeLabel}</span>
      <span class="text-sm text-foreground/60">{dateLabel}</span>
      {#if regularAttendance}
        <span class="mt-2 text-sm text-foreground/60">
          Time-in was recorded at
          {formatAttendanceDateTime(
            regularAttendance.started_at,
            regularAttendance.timezone,
          )}
        </span>
      {/if}
    </div>
    <Dialog.Footer>
      <Button
        variant="outline"
        disabled={attendanceSaving}
        onclick={() => (timeDialogOpen = false)}
      >
        Cancel
      </Button>
      <Button onclick={confirmPunch} disabled={attendanceSaving || !punchDirection}>
        {#if attendanceSaving}
          <span
            class="inline-block size-4 animate-spin rounded-full border-2 border-current border-t-transparent"
            aria-hidden="true"
          ></span>
        {/if}
        {punchDirection === "time-out" ? "Confirm time out" : "Confirm time in"}
      </Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<TaskDetailModal
  bind:open={detailOpen}
  taskId={detailTaskId}
  {projects}
  formId="submit-work-dashboard"
/>

<style>
  .dashboard {
    animation: arrive 420ms cubic-bezier(0.2, 0.75, 0.25, 1) both;
  }

  .greeting-mark {
    color: var(--color-primary);
  }

  .priority-mark {
    width: 3px;
    height: 2.2rem;
    flex: 0 0 3px;
    border-radius: 99px;
    background: var(--priority);
  }

  @keyframes arrive {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .dashboard {
      animation: none;
    }
  }
</style>
