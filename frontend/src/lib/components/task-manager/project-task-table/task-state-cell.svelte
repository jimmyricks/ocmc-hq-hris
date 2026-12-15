<script lang="ts">
  import { Badge } from "$lib/components/ui/badge/index.js";
  import {
    stateBadge,
    stateIcon,
    taskState,
  } from "$lib/task-manager/utils.js";

  let {
    workflowState,
    status,
  }: {
    workflowState?: string | null;
    status?: string | null;
  } = $props();

  const state = $derived(taskState({ workflow_state: workflowState, status }));
  const badge = $derived(
    stateBadge({ workflow_state: workflowState, status }),
  );
  const Icon = $derived(stateIcon(state));
</script>

<Badge variant={badge.badgeVariant}>
  {#if Icon}
    {@const StateIcon = Icon}
    <StateIcon class="size-3.5" aria-hidden="true" />
  {/if}
  <span class="sr-only">Status: </span>
  {badge.label}
</Badge>
