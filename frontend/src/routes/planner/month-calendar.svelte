<script lang="ts">
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import CalendarCell from "./calendar-cell.svelte";
  import type { PlannerActivity } from "$lib/workspaces/types";
  import {
    activityCoversDate,
    dateKey,
    segmentsForWindow,
    weekdayNames,
    type ActivitySegment,
  } from "./planner-date-utils.js";

  type CalendarCellData = {
    date: Date;
    key: string;
    inMonth: boolean;
    activities: PlannerActivity[];
  };

  type CalendarWeek = {
    key: string;
    cells: CalendarCellData[];
    segments: ActivitySegment[];
    laneCount: number;
    overflowColumns: number[];
  };

  interface Props {
    activities: PlannerActivity[];
    month: Date;
    loading: boolean;
    selectedDate?: string;
    activityTimeLabel: (activity: PlannerActivity) => string;
    onOpenActivity: (activity: PlannerActivity) => void;
    onSelectDay?: (key: string) => void;
  }

  let {
    activities,
    month,
    loading,
    selectedDate = $bindable(""),
    activityTimeLabel,
    onOpenActivity,
    onSelectDay,
  }: Props = $props();

  const monthCells = $derived.by(() => {
    const first = new Date(month.getFullYear(), month.getMonth(), 1);
    const offset = (first.getDay() + 6) % 7;
    const start = new Date(first);
    start.setDate(first.getDate() - offset);

    return Array.from({ length: 42 }, (_, index): CalendarCellData => {
      const date = new Date(start);
      date.setDate(start.getDate() + index);
      const key = dateKey(date);
      return {
        date,
        key,
        inMonth: date.getMonth() === month.getMonth(),
        activities: activities.filter((activity) =>
          activityCoversDate(activity, key),
        ),
      };
    });
  });

  const calendarWeeks = $derived.by(() => {
    const weeks: CalendarWeek[] = [];
    for (let weekIndex = 0; weekIndex < 6; weekIndex += 1) {
      const cells = monthCells.slice(weekIndex * 7, weekIndex * 7 + 7);
      if (cells.length < 7 || !cells.some((cell) => cell.inMonth)) continue;
      const layout = segmentsForWindow(activities, cells[0].key, cells[6].key);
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
</script>

<div class="calendar-wrap">
  <div class="calendar-grid weekday-row">
    {#each weekdayNames as day (day)}
      <div class="weekday-label">{day}</div>
    {/each}
  </div>
  {#if loading}
    <div class="calendar-grid calendar-loading-grid">
      {#each Array.from({ length: 42 }) as _, index (index)}
        <div class="calendar-skeleton-cell">
          <Skeleton class="h-4 w-5" aria-hidden="true"></Skeleton>
        </div>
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
                onclick={() => {
                  selectedDate = cell.key;
                  onSelectDay?.(cell.key);
                }}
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
                onclick={() => onOpenActivity(segment.activity)}
              >
                <span class="truncate">{segment.activity.title}</span>
              </button>
            {/each}
            {#each week.overflowColumns as column (`${week.key}:overflow:${column}`)}
              {@const day = week.cells[column - 1]}
              {@const overflowLabel = `Show all activity for ${day.date.toLocaleDateString("en-US", { month: "short", day: "numeric" })}`}
              <button
                type="button"
                class="calendar-overflow"
                style={`grid-column: ${column}; grid-row: 3;`}
                title={overflowLabel}
                aria-label={overflowLabel}
                onclick={() => {
                  selectedDate = day.key;
                  onSelectDay?.(day.key);
                }}
              >
                …
              </button>
            {/each}
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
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

  @media (max-width: 49.999rem), (min-width: 70rem) {
    .calendar-wrap {
      flex: 1;
      min-block-size: 0;
      display: flex;
      flex-direction: column;
      --calendar-cell-min-height: 0rem;
    }

    .calendar-weeks {
      flex: 1;
      min-block-size: 0;
      display: flex;
      flex-direction: column;
    }

    .calendar-week {
      flex: 1;
      min-block-size: 0;
      display: flex;
    }

    .calendar-week-cells {
      flex: 1;
      grid-template-rows: minmax(0, 1fr);
    }

    .calendar-loading-grid {
      flex: 1;
      min-block-size: 0;
      grid-auto-rows: 1fr;
    }
  }

  .calendar-event-layer {
    position: absolute;
    z-index: 2;
    inset: 2.1rem 0 0.3rem;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    grid-template-rows: repeat(3, minmax(0, 1.05rem));
    align-content: start;
    row-gap: 0.15rem;
    overflow: hidden;
    pointer-events: none;
  }

  .calendar-span {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 0.3rem;
    overflow: hidden;
    margin-inline: 0.15rem;
    border: 1px solid
      color-mix(in oklab, var(--activity-color) 42%, var(--color-border));
    border-radius: var(--radius-lg);
    background: color-mix(
      in oklab,
      var(--activity-color) 36%,
      var(--color-card)
    );
    color: var(--color-foreground);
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
    border-color: color-mix(
      in oklab,
      var(--activity-color) 70%,
      var(--color-border)
    );
    background: color-mix(
      in oklab,
      var(--activity-color) 48%,
      var(--color-card)
    );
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
    border: 1px dashed var(--color-border);
    border-radius: var(--radius-lg);
    background: var(--color-muted);
    color: var(--color-foreground);
    cursor: pointer;
    font-size: 0.75rem;
    font-weight: 700;
    line-height: 1;
    padding: 0 0.4rem;
    pointer-events: auto;
  }

  .calendar-overflow:hover {
    background: var(--color-border);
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

  .calendar-wrap {
    overflow-x: auto;
  }

  .calendar-grid {
    display: grid;
    min-width: 660px;
    grid-template-columns: repeat(7, minmax(0, 1fr));
  }

  .weekday-row {
    border-bottom: 1px solid var(--color-border);
    background: var(--color-muted);
  }

  .weekday-label {
    padding: 0.7rem 0.75rem;
    color: color-mix(in oklab, var(--color-foreground) 62%, transparent);
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: normal;
    text-transform: uppercase;
  }

  .calendar-skeleton-cell {
    display: flex;
    min-height: 7.2rem;
    align-items: flex-start;
    justify-content: flex-end;
    padding: 0.8rem;
    border-right: 1px solid var(--color-border);
    border-bottom: 1px solid var(--color-border);
    background: var(--color-card);
  }

  .calendar-skeleton-cell:nth-child(7n) {
    border-right: 0;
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

    .calendar-skeleton-cell {
      min-height: 4.65rem;
      padding: 0.28rem;
    }
  }
</style>
