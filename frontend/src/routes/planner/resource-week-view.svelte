<script lang="ts">
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";
  import CalendarDaysIcon from "$lib/components/icons/hero/calendar-days.svelte";
  import type { PlannerActivity } from "$lib/workspaces/types";
  import {
    activityCoversRange,
    addDaysToKey,
    parsePlannerDate,
    segmentsForWindow,
    weekdayNames,
  } from "./planner-date-utils.js";

  type ResourceTarget = {
    id: string;
    group: "person" | "resource" | "team" | "workspace";
    name: string;
  };

  interface Props {
    activities: PlannerActivity[];
    directoryUsers: Array<{ id: string; username: string; full_name: string }>;
    resourceWeekStartKey: string;
    resourceWeekEndKey: string;
    resourceWeekHeading: string;
    loading: boolean;
    selectedDate?: string;
    activityTimeLabel: (activity: PlannerActivity) => string;
    onOpenActivity: (activity: PlannerActivity) => void;
  }

  let {
    activities,
    directoryUsers,
    resourceWeekStartKey,
    resourceWeekEndKey,
    resourceWeekHeading,
    loading,
    selectedDate = $bindable(""),
    activityTimeLabel,
    onOpenActivity,
  }: Props = $props();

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
        activities: [],
      });
    }
    for (const activity of activities) {
      if (
        !activityCoversRange(activity, resourceWeekStartKey, resourceWeekEndKey)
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

  function activityResourceTargets(
    activity: PlannerActivity,
  ): ResourceTarget[] {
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
            }
          : {
              id: "person:unassigned",
              group: "person",
              name: "Unassigned tasks",
            },
      ];
    }

    const targets: ResourceTarget[] = activity.resources.map((resource) => ({
      id: `resource:${resource.id}`,
      group: "resource",
      name: resource.name,
    }));
    if (activity.team) {
      targets.push({
        id: `team:${activity.team.id}`,
        group: "team",
        name: activity.team.name,
      });
    }
    if (targets.length === 0) {
      targets.push({
        id: `workspace:${activity.workspace.id}`,
        group: "workspace",
        name: activity.workspace.name,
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
</script>

<div class="resource-board-wrap overflow-x-auto">
  {#if loading}
    <div class="space-y-3 p-4 sm:p-5">
      {#each Array.from({ length: 4 }) as _, index (index)}
        <Skeleton class="h-20 w-full" aria-hidden="true"></Skeleton>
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
          <CalendarDaysIcon class="mx-auto size-8 text-foreground/40" />
          <p class="mt-3 font-semibold">No scheduled work this week</p>
          <p class="mt-1 text-sm text-foreground/60">
            Assigned tasks, resources, teams, and department activities
            will appear here.
          </p>
        </div>
      {:else}
        {#each resourceWeekRows as row (row.id)}
          {@const personAvatar = row.id.startsWith("person:")
            ? avatarUrlForUser(row.id.slice("person:".length))
            : undefined}
          <div
            class="resource-board-row"
            role="row"
            aria-labelledby="resource-row-{row.id}"
          >
            <div class="resource-row-label" role="rowheader">
              <Avatar.Root class="size-9" aria-hidden="true">
                {#if personAvatar}
                  <Avatar.Image src={personAvatar} alt={row.name} />
                {/if}
                <Avatar.Fallback seed={row.name} class="text-sm font-bold">
                  {resourceInitials(row.name)}
                </Avatar.Fallback>
              </Avatar.Root>
              <span class="min-w-0">
                <span
                  id="resource-row-{row.id}"
                  class="block truncate font-semibold"
                  title={row.name}
                >
                  {row.name}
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
                  <span class:selected-day={day.key === selectedDate}
                  ></span>
                {/each}
              </div>
              <div class="resource-event-grid">
                {#each row.segments as segment (segment.key)}
                  <button
                    type="button"
                    class={`resource-event${segment.continuesBefore ? " continues-before" : ""}${segment.continuesAfter ? " continues-after" : ""}`}
                    style={`--activity-color: ${segment.activity.workspace.color}; grid-column: ${segment.startColumn} / ${segment.endColumn + 1}; grid-row: ${segment.lane + 1};`}
                    title={`${segment.activity.title} · ${activityTimeLabel(segment.activity)}`}
                    onclick={() => onOpenActivity(segment.activity)}
                  >
                    {#if compactActivityTime(segment.activity)}
                      <span class="resource-event-time">
                        {compactActivityTime(segment.activity)}
                      </span>
                    {/if}
                    <span class="truncate">
                      {segment.activity.title}
                    </span>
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

<style>
  .resource-board {
    min-width: 67rem;
  }

  .resource-board-header,
  .resource-board-row {
    display: grid;
    grid-template-columns: 16rem repeat(7, minmax(0, 1fr));
  }

  .resource-board-header {
    border-bottom: 1px solid var(--color-border);
    background: var(--color-muted);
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
    border-left: 1px solid var(--color-border);
  }

  .resource-day-heading {
    display: flex;
    width: 100%;
    min-width: 0;
    flex-direction: column;
    align-items: center;
    gap: 0.1rem;
    padding: 0.55rem 0.35rem;
    color: var(--color-foreground);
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
    border-bottom: 1px solid var(--color-border);
    background: var(--color-card);
  }

  .resource-row-label {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 0.65rem;
    border-right: 1px solid var(--color-border);
    padding: 0.7rem 0.8rem;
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
    border-left: 1px solid
      color-mix(in oklab, var(--color-border) 70%, transparent);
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
    border: 1px solid
      color-mix(in oklab, var(--activity-color) 42%, var(--color-border));
    border-radius: var(--radius-lg);
    background: color-mix(
      in oklab,
      var(--activity-color) 24%,
      var(--color-card)
    );
    color: var(--color-foreground);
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
    border-color: color-mix(
      in oklab,
      var(--activity-color) 70%,
      var(--color-border)
    );
    background: color-mix(
      in oklab,
      var(--activity-color) 34%,
      var(--color-card)
    );
  }

  .resource-event:focus-visible {
    outline: 3px solid var(--color-primary);
    outline-offset: 1px;
  }

  .resource-event-time {
    flex: 0 0 auto;
    color: color-mix(in oklab, var(--color-foreground) 68%, transparent);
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

  @media (min-width: 70rem) {
    .resource-board-wrap {
      flex: 1;
      min-block-size: 0;
      overflow-y: auto;
    }

    .resource-board {
      display: flex;
      min-block-size: 100%;
      flex-direction: column;
    }

    .resource-board-header {
      flex-shrink: 0;
    }

    .resource-board-row {
      flex: 1 0 auto;
    }
  }
</style>
