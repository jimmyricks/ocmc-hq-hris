<script lang="ts">
  import { goto } from "$app/navigation";
  import { onMount } from "svelte";
  import { getToken } from "$lib/auth";
  import TaskDetailModal from "$lib/components/task-manager/task-detail-modal.svelte";
  import CalendarCell from "./calendar-cell.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { workspaceApi } from "$lib/workspaces/api";
  import { listWorkspaceTeams } from "$lib/api/workspaces";
  import { lookupUsers } from "$lib/api/users";
  import type { PlannerActivity } from "$lib/workspaces/types";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { listAllProjects } from "$lib/api/project-tasks";
  import type { Project } from "$lib/task-manager/types.js";


  type CalendarCell = {
    date: Date;
    key: string;
    inMonth: boolean;
    activities: PlannerActivity[];
  };

  type ActivitySegment = {
    key: string;
    activity: PlannerActivity;
    startColumn: number;
    endColumn: number;
    lane: number;
    continuesBefore: boolean;
    continuesAfter: boolean;
  };

  type CalendarWeek = {
    key: string;
    cells: CalendarCell[];
    segments: ActivitySegment[];
    laneCount: number;
    overflowColumns: number[];
  };

  type ResourceTarget = {
    id: string;
    group: "person" | "resource" | "team" | "workspace";
    name: string;
    meta: string;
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
  let viewPopoverOpen = $state(false);
  let teamPopoverOpen = $state(false);
  let workspacePopoverOpen = $state(false);
  let view = $state<"month" | "day" | "agenda">("month");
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
  let directoryUsers = $state<Array<{ id: string; username: string; full_name: string }>>([]);
  let insightPanelsOpen = $state(true);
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
    workspaceContext?.active_workspace_id ??
      workspaceContext?.home_workspace_id ??
      (workspaceContext?.workspaces.length === 1
        ? workspaceContext.workspaces[0]?.id
        : "") ??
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
  const calendarWeeks = $derived.by(() => {
    const weeks: CalendarWeek[] = [];
    for (let weekIndex = 0; weekIndex < 6; weekIndex += 1) {
      const cells = monthCells.slice(weekIndex * 7, weekIndex * 7 + 7);
      if (cells.length < 7) continue;
      const layout = segmentsForWindow(
        filteredActivities,
        cells[0].key,
        cells[6].key,
      );
      const overflowColumns =
        layout.laneCount > 3
          ? [
              ...new Set(
                layout.segments
                  .filter((segment) => segment.lane >= 2)
                  .flatMap((segment) =>
                    Array.from(
                      {
                        length: segment.endColumn - segment.startColumn + 1,
                      },
                      (_, index) => segment.startColumn + index,
                    ),
                  ),
              ),
            ].sort((a, b) => a - b)
          : [];
      weeks.push({
        key: cells[0].key,
        cells,
        segments:
          layout.laneCount > 3
            ? layout.segments.filter((segment) => segment.lane < 2)
            : layout.segments,
        laneCount: Math.min(layout.laneCount, 3),
        overflowColumns,
      });
    }
    return weeks;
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
      .sort((a, b) => activityTime(a) - activityTime(b)),
  );
  const selectedActivities = $derived(
    filteredActivities.filter((activity) =>
      activityCoversDate(activity, selectedDate),
    ),
  );
  const resourceWeekStartKey = $derived(startOfWeekKey(selectedDate));
  const resourceWeekEndKey = $derived(addDaysToKey(resourceWeekStartKey, 6));
  const resourceWeekDays = $derived.by(() =>
    Array.from({ length: 7 }, (_, index) => {
      const key = addDaysToKey(resourceWeekStartKey, index);
      const date = new Date(`${key}T00:00:00`);
      return {
        key,
        date,
        weekday: weekdayNames[index],
        label: new Intl.DateTimeFormat("en-US", {
          month: "short",
          day: "numeric",
        }).format(date),
      };
    }),
  );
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
  const resourceWeekRows = $derived.by(() => {
    const rows = new Map<
      string,
      ResourceTarget & { activities: PlannerActivity[] }
    >();
    for (const user of directoryUsers) {
      rows.set(`person:${user.id}`, {
        id: `person:${user.id}`,
        group: "person",
        name: user.full_name || user.username,
        meta: "Assigned person",
        activities: [],
      });
    }
    for (const activity of filteredActivities) {
      if (
        !activityCoversRange(
          activity,
          resourceWeekStartKey,
          resourceWeekEndKey,
        )
      ) {
        continue;
      }
      for (const target of activityResourceTargets(activity)) {
        const row = rows.get(target.id) ?? { ...target, activities: [] };
        row.activities.push(activity);
        rows.set(target.id, row);
      }
    }
    const groupOrder = { person: 0, resource: 1, team: 2, workspace: 3 };
    return [...rows.values()]
      .sort(
        (a, b) =>
          groupOrder[a.group] - groupOrder[b.group] ||
          a.name.localeCompare(b.name),
      )
      .map((row) => {
        const layout = segmentsForWindow(
          row.activities,
          resourceWeekStartKey,
          resourceWeekEndKey,
        );
        return {
          ...row,
          segments: layout.segments,
          laneCount: layout.laneCount,
        };
      });
  });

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

  function dateKey(date: Date) {
    const year = date.getFullYear();
    const monthValue = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${year}-${monthValue}-${day}`;
  }

  function parsePlannerDate(value?: string | null) {
    if (!value) return null;
    if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      return new Date(`${value}T00:00:00`);
    }
    const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value);
    return new Date(hasTimezone ? value : `${value}Z`);
  }

  function activityStartDate(activity: PlannerActivity) {
    return parsePlannerDate(activity.starts_at) ?? new Date(0);
  }

  function activityStartKey(activity: PlannerActivity) {
    const date = parsePlannerDate(activity.starts_at);
    return date ? dateKey(date) : "";
  }

  function activityTime(activity: PlannerActivity) {
    return parsePlannerDate(activity.starts_at)?.getTime() ?? 0;
  }

  function activityLocalDateRange(activity: PlannerActivity) {
    const startDate = parsePlannerDate(activity.starts_at);
    const endDate = parsePlannerDate(activity.ends_at);
    if (!startDate || !endDate) return null;

    const start = dateKey(startDate);
    const endKey = dateKey(endDate);
    const lastDate = new Date(endDate);
    const endIsMidnight =
      endDate.getHours() === 0 &&
      endDate.getMinutes() === 0 &&
      endDate.getSeconds() === 0 &&
      endDate.getMilliseconds() === 0;
    if (endIsMidnight && endKey > start) {
      lastDate.setDate(lastDate.getDate() - 1);
    }
    return { start, end: dateKey(lastDate) };
  }

  function keyToLocalDate(key: string) {
    return new Date(`${key}T00:00:00`);
  }

  function addDaysToKey(key: string, amount: number) {
    const date = keyToLocalDate(key);
    date.setDate(date.getDate() + amount);
    return dateKey(date);
  }

  function startOfWeekKey(key: string) {
    const date = keyToLocalDate(key);
    date.setDate(date.getDate() - ((date.getDay() + 6) % 7));
    return dateKey(date);
  }

  function daysBetweenKeys(startKey: string, endKey: string) {
    return Math.round(
      (keyToLocalDate(endKey).getTime() - keyToLocalDate(startKey).getTime()) /
        86400000,
    );
  }

  function segmentsForWindow(
    activitiesForWindow: PlannerActivity[],
    startKey: string,
    endKey: string,
  ) {
    const segments: ActivitySegment[] = [];
    for (const activity of activitiesForWindow) {
      const range = activityLocalDateRange(activity);
      if (!range || range.end < startKey || range.start > endKey) continue;
      const visibleStart = range.start < startKey ? startKey : range.start;
      const visibleEnd = range.end > endKey ? endKey : range.end;
      segments.push({
        key: `${activity.id}:${startKey}`,
        activity,
        startColumn: daysBetweenKeys(startKey, visibleStart) + 1,
        endColumn: daysBetweenKeys(startKey, visibleEnd) + 1,
        lane: 0,
        continuesBefore: range.start < startKey,
        continuesAfter: range.end > endKey,
      });
    }

    segments.sort(
      (a, b) =>
        a.startColumn - b.startColumn ||
        b.endColumn - b.startColumn - (a.endColumn - a.startColumn) ||
        a.activity.title.localeCompare(b.activity.title),
    );
    const laneEnds: number[] = [];
    for (const segment of segments) {
      let lane = laneEnds.findIndex(
        (endColumn) => segment.startColumn > endColumn,
      );
      if (lane === -1) {
        lane = laneEnds.length;
        laneEnds.push(0);
      }
      laneEnds[lane] = segment.endColumn;
      segment.lane = lane;
    }
    return { segments, laneCount: laneEnds.length };
  }

  function activityResourceTargets(activity: PlannerActivity): ResourceTarget[] {
    if (activity.source_type === "task") {
      const assignee =
        activity.assignee_user_id && activity.assignee_name
          ? { id: activity.assignee_user_id, name: activity.assignee_name }
          : null;
      return [
        assignee
          ? {
              id: `person:${assignee.id}`,
              group: "person",
              name: assignee.name,
              meta: "Assigned person",
            }
          : {
              id: "person:unassigned",
              group: "person",
              name: "Unassigned tasks",
              meta: "Needs assignment",
            },
      ];
    }

    const targets: ResourceTarget[] = activity.resources.map((resource) => ({
      id: `resource:${resource.id}`,
      group: "resource",
      name: resource.name,
      meta: resource.resource_type.replaceAll("_", " "),
    }));
    if (activity.team) {
      targets.push({
        id: `team:${activity.team.id}`,
        group: "team",
        name: activity.team.name,
        meta: "Team",
      });
    }
    if (targets.length === 0) {
      targets.push({
        id: `workspace:${activity.workspace.id}`,
        group: "workspace",
        name: activity.workspace.name,
        meta: "Workspace schedule",
      });
    }
    return targets;
  }

  function resourceInitials(name: string) {
    return name
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part.charAt(0).toUpperCase())
      .join("");
  }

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
    const startDate = activityStartsAt.slice(0, 10) || dateKey(new Date());
    const start = new Date(`${startDate}T00:00`);
    activityStartsAt = localDateTimeValue(start);
    start.setDate(start.getDate() + 1);
    activityEndsAt = localDateTimeValue(start);
    recurrence = "none";
  }

  function setActivityDateTimePart(
    field: "start" | "end",
    part: "date" | "time",
    value: string,
  ) {
    const current = field === "start" ? activityStartsAt : activityEndsAt;
    const date = part === "date" ? value : current.slice(0, 10);
    const time =
      part === "time" ? value : current.slice(11, 16) || (part === "date" ? "09:00" : "");
    const next = date ? `${date}T${time || "00:00"}` : "";
    if (field === "start") activityStartsAt = next;
    else activityEndsAt = next;
  }

  function setAllDayEndDate(value: string) {
    if (!value) {
      activityEndsAt = "";
      return;
    }
    const endDate = new Date(`${value}T00:00`);
    endDate.setDate(endDate.getDate() + 1);
    activityEndsAt = localDateTimeValue(endDate);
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

  function compactActivityTime(activity: PlannerActivity) {
    if (activity.all_day) return "All day";
    const start = parsePlannerDate(activity.starts_at);
    const end = parsePlannerDate(activity.ends_at);
    if (!start) return "";
    const compact = (date: Date) => {
      const hour = date.getHours() % 12 || 12;
      const minutes = String(date.getMinutes()).padStart(2, "0");
      const suffix = date.getHours() >= 12 ? "p" : "a";
      return `${hour}${date.getMinutes() ? `:${minutes}` : ""}${suffix}`;
    };
    if (!end) return compact(start);
    if (end.getTime() === start.getTime()) {
      const label = compact(start);
      return activity.source_type === "task" ? `Due ${label}` : label;
    }
    return `${compact(start)}–${compact(end)}`;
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
      composerError = "No active company workspace is available for this activity.";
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
    const range = activityLocalDateRange(activity);
    return Boolean(range && key >= range.start && key <= range.end);
  }

  function activityCoversRange(
    activity: PlannerActivity,
    start: string,
    end: string,
  ) {
    const range = activityLocalDateRange(activity);
    return Boolean(range && range.start <= end && range.end >= start);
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
    if (!activityOpen || !composerWorkspaceId) {
      teams = [];
      return;
    }
    listWorkspaceTeams(composerWorkspaceId)
      .then((rows) => (teams = rows))
      .catch(() => (teams = []));
  });

  $effect(() => {
    insightPanelsOpen = view === "month";
  });

  function handleViewPopoverToggle(event: Event) {
    const popover = event.currentTarget as HTMLElement;
    viewPopoverOpen = (event as ToggleEvent).newState === "open";
    if (viewPopoverOpen) {
      requestAnimationFrame(() => {
        popover.querySelector<HTMLInputElement>("input:checked")?.focus();
      });
    }
  }

  function closeViewPopover() {
    const popover = document.getElementById("planner-view-popover") as
      | (HTMLElement & { hidePopover?: () => void })
      | null;
    popover?.hidePopover?.();
  }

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


{#snippet chevronLeftIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path fill-rule="evenodd" clip-rule="evenodd" d="M7.71967 12.5303C7.42678 12.2374 7.42678 11.7626 7.71967 11.4697L15.2197 3.96967C15.5126 3.67678 15.9874 3.67678 16.2803 3.96967C16.5732 4.26256 16.5732 4.73744 16.2803 5.03033L9.31066 12L16.2803 18.9697C16.5732 19.2626 16.5732 19.7374 16.2803 20.0303C15.9874 20.3232 15.5126 20.3232 15.2197 20.0303L7.71967 12.5303Z"/>
  </svg>
{/snippet}

{#snippet chevronRightIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path fill-rule="evenodd" clip-rule="evenodd" d="M16.2803 11.4697C16.5732 11.7626 16.5732 12.2374 16.2803 12.5303L8.78033 20.0303C8.48744 20.3232 8.01256 20.3232 7.71967 20.0303C7.42678 19.7374 7.42678 19.2626 7.71967 18.9697L14.6893 12L7.71967 5.03033C7.42678 4.73744 7.42678 4.26256 7.71967 3.96967C8.01256 3.67678 8.48744 3.67678 8.78033 3.96967L16.2803 11.4697Z"/>
  </svg>
{/snippet}

{#snippet calendarDaysIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path d="M12.75 12.75C12.75 13.1642 12.4142 13.5 12 13.5C11.5858 13.5 11.25 13.1642 11.25 12.75C11.25 12.3358 11.5858 12 12 12C12.4142 12 12.75 12.3358 12.75 12.75Z"/>
    <path d="M7.5 15.75C7.91421 15.75 8.25 15.4142 8.25 15C8.25 14.5858 7.91421 14.25 7.5 14.25C7.08579 14.25 6.75 14.5858 6.75 15C6.75 15.4142 7.08579 15.75 7.5 15.75Z"/>
    <path d="M8.25 17.25C8.25 17.6642 7.91421 18 7.5 18C7.08579 18 6.75 17.6642 6.75 17.25C6.75 16.8358 7.08579 16.5 7.5 16.5C7.91421 16.5 8.25 16.8358 8.25 17.25Z"/>
    <path d="M9.75 15.75C10.1642 15.75 10.5 15.4142 10.5 15C10.5 14.5858 10.1642 14.25 9.75 14.25C9.33579 14.25 9 14.5858 9 15C9 15.4142 9.33579 15.75 9.75 15.75Z"/>
    <path d="M10.5 17.25C10.5 17.6642 10.1642 18 9.75 18C9.33579 18 9 17.6642 9 17.25C9 16.8358 9.33579 16.5 9.75 16.5C10.1642 16.5 10.5 16.8358 10.5 17.25Z"/>
    <path d="M12 15.75C12.4142 15.75 12.75 15.4142 12.75 15C12.75 14.5858 12.4142 14.25 12 14.25C11.5858 14.25 11.25 14.5858 11.25 15C11.25 15.4142 11.5858 15.75 12 15.75Z"/>
    <path d="M12.75 17.25C12.75 17.6642 12.4142 18 12 18C11.5858 18 11.25 17.6642 11.25 17.25C11.25 16.8358 11.5858 16.5 12 16.5C12.4142 16.5 12.75 16.8358 12.75 17.25Z"/>
    <path d="M14.25 15.75C14.6642 15.75 15 15.4142 15 15C15 14.5858 14.6642 14.25 14.25 14.25C13.8358 14.25 13.5 14.5858 13.5 15C13.5 15.4142 13.8358 15.75 14.25 15.75Z"/>
    <path d="M15 17.25C15 17.6642 14.6642 18 14.25 18C13.8358 18 13.5 17.6642 13.5 17.25C13.5 16.8358 13.8358 16.5 14.25 16.5C14.6642 16.5 15 16.8358 15 17.25Z"/>
    <path d="M16.5 15.75C16.9142 15.75 17.25 15.4142 17.25 15C17.25 14.5858 16.9142 14.25 16.5 14.25C16.0858 14.25 15.75 14.5858 15.75 15C15.75 15.4142 16.0858 15.75 16.5 15.75Z"/>
    <path d="M15 12.75C15 13.1642 14.6642 13.5 14.25 13.5C13.8358 13.5 13.5 13.1642 13.5 12.75C13.5 12.3358 13.8358 12 14.25 12C14.6642 12 15 12.3358 15 12.75Z"/>
    <path d="M16.5 13.5C16.9142 13.5 17.25 13.1642 17.25 12.75C17.25 12.3358 16.9142 12 16.5 12C16.0858 12 15.75 12.3358 15.75 12.75C15.75 13.1642 16.0858 13.5 16.5 13.5Z"/>
    <path fill-rule="evenodd" clip-rule="evenodd" d="M6.75 2.25C7.16421 2.25 7.5 2.58579 7.5 3V4.5H16.5V3C16.5 2.58579 16.8358 2.25 17.25 2.25C17.6642 2.25 18 2.58579 18 3V4.5H18.75C20.4069 4.5 21.75 5.84315 21.75 7.5V18.75C21.75 20.4069 20.4069 21.75 18.75 21.75H5.25C3.59315 21.75 2.25 20.4069 2.25 18.75V7.5C2.25 5.84315 3.59315 4.5 5.25 4.5H6V3C6 2.58579 6.33579 2.25 6.75 2.25ZM20.25 11.25C20.25 10.4216 19.5784 9.75 18.75 9.75H5.25C4.42157 9.75 3.75 10.4216 3.75 11.25V18.75C3.75 19.5784 4.42157 20.25 5.25 20.25H18.75C19.5784 20.25 20.25 19.5784 20.25 18.75V11.25Z"/>
  </svg>
{/snippet}

{#snippet funnelIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path fill-rule="evenodd" clip-rule="evenodd" d="M3.79154 2.93825C6.46066 2.48562 9.20314 2.25 12.0001 2.25C14.7969 2.25 17.5394 2.48561 20.2085 2.93822C21.1108 3.09125 21.75 3.87676 21.75 4.77402V5.81802C21.75 6.61367 21.4339 7.37673 20.8713 7.93934L14.6893 14.1213C14.408 14.4026 14.25 14.7842 14.25 15.182V18.1094C14.25 19.2457 13.608 20.2845 12.5916 20.7927L10.8354 21.6708C10.6029 21.7871 10.3268 21.7746 10.1057 21.638C9.88459 21.5013 9.75 21.2599 9.75 21V15.182C9.75 14.7842 9.59196 14.4026 9.31066 14.1213L3.12868 7.93934C2.56607 7.37673 2.25 6.61367 2.25 5.81802V4.77404C2.25 3.87678 2.88917 3.09127 3.79154 2.93825Z"/>
  </svg>
{/snippet}

{#snippet plusIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path fill-rule="evenodd" clip-rule="evenodd" d="M12 3.75C12.4142 3.75 12.75 4.08579 12.75 4.5V11.25H19.5C19.9142 11.25 20.25 11.5858 20.25 12C20.25 12.4142 19.9142 12.75 19.5 12.75H12.75V19.5C12.75 19.9142 12.4142 20.25 12 20.25C11.5858 20.25 11.25 19.9142 11.25 19.5V12.75H4.5C4.08579 12.75 3.75 12.4142 3.75 12C3.75 11.5858 4.08579 11.25 4.5 11.25H11.25V4.5C11.25 4.08579 11.5858 3.75 12 3.75Z"/>
  </svg>
{/snippet}

{#snippet clipboardDocumentListIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path fill-rule="evenodd" clip-rule="evenodd" d="M7.50183 6H11.2477L11.25 6H14.6299C16.4915 6.00268 17.9999 7.51269 17.9999 9.375V18.75C19.6567 18.75 20.9999 17.4068 20.9999 15.75V6.10821C20.9999 4.60282 19.8751 3.2966 18.3358 3.16884C18.1121 3.15027 17.8879 3.13321 17.6632 3.11767C17.1633 2.15647 16.1583 1.5 15 1.5H13.5C12.3417 1.5 11.3367 2.15647 10.8368 3.11765C10.6121 3.13319 10.3878 3.15026 10.1639 3.16884C8.66165 3.29353 7.55421 4.54069 7.50183 6ZM13.5 3C12.6716 3 12 3.67157 12 4.5H16.5C16.5 3.67157 15.8284 3 15 3H13.5Z"/>
    <path fill-rule="evenodd" clip-rule="evenodd" d="M3 9.375C3 8.33947 3.83947 7.5 4.875 7.5H14.625C15.6605 7.5 16.5 8.33947 16.5 9.375V20.625C16.5 21.6605 15.6605 22.5 14.625 22.5H4.875C3.83947 22.5 3 21.6605 3 20.625V9.375ZM6 12C6 11.5858 6.33579 11.25 6.75 11.25H6.7575C7.17171 11.25 7.5075 11.5858 7.5075 12V12.0075C7.5075 12.4217 7.17171 12.7575 6.7575 12.7575H6.75C6.33579 12.7575 6 12.4217 6 12.0075V12ZM8.25 12C8.25 11.5858 8.58579 11.25 9 11.25H12.75C13.1642 11.25 13.5 11.5858 13.5 12C13.5 12.4142 13.1642 12.75 12.75 12.75H9C8.58579 12.75 8.25 12.4142 8.25 12ZM6 15C6 14.5858 6.33579 14.25 6.75 14.25H6.7575C7.17171 14.25 7.5075 14.5858 7.5075 15V15.0075C7.5075 15.4217 7.17171 15.7575 6.7575 15.7575H6.75C6.33579 15.7575 6 15.4217 6 15.0075V15ZM8.25 15C8.25 14.5858 8.58579 14.25 9 14.25H12.75C13.1642 14.25 13.5 14.5858 13.5 15C13.5 15.4142 13.1642 15.75 12.75 15.75H9C8.58579 15.75 8.25 15.4142 8.25 15ZM6 18C6 17.5858 6.33579 17.25 6.75 17.25H6.7575C7.17171 17.25 7.5075 17.5858 7.5075 18V18.0075C7.5075 18.4217 7.17171 18.7575 6.7575 18.7575H6.75C6.33579 18.7575 6 18.4217 6 18.0075V18ZM8.25 18C8.25 17.5858 8.58579 17.25 9 17.25H12.75C13.1642 17.25 13.5 17.5858 13.5 18C13.5 18.4142 13.1642 18.75 12.75 18.75H9C8.58579 18.75 8.25 18.4142 8.25 18Z"/>
  </svg>
{/snippet}

{#snippet flagIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path fill-rule="evenodd" clip-rule="evenodd" d="M3 2.25C3.41421 2.25 3.75 2.58579 3.75 3V3.53942L5.58819 3.07987C7.84613 2.51539 10.2315 2.77724 12.3132 3.8181L12.421 3.87196C14.1472 4.73507 16.1214 4.96567 18 4.52363L21.1096 3.79196C21.3465 3.73622 21.5958 3.79888 21.7781 3.96005C21.9605 4.12121 22.0533 4.36083 22.0271 4.60278C21.844 6.29313 21.75 8.01046 21.75 9.75C21.75 11.504 21.8455 13.2355 22.0317 14.9395C22.0728 15.3161 21.8266 15.6642 21.4579 15.751L18.3436 16.4837C16.1234 17.0062 13.7902 16.7336 11.7501 15.7136L11.6424 15.6597C9.88097 14.779 7.86256 14.5574 5.95199 15.0351L3.75 15.5856V21C3.75 21.4142 3.41421 21.75 3 21.75C2.58579 21.75 2.25 21.4142 2.25 21V3C2.25 2.58579 2.58579 2.25 3 2.25Z"/>
  </svg>
{/snippet}

{#snippet squaresIcon(className: string)}
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class={className} aria-hidden="true">
    <path fill-rule="evenodd" clip-rule="evenodd" d="M3 6C3 4.34315 4.34315 3 6 3H8.25C9.90685 3 11.25 4.34315 11.25 6V8.25C11.25 9.90685 9.90685 11.25 8.25 11.25H6C4.34315 11.25 3 9.90685 3 8.25V6ZM12.75 6C12.75 4.34315 14.0931 3 15.75 3H18C19.6569 3 21 4.34315 21 6V8.25C21 9.90685 19.6569 11.25 18 11.25H15.75C14.0931 11.25 12.75 9.90685 12.75 8.25V6ZM3 15.75C3 14.0931 4.34315 12.75 6 12.75H8.25C9.90685 12.75 11.25 14.0931 11.25 15.75V18C11.25 19.6569 9.90685 21 8.25 21H6C4.34315 21 3 19.6569 3 18V15.75ZM12.75 15.75C12.75 14.0931 14.0931 12.75 15.75 12.75H18C19.6569 12.75 21 14.0931 21 15.75V18C21 19.6569 19.6569 21 18 21H15.75C14.0931 21 12.75 19.6569 12.75 18V15.75Z"/>
  </svg>
{/snippet}

<div class="planner flex flex-col gap-6">
  <section class="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Bahandi Activities</h1>
      {#if canViewGlobalSchedule}
        <p class="mt-2 max-w-xl text-sm text-base-content/60">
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
          {@render calendarDaysIcon("size-4")}
          Add Activity
        </button>
      </div>
    {/if}
  </section>

  <!-- Filters -->
  <div
    class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between"
  >
    <div class="flex flex-wrap items-center gap-2">
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="planner-view-trigger"
          class:open={viewPopoverOpen}
          {...{ popovertarget: "planner-view-popover" } as any}
          aria-haspopup="dialog"
          aria-controls="planner-view-popover"
          aria-expanded={viewPopoverOpen}
          aria-labelledby="planner-view-label planner-view-current"
        >
          <span id="planner-view-label" class="sr-only">Planner view</span>
          <span id="planner-view-current" class="flex min-w-0 items-center gap-2">
            {#if view === "month"}
              {@render calendarDaysIcon("size-4")}
              <span>Month</span>
            {:else if view === "day"}
              {@render squaresIcon("size-4")}
              <span>Week Board</span>
            {:else}
              {@render clipboardDocumentListIcon("size-4")}
              <span>Agenda</span>
            {/if}
          </span>
        </button>

        <div
          id="planner-view-popover"
          class="planner-filter-popover planner-view-menu rounded-box border border-base-300 bg-base-100 p-2 shadow-lg"
          {...{ popover: "auto" } as any}
          role="radiogroup"
          aria-labelledby="planner-view-label"
          ontoggle={handleViewPopoverToggle}
        >
          <label
            class="planner-view-option"
            class:selected={view === "month"}
          >
            <input
              type="radio"
              class="sr-only"
              name="planner-view"
              value="month"
              bind:group={view}
              onchange={closeViewPopover}
            />
            {@render calendarDaysIcon("size-4")}
            <span>Month</span>
          </label>
          <label
            class="planner-view-option"
            class:selected={view === "day"}
          >
            <input
              type="radio"
              class="sr-only"
              name="planner-view"
              value="day"
              bind:group={view}
              onchange={closeViewPopover}
            />
            {@render squaresIcon("size-4")}
            <span>Week Board</span>
          </label>
          <label
            class="planner-view-option"
            class:selected={view === "agenda"}
          >
            <input
              type="radio"
              class="sr-only"
              name="planner-view"
              value="agenda"
              bind:group={view}
              onchange={closeViewPopover}
            />
            {@render clipboardDocumentListIcon("size-4")}
            <span>Agenda</span>
          </label>
        </div>
      </div>

      <button
        type="button"
        class="btn btn-sm btn-primary btn-soft"
        {...{ popovertarget: "planner-project-filter-popover" } as any}
        aria-haspopup="dialog"
        aria-controls="planner-project-filter-popover"
        aria-expanded={projectPopoverOpen}
      >
        {@render funnelIcon("size-4")}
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
          {@render funnelIcon("size-4")}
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
        {@render funnelIcon("size-4")}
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

  </div>

  {#if errorMessage}
    <div
      class="rounded-xl border border-error/20 bg-error/5 px-4 py-3 text-sm text-error"
    >
      {errorMessage}
    </div>
  {/if}

  <div
    class={insightPanelsOpen
      ? "grid grid-cols-1 items-start gap-5 2xl:grid-cols-[minmax(0,1fr)_310px]"
      : "grid grid-cols-1 items-start gap-5"}
  >
    <section class="card bg-base-100 shadow-sm min-w-0 overflow-hidden">
      <div
        class="flex items-center gap-3 border-b border-base-300/70 p-4 sm:px-5"
      >
        <!-- Month navigation -->
        <div class="join shrink-0">
          <button
            type="button"
            aria-label={view === "day" ? "Previous week" : "Previous month"}
            onclick={() => stepPeriod(-1)}
            class="btn btn-outline border-base-300 btn-sm btn-square"
          >
            {@render chevronLeftIcon("size-4")}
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
            aria-label={view === "day" ? "Next week" : "Next month"}
            onclick={() => stepPeriod(1)}
            class="btn btn-outline border-base-300 btn-sm btn-square"
          >
            {@render chevronRightIcon("size-4")}
          </button>
        </div>

        <h2 class="min-w-0 truncate text-xl font-semibold tracking-tight">
          {periodHeading}
        </h2>
        <button
          type="button"
          class="btn btn-outline border-base-300 btn-sm ml-auto"
          aria-expanded={insightPanelsOpen}
          onclick={() => (insightPanelsOpen = !insightPanelsOpen)}
        >
          {insightPanelsOpen ? "Hide panels" : "Show panels"}
        </button>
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
            <div class="calendar-weeks">
              {#each calendarWeeks as week (week.key)}
                <div
                  class="calendar-week"
                  style="--lane-count: {Math.max(week.laneCount, 1)}"
                >
                  <div class="calendar-week-cells">
                    {#each week.cells as cell (cell.key)}
                      <CalendarCell
                        {cell}
                        selected={selectedDate === cell.key}
                        today={cell.key === dateKey(new Date())}
                        onclick={() => (selectedDate = cell.key)}
                      />
                    {/each}
                  </div>
                  <div class="calendar-event-layer">
                    {#each week.segments as segment (segment.key)}
                      <button
                        type="button"
                        class={`calendar-span${segment.continuesBefore ? " continues-before" : ""}${segment.continuesAfter ? " continues-after" : ""}`}
                        style={`--activity-color: ${segment.activity.workspace.color}; grid-column: ${segment.startColumn} / ${segment.endColumn + 1}; grid-row: ${segment.lane + 1};`}
                        title={`${segment.activity.title} · ${activityTimeLabel(segment.activity)}`}
                        onclick={() => openActivity(segment.activity)}
                      >
                        <span class="truncate">{segment.activity.title}</span>
                      </button>
                    {/each}
                    {#each week.overflowColumns as column (`${week.key}:overflow:${column}`)}
                      {@const day = week.cells[column - 1]}
                      <button
                        type="button"
                        class="calendar-overflow"
                        style={`grid-column: ${column}; grid-row: 3;`}
                        title={`Show all activity for ${day.date.toLocaleDateString("en-US", { month: "short", day: "numeric" })}`}
                        onclick={() => (selectedDate = day.key)}
                      >
                        ... more
                      </button>
                    {/each}
                  </div>
                </div>
              {/each}
            </div>
          {/if}
        </div>
      {:else if view === "day"}
        <div class="resource-board-wrap overflow-x-auto">
          {#if loading}
            <div class="space-y-3 p-4 sm:p-5">
              {#each Array.from({ length: 4 }) as _, index (index)}
                <div class="skeleton h-20 w-full" aria-hidden="true"></div>
              {/each}
            </div>
          {:else}
            <div
              class="resource-board"
              role="table"
              aria-label={`Resource schedule for ${resourceWeekHeading}`}
            >
              <div class="resource-board-header" role="row">
                <div class="resource-board-corner" role="columnheader">
                  Resource
                </div>
                {#each resourceWeekDays as day (day.key)}
                  <div role="columnheader" class="resource-day-cell-heading">
                    <button
                      type="button"
                      class="resource-day-heading"
                      class:selected={day.key === selectedDate}
                      onclick={() => (selectedDate = day.key)}
                    >
                      <span class="resource-day-weekday">{day.weekday}</span>
                      <span class="resource-day-date">{day.label}</span>
                    </button>
                  </div>
                {/each}
              </div>

              {#if resourceWeekRows.length === 0}
                <div class="resource-board-empty">
                  {@render calendarDaysIcon("mx-auto size-8 text-base-content/40")}
                  <p class="mt-3 font-semibold">No scheduled work this week</p>
                  <p class="mt-1 text-sm text-base-content/60">
                    Assigned tasks, resources, teams, and workspace activities
                    will appear here.
                  </p>
                </div>
              {:else}
                {#each resourceWeekRows as row (row.id)}
                  <div
                    class="resource-board-row"
                    role="row"
                    aria-labelledby="resource-row-{row.id}"
                  >
                    <div class="resource-row-label" role="rowheader">
                      <span class="resource-avatar" aria-hidden="true">
                        {resourceInitials(row.name)}
                      </span>
                      <span class="min-w-0">
                        <span
                          id="resource-row-{row.id}"
                          class="block truncate font-semibold"
                          title={row.name}
                        >
                          {row.name}
                        </span>
                        <span class="mt-0.5 block truncate text-sm text-base-content/60">
                          {row.meta} · {row.activities.length}
                          {row.activities.length === 1 ? "item" : "items"}
                        </span>
                      </span>
                    </div>

                    <div
                      class="resource-row-timeline"
                      role="cell"
                      aria-colspan={7}
                      style="--lane-count: {Math.max(row.laneCount, 1)}"
                    >
                      <div class="resource-day-cells" aria-hidden="true">
                        {#each resourceWeekDays as day (day.key)}
                          <span class:selected-day={day.key === selectedDate}></span>
                        {/each}
                      </div>
                      <div class="resource-event-grid">
                        {#each row.segments as segment (segment.key)}
                          <button
                            type="button"
                            class={`resource-event${segment.continuesBefore ? " continues-before" : ""}${segment.continuesAfter ? " continues-after" : ""}`}
                            style={`--activity-color: ${segment.activity.workspace.color}; grid-column: ${segment.startColumn} / ${segment.endColumn + 1}; grid-row: ${segment.lane + 1};`}
                            title={`${segment.activity.title} · ${activityTimeLabel(segment.activity)}`}
                            onclick={() => openActivity(segment.activity)}
                          >
                            {#if compactActivityTime(segment.activity)}
                              <span class="resource-event-time">
                                {compactActivityTime(segment.activity)}
                              </span>
                            {/if}
                            <span class="truncate">{segment.activity.title}</span>
                          </button>
                        {/each}
                      </div>
                    </div>
                  </div>
                {/each}
              {/if}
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
              {@render calendarDaysIcon("mx-auto size-8 text-base-content/40")}
              <p class="mt-3 font-semibold">A clear month ahead</p>
              <p class="mt-1 text-sm text-base-content/60">
                Scheduled tasks, plans, and sessions will appear here.
              </p>
            </div>
          {:else}
            {#each monthActivities as activity (activity.id)}
              <button
                class="flex w-full items-center gap-4 px-5 py-4 text-left transition hover:bg-base-200"
                onclick={() => openActivity(activity)}
              >
                <span
                  class="agenda-date shrink-0 rounded-xl px-3 py-2 text-center"
                  style="--task-color: {activity.workspace.color}"
                >
                  <span
                    class="block text-xs font-semibold uppercase tracking-normal"
                    >{activityStartDate(activity).toLocaleDateString("en-US", {
                      month: "short",
                    })}</span
                  >
                  <span class="block text-lg font-semibold leading-none"
                    >{activityStartDate(activity).getDate()}</span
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
    </section>

    {#if insightPanelsOpen}
      <div class="flex min-w-0 flex-col gap-5">
        <section class="card bg-base-100 shadow-sm min-w-0">
        <header class="flex flex-col gap-2 p-5 pb-4 px-5 pb-3 pt-5">
          <div class="flex items-center justify-between">
            <div>
              <h3 class="card-title text-base font-semibold">Selected Day</h3>
              <p class="text-sm text-base-content/60 text-light">
                {new Date(`${selectedDate}T00:00:00`).toLocaleDateString(
                  "en-US",
                  {
                    weekday: "long",
                    month: "long",
                    day: "numeric",
                  },
                )}
              </p>
            </div>
            {@render calendarDaysIcon("size-5 text-primary")}
          </div>
        </header>
        <div class="px-5 pb-5">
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
        </div>
      </section>

      <section class="card bg-base-100 shadow-sm min-w-0">
        <header class="flex flex-col gap-2 p-5 pb-4 px-5 pb-3 pt-5">
          <div class="flex items-center justify-between">
            <div>
              <h3 class="card-title text-base font-semibold">Coming Up</h3>
              <p class="text-sm text-base-content/60 text-light">Next Two Weeks</p>
            </div>
            <span
              class="rounded-md bg-base-200 px-2.5 py-1 text-xs font-bold text-base-content"
              >{nextUp.length}</span
            >
          </div>
        </header>
        <div class="px-5 pb-5">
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
        </div>
        </section>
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

<Dialog.Root bind:open={activityOpen}>
  <Dialog.Content
    class="max-h-[95vh] overflow-y-auto max-w-xl!"
    aria-labelledby="planned-activity-title"
  >
    <Dialog.Header class="mb-0!">
      <Dialog.Title id="planned-activity-title">Add Planned Activity</Dialog.Title>
      <Dialog.Description>
        Add an event, milestone, lesson, or recurring series.
      </Dialog.Description>
    </Dialog.Header>

    <form
      class="flex min-w-0 flex-col gap-4 py-4"
      aria-labelledby="planned-activity-title"
      onsubmit={(event) => {
        event.preventDefault();
        void createActivity();
      }}
    >
      <fieldset class="fieldset">
        <label class="label" for="planner-title">Title</label>
        <input
          type="text"
          id="planner-title"
          class="input w-full"
          placeholder="Activity name"
          bind:value={activityTitle}
          maxlength={255}
          required
        />
      </fieldset>

      <fieldset class="fieldset">
        <label class="label" for="planner-description">Description</label>
        <textarea
          id="planner-description"
          class="textarea w-full min-h-[96px] resize-none"
          placeholder="Add details..."
          bind:value={activityDescription}
        ></textarea>
      </fieldset>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <fieldset class="fieldset">
          <label class="label" for="planner-type">Activity type</label>
          <select
            id="planner-type"
            class="select w-full"
            bind:value={activityType}
            onchange={(event) => {
              const value = event.currentTarget.value;
              if (["holiday", "non_working"].includes(value)) {
                activityAllDay = true;
                enableAllDay();
              } else {
                activityAllDay = false;
              }
            }}
          >
            {#each ["plan", "milestone", "event", "lesson", "recording", "holiday", "non_working"] as kind (kind)}
              <option value={kind}>{activityTypeLabel(kind)}</option>
            {/each}
          </select>
        </fieldset>

        {#if !activityAllDay}
          <fieldset class="fieldset">
            <label class="label" for="planner-recurrence">Repeat</label>
            <select
              id="planner-recurrence"
              class="select w-full"
              bind:value={recurrence}
            >
              <option value="none">Does not repeat</option>
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </fieldset>
        {/if}
      </div>

      {#if teams.length > 0}
        <fieldset class="fieldset">
          <label class="label" for="planner-team">Team (optional)</label>
          <select
            id="planner-team"
            class="select w-full"
            bind:value={activityTeamId}
          >
            <option value="">No team</option>
            {#each teams as team (team.id)}
              <option value={team.id}>{team.name}</option>
            {/each}
          </select>
        </fieldset>
      {/if}

      {#if activityAllDay}
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <fieldset class="fieldset">
            <legend class="label">Starts</legend>
            <label class="sr-only" for="planner-start-date">Start date</label>
            <input
              type="date"
              id="planner-start-date"
              class="input w-full"
              value={activityStartsAt.slice(0, 10)}
              oninput={(event) =>
                setActivityDateTimePart("start", "date", event.currentTarget.value)}
              required
            />
          </fieldset>
          <fieldset class="fieldset">
            <legend class="label">Ends</legend>
            <label class="sr-only" for="planner-end-date">End date</label>
            <input
              type="date"
              id="planner-end-date"
              class="input w-full"
              value={finalAllDayDate()}
              min={activityStartsAt.slice(0, 10)}
              oninput={(event) => setAllDayEndDate(event.currentTarget.value)}
              required
            />
          </fieldset>
        </div>
      {:else}
        <div class="grid grid-cols-1 gap-4">
          <fieldset class="fieldset">
            <legend class="label">Starts</legend>
            <div class="grid grid-cols-1 gap-2 sm:grid-cols-[minmax(0,1fr)_9rem]">
              <div>
                <label class="sr-only" for="planner-start-date">Start date</label>
                <input
                  type="date"
                  id="planner-start-date"
                  class="input w-full"
                  value={activityStartsAt.slice(0, 10)}
                  oninput={(event) =>
                    setActivityDateTimePart("start", "date", event.currentTarget.value)}
                  required
                />
              </div>
              <div>
                <label class="sr-only" for="planner-start-time">Start time</label>
                <input
                  type="time"
                  id="planner-start-time"
                  class="input w-full"
                  value={activityStartsAt.slice(11, 16)}
                  oninput={(event) =>
                    setActivityDateTimePart("start", "time", event.currentTarget.value)}
                  required
                />
              </div>
            </div>
          </fieldset>

          <fieldset class="fieldset">
            <legend class="label">Ends</legend>
            <div class="grid grid-cols-1 gap-2 sm:grid-cols-[minmax(0,1fr)_9rem]">
              <div>
                <label class="sr-only" for="planner-end-date">End date</label>
                <input
                  type="date"
                  id="planner-end-date"
                  class="input w-full"
                  value={activityEndsAt.slice(0, 10)}
                  min={activityStartsAt.slice(0, 10)}
                  oninput={(event) =>
                    setActivityDateTimePart("end", "date", event.currentTarget.value)}
                  required
                />
              </div>
              <div>
                <label class="sr-only" for="planner-end-time">End time</label>
                <input
                  type="time"
                  id="planner-end-time"
                  class="input w-full"
                  value={activityEndsAt.slice(11, 16)}
                  oninput={(event) =>
                    setActivityDateTimePart("end", "time", event.currentTarget.value)}
                  required
                />
              </div>
            </div>
          </fieldset>
        </div>
      {/if}

      <label class="flex items-center gap-3 text-sm" for="planner-all-day">
        <input
          id="planner-all-day"
          class="checkbox checkbox-sm"
          type="checkbox"
          bind:checked={activityAllDay}
          onchange={() => {
            if (activityAllDay) enableAllDay();
          }}
        />
        All-day activity
      </label>

      {#if recurrence !== "none" && !activityAllDay}
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <fieldset class="fieldset">
            <label class="label" for="planner-interval">Repeat every</label>
            <input
              id="planner-interval"
              type="number"
              min="1"
              max="52"
              class="input w-full"
              bind:value={recurrenceInterval}
              required
            />
          </fieldset>
          <fieldset class="fieldset">
            <label class="label" for="planner-until">Repeat through</label>
            <input
              id="planner-until"
              type="date"
              class="input w-full"
              bind:value={recurrenceUntil}
              required
            />
          </fieldset>
        </div>
      {/if}

      <fieldset class="fieldset">
        <label class="label" for="planner-resource">Reserve resource (optional)</label>
        <select
          id="planner-resource"
          class="select w-full"
          bind:value={activityResourceId}
        >
          <option value="">No resource</option>
          {#each filteredResources as resource (resource.id)}
            <option value={resource.id}>
              {resource.name} · {resource.resource_type}
            </option>
          {/each}
        </select>
      </fieldset>

      {#if composerError}
        <p
          class="rounded-lg border border-error/20 bg-error/5 px-3 py-2 text-sm text-error"
          role="alert"
        >
          {composerError}
        </p>
      {/if}

      <Dialog.Footer class="mt-2 gap-2">
        <button
          type="button"
          onclick={() => (activityOpen = false)}
          class="btn btn-outline border-base-300 btn-sm"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={activitySaving || !canManage}
          class="btn btn-primary btn-sm gap-1.5"
        >
          {@render plusIcon("size-4")}
          {activitySaving ? "Saving…" : "Create activity"}
        </button>
      </Dialog.Footer>
    </form>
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

  .planner-view-trigger {
    display: flex;
    width: 11.75rem;
    min-height: 2rem;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    border: 1px solid var(--color-base-300);
    border-radius: var(--radius-selector);
    background: var(--color-base-100);
    color: var(--color-base-content);
    cursor: pointer;
    font-size: 0.875rem;
    font-weight: 500;
    padding: 0.35rem 0.65rem;
  }

  .planner-view-trigger:hover {
    border-color: color-mix(in oklab, var(--color-primary) 45%, var(--color-base-300));
  }

  .planner-view-trigger:focus-visible {
    outline: 3px solid color-mix(in oklab, var(--color-primary) 70%, transparent);
    outline-offset: 2px;
  }

  .planner-view-trigger::after {
    width: 0.48rem;
    height: 0.48rem;
    flex: 0 0 auto;
    border-right: 2px solid currentColor;
    border-bottom: 2px solid currentColor;
    content: "";
    opacity: 0.62;
    transform: translateY(-0.1rem) rotate(45deg);
    transition: transform 160ms ease;
  }

  .planner-view-trigger.open::after {
    transform: translateY(0.12rem) rotate(225deg);
  }

  .planner-view-menu {
    width: 11.75rem;
  }

  .planner-view-option {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    border-radius: calc(var(--radius-box) - 0.25rem);
    cursor: pointer;
    font-size: 0.875rem;
    font-weight: 500;
    padding: 0.55rem 0.65rem;
  }

  .planner-view-option:hover {
    background: var(--color-base-200);
  }

  .planner-view-option.selected {
    background: color-mix(in oklab, var(--color-primary) 18%, var(--color-base-100));
    color: var(--color-primary);
  }

  .planner-view-option:focus-within {
    outline: none;
  }

  .calendar-weeks {
    min-width: 660px;
  }

  .calendar-week {
    position: relative;
  }

  .calendar-week-cells {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
  }

  .calendar-event-layer {
    position: absolute;
    z-index: 2;
    inset: 2.35rem 0 0.45rem;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    grid-template-rows: repeat(3, 1.22rem);
    row-gap: 0.2rem;
    pointer-events: none;
  }

  .calendar-span {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 0.3rem;
    overflow: hidden;
    margin-inline: 0.15rem;
    border: 1px solid color-mix(in oklab, var(--activity-color) 42%, var(--color-base-300));
    border-radius: var(--radius-selector);
    background: color-mix(in oklab, var(--activity-color) 36%, var(--color-base-100));
    color: var(--color-base-content);
    cursor: pointer;
    font-size: 0.75rem;
    font-weight: 650;
    line-height: 1;
    padding: 0 0.4rem;
    pointer-events: auto;
    justify-content: center;
    text-align: center;
    transition:
      border-color 160ms ease,
      background-color 160ms ease;
  }

  .calendar-span:hover {
    border-color: color-mix(in oklab, var(--activity-color) 70%, var(--color-base-300));
    background: color-mix(in oklab, var(--activity-color) 48%, var(--color-base-100));
  }

  .calendar-span:focus-visible {
    outline: 3px solid var(--color-primary);
    outline-offset: 1px;
  }


  .calendar-overflow {
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    margin-inline: 0.15rem;
    border: 1px dashed var(--color-base-300);
    border-radius: var(--radius-selector);
    background: var(--color-base-200);
    color: var(--color-base-content);
    cursor: pointer;
    font-size: 0.75rem;
    font-weight: 700;
    line-height: 1;
    padding: 0 0.4rem;
    pointer-events: auto;
  }

  .calendar-overflow:hover {
    background: var(--color-base-300);
  }

  .calendar-overflow:focus-visible {
    outline: 3px solid var(--color-primary);
    outline-offset: 1px;
  }

  .calendar-span.continues-before {
    margin-left: 0;
    border-start-start-radius: 0;
    border-end-start-radius: 0;
  }

  .calendar-span.continues-after {
    margin-right: 0;
    border-start-end-radius: 0;
    border-end-end-radius: 0;
  }

  .resource-board {
    min-width: 67rem;
  }

  .resource-board-header,
  .resource-board-row {
    display: grid;
    grid-template-columns: 16rem repeat(7, minmax(0, 1fr));
  }

  .resource-board-header {
    border-bottom: 1px solid var(--color-base-300);
    background: var(--color-base-200);
  }

  .resource-board-corner {
    display: flex;
    align-items: center;
    padding: 0.7rem 0.9rem;
    font-size: 0.875rem;
    font-weight: 700;
  }

  .resource-day-cell-heading {
    min-width: 0;
    border-left: 1px solid var(--color-base-300);
  }

  .resource-day-heading {
    display: flex;
    width: 100%;
    min-width: 0;
    flex-direction: column;
    align-items: center;
    gap: 0.1rem;
    padding: 0.55rem 0.35rem;
    color: var(--color-base-content);
  }

  .resource-day-heading:hover {
    background: color-mix(in oklab, var(--color-primary) 8%, transparent);
  }

  .resource-day-heading.selected {
    background: color-mix(in oklab, var(--color-primary) 15%, transparent);
    color: var(--color-primary);
  }

  .resource-day-weekday {
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: normal;
    text-transform: uppercase;
  }

  .resource-day-date {
    font-size: 0.875rem;
    font-weight: 650;
  }

  .resource-board-row {
    min-height: 4.75rem;
    border-bottom: 1px solid var(--color-base-300);
    background: var(--color-base-100);
  }

  .resource-row-label {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 0.65rem;
    border-right: 1px solid var(--color-base-300);
    padding: 0.7rem 0.8rem;
  }

  .resource-avatar {
    display: inline-flex;
    width: 2.2rem;
    height: 2.2rem;
    flex: 0 0 2.2rem;
    align-items: center;
    justify-content: center;
    border-radius: 999px;
    background: color-mix(in oklab, var(--color-primary) 13%, var(--color-base-100));
    color: var(--color-primary);
    font-size: 0.875rem;
    font-weight: 800;
  }

  .resource-row-timeline {
    position: relative;
    grid-column: 2 / -1;
    min-width: 0;
    min-height: calc(var(--lane-count) * 1.9rem + 0.5rem);
  }

  .resource-day-cells {
    position: absolute;
    inset: 0;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
  }

  .resource-day-cells span + span {
    border-left: 1px solid color-mix(in oklab, var(--color-base-300) 70%, transparent);
  }

  .resource-day-cells span.selected-day {
    background: color-mix(in oklab, var(--color-primary) 6%, transparent);
  }

  .resource-event-grid {
    position: absolute;
    inset: 0.35rem 0;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    grid-template-rows: repeat(var(--lane-count), 1.55rem);
    row-gap: 0.3rem;
    pointer-events: none;
  }

  .resource-event {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 0.4rem;
    overflow: hidden;
    margin-inline: 0.2rem;
    border: 1px solid color-mix(in oklab, var(--activity-color) 42%, var(--color-base-300));
    border-radius: var(--radius-selector);
    background: color-mix(in oklab, var(--activity-color) 24%, var(--color-base-100));
    color: var(--color-base-content);
    cursor: pointer;
    font-size: 0.8125rem;
    font-weight: 650;
    line-height: 1;
    padding: 0 0.45rem;
    pointer-events: auto;
    text-align: start;
    transition:
      border-color 160ms ease,
      background-color 160ms ease;
  }

  .resource-event:hover {
    border-color: color-mix(in oklab, var(--activity-color) 70%, var(--color-base-300));
    background: color-mix(in oklab, var(--activity-color) 34%, var(--color-base-100));
  }

  .resource-event:focus-visible {
    outline: 3px solid var(--color-primary);
    outline-offset: 1px;
  }

  .resource-event-time {
    flex: 0 0 auto;
    color: color-mix(in oklab, var(--color-base-content) 68%, transparent);
    font-size: 0.75rem;
    font-weight: 700;
  }

  .resource-event.continues-before {
    margin-left: 0;
    border-start-start-radius: 0;
    border-end-start-radius: 0;
  }

  .resource-event.continues-after {
    margin-right: 0;
    border-start-end-radius: 0;
    border-end-end-radius: 0;
  }

  .resource-board-empty {
    grid-column: 1 / -1;
    padding: 4rem 1.5rem;
    text-align: center;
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

    .calendar-weeks {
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
