<script lang="ts">
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { initials } from "$lib/task-manager/utils.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";

  let { name, userId }: { name?: string | null; userId?: string | null } = $props();

  const src = $derived(avatarUrlForUser(userId));
</script>

<Avatar.Root class="size-7" aria-hidden="true">
  {#if src}
    <Avatar.Image {src} alt={name ?? ""} />
  {/if}
  <Avatar.Fallback seed={name ?? userId} class="text-xs">{name ? initials(name) : "—"}</Avatar.Fallback>
</Avatar.Root>
