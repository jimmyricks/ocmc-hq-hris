<script lang="ts">
  import CalendarDaysIcon from "$lib/components/icons/hero/calendar-days.svelte";
  import type { PlannerActivity } from "$lib/workspaces/types";
  import {
    activityCoversRange,
    activityStartDate,
    activityTime,
    dateKey,
  } from "./planner-date-utils.js";

  interface Props {
    activities: PlannerActivity[];
    month: Date;
    loading: boolean;
    activitySubtitle: (activity: PlannerActivity) => string;
    onOpenActivity: (activity: PlannerActivity) => void;
  }

  let {
    activities,
    month,
    loading,
    activitySubtitle,
    onOpenActivity,
  }: Props = $props();

  const monthActivities = $derived(
    activities
      .filter((activity) =>
        activityCoversRange(
          activity,
          dateKey(new Date(month.getFullYear(), month.getMonth(), 1)),
          dateKey(new Date(month.getFullYear(), month.getMonth() + 1, 0)),
        ),
      )
      .sort((a, b) => activityTime(a) - activityTime(b)),
  );
</script>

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
        class="flex w-full items-center gap-4 px-5 py-4 text-left transition hover:bg-base-200"
        onclick={() => onOpenActivity(activity)}
      >
        <span
          class="agenda-date shrink-0 rounded-xl px-3 py-2 text-center"
          style="--task-color: {activity.workspace.color}"
        >
          <span
            class="block text-xs font-semibold uppercase tracking-normal"
          >
            {activityStartDate(activity).toLocaleDateString("en-US", {
              month: "short",
            })}
          </span>
          <span class="block text-lg font-semibold leading-none">
            {activityStartDate(activity).getDate()}
          </span>
        </span>
        <span class="min-w-0 flex-1">
          <span class="block truncate text-sm font-semibold">
            {activity.title}
          </span>
          <span
            class="mt-1 block truncate text-xs text-base-content/60"
          >
            {activitySubtitle(activity)}
          </span>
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

<style>
  .agenda-date {
    min-width: 3.2rem;
    background: color-mix(
      in oklab,
      var(--task-color) 10%,
      var(--color-base-100)
    );
    color: var(--color-base-content);
  }
</style>
