<script lang="ts">
  import type { HTMLButtonAttributes } from "svelte/elements";
  import type { PlannerActivity } from "$lib/workspaces/types";
  import { cn } from "$lib/utils.js";

  type CalendarCellData = {
    date: Date;
    key: string;
    inMonth: boolean;
    activities: PlannerActivity[];
  };

  let {
    cell,
    selected = false,
    today = false,
    class: className,
    ...rest
  }: HTMLButtonAttributes & {
    cell: CalendarCellData;
    selected?: boolean;
    today?: boolean;
    class?: string;
  } = $props();
</script>

<button
  type="button"
  class={cn("calendar-cell group text-left transition", className)}
  class:outside={!cell.inMonth}
  class:selected
  class:today
  class:sunday={cell.date.getDay() === 0}
  class:holiday={cell.activities.some((activity) =>
    ["holiday", "non_working"].includes(activity.kind),
  )}
  aria-label="{cell.date.toLocaleDateString('en-US', {
    month: 'long',
    day: 'numeric',
  })}, {cell.activities.length} activities"
  aria-pressed={selected}
  {...rest}
>
  <span class="day-number">{cell.date.getDate()}</span>
</button>

<style>
  .calendar-cell {
    --planner-blue: color-mix(
      in oklab,
      var(--color-info) 78%,
      var(--color-foreground)
    );
    --planner-red: color-mix(
      in oklab,
      var(--color-destructive) 84%,
      var(--color-foreground)
    );
    position: relative;
    min-width: 0;
    min-height: var(--calendar-cell-min-height, 7.2rem);
    padding: 0.35rem;
    border-right: 1px solid var(--calendar-grid-line, var(--color-border));
    border-bottom: 1px solid var(--calendar-grid-line, var(--color-border));
    background: var(--color-card);
  }

  .calendar-cell:nth-child(7n) {
    border-right: 0;
  }

  .calendar-cell:hover {
    background: var(--color-muted);
  }

  .calendar-cell.outside {
    background: var(--color-muted);
  }

  .calendar-cell.outside .day-number {
    color: color-mix(in oklab, var(--planner-blue) 42%, var(--color-muted-foreground));
  }

  .calendar-cell.outside.sunday .day-number,
  .calendar-cell.outside.holiday .day-number {
    color: color-mix(in oklab, var(--planner-red) 42%, var(--color-muted-foreground));
  }

  .calendar-cell.selected {
    z-index: 1;
    box-shadow: inset 0 0 0 2px var(--planner-red);
  }

  .day-number {
    position: absolute;
    top: 0.35rem;
    left: 0.35rem;
    display: inline-flex;
    width: 1.7rem;
    height: 1.7rem;
    align-items: center;
    justify-content: center;
    border-radius: 0.35rem;
    color: var(--planner-blue);
    font-family: var(--calendar-display-font);
    font-size: 0.86rem;
    font-weight: 750;
    font-variant-numeric: tabular-nums;
  }

  .calendar-cell.sunday .day-number,
  .calendar-cell.holiday .day-number {
    color: var(--planner-red);
  }

  .calendar-cell.today .day-number {
    background: var(--planner-blue);
    color: var(--color-info-foreground);
  }

  .calendar-cell.selected .day-number {
    background: var(--planner-red);
    color: var(--color-destructive-foreground);
    font-weight: 850;
  }

  .calendar-cell.today.selected .day-number {
    background: var(--planner-red);
    color: var(--color-destructive-foreground);
  }

  @media (max-width: 639px) {
    .calendar-cell {
      min-height: var(--calendar-cell-min-height, 7.2rem);
      padding: 0.28rem;
      text-align: left;
    }

    .day-number {
      top: 0.28rem;
      left: 0.28rem;
      width: 1.55rem;
      height: 1.55rem;
    }

  }
</style>
