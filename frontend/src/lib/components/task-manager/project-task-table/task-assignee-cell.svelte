<script lang="ts">
  import TaskAssigneeAvatar from "./task-assignee-avatar.svelte";

  let { name, userId }: { name?: string | null; userId?: string | null } = $props();
</script>

{#if name}
  <div class="flex min-w-0 items-center gap-2">
    <TaskAssigneeAvatar {name} {userId} />
    <span class="min-w-0 truncate">{name}</span>
  </div>
{:else}
  <span class="text-foreground/60">Unassigned</span>
{/if}
