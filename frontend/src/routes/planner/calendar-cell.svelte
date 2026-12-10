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
    position: relative;
    min-width: 0;
    min-height: var(--calendar-cell-min-height, 7.2rem);
    padding: 0.6rem 0.55rem 0.5rem;
    border-right: 1px solid var(--color-base-300);
    border-bottom: 1px solid var(--color-base-300);
    background: var(--color-base-100);
  }

  .calendar-cell:nth-child(7n) {
    border-right: 0;
  }

  .calendar-cell:hover {
    background: var(--color-base-200);
  }

  .calendar-cell.outside {
    background: var(--color-base-200);
  }

  .calendar-cell.outside .day-number {
    color: color-mix(in oklab, var(--color-base-content) 62%, transparent);
  }

  .calendar-cell.selected {
    z-index: 1;
    box-shadow: inset 0 0 0 2px var(--color-primary);
  }

  .day-number {
    position: absolute;
    top: 0.6rem;
    left: 0.55rem;
    display: inline-flex;
    width: 1.7rem;
    height: 1.7rem;
    align-items: center;
    justify-content: center;
    border-radius: 999px;
    color: var(--color-base-content);
    font-size: 0.75rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }

  .calendar-cell.today .day-number {
    background: var(--color-primary);
    color: var(--color-primary-content);
  }

  .calendar-cell.selected .day-number {
    color: var(--color-base-content);
    font-weight: 800;
  }

  .calendar-cell.today.selected .day-number {
    background: var(--color-primary);
    color: var(--color-primary-content);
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
