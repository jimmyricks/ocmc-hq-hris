<script lang="ts">
  import { goto } from "$app/navigation";
  import { onMount } from "svelte";
  import { getToken } from "$lib/auth";
  import TaskDetailModal from "$lib/components/task-manager/task-detail-modal.svelte";
  import CalendarCell from "./calendar-cell.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import DateTimePicker from "$lib/components/ui/date-time-picker.svelte";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Card from "$lib/components/ui/card/index.js";
  import { workspaceApi } from "$lib/workspaces/api";
  import { listWorkspaceTeams } from "$lib/api/workspaces";
  import type { PlannerActivity } from "$lib/workspaces/types";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { listAllProjects } from "$lib/api/project-tasks";
  import type { Project } from "$lib/task-manager/types.js";

  import ArrowLeftIcon from "@lucide/svelte/icons/arrow-left";
  import ArrowRightIcon from "@lucide/svelte/icons/arrow-right";
  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import FilterIcon from "@lucide/svelte/icons/filter";
  import PlusIcon from "@lucide/svelte/icons/plus";

  type CalendarCell = {
    date: Date;
    key: string;
    inMonth: boolean;
    activities: PlannerActivity[];
  };

  let projects = $state<Project[]>([]);
  let activities = $state<PlannerActivity[]>([]);
  let scheduleSummaries = $state<PlannerActivity[]>([]);
  let loading = $state(true);
  let errorMessage = $state("");
  let month = $state(
    new Date(new Date().getFullYear(), new Date().getMonth(), 1),
  );
  let selectedDate = $state(dateKey(new Date()));
  let projectFilters = $state<string[]>([]);
  let teamFilters = $state<string[]>([]);
  let workspaceFilters = $state<string[]>([]);
  let projectPopoverOpen = $state(false);
  let teamPopoverOpen = $state(false);
  let workspacePopoverOpen = $state(false);
  let view = $state<"month" | "agenda">("month");
  let detailOpen = $state(false);
  let detailTaskId = $state<string | null>(null);
  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  let activityOpen = $state(false);
  let activitySaving = $state(false);
  let composerError = $state("");
  let activityTitle = $state("");
  let activityDescription = $state("");
  let activityType = $state("plan");
  let activityAllDay = $state(false);
  let activityProjectId = $state("");
  let activityWorkspaceId = $state("");
  let activityTeamId = $state("");
  let activityResourceId = $state("");
  let activityStartsAt = $state("");
  let activityEndsAt = $state("");
  let recurrence = $state("none");
  let recurrenceUntil = $state("");
  let recurrenceInterval = $state("1");
  let loadGeneration = 0;
  let resources = $state<
    Array<{
      id: string;
      workspace_id: string;
      name: string;
      resource_type: string;
    }>
  >([]);
  let teams = $state<Array<{ id: string; name: string }>>([]);
  const canManage = $derived(
    Boolean(
      workspaceContext?.capabilities?.can_manage_active_workspace ??
        workspaceContext?.can_manage,
    ),
  );
  const canViewGlobalSchedule = $derived(
    Boolean(
      workspaceContext?.capabilities?.can_view_global_schedule &&
        !workspaceContext?.capabilities?.is_system_admin,
    ),
  );
  const canFilterWorkspace = $derived(
    Boolean(
      canViewGlobalSchedule ||
        (workspaceContext?.capabilities?.is_system_admin &&
          workspaceContext?.is_global),
    ),
  );
  const composerWorkspaceId = $derived(
    projects.find((project) => project.id === activityProjectId)
      ?.workspace_id ??
      activityWorkspaceId ??
      workspaceContext?.active_workspace_id ??
      "",
  );
  const filteredResources = $derived(
    resources.filter(
      (resource) => resource.workspace_id === composerWorkspaceId,
    ),
  );
  const selectedComposerWorkspace = $derived(
    workspaceContext?.workspaces.find(
      (workspace) => workspace.id === composerWorkspaceId,
    ),
  );
  const workspaceOptions = $derived.by(() => {
    const workspaces = (workspaceContext?.workspaces ?? []).filter(
      (workspace) =>
        workspaceContext?.capabilities?.is_system_admin
          ? workspaceContext.is_global
          : workspace.id === workspaceContext?.active_workspace_id,
    );
    for (const activity of scheduleSummaries) {
      if (
        !workspaces.some((workspace) => workspace.id === activity.workspace.id)
      ) {
        workspaces.push({
          ...activity.workspace,
          slug: activity.workspace.id,
          timezone: "UTC",
          is_active: true,
        });
      }
    }
    return workspaces.sort((a, b) => a.name.localeCompare(b.name));
  });
  const teamOptions = $derived.by(() => {
    const teams: Array<{ id: string; name: string }> = [];
    for (const activity of activities) {
      if (
        activity.team &&
        !teams.some((team) => team.id === activity.team?.id)
      ) {
        teams.push(activity.team);
      }
    }
    return teams.sort((a, b) => a.name.localeCompare(b.name));
  });

  const weekdayNames = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const monthHeading = $derived(
    new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric" }).format(
      month,
    ),
  );
  const filteredActivities = $derived(
    [...activities, ...scheduleSummaries].filter((activity) => {
      const matchesProject =
        projectFilters.length === 0 ||
        (activity.project != null &&
          projectFilters.includes(activity.project.id));
      const matchesTeam =
        teamFilters.length === 0 ||
        (activity.team != null && teamFilters.includes(activity.team.id));
      const matchesWorkspace =
        workspaceFilters.length === 0 ||
        workspaceFilters.includes(activity.workspace.id);
      return matchesProject && matchesTeam && matchesWorkspace;
    }),
  );
  const monthCells = $derived.by(() => {
    const first = new Date(month.getFullYear(), month.getMonth(), 1);
    const offset = (first.getDay() + 6) % 7;
    const start = new Date(first);
    start.setDate(first.getDate() - offset);

    return Array.from({ length: 42 }, (_, index): CalendarCell => {
      const date = new Date(start);
      date.setDate(start.getDate() + index);
      const key = dateKey(date);
      return {
        date,
        key,
        inMonth: date.getMonth() === month.getMonth(),
        activities: filteredActivities.filter((activity) =>
          activityCoversDate(activity, key),
        ),
      };
    });
  });
  const monthActivities = $derived(
    filteredActivities
      .filter((activity) =>
        activityCoversRange(
          activity,
          dateKey(new Date(month.getFullYear(), month.getMonth(), 1)),
          dateKey(new Date(month.getFullYear(), month.getMonth() + 1, 0)),
        ),
      )
      .sort((a, b) => (a.starts_at ?? "").localeCompare(b.starts_at ?? "")),
  );
  const selectedActivities = $derived(
    filteredActivities.filter((activity) =>
      activityCoversDate(activity, selectedDate),
    ),
  );
  const nextUp = $derived.by(() => {
    const start = dateKey(new Date());
    const endDate = new Date();
    endDate.setDate(endDate.getDate() + 14);
    const end = dateKey(endDate);
    return filteredActivities
      .filter((activity) => {
        const date = activity.starts_at?.slice(0, 10);
        return date && date >= start && date <= end;
      })
      .sort((a, b) => (a.starts_at ?? "").localeCompare(b.starts_at ?? ""))
      .slice(0, 5);
  });

  function dateKey(date: Date) {
    const year = date.getFullYear();
    const monthValue = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${year}-${monthValue}-${day}`;
  }

  function changeMonth(amount: number) {
    month = new Date(month.getFullYear(), month.getMonth() + amount, 1);
    selectedDate = dateKey(month);
    load();
  }

  function goToToday() {
    const today = new Date();
    month = new Date(today.getFullYear(), today.getMonth(), 1);
    selectedDate = dateKey(today);
    load();
  }

  function updateFilterValues(
    current: string[],
    value: string,
    selected: boolean,
  ) {
    const next = new Set(current);
    if (selected) next.add(value);
    else next.delete(value);
    return [...next].sort();
  }

  function setProjectFilter(projectId: string, selected: boolean) {
    projectFilters = updateFilterValues(projectFilters, projectId, selected);
  }

  function clearProjectFilters() {
    projectFilters = [];
  }

  function setTeamFilter(teamId: string, selected: boolean) {
    teamFilters = updateFilterValues(teamFilters, teamId, selected);
  }

  function clearTeamFilters() {
    teamFilters = [];
  }

  function setWorkspaceFilter(workspaceId: string, selected: boolean) {
    workspaceFilters = updateFilterValues(
      workspaceFilters,
      workspaceId,
      selected,
    );
  }

  function clearWorkspaceFilters() {
    workspaceFilters = [];
  }

  function openActivity(activity: PlannerActivity) {
    if (activity.source_type === "task") {
      detailTaskId = activity.source_id;
      detailOpen = true;
    } else if (activity.starts_at) {
      selectedDate = activity.starts_at.slice(0, 10);
    }
  }

  function localDateTimeValue(date: Date) {
    const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 16);
  }

  function finalAllDayDate() {
    if (!activityEndsAt) return "";
    const end = new Date(activityEndsAt);
    end.setDate(end.getDate() - 1);
    return dateKey(end);
  }

  function enableAllDay() {
    const start = new Date(`${activityStartsAt.slice(0, 10)}T00:00`);
    activityStartsAt = localDateTimeValue(start);
    start.setDate(start.getDate() + 1);
    activityEndsAt = localDateTimeValue(start);
    recurrence = "none";
  }

  async function openActivityComposer() {
    const context =
      workspaceContext ?? (await appState.ensureBoot())?.workspace_context;
    if (!context) {
      errorMessage = "Workspace access could not be loaded.";
      return;
    }
    activityTitle = "";
    activityDescription = "";
    activityType = "plan";
    activityAllDay = false;
    activityProjectId = "";
    activityWorkspaceId =
      context.active_workspace_id ??
      (context.is_global ? "" : (context.workspaces[0]?.id ?? ""));
    activityTeamId = "";
    activityResourceId = "";
    const starts = new Date();
    starts.setMinutes(0, 0, 0);
    starts.setHours(starts.getHours() + 1);
    const ends = new Date(starts);
    ends.setHours(ends.getHours() + 1);
    activityStartsAt = localDateTimeValue(starts);
    activityEndsAt = localDateTimeValue(ends);
    recurrence = "none";
    const until = new Date(starts);
    until.setDate(until.getDate() + 28);
    recurrenceUntil = dateKey(until);
    recurrenceInterval = "1";
    composerError = "";
    resources = await workspaceApi.getResources();
    activityOpen = true;
  }

  async function createActivity() {
    if (!activityTitle.trim() || !activityStartsAt || !activityEndsAt) return;
    const workspaceId = composerWorkspaceId;
    if (!workspaceId) {
      composerError = "Select a company workspace before creating an activity.";
      return;
    }
    if (new Date(activityEndsAt) <= new Date(activityStartsAt)) {
      composerError = "The activity end must be later than its start.";
      return;
    }

    activitySaving = true;
    composerError = "";
    try {
      const common = {
        title: activityTitle.trim(),
        description: activityDescription.trim() || undefined,
        project_id: activityProjectId || undefined,
        team_id: activityTeamId || undefined,
        workspace_id: workspaceId,
        starts_at: activityAllDay
          ? `${activityStartsAt.slice(0, 10)}T00:00:00`
          : new Date(activityStartsAt).toISOString(),
        ends_at: activityAllDay
          ? `${activityEndsAt.slice(0, 10)}T00:00:00`
          : new Date(activityEndsAt).toISOString(),
        timezone: selectedComposerWorkspace?.timezone ?? "UTC",
        resource_id: activityResourceId || undefined,
      };
      if (recurrence === "none") {
        await workspaceApi.createEvent({
          ...common,
          event_type: activityType,
          all_day: activityAllDay,
        });
      } else {
        const startWeekday = (new Date(activityStartsAt).getDay() + 6) % 7;
        await workspaceApi.createSeries({
          ...common,
          event_type: ["lesson", "recording", "event"].includes(activityType)
            ? activityType
            : "event",
          frequency: recurrence,
          interval: Number(recurrenceInterval) || 1,
          weekdays: recurrence === "weekly" ? [startWeekday] : [],
          until_date: recurrenceUntil,
        });
      }
      activityOpen = false;
      await load();
    } catch (error: any) {
      composerError = error.message || "The activity could not be saved.";
    } finally {
      activitySaving = false;
    }
  }

  function activityCoversDate(activity: PlannerActivity, key: string) {
    const start = activity.starts_at?.slice(0, 10);
    const end = activity.ends_at?.slice(0, 10);
    if (!start || !end) return false;
    const endIsMidnight = activity.ends_at?.slice(11, 19) === "00:00:00";
    const lastDateObject = new Date(`${end}T00:00:00`);
    if (endIsMidnight && end > start) {
      lastDateObject.setDate(lastDateObject.getDate() - 1);
    }
    const lastDate = dateKey(lastDateObject);
    return key >= start && key <= lastDate;
  }

  function activityCoversRange(
    activity: PlannerActivity,
    start: string,
    end: string,
  ) {
    return (
      activityCoversDate(activity, end) ||
      activityCoversDate(activity, start) ||
      Boolean(
        activity.starts_at &&
          activity.starts_at.slice(0, 10) > start &&
          activity.starts_at.slice(0, 10) < end,
      )
    );
  }

  function activityDetailLabels(activity: PlannerActivity): string[] {
    const labels = activity.summary_only
      ? [activity.workspace.name, activity.status, activity.resource_label]
      : [
          activityTypeLabel(activity.kind),
          activity.project?.name,
          ...activity.resources.map((resource) => resource.name),
        ];
    return labels.filter((label): label is string => Boolean(label));
  }

  function activitySubtitle(activity: PlannerActivity) {
    return (
      activityDetailLabels(activity).join(" · ") || activity.workspace.name
    );
  }

  function activityTypeLabel(kind: string) {
    if (kind === "non_working") return "Special non-working day";
    const label = kind.replaceAll("_", " ");
    return label.charAt(0).toUpperCase() + label.slice(1);
  }

  function dueDateLabel(iso?: string | null) {
    if (!iso) return "No due date";
    return new Intl.DateTimeFormat("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
    }).format(new Date(`${iso.slice(0, 10)}T00:00:00`));
  }

  onMount(() => {
    if (!getToken()) {
      goto("/login");
      return;
    }
    load();
  });

  $effect(() => {
    if (!activityOpen || !composerWorkspaceId) {
      teams = [];
      return;
    }
    listWorkspaceTeams(composerWorkspaceId)
      .then((rows) => (teams = rows))
      .catch(() => (teams = []));
  });

  async function load() {
    const generation = ++loadGeneration;
    loading = true;
    errorMessage = "";
    try {
      const first = new Date(month.getFullYear(), month.getMonth(), 1);
      const offset = (first.getDay() + 6) % 7;
      const rangeStart = new Date(first);
      rangeStart.setDate(first.getDate() - offset);
      const rangeEnd = new Date(rangeStart);
      rangeEnd.setDate(rangeStart.getDate() + 42);
      const [projectData, activityData, boot] = await Promise.all([
        listAllProjects(),
        workspaceApi.getPlannerActivities(
          rangeStart.toISOString(),
          rangeEnd.toISOString(),
        ),
        appState.ensureBoot(),
      ]);
      if (generation !== loadGeneration) return;
      projects = projectData;
      activities = activityData;
      const contextData = boot?.workspace_context;
      if (!contextData) throw new Error("Workspace access could not be loaded");
      if (
        contextData.capabilities?.can_view_global_schedule &&
        !contextData.capabilities.is_system_admin
      ) {
        const summaries = await workspaceApi.getScheduleSummaries(
          rangeStart.toISOString(),
          rangeEnd.toISOString(),
        );
        if (generation !== loadGeneration) return;
        scheduleSummaries = summaries.map((summary, index) => ({
          id: `summary:${summary.workspace.id}:${summary.kind}:${summary.starts_at}:${index}`,
          source_type: "schedule_summary",
          source_id: "",
          kind: summary.kind,
          title: `${activityTypeLabel(summary.kind)} · ${summary.workspace.name}`,
          starts_at: summary.starts_at,
          ends_at: summary.ends_at,
          all_day: summary.all_day,
          status: summary.status,
          workspace: summary.workspace,
          project: null,
          team: null,
          resources: [],
          summary_only: true,
          resource_label: summary.resource_label,
        }));
      } else {
        scheduleSummaries = [];
      }
    } catch (error) {
      if (generation !== loadGeneration) return;
      console.error("Failed to load planner:", error);
      errorMessage = "The planner couldn't load. Refresh to try again.";
    } finally {
      if (generation === loadGeneration) loading = false;
    }
  }
</script>

<svelte:head>
  <title>Planner · OCMC HQ</title>
  <meta
    name="description"
    content="See upcoming team work and project deadlines in one calendar."
  />
</svelte:head>

<div class="planner flex flex-col gap-6">
  <section class="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Team Planner</h1>
      <p class="mt-1 max-w-xl text-sm text-base-content/60">
        Tasks and planned activity across your teams.
      </p>
      {#if canViewGlobalSchedule}
        <p class="mt-2 max-w-xl text-xs text-base-content/60">
          Other workspaces show summaries only; their items cannot be opened
          here.
        </p>
      {/if}
    </div>
    {#if canManage}
      <div class="flex flex-wrap gap-2 self-start sm:self-auto">
        <button
          type="button"
          onclick={openActivityComposer}
          class="btn btn-primary btn-sm"
        >
          <CalendarDaysIcon class="size-4" />
          Add Activity
        </button>
        <a href="/project/all" class="btn btn-outline border-base-300 btn-sm">
          <PlusIcon class="size-4" />
          Add Task
        </a>
      </div>
    {/if}
  </section>

  <!-- Filters -->
  <div
    class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between"
  >
    <div class="flex flex-wrap items-center gap-2">
      <button
        type="button"
        class="btn btn-sm btn-primary btn-soft"
        {...{ popovertarget: "planner-project-filter-popover" } as any}
        aria-haspopup="dialog"
        aria-controls="planner-project-filter-popover"
        aria-expanded={projectPopoverOpen}
      >
        <FilterIcon class="size-4" aria-hidden="true" />
        Project
        {#if projectFilters.length > 0}
          <div class="badge badge-sm badge-error rounded-full text-white">
            {projectFilters.length}
          </div>
        {/if}
      </button>

      <div
        id="planner-project-filter-popover"
        class="planner-filter-popover rounded-box border border-base-300 bg-base-100 p-3 shadow-lg"
        style="--planner-filter-popover-max-inline-size: 20rem"
        {...{ popover: "auto" } as any}
        role="dialog"
        aria-label="Filter planner activities by project"
        ontoggle={(event) => {
          projectPopoverOpen = (event as ToggleEvent).newState === "open";
        }}
      >
        {#if projects.length === 0}
          <p class="mb-2 text-sm text-base-content/70">No projects found.</p>
        {/if}
        <form
          class="filter flex max-w-full flex-wrap content-start gap-1"
          aria-label="Filter planner activities by project"
          onsubmit={(event) => event.preventDefault()}
          onreset={(event) => {
            event.preventDefault();
            clearProjectFilters();
          }}
        >
          {#each projects as project (project.id)}
            <input
              class="btn btn-sm btn-soft"
              type="checkbox"
              name="planner-project-filter"
              value={project.id}
              aria-label={project.name}
              checked={projectFilters.includes(project.id)}
              onchange={(event) =>
                setProjectFilter(project.id, event.currentTarget.checked)}
            />
          {/each}
          <input
            class="btn btn-square btn-sm btn-soft"
            type="reset"
            value="×"
            aria-label="Clear project filters"
            disabled={projectFilters.length === 0}
          />
        </form>
      </div>

      {#if canFilterWorkspace}
        <button
          type="button"
          class="btn btn-sm btn-soft btn-primary"
          {...{ popovertarget: "planner-workspace-filter-popover" } as any}
          aria-haspopup="dialog"
          aria-controls="planner-workspace-filter-popover"
          aria-expanded={workspacePopoverOpen}
        >
          <FilterIcon class="size-4" aria-hidden="true" />
          Workspace
          {#if workspaceFilters.length > 0}
            <div class="badge badge-sm badge-error rounded-full text-white">
              {workspaceFilters.length}
            </div>
          {/if}
        </button>

        <div
          id="planner-workspace-filter-popover"
          class="planner-filter-popover rounded-box border border-base-300 bg-base-100 p-3 shadow-lg"
          style="--planner-filter-popover-max-inline-size: 20rem"
          {...{ popover: "auto" } as any}
          role="dialog"
          aria-label="Filter planner activities by workspace"
          ontoggle={(event) => {
            workspacePopoverOpen = (event as ToggleEvent).newState === "open";
          }}
        >
          {#if workspaceOptions.length === 0}
            <p class="mb-2 text-sm text-base-content/70">
              No workspaces found.
            </p>
          {/if}
          <form
            class="filter flex max-w-full flex-wrap content-start gap-1"
            aria-label="Filter planner activities by workspace"
            onsubmit={(event) => event.preventDefault()}
            onreset={(event) => {
              event.preventDefault();
              clearWorkspaceFilters();
            }}
          >
            {#each workspaceOptions as workspace (workspace.id)}
              <input
                class="btn btn-sm btn-soft"
                type="checkbox"
                name="planner-workspace-filter"
                value={workspace.id}
                aria-label={workspace.name}
                checked={workspaceFilters.includes(workspace.id)}
                onchange={(event) =>
                  setWorkspaceFilter(workspace.id, event.currentTarget.checked)}
              />
            {/each}
            <input
              class="btn btn-square btn-sm btn-soft"
              type="reset"
              value="×"
              aria-label="Clear workspace filters"
              disabled={workspaceFilters.length === 0}
            />
          </form>
        </div>
      {/if}

      <button
        type="button"
        class="btn btn-sm btn-soft btn-primary"
        {...{ popovertarget: "planner-team-filter-popover" } as any}
        aria-haspopup="dialog"
        aria-controls="planner-team-filter-popover"
        aria-expanded={teamPopoverOpen}
      >
        <FilterIcon class="size-4" aria-hidden="true" />
        Team
        {#if teamFilters.length > 0}
          <div class="badge badge-sm badge-error rounded-full text-white">
            {teamFilters.length}
          </div>
        {/if}
      </button>

      <div
        id="planner-team-filter-popover"
        class="planner-filter-popover rounded-box border border-base-300 bg-base-100 p-3 shadow-lg"
        style="--planner-filter-popover-max-inline-size: 16rem"
        {...{ popover: "auto" } as any}
        role="dialog"
        aria-label="Filter planner activities by team"
        ontoggle={(event) => {
          teamPopoverOpen = (event as ToggleEvent).newState === "open";
        }}
      >
        {#if teamOptions.length === 0}
          <p class="mb-2 text-sm text-base-content/70">No teams found.</p>
        {/if}
        <form
          class="filter flex max-w-full flex-wrap content-start gap-1"
          aria-label="Filter planner activities by team"
          onsubmit={(event) => event.preventDefault()}
          onreset={(event) => {
            event.preventDefault();
            clearTeamFilters();
          }}
        >
          {#each teamOptions as team (team.id)}
            <input
              class="btn btn-sm btn-soft"
              type="checkbox"
              name="planner-team-filter"
              value={team.id}
              aria-label={team.name}
              checked={teamFilters.includes(team.id)}
              onchange={(event) =>
                setTeamFilter(team.id, event.currentTarget.checked)}
            />
          {/each}
          <input
            class="btn btn-square btn-sm btn-soft"
            type="reset"
            value="×"
            aria-label="Clear team filters"
            disabled={teamFilters.length === 0}
          />
        </form>
      </div>
    </div>

    <Tabs.Root bind:value={view} class="w-full sm:w-auto">
      <Tabs.List class="tabs-sm grid w-full grid-cols-2 sm:flex">
        <Tabs.Trigger value="month" class="text-xs">Month</Tabs.Trigger>
        <Tabs.Trigger value="agenda" class="text-xs">Agenda</Tabs.Trigger>
      </Tabs.List>
    </Tabs.Root>
  </div>

  {#if errorMessage}
    <div
      class="rounded-xl border border-error/20 bg-error/5 px-4 py-3 text-sm text-error"
    >
      {errorMessage}
    </div>
  {/if}

  <div
    class="grid grid-cols-1 items-start gap-5 2xl:grid-cols-[minmax(0,1fr)_310px]"
  >
    <Card.Root class="min-w-0 overflow-hidden">
      <div
        class="flex items-center gap-3 border-b border-base-300/70 p-4 sm:px-5"
      >
        <!-- Month navigation -->
        <div class="join shrink-0">
          <button
            type="button"
            aria-label="Previous Month"
            onclick={() => changeMonth(-1)}
            class="btn btn-outline border-base-300 btn-sm btn-square"
          >
            <ArrowLeftIcon class="size-4" />
          </button>
          <button
            type="button"
            class="btn btn-outline border-base-300 btn-sm shrink-0"
            onclick={goToToday}
          >
            Today
          </button>
          <button
            type="button"
            aria-label="Next Month"
            onclick={() => changeMonth(1)}
            class="btn btn-outline border-base-300 btn-sm btn-square"
          >
            <ArrowRightIcon class="size-4" />
          </button>
        </div>

        <h2 class="min-w-0 truncate text-xl font-semibold tracking-tight">
          {monthHeading}
        </h2>
      </div>

      {#if view === "month"}
        <div class="calendar-wrap">
          <div class="calendar-grid weekday-row">
            {#each weekdayNames as day (day)}
              <div class="weekday-label">{day}</div>
            {/each}
          </div>
          {#if loading}
            <div class="calendar-grid loading-grid">
              {#each Array.from({ length: 42 }) as _, index (index)}
                <div class="skeleton-cell"><div class="skeleton h-4 w-5" aria-hidden="true"></div></div>
              {/each}
            </div>
          {:else}
            <div class="calendar-grid">
              {#each monthCells as cell (cell.key)}
                <CalendarCell
                  {cell}
                  selected={selectedDate === cell.key}
                  today={cell.key === dateKey(new Date())}
                  onclick={() => (selectedDate = cell.key)}
                />
              {/each}
            </div>
          {/if}
        </div>
      {:else}
        <div class="agenda-list divide-y divide-base-300/70">
          {#if loading}
            <div class="space-y-4 p-6">
              {#each Array.from({ length: 5 }) as _, i (i)}
                <div class="skeleton h-14 w-full" aria-hidden="true"></div>
              {/each}
            </div>
          {:else if monthActivities.length === 0}
            <div class="px-6 py-16 text-center">
              <CalendarDaysIcon class="mx-auto size-8 text-base-content/40" />
              <p class="mt-3 font-semibold">A clear month ahead</p>
              <p class="mt-1 text-sm text-base-content/60">
                Scheduled tasks, plans, and sessions will appear here.
              </p>
            </div>
          {:else}
            {#each monthActivities as activity (activity.id)}
              <button
                class="flex w-full items-center gap-4 px-5 py-4 text-left transition hover:bg-base-200/50"
                onclick={() => openActivity(activity)}
              >
                <span
                  class="agenda-date shrink-0 rounded-xl px-3 py-2 text-center"
                  style="--task-color: {activity.workspace.color}"
                >
                  <span
                    class="block text-xs font-semibold uppercase tracking-normal"
                    >{new Date(
                      `${activity.starts_at!.slice(0, 10)}T00:00:00`,
                    ).toLocaleDateString("en-US", { month: "short" })}</span
                  >
                  <span class="block text-lg font-semibold leading-none"
                    >{new Date(
                      `${activity.starts_at!.slice(0, 10)}T00:00:00`,
                    ).getDate()}</span
                  >
                </span>
                <span class="min-w-0 flex-1">
                  <span class="block truncate text-sm font-semibold"
                    >{activity.title}</span
                  >
                  <span class="mt-1 block truncate text-xs text-base-content/60"
                    >{activitySubtitle(activity)}</span
                  >
                </span>
                <div class="hidden items-center gap-2 sm:flex">
                  <div class="badge badge-soft badge-secondary">
                    {activity.workspace.name}
                  </div>
                </div>
              </button>
            {/each}
          {/if}
        </div>
      {/if}
    </Card.Root>

    <div class="flex min-w-0 flex-col gap-5">
      <Card.Root class="min-w-0">
        <Card.Header class="px-5 pb-3 pt-5">
          <div class="flex items-center justify-between">
            <div>
              <Card.Title class="text-base">Selected Day</Card.Title>
              <Card.Description class="text-light">
                {new Date(`${selectedDate}T00:00:00`).toLocaleDateString(
                  "en-US",
                  {
                    weekday: "long",
                    month: "long",
                    day: "numeric",
                  },
                )}
              </Card.Description>
            </div>
            <CalendarDaysIcon class="size-5 text-primary" />
          </div>
        </Card.Header>
        <Card.Content class="px-5 pb-5">
          {#if loading}
            <div class="space-y-3">
              <div class="skeleton h-12 w-full" aria-hidden="true"></div>
              <div class="skeleton h-12 w-full" aria-hidden="true"></div>
            </div>
          {:else if selectedActivities.length === 0}
            <p
              class="rounded-xl bg-base-200/60 px-4 py-5 text-center text-xs leading-relaxed text-base-content/60"
            >
              No activity is scheduled for this day.
            </p>
          {:else}
            <ul class="list w-full gap-2">
              {#each selectedActivities as activity (activity.id)}
                <li class="list-row min-w-0 p-0">
                  <button
                    type="button"
                    class="list-col-grow planner-activity-row flex min-w-0 flex-col items-start gap-2 rounded-xl p-3 text-left"
                    style="--activity-color: {activity.workspace.color}"
                    onclick={() => openActivity(activity)}
                  >
                    <span
                      class="block w-full min-w-0 truncate text-sm font-semibold"
                      title={activity.title}>{activity.title}</span
                    >
                    <span class="flex w-full min-w-0 flex-wrap gap-1.5">
                      {#each activityDetailLabels(activity) as label, index (index)}
                        <span
                          class="badge badge-sm max-w-full truncate badge-soft {index ===
                          0
                            ? 'badge-primary'
                            : 'badge-secondary'}"
                          title={label}>{label}</span
                        >
                      {/each}
                    </span>
                  </button>
                </li>
              {/each}
            </ul>
          {/if}
        </Card.Content>
      </Card.Root>

      <Card.Root class="min-w-0">
        <Card.Header class="px-5 pb-3 pt-5">
          <div class="flex items-center justify-between">
            <div>
              <Card.Title class="text-base">Coming Up</Card.Title>
              <Card.Description class="text-light"
                >Next Two Weeks</Card.Description
              >
            </div>
            <span
              class="rounded-md bg-base-200 px-2.5 py-1 text-xs font-bold text-base-content"
              >{nextUp.length}</span
            >
          </div>
        </Card.Header>
        <Card.Content class="px-5 pb-5">
          {#if loading}
            <div class="space-y-3">
              {#each Array.from({ length: 3 }) as _, i (i)}
                <div class="skeleton h-10 w-full" aria-hidden="true"></div>
              {/each}
            </div>
          {:else if nextUp.length === 0}
            <p class="text-xs leading-relaxed text-base-content/60">
              No scheduled activity in the next two weeks.
            </p>
          {:else}
            <div class="flex flex-col gap-3">
              {#each nextUp as activity (activity.id)}
                <button
                  class="flex items-start gap-3 text-left"
                  onclick={() => openActivity(activity)}
                >
                  <span
                    class="mt-1 size-2 shrink-0 rounded-full"
                    style="background: {activity.workspace.color}"
                  ></span>
                  <span class="min-w-0 flex-1">
                    <span class="block truncate text-xs font-semibold"
                      >{activity.title}</span
                    >
                    <span
                      class="mt-1 block truncate text-xs text-base-content/60"
                      >{activitySubtitle(activity)}</span
                    >
                  </span>
                  <span
                    class="shrink-0 text-xs font-medium text-base-content/60"
                    >{dueDateLabel(activity.starts_at)}</span
                  >
                </button>
              {/each}
            </div>
          {/if}
        </Card.Content>
      </Card.Root>
    </div>
  </div>
</div>

<TaskDetailModal
  bind:open={detailOpen}
  taskId={detailTaskId}
  {projects}
  formId="submit-work-planner"
/>

<Dialog.Root bind:open={activityOpen}>
  <Dialog.Content class="max-w-xl">
    <Dialog.Header>
      <Dialog.Title>Add Planned Activity</Dialog.Title>
      <Dialog.Description>
        Add an event, milestone, lesson, or recurring series.
      </Dialog.Description>
    </Dialog.Header>

    <Field.FieldGroup class="py-2">
      <Field.Field>
        <Field.Label for="planner-title">Title</Field.Label>
        <Input id="planner-title" bind:value={activityTitle} maxlength={255} />
      </Field.Field>

      <div class="grid gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="planner-type">Activity Type</Field.Label>
          <Select.Root
            type="single"
            value={activityType}
            onValueChange={(value) => {
              activityType = value ?? "plan";
              if (["holiday", "non_working"].includes(activityType)) {
                activityAllDay = true;
                enableAllDay();
              } else {
                activityAllDay = false;
              }
            }}
          >
            <Select.Trigger id="planner-type" class="w-full">
              <span>{activityTypeLabel(activityType)}</span>
            </Select.Trigger>
            <Select.Content>
              <Select.Group>
                {#each ["plan", "milestone", "event", "lesson", "recording", "holiday", "non_working"] as kind (kind)}
                  <Select.Item value={kind} label={activityTypeLabel(kind)}>
                    <span>{activityTypeLabel(kind)}</span>
                  </Select.Item>
                {/each}
              </Select.Group>
            </Select.Content>
          </Select.Root>
        </Field.Field>

        {#if !activityAllDay}
          <Field.Field>
            <Field.Label for="planner-recurrence">Repeat</Field.Label>
            <Select.Root
              type="single"
              value={recurrence}
              onValueChange={(value) => (recurrence = value ?? "none")}
            >
              <Select.Trigger id="planner-recurrence" class="w-full">
                <span class="capitalize"
                  >{recurrence === "none"
                    ? "Does not repeat"
                    : recurrence}</span
                >
              </Select.Trigger>
              <Select.Content>
                <Select.Group>
                  <Select.Item value="none" label="Does Not Repeat">
                    Does Not Repeat
                  </Select.Item>
                  <Select.Item value="daily" label="Daily">Daily</Select.Item>
                  <Select.Item value="weekly" label="Weekly">Weekly</Select.Item
                  >
                  <Select.Item value="monthly" label="Monthly"
                    >Monthly</Select.Item
                  >
                </Select.Group>
              </Select.Content>
            </Select.Root>
          </Field.Field>
        {/if}
      </div>

      {#if workspaceContext?.is_global && !activityProjectId}
        <Field.Field>
          <Field.Label for="planner-workspace">Company Workspace</Field.Label>
          <Select.Root
            type="single"
            value={activityWorkspaceId}
            onValueChange={(value) => {
              activityWorkspaceId = value ?? "";
              activityTeamId = "";
              activityResourceId = "";
            }}
          >
            <Select.Trigger id="planner-workspace" class="w-full">
              <span class="truncate">
                {workspaceContext.workspaces.find(
                  (workspace) => workspace.id === activityWorkspaceId,
                )?.name ?? "Select workspace"}
              </span>
            </Select.Trigger>
            <Select.Content>
              <Select.Group>
                {#each workspaceContext.workspaces as workspace (workspace.id)}
                  <Select.Item value={workspace.id} label={workspace.name}>
                    {workspace.name}
                  </Select.Item>
                {/each}
              </Select.Group>
            </Select.Content>
          </Select.Root>
        </Field.Field>
      {:else if selectedComposerWorkspace}
        <p
          class="rounded-lg bg-base-200/50 px-3 py-2 text-xs text-base-content/60"
        >
          Company: {selectedComposerWorkspace.name}
        </p>
      {/if}

      <Field.Field>
        <Field.Label for="planner-project">Project (optional)</Field.Label>
        <Select.Root
          type="single"
          value={activityProjectId || "none"}
          onValueChange={(value) => {
            activityProjectId = value === "none" ? "" : (value ?? "");
            activityTeamId = "";
            activityResourceId = "";
          }}
        >
          <Select.Trigger id="planner-project" class="w-full">
            <span class="truncate">
              {projects.find((project) => project.id === activityProjectId)
                ?.name ?? "No project"}
            </span>
          </Select.Trigger>
          <Select.Content>
            <Select.Group>
              <Select.Item value="none" label="No Project"
                >No Project</Select.Item
              >
              {#each projects as project (project.id)}
                <Select.Item value={project.id} label={project.name ?? ""}>
                  {project.name}
                </Select.Item>
              {/each}
            </Select.Group>
          </Select.Content>
        </Select.Root>
      </Field.Field>

      {#if teams.length > 0}
        <Field.Field>
          <Field.Label for="planner-team">Team (optional)</Field.Label>
          <Select.Root
            type="single"
            value={activityTeamId || "none"}
            onValueChange={(value) =>
              (activityTeamId = value === "none" ? "" : (value ?? ""))}
          >
            <Select.Trigger id="planner-team" class="w-full">
              <span
                >{teams.find((team) => team.id === activityTeamId)?.name ??
                  "No team"}</span
              >
            </Select.Trigger>
            <Select.Content>
              <Select.Group>
                <Select.Item value="none" label="No Team">No Team</Select.Item>
                {#each teams as team (team.id)}
                  <Select.Item value={team.id} label={team.name}>
                    {team.name}
                  </Select.Item>
                {/each}
              </Select.Group>
            </Select.Content>
          </Select.Root>
        </Field.Field>
      {/if}

      {#if activityAllDay}
        <div class="grid gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="planner-start-date">Date</Field.Label>
            <DatePicker
              id="planner-start-date"
              label="Date"
              value={activityStartsAt.slice(0, 10)}
              onValueChange={(date) => {
                if (!date) {
                  activityStartsAt = "";
                  activityEndsAt = "";
                  return;
                }
                activityStartsAt = `${date}T00:00`;
                const endDate = new Date(`${date}T00:00`);
                endDate.setDate(endDate.getDate() + 1);
                activityEndsAt = localDateTimeValue(endDate);
              }}
            />
          </Field.Field>
          <Field.Field>
            <Field.Label for="planner-end-date">Through</Field.Label>
            <DatePicker
              id="planner-end-date"
              label="Through Date"
              value={finalAllDayDate()}
              onValueChange={(date) => {
                if (!date) {
                  activityEndsAt = "";
                  return;
                }
                const endDate = new Date(`${date}T00:00`);
                endDate.setDate(endDate.getDate() + 1);
                activityEndsAt = localDateTimeValue(endDate);
              }}
            />
          </Field.Field>
        </div>
      {:else}
        <div class="grid gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="planner-start-date">Starts</Field.Label>
            <DateTimePicker
              id="planner-start"
              label="Starts"
              value={activityStartsAt}
              onValueChange={(value) => (activityStartsAt = value)}
            />
          </Field.Field>
          <Field.Field>
            <Field.Label for="planner-end-date">Ends</Field.Label>
            <DateTimePicker
              id="planner-end"
              label="Ends"
              value={activityEndsAt}
              onValueChange={(value) => (activityEndsAt = value)}
            />
          </Field.Field>
        </div>
      {/if}

      <label class="flex items-center gap-3 text-sm">
        <input
          class="checkbox checkbox-sm"
          type="checkbox"
          bind:checked={activityAllDay}
          onchange={() => {
            if (activityAllDay) enableAllDay();
          }}
        />
        All-day Date
      </label>

      {#if recurrence !== "none" && !activityAllDay}
        <div class="grid gap-4 sm:grid-cols-2">
          <Field.Field>
            <Field.Label for="planner-interval">Repeat Every</Field.Label>
            <Input
              id="planner-interval"
              type="number"
              min="1"
              max="52"
              bind:value={recurrenceInterval}
            />
          </Field.Field>
          <Field.Field>
            <Field.Label for="planner-until">Repeat Through</Field.Label>
            <DatePicker
              id="planner-until"
              label="Repeat Through"
              value={recurrenceUntil}
              onValueChange={(value) => (recurrenceUntil = value)}
            />
          </Field.Field>
        </div>
      {/if}

      <Field.Field>
        <Field.Label for="planner-resource"
          >Reserve Resource (Optional)</Field.Label
        >
        <Select.Root
          type="single"
          value={activityResourceId || "none"}
          onValueChange={(value) =>
            (activityResourceId = value === "none" ? "" : (value ?? ""))}
        >
          <Select.Trigger id="planner-resource" class="w-full">
            <span class="truncate">
              {filteredResources.find(
                (resource) => resource.id === activityResourceId,
              )?.name ?? "No resource"}
            </span>
          </Select.Trigger>
          <Select.Content>
            <Select.Group>
              <Select.Item value="none" label="No Resource"
                >No Resource</Select.Item
              >
              {#each filteredResources as resource (resource.id)}
                <Select.Item value={resource.id} label={resource.name}>
                  {resource.name} · {resource.resource_type}
                </Select.Item>
              {/each}
            </Select.Group>
          </Select.Content>
        </Select.Root>
      </Field.Field>

      <Field.Field>
        <Field.Label for="planner-description"
          >Description (optional)</Field.Label
        >
        <Input id="planner-description" bind:value={activityDescription} />
      </Field.Field>
    </Field.FieldGroup>

    {#if composerError}
      <p
        class="rounded-lg border border-error/20 bg-error/5 px-3 py-2 text-sm text-error"
      >
        {composerError}
      </p>
    {/if}

    <Dialog.Footer>
      <button
        type="button"
        onclick={() => (activityOpen = false)}
        class="btn btn-outline border-base-300 btn-sm"
      >
        Cancel
      </button>
      <button
        type="button"
        disabled={activitySaving || !canManage}
        onclick={createActivity}
        class="btn btn-primary btn-sm"
      >
        {activitySaving ? "Saving…" : "Create activity"}
      </button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<style>
  .planner-filter-popover {
    inline-size: fit-content;
    min-inline-size: min(12rem, calc(100vw - 2rem));
    max-inline-size: min(
      var(--planner-filter-popover-max-inline-size, 20rem),
      calc(100vw - 2rem)
    );
    max-height: min(70dvh, 30rem);
    overflow: auto;
  }

  .planner-activity-row {
    border: 1px solid var(--color-base-300);
    background-color: color-mix(
      in oklab,
      var(--activity-color) 10%,
      var(--color-base-100)
    );
  }

  .planner-activity-row:hover {
    border-color: var(--activity-color);
  }

  @supports (position-area: block-end) {
    .planner-filter-popover {
      inset: auto;
      margin: 0;
      position-area: block-end span-inline-end;
      position-try-fallbacks:
        flip-block,
        flip-inline,
        flip-block flip-inline;
    }
  }

  @supports not (position-area: block-end) {
    .planner-filter-popover {
      position: fixed;
      inset: auto 1rem 1rem;
      margin: 0 auto;
    }
  }

  .planner {
    animation: arrive 420ms cubic-bezier(0.2, 0.75, 0.25, 1) both;
  }

  .calendar-wrap {
    overflow-x: auto;
  }

  .calendar-grid {
    display: grid;
    min-width: 660px;
    grid-template-columns: repeat(7, minmax(0, 1fr));
  }

  .weekday-row {
    border-bottom: 1px solid var(--color-base-300);
    background: var(--color-base-200);
  }

  .weekday-label {
    padding: 0.7rem 0.75rem;
    color: color-mix(in oklab, var(--color-base-content) 62%, transparent);
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: normal;
    text-transform: uppercase;
  }

  .skeleton-cell {
    display: flex;
    min-height: 7.2rem;
    align-items: flex-start;
    justify-content: flex-end;
    padding: 0.8rem;
    border-right: 1px solid var(--color-base-300);
    border-bottom: 1px solid var(--color-base-300);
    background: var(--color-base-100);
  }

  .skeleton-cell:nth-child(7n) {
    border-right: 0;
  }

  .agenda-date {
    min-width: 3.2rem;
    background: color-mix(
      in oklab,
      var(--task-color) 10%,
      var(--color-base-100)
    );
    color: var(--color-base-content);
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

  @media (max-width: 639px) {
    .calendar-grid {
      min-width: 0;
    }

    .weekday-label {
      padding-inline: 0.25rem;
      text-align: center;
    }

    .skeleton-cell {
      min-height: 4.65rem;
      padding: 0.28rem;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .planner {
      animation: none;
    }
  }
</style>
