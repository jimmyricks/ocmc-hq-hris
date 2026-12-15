<script lang="ts">
  import AlertTriangleIcon from "@lucide/svelte/icons/alert-triangle";
  import { formatDueDate } from "$lib/task-manager/utils.js";
  import { cn } from "$lib/utils.js";

  let {
    dueDate,
    emptyLabel = "—",
    class: className,
  }: {
    dueDate?: string | null;
    emptyLabel?: string;
    class?: string;
  } = $props();

  const due = $derived(formatDueDate(dueDate));
</script>

{#if !dueDate}
  <span class={cn("text-foreground/60", className)}>{emptyLabel}</span>
{:else if due.isOverdue}
  <span class={cn("inline-flex items-center gap-1 text-destructive", className)}>
    <span class="sr-only">Deadline: </span>
    <AlertTriangleIcon class="size-3.5" aria-hidden="true" />
    {due.relative}
  </span>
{:else}
  <span class={className}>
    <span class="sr-only">Deadline: </span>
    {due.relative}
  </span>
{/if}
