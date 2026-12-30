<script lang="ts">
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import type { DashboardDailyActivity } from "$lib/api/dashboard";

  let {
    activity,
    loading = false,
  }: {
    activity: DashboardDailyActivity | null;
    loading?: boolean;
  } = $props();

  type HeatCell = {
    date: Date;
    count: number;
    level: number;
    label: string;
  };

  const WEEKDAYS = 7;
  const CELL_REM = 0.8;
  const CELL_GAP_PX = 3;
  // .activity-heatmap padding-inline (0.25rem each side)
  const BLOCK_PADDING_PX = 8;

  function parseDay(value: string): Date {
    const [year, month, day] = value.split("-").map(Number);
    return new Date(year, month - 1, day);
  }

  function dayLabel(date: Date): string {
    return date.toLocaleDateString(undefined, {
      weekday: "short",
      month: "short",
      day: "numeric",
    });
  }

  function columnPitchPx(): number {
    if (typeof document === "undefined") return CELL_REM * 16 + CELL_GAP_PX;
    const rem =
      parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    return CELL_REM * rem + CELL_GAP_PX;
  }

  let containerWidth = $state(0);

  let weeks = $derived.by((): (HeatCell | null)[][] => {
    const items = activity?.items ?? [];
    if (items.length === 0) return [];

    const maxCount = Math.max(...items.map((item) => item.count), 1);
    const first = parseDay(items[0].date);

    // Pad with empty leading cells so the grid starts on a Monday.
    const leadBlank = (first.getDay() + 6) % WEEKDAYS;
    const totalCells = leadBlank + items.length;
    const cells: (HeatCell | null)[] = [];
    for (let position = 0; position < totalCells; position += 1) {
      const index = position - leadBlank;
      if (index < 0 || index >= items.length) {
        cells.push(null);
        continue;
      }
      const item = items[index];
      const date = parseDay(item.date);
      const level =
        item.count === 0
          ? 0
          : Math.min(4, Math.max(1, Math.ceil((item.count / maxCount) * 4)));
      cells.push({
        date,
        count: item.count,
        level,
        label:
          item.count === 0
            ? `No tasks completed on ${dayLabel(date)}`
            : `${item.count} task${item.count === 1 ? "" : "s"} completed on ${dayLabel(date)}`,
      });
    }
    // Trailing blanks keep the final week rectangular.
    while (cells.length % WEEKDAYS !== 0) cells.push(null);

    const columns: (HeatCell | null)[][] = [];
    for (let index = 0; index < cells.length; index += WEEKDAYS) {
      columns.push(cells.slice(index, index + WEEKDAYS));
    }
    return columns;
  });

  // Show only as many trailing (most recent) week columns as fit the rail
  // width at the fixed cell size — the window grows on wider layouts.
  let visibleWeeks = $derived.by(() => {
    if (containerWidth <= 0) return weeks;
    const innerWidth = Math.max(0, containerWidth - BLOCK_PADDING_PX);
    const fit = Math.floor((innerWidth + CELL_GAP_PX) / columnPitchPx());
    return weeks.slice(-Math.max(1, Math.min(weeks.length, fit)));
  });

  let visibleStats = $derived.by(() => {
    let total = 0;
    let dayCount = 0;
    for (const week of visibleWeeks) {
      for (const cell of week) {
        if (cell) {
          total += cell.count;
          dayCount += 1;
        }
      }
    }
    return { total, dayCount };
  });
</script>

<div class="rail-block activity-heatmap" bind:clientWidth={containerWidth} data-layout-label="Daily completions section" data-label-placement="center">
  <div class="rail-heading">
    <h2>Daily progress</h2>
    <p>
      {#if activity}
        {visibleStats.total} task{visibleStats.total === 1 ? "" : "s"} completed in the last {visibleStats.dayCount} days.
      {:else}
        Tasks completed across the workspace.
      {/if}
    </p>
  </div>

  {#if loading}
    <Skeleton class="h-24 w-full rounded-xl" aria-hidden="true" />
  {:else if visibleWeeks.length > 0}
    <div
      class="heatmap"
      role="img"
      aria-label="Tasks completed per day for the last {visibleStats.dayCount} days. {visibleStats.total} tasks completed in total."
    >
      {#each visibleWeeks as week, weekIndex (weekIndex)}
        <div class="heatmap-week">
          {#each week as cell, dayIndex (dayIndex)}
            {#if cell}
              <span
                class="heatmap-cell level-{cell.level}"
                data-level={cell.level}
                title={cell.label}
              ></span>
            {:else}
              <span class="heatmap-cell heatmap-cell--empty" aria-hidden="true"></span>
            {/if}
          {/each}
        </div>
      {/each}
    </div>

    <div class="heatmap-legend" aria-hidden="true">
      <span>Less</span>
      {#each [0, 1, 2, 3, 4] as level (level)}
        <span class="heatmap-cell level-{level}"></span>
      {/each}
      <span>More</span>
    </div>
  {/if}
</div>

<style>
  .activity-heatmap {
    display: grid;
    flex-shrink: 0;
    gap: 1rem;
    padding-inline: 0.25rem;
  }

  .rail-heading h2 {
    margin: 0;
    font-size: 1.2rem;
    line-height: 1.2;
    letter-spacing: -0.025em;
  }

  .rail-heading p {
    margin: 0.3rem 0 0;
    color: color-mix(in oklab, var(--foreground) 64%, transparent);
    font-size: 0.925rem;
    line-height: 1.4;
  }

  .heatmap {
    display: flex;
    gap: 3px;
    overflow-x: auto;
    padding-block: 2px;
  }

  .heatmap-week {
    display: grid;
    flex: 0 0 auto;
    grid-template-rows: repeat(7, 0.8rem);
    gap: 3px;
  }

  .heatmap-cell {
    display: block;
    inline-size: 0.8rem;
    block-size: 0.8rem;
    border-radius: 3px;
    background: color-mix(in oklab, var(--muted-foreground) 18%, transparent);
  }

  .heatmap-cell--empty {
    background: transparent;
  }

  .level-1 {
    background: color-mix(in oklab, var(--success) 30%, var(--muted));
  }

  .level-2 {
    background: color-mix(in oklab, var(--success) 55%, var(--muted));
  }

  .level-3 {
    background: color-mix(in oklab, var(--success) 80%, var(--muted));
  }

  .level-4 {
    background: var(--success);
  }

  .heatmap-legend {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 3px;
    color: color-mix(in oklab, var(--foreground) 64%, transparent);
    font-size: 0.8rem;
  }
</style>
