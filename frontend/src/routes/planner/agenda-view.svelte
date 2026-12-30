<script lang="ts">
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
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

<div class="agenda-list">
  {#if loading}
    <div class="space-y-4 p-6">
      {#each Array.from({ length: 5 }) as _, i (i)}
        <Skeleton class="h-14 w-full" aria-hidden="true"></Skeleton>
      {/each}
    </div>
  {:else if monthActivities.length === 0}
    <Empty.Root class="m-6 border">
      <Empty.Header>
        <Empty.Media variant="icon">
          <CalendarDaysIcon />
        </Empty.Media>
        <Empty.Title>A clear month ahead</Empty.Title>
        <Empty.Description>
          Scheduled tasks, plans, and sessions will appear here.
        </Empty.Description>
      </Empty.Header>
    </Empty.Root>
  {:else}
    <Item.Group class="gap-0 divide-y divide-border/70">
      {#each monthActivities as activity (activity.id)}
        <Item.Root role="listitem" class="w-full rounded-none px-5 py-4 text-left hover:bg-muted">
          {#snippet child({ props })}
            <button
              type="button"
              {...props}
              onclick={() => onOpenActivity(activity)}
            >
              <Item.Media class="shrink-0">
                <span
                  class="agenda-date rounded-xl px-3 py-2 text-center"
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
              </Item.Media>
              <Item.Content class="min-w-0">
                <Item.Title class="w-full truncate">
                  {activity.title}
                </Item.Title>
                <Item.Description class="truncate">
                  {activitySubtitle(activity)}
                </Item.Description>
              </Item.Content>
              <Item.Actions class="ml-auto hidden shrink-0 items-center gap-2 sm:flex">
                <Badge variant="secondary">
                  {activity.workspace.name}
                </Badge>
              </Item.Actions>
            </button>
          {/snippet}
        </Item.Root>
      {/each}
    </Item.Group>
  {/if}
</div>

<style>
  .agenda-date {
    min-width: 3.2rem;
    background: color-mix(
      in oklab,
      var(--task-color) 10%,
      var(--color-card)
    );
    color: var(--color-foreground);
  }

  @media (min-width: 70rem) {
    .agenda-list {
      flex: 1;
      min-block-size: 0;
      overflow-y: auto;
    }
  }
</style>
