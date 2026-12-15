<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { goto } from "$app/navigation";
  import { onMount } from "svelte";
  import { getToken } from "$lib/auth";
  import TaskDetailModal from "$lib/components/task-manager/task-detail-modal.svelte";
  import MonthCalendar from "./month-calendar.svelte";
  import ResourceWeekView from "./resource-week-view.svelte";
  import AgendaView from "./agenda-view.svelte";
  import ActivityComposerModal from "./activity-composer-modal.svelte";
  import FilterPopover from "$lib/components/filter-popover.svelte";
  import { workspaceApi } from "$lib/workspaces/api";
  import { lookupUsers } from "$lib/api/users";
  import type { PlannerActivity } from "$lib/workspaces/types";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { listAllProjects } from "$lib/api/project-tasks";
  import type { Project } from "$lib/task-manager/types.js";
  import {
    activityCoversDate,
    activityStartKey,
    activityTime,
    addDaysToKey,
    dateKey,
    parsePlannerDate,
    startOfWeekKey,
  } from "./planner-date-utils.js";

  let projects = $state<Project[]>([]);
  let activities = $state<PlannerActivity[]>([]);
  let loading = $state(true);
  let errorMessage = $state("");
  let month = $state(
    new Date(new Date().getFullYear(), new Date().getMonth(), 1),
  );
  let selectedDate = $state(dateKey(new Date()));
  let projectFilters = $state<string[]>([]);
  let teamFilters = $state<string[]>([]);
  let workspaceFilters = $state<string[]>([]);
  let view = $state<"month" | "day" | "agenda">("month");

  let detailOpen = $state(false);
  let detailTaskId = $state<string | null>(null);
  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  let activityOpen = $state(false);
  let loadGeneration = 0;
  let directoryUsers = $state<
    Array<{ id: string; username: string; full_name: string }>
  >([]);
  let insightPanelsOpen = $state(true);
  const canManage = $derived(
    Boolean(
      workspaceContext?.capabilities?.can_manage_active_workspace ??
        workspaceContext?.can_manage,
    ),
  );
  const canFilterWorkspace = $derived(
    Boolean(workspaceContext?.workspaces.length),
  );
  const workspaceOptions = $derived.by(() => {
    const workspaces = [...(workspaceContext?.workspaces ?? [])];
    for (const activity of activities) {
      if (
        activity.workspace.id === "no-department" &&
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

  const projectFilterOptions = $derived(
    projects.map((project) => ({ value: project.id, label: project.name ?? project.id })),
  );
  const workspaceFilterOptions = $derived(
    workspaceOptions.map((workspace) => ({
      value: workspace.id,
      label: workspace.name,
    })),
  );
  const teamFilterOptions = $derived(
    teamOptions.map((team) => ({ value: team.id, label: team.name })),
  );

  const monthHeading = $derived(
    new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric" }).format(
      month,
    ),
  );
  const filteredActivities = $derived(
    activities.filter((activity) => {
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
  const selectedActivities = $derived(
    filteredActivities.filter((activity) =>
      activityCoversDate(activity, selectedDate),
    ),
  );
  const resourceWeekStartKey = $derived(startOfWeekKey(selectedDate));
  const resourceWeekEndKey = $derived(addDaysToKey(resourceWeekStartKey, 6));
  const resourceWeekHeading = $derived.by(() => {
    const format = new Intl.DateTimeFormat("en-US", {
      month: "short",
      day: "numeric",
    });
    const start = new Date(`${resourceWeekStartKey}T00:00:00`);
    const end = new Date(`${resourceWeekEndKey}T00:00:00`);
    return `${format.format(start)} – ${format.format(end)}, ${end.getFullYear()}`;
  });
  const periodHeading = $derived(
    view === "day" ? resourceWeekHeading : monthHeading,
  );
  const nextUp = $derived.by(() => {
    const start = dateKey(new Date());
    const endDate = new Date();
    endDate.setDate(endDate.getDate() + 14);
    const end = dateKey(endDate);
    return filteredActivities
      .filter((activity) => {
        const date = activityStartKey(activity);
        return date && date >= start && date <= end;
      })
      .sort((a, b) => activityTime(a) - activityTime(b))
      .slice(0, 5);
  });

  function changeMonth(amount: number) {
    month = new Date(month.getFullYear(), month.getMonth() + amount, 1);
    selectedDate = dateKey(month);
    load();
  }

  function changeSelectedDay(amount: number) {
    const next = new Date(`${selectedDate}T00:00:00`);
    next.setDate(next.getDate() + amount);
    selectedDate = dateKey(next);
    if (
      next.getFullYear() !== month.getFullYear() ||
      next.getMonth() !== month.getMonth()
    ) {
      month = new Date(next.getFullYear(), next.getMonth(), 1);
      load();
    }
  }

  function stepPeriod(amount: number) {
    if (view === "day") changeSelectedDay(amount * 7);
    else changeMonth(amount);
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
      selectedDate = activityStartKey(activity);
    }
  }

  function activityTimeLabel(activity: PlannerActivity) {
    if (activity.all_day) return "All day";
    if (!activity.starts_at) return "No start time";
    const format = new Intl.DateTimeFormat("en-US", {
      hour: "numeric",
      minute: "2-digit",
    });
    const startDate = parsePlannerDate(activity.starts_at);
    if (!startDate) return "No start time";
    const start = format.format(startDate);
    const endDate = parsePlannerDate(activity.ends_at);
    if (!endDate) return start;
    return `${start} – ${format.format(endDate)}`;
  }

  async function openActivityComposer() {
    const context =
      workspaceContext ?? (await appState.ensureBoot())?.workspace_context;
    if (!context) {
      errorMessage = "Department access could not be loaded.";
      return;
    }
    activityOpen = true;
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
    const date = parsePlannerDate(iso);
    if (!date) return "No due date";
    return new Intl.DateTimeFormat("en-US", {
      weekday: "short",
      month: "short",
      day: "numeric",
    }).format(date);
  }

  onMount(() => {
    if (!getToken()) {
      goto("/login");
      return;
    }
    load();
  });

  $effect(() => {
    insightPanelsOpen = view === "month";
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
      const [projectData, activityData, boot, users] = await Promise.all([
        listAllProjects(),
        workspaceApi.getPlannerActivities(
          rangeStart.toISOString(),
          rangeEnd.toISOString(),
        ),
        appState.ensureBoot(),
        lookupUsers({ page: 1, pageSize: 100 }).catch(() => []),
      ]);
      if (generation !== loadGeneration) return;
      projects = projectData;
      activities = activityData;
      directoryUsers = users.map((user) => ({
        id: user.id,
        username: user.username ?? "",
        full_name: user.full_name ?? user.username ?? user.id,
      }));
      const contextData = boot?.workspace_context;
      if (!contextData) throw new Error("Department access could not be loaded");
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

{#snippet chevronLeftIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M7.71967 12.5303C7.42678 12.2374 7.42678 11.7626 7.71967 11.4697L15.2197 3.96967C15.5126 3.67678 15.9874 3.67678 16.2803 3.96967C16.5732 4.26256 16.5732 4.73744 16.2803 5.03033L9.31066 12L16.2803 18.9697C16.5732 19.2626 16.5732 19.7374 16.2803 20.0303C15.9874 20.3232 15.5126 20.3232 15.2197 20.0303L7.71967 12.5303Z"
    />
  </svg>
{/snippet}

{#snippet chevronRightIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M16.2803 11.4697C16.5732 11.7626 16.5732 12.2374 16.2803 12.5303L8.78033 20.0303C8.48744 20.3232 8.01256 20.3232 7.71967 20.0303C7.42678 19.7374 7.42678 19.2626 7.71967 18.9697L14.6893 12L7.71967 5.03033C7.42678 4.73744 7.42678 4.26256 7.71967 3.96967C8.01256 3.67678 8.48744 3.67678 8.78033 3.96967L16.2803 11.4697Z"
    />
  </svg>
{/snippet}

{#snippet calendarDaysIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      d="M12.75 12.75C12.75 13.1642 12.4142 13.5 12 13.5C11.5858 13.5 11.25 13.1642 11.25 12.75C11.25 12.3358 11.5858 12 12 12C12.4142 12 12.75 12.3358 12.75 12.75Z"
    />
    <path
      d="M7.5 15.75C7.91421 15.75 8.25 15.4142 8.25 15C8.25 14.5858 7.91421 14.25 7.5 14.25C7.08579 14.25 6.75 14.5858 6.75 15C6.75 15.4142 7.08579 15.75 7.5 15.75Z"
    />
    <path
      d="M8.25 17.25C8.25 17.6642 7.91421 18 7.5 18C7.08579 18 6.75 17.6642 6.75 17.25C6.75 16.8358 7.08579 16.5 7.5 16.5C7.91421 16.5 8.25 16.8358 8.25 17.25Z"
    />
    <path
      d="M9.75 15.75C10.1642 15.75 10.5 15.4142 10.5 15C10.5 14.5858 10.1642 14.25 9.75 14.25C9.33579 14.25 9 14.5858 9 15C9 15.4142 9.33579 15.75 9.75 15.75Z"
    />
    <path
      d="M10.5 17.25C10.5 17.6642 10.1642 18 9.75 18C9.33579 18 9 17.6642 9 17.25C9 16.8358 9.33579 16.5 9.75 16.5C10.1642 16.5 10.5 16.8358 10.5 17.25Z"
    />
    <path
      d="M12 15.75C12.4142 15.75 12.75 15.4142 12.75 15C12.75 14.5858 12.4142 14.25 12 14.25C11.5858 14.25 11.25 14.5858 11.25 15C11.25 15.4142 11.5858 15.75 12 15.75Z"
    />
    <path
      d="M12.75 17.25C12.75 17.6642 12.4142 18 12 18C11.5858 18 11.25 17.6642 11.25 17.25C11.25 16.8358 11.5858 16.5 12 16.5C12.4142 16.5 12.75 16.8358 12.75 17.25Z"
    />
    <path
      d="M14.25 15.75C14.6642 15.75 15 15.4142 15 15C15 14.5858 14.6642 14.25 14.25 14.25C13.8358 14.25 13.5 14.5858 13.5 15C13.5 15.4142 13.8358 15.75 14.25 15.75Z"
    />
    <path
      d="M15 17.25C15 17.6642 14.6642 18 14.25 18C13.8358 18 13.5 17.6642 13.5 17.25C13.5 16.8358 13.8358 16.5 14.25 16.5C14.6642 16.5 15 16.8358 15 17.25Z"
    />
    <path
      d="M16.5 15.75C16.9142 15.75 17.25 15.4142 17.25 15C17.25 14.5858 16.9142 14.25 16.5 14.25C16.0858 14.25 15.75 14.5858 15.75 15C15.75 15.4142 16.0858 15.75 16.5 15.75Z"
    />
    <path
      d="M15 12.75C15 13.1642 14.6642 13.5 14.25 13.5C13.8358 13.5 13.5 13.1642 13.5 12.75C13.5 12.3358 13.8358 12 14.25 12C14.6642 12 15 12.3358 15 12.75Z"
    />
    <path
      d="M16.5 13.5C16.9142 13.5 17.25 13.1642 17.25 12.75C17.25 12.3358 16.9142 12 16.5 12C16.0858 12 15.75 12.3358 15.75 12.75C15.75 13.1642 16.0858 13.5 16.5 13.5Z"
    />
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M6.75 2.25C7.16421 2.25 7.5 2.58579 7.5 3V4.5H16.5V3C16.5 2.58579 16.8358 2.25 17.25 2.25C17.6642 2.25 18 2.58579 18 3V4.5H18.75C20.4069 4.5 21.75 5.84315 21.75 7.5V18.75C21.75 20.4069 20.4069 21.75 18.75 21.75H5.25C3.59315 21.75 2.25 20.4069 2.25 18.75V7.5C2.25 5.84315 3.59315 4.5 5.25 4.5H6V3C6 2.58579 6.33579 2.25 6.75 2.25ZM20.25 11.25C20.25 10.4216 19.5784 9.75 18.75 9.75H5.25C4.42157 9.75 3.75 10.4216 3.75 11.25V18.75C3.75 19.5784 4.42157 20.25 5.25 20.25H18.75C19.5784 20.25 20.25 19.5784 20.25 18.75V11.25Z"
    />
  </svg>
{/snippet}

{#snippet funnelIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M3.79154 2.93825C6.46066 2.48562 9.20314 2.25 12.0001 2.25C14.7969 2.25 17.5394 2.48561 20.2085 2.93822C21.1108 3.09125 21.75 3.87676 21.75 4.77402V5.81802C21.75 6.61367 21.4339 7.37673 20.8713 7.93934L14.6893 14.1213C14.408 14.4026 14.25 14.7842 14.25 15.182V18.1094C14.25 19.2457 13.608 20.2845 12.5916 20.7927L10.8354 21.6708C10.6029 21.7871 10.3268 21.7746 10.1057 21.638C9.88459 21.5013 9.75 21.2599 9.75 21V15.182C9.75 14.7842 9.59196 14.4026 9.31066 14.1213L3.12868 7.93934C2.56607 7.37673 2.25 6.61367 2.25 5.81802V4.77404C2.25 3.87678 2.88917 3.09127 3.79154 2.93825Z"
    />
  </svg>
{/snippet}


{#snippet clipboardDocumentListIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M7.50183 6H11.2477L11.25 6H14.6299C16.4915 6.00268 17.9999 7.51269 17.9999 9.375V18.75C19.6567 18.75 20.9999 17.4068 20.9999 15.75V6.10821C20.9999 4.60282 19.8751 3.2966 18.3358 3.16884C18.1121 3.15027 17.8879 3.13321 17.6632 3.11767C17.1633 2.15647 16.1583 1.5 15 1.5H13.5C12.3417 1.5 11.3367 2.15647 10.8368 3.11765C10.6121 3.13319 10.3878 3.15026 10.1639 3.16884C8.66165 3.29353 7.55421 4.54069 7.50183 6ZM13.5 3C12.6716 3 12 3.67157 12 4.5H16.5C16.5 3.67157 15.8284 3 15 3H13.5Z"
    />
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M3 9.375C3 8.33947 3.83947 7.5 4.875 7.5H14.625C15.6605 7.5 16.5 8.33947 16.5 9.375V20.625C16.5 21.6605 15.6605 22.5 14.625 22.5H4.875C3.83947 22.5 3 21.6605 3 20.625V9.375ZM6 12C6 11.5858 6.33579 11.25 6.75 11.25H6.7575C7.17171 11.25 7.5075 11.5858 7.5075 12V12.0075C7.5075 12.4217 7.17171 12.7575 6.7575 12.7575H6.75C6.33579 12.7575 6 12.4217 6 12.0075V12ZM8.25 12C8.25 11.5858 8.58579 11.25 9 11.25H12.75C13.1642 11.25 13.5 11.5858 13.5 12C13.5 12.4142 13.1642 12.75 12.75 12.75H9C8.58579 12.75 8.25 12.4142 8.25 12ZM6 15C6 14.5858 6.33579 14.25 6.75 14.25H6.7575C7.17171 14.25 7.5075 14.5858 7.5075 15V15.0075C7.5075 15.4217 7.17171 15.7575 6.7575 15.7575H6.75C6.33579 15.7575 6 15.4217 6 15.0075V15ZM8.25 15C8.25 14.5858 8.58579 14.25 9 14.25H12.75C13.1642 14.25 13.5 14.5858 13.5 15C13.5 15.4142 13.1642 15.75 12.75 15.75H9C8.58579 15.75 8.25 15.4142 8.25 15ZM6 18C6 17.5858 6.33579 17.25 6.75 17.25H6.7575C7.17171 17.25 7.5075 17.5858 7.5075 18V18.0075C7.5075 18.4217 7.17171 18.7575 6.7575 18.7575H6.75C6.33579 18.7575 6 18.4217 6 18.0075V18ZM8.25 18C8.25 17.5858 8.58579 17.25 9 17.25H12.75C13.1642 17.25 13.5 17.5858 13.5 18C13.5 18.4142 13.1642 18.75 12.75 18.75H9C8.58579 18.75 8.25 18.4142 8.25 18Z"
    />
  </svg>
{/snippet}

{#snippet flagIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M3 2.25C3.41421 2.25 3.75 2.58579 3.75 3V3.53942L5.58819 3.07987C7.84613 2.51539 10.2315 2.77724 12.3132 3.8181L12.421 3.87196C14.1472 4.73507 16.1214 4.96567 18 4.52363L21.1096 3.79196C21.3465 3.73622 21.5958 3.79888 21.7781 3.96005C21.9605 4.12121 22.0533 4.36083 22.0271 4.60278C21.844 6.29313 21.75 8.01046 21.75 9.75C21.75 11.504 21.8455 13.2355 22.0317 14.9395C22.0728 15.3161 21.8266 15.6642 21.4579 15.751L18.3436 16.4837C16.1234 17.0062 13.7902 16.7336 11.7501 15.7136L11.6424 15.6597C9.88097 14.779 7.86256 14.5574 5.95199 15.0351L3.75 15.5856V21C3.75 21.4142 3.41421 21.75 3 21.75C2.58579 21.75 2.25 21.4142 2.25 21V3C2.25 2.58579 2.58579 2.25 3 2.25Z"
    />
  </svg>
{/snippet}

{#snippet squaresIcon(className: string)}
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="currentColor"
    class={className}
    aria-hidden="true"
  >
    <path
      fill-rule="evenodd"
      clip-rule="evenodd"
      d="M3 6C3 4.34315 4.34315 3 6 3H8.25C9.90685 3 11.25 4.34315 11.25 6V8.25C11.25 9.90685 9.90685 11.25 8.25 11.25H6C4.34315 11.25 3 9.90685 3 8.25V6ZM12.75 6C12.75 4.34315 14.0931 3 15.75 3H18C19.6569 3 21 4.34315 21 6V8.25C21 9.90685 19.6569 11.25 18 11.25H15.75C14.0931 11.25 12.75 9.90685 12.75 8.25V6ZM3 15.75C3 14.0931 4.34315 12.75 6 12.75H8.25C9.90685 12.75 11.25 14.0931 11.25 15.75V18C11.25 19.6569 9.90685 21 8.25 21H6C4.34315 21 3 19.6569 3 18V15.75ZM12.75 15.75C12.75 14.0931 14.0931 12.75 15.75 12.75H18C19.6569 12.75 21 14.0931 21 15.75V18C21 19.6569 19.6569 21 18 21H15.75C14.0931 21 12.75 19.6569 12.75 18V15.75Z"
    />
  </svg>
{/snippet}

<div class="planner flex flex-col gap-6">
  <PageHeader title="Planner">
    {#if canManage}
      <Button size="sm"
        type="button"
        onclick={openActivityComposer}
      >
        <!-- if mobile: + Activity -->
        <!-- else: Add Activity -->
        {@render calendarDaysIcon("size-4")}
        Add Activity
      </Button>
    {/if}
  </PageHeader>

  <!-- Filters -->
  <div
    class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between"
  >
    <div class="flex flex-wrap items-center gap-2">
      <div class="flex items-center gap-2">
        <Select.Root
          type="single"
          value={view}
          onValueChange={(v) => (view = v as typeof view)}
          items={[
            { value: "month", label: "Month" },
            { value: "day", label: "Week Board" },
            { value: "agenda", label: "Agenda" },
          ]}
        >
          <Select.Trigger size="sm" class="w-[11.75rem] min-w-0" aria-label="Planner view">
            <Select.Value />
          </Select.Trigger>
          <Select.Content>
            <Select.Item value="month" label="Month">Month</Select.Item>
            <Select.Item value="day" label="Week Board">Week Board</Select.Item>
            <Select.Item value="agenda" label="Agenda">Agenda</Select.Item>
          </Select.Content>
        </Select.Root>
      </div>

      <FilterPopover
        label="Project"
        options={projectFilterOptions}
        selected={projectFilters}
        onchange={setProjectFilter}
        onclear={clearProjectFilters}
      />

      {#if canFilterWorkspace}
        <FilterPopover
          label="Department"
          options={workspaceFilterOptions}
          selected={workspaceFilters}
          onchange={setWorkspaceFilter}
          onclear={clearWorkspaceFilters}
        />
      {/if}

      <FilterPopover
        label="Team"
        options={teamFilterOptions}
        selected={teamFilters}
        onchange={setTeamFilter}
        onclear={clearTeamFilters}
        maxInlineSize="16rem"
      />
    </div>
  </div>

  {#if errorMessage}
    <Alert.Root variant="destructive">
      {errorMessage}
    </Alert.Root>
  {/if}

  <div
    class={insightPanelsOpen
      ? "grid grid-cols-1 items-start gap-5 2xl:grid-cols-[minmax(0,1fr)_310px]"
      : "grid grid-cols-1 items-start gap-5"}
  >
    <Card.Root role="region" class="min-w-0 py-0">
      <div
        class="flex items-center gap-3 border-b border-border/70 p-4 sm:px-5"
      >
        <!-- Month navigation -->
        <div class="inline-flex items-stretch shrink-0">
          <Button variant="outline" size="icon-sm"
            type="button"
            aria-label={view === "day" ? "Previous week" : "Previous month"}
            onclick={() => stepPeriod(-1)}
          >
            {@render chevronLeftIcon("size-4")}
          </Button>
          <Button variant="outline" size="sm"
            type="button"
            onclick={goToToday}
          >
            Today
          </Button>
          <Button variant="outline" size="icon-sm"
            type="button"
            aria-label={view === "day" ? "Next week" : "Next month"}
            onclick={() => stepPeriod(1)}
          >
            {@render chevronRightIcon("size-4")}
          </Button>
        </div>

        <h2 class="min-w-0 truncate text-xl font-semibold tracking-tight">
          {periodHeading}
        </h2>
        <Button variant="outline" size="sm"
          type="button"
          class="ml-auto"
          aria-expanded={insightPanelsOpen}
          onclick={() => (insightPanelsOpen = !insightPanelsOpen)}
        >
          {insightPanelsOpen ? "Hide panels" : "Show panels"}
        </Button>
      </div>

      {#if view === "month"}
        <MonthCalendar
          activities={filteredActivities}
          {month}
          {loading}
          bind:selectedDate
          {activityTimeLabel}
          onOpenActivity={openActivity}
        />
      {:else if view === "day"}
        <ResourceWeekView
          activities={filteredActivities}
          {directoryUsers}
          {resourceWeekStartKey}
          {resourceWeekEndKey}
          {resourceWeekHeading}
          {loading}
          bind:selectedDate
          {activityTimeLabel}
          onOpenActivity={openActivity}
        />
      {:else}
        <AgendaView
          activities={filteredActivities}
          {month}
          {loading}
          {activitySubtitle}
          onOpenActivity={openActivity}
        />
      {/if}
    </Card.Root>

    {#if insightPanelsOpen}
      <div class="flex min-w-0 flex-col gap-5">
        <Card.Root role="region" class="min-w-0 py-0">
          <Card.Header class="flex flex-row items-center justify-between gap-3 p-5 pb-3 pt-5">
            <div class="min-w-0">
              <Card.Title>Selected Day</Card.Title>
              <Card.Description>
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
            <div class="flex shrink-0 items-center gap-2">
              {#if !loading && selectedActivities.length > 0}
                <Badge variant="secondary">{selectedActivities.length}</Badge>
              {/if}
              {@render calendarDaysIcon("size-5 text-primary")}
            </div>
          </Card.Header>
          <Card.Content class="px-5 pb-5">
            {#if loading}
              <div class="space-y-3">
                <Skeleton class="h-12 w-full" aria-hidden="true"></Skeleton>
                <Skeleton class="h-12 w-full" aria-hidden="true"></Skeleton>
              </div>
            {:else if selectedActivities.length === 0}
              <Empty.Root class="p-5">
                <Empty.Header>
                  <Empty.Title>No activity scheduled</Empty.Title>
                  <Empty.Description>No activity is scheduled for this day.</Empty.Description>
                </Empty.Header>
              </Empty.Root>
            {:else}
              <Item.Group class="w-full gap-2">
                {#each selectedActivities as activity (activity.id)}
                  <Item.Root
                    role="listitem"
                    class="planner-activity-row border-border"
                    style="--activity-color: {activity.workspace.color}"
                  >
                    {#snippet child({ props })}
                      <button
                        type="button"
                        {...props}
                        onclick={() => openActivity(activity)}
                      >
                        <Item.Content class="min-w-0 items-start gap-1.5">
                          <Item.Title class="w-full truncate" title={activity.title}>
                            {activity.title}
                          </Item.Title>
                          <div class="flex w-full min-w-0 flex-wrap gap-1.5">
                            {#each activityDetailLabels(activity) as label, index (index)}
                              <Badge
                                variant={index === 0 ? "soft" : "secondary"}
                                class="max-w-full truncate"
                                title={label}
                              >
                                {label}
                              </Badge>
                            {/each}
                          </div>
                        </Item.Content>
                      </button>
                    {/snippet}
                  </Item.Root>
                {/each}
              </Item.Group>
            {/if}
          </Card.Content>
        </Card.Root>

        <Card.Root role="region" class="min-w-0 py-0">
          <Card.Header class="flex flex-row items-center justify-between gap-3 p-5 pb-3 pt-5">
            <div class="min-w-0">
              <Card.Title>Coming Up</Card.Title>
              <Card.Description>
                Next Two Weeks
              </Card.Description>
            </div>
            <div class="flex shrink-0 items-center gap-2">
              {#if !loading && nextUp.length > 0}
                <Badge variant="secondary">{nextUp.length}</Badge>
              {/if}
              {@render calendarDaysIcon("size-5 text-primary")}
            </div>
          </Card.Header>
          <Card.Content class="px-5 pb-5">
            {#if loading}
              <div class="space-y-3">
                {#each Array.from({ length: 3 }) as _, i (i)}
                  <Skeleton class="h-10 w-full" aria-hidden="true"></Skeleton>
                {/each}
              </div>
            {:else if nextUp.length === 0}
              <Empty.Root class="p-4">
                <Empty.Header>
                  <Empty.Description>
                    No scheduled activity in the next two weeks.
                  </Empty.Description>
                </Empty.Header>
              </Empty.Root>
            {:else}
              <Item.Group class="gap-3">
                {#each nextUp as activity (activity.id)}
                  <Item.Root size="sm" role="listitem" class="text-left">
                    {#snippet child({ props })}
                      <button
                        type="button"
                        {...props}
                        onclick={() => openActivity(activity)}
                      >
                        <Item.Media class="mt-0.5 self-start">
                          <span
                            class="size-2 rounded-full"
                            style="background: {activity.workspace.color}"
                          ></span>
                        </Item.Media>
                        <Item.Content class="min-w-0">
                          <Item.Title class="w-full truncate">
                            {activity.title}
                          </Item.Title>
                          <Item.Description class="truncate">
                            {activitySubtitle(activity)}
                          </Item.Description>
                        </Item.Content>
                        <Item.Actions class="ml-auto shrink-0">
                          <span class="text-xs font-medium text-foreground/60">
                            {dueDateLabel(activity.starts_at)}
                          </span>
                        </Item.Actions>
                      </button>
                    {/snippet}
                  </Item.Root>
                {/each}
              </Item.Group>
            {/if}
          </Card.Content>
        </Card.Root>
      </div>
    {/if}
  </div>
</div>

<TaskDetailModal
  bind:open={detailOpen}
  taskId={detailTaskId}
  {projects}
  formId="submit-work-planner"
/>

<ActivityComposerModal
  bind:open={activityOpen}
  onCreated={load}
/>

<style>
  .planner-activity-row {
    border: 1px solid var(--color-border);
    background-color: color-mix(
      in oklab,
      var(--activity-color) 10%,
      var(--color-card)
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
    .planner {
      animation: none;
    }
  }
</style>
