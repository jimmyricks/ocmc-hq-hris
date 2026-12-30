<script lang="ts">
  import { goto } from "$app/navigation";
  import LogOutIcon from "@lucide/svelte/icons/log-out";
  import UserIcon from "@lucide/svelte/icons/user";
  import { useAppState } from "$lib/app-state.svelte.js";
  import * as Avatar from "$lib/components/ui/avatar";
  import { Button } from "$lib/components/ui/button";
  import * as DropdownMenu from "$lib/components/ui/dropdown-menu";

  let {
    user,
  }: {
    user: {
      name: string;
      email: string;
      avatar?: string | null;
    };
  } = $props();

  const appState = useAppState();

  function initials(name: string) {
    return name
      .split(" ")
      .map((part) => part[0])
      .filter(Boolean)
      .slice(0, 2)
      .join("")
      .toUpperCase();
  }

  function openProfile() {
    goto("/profile");
  }

  function logout() {
    appState.signOut();
    goto("/login");
  }
</script>

<DropdownMenu.Root>
  <DropdownMenu.Trigger>
    {#snippet child({ props })}
      <Button
        {...props}
        variant="ghost"
        class="size-11 rounded-full p-1.5"
        aria-label={`${user.name} profile menu`}
      >
        <Avatar.Root>
          <Avatar.Image src={user.avatar ?? undefined} alt="" />
          <Avatar.Fallback seed={user.name}>{initials(user.name)}</Avatar.Fallback>
        </Avatar.Root>
      </Button>
    {/snippet}
  </DropdownMenu.Trigger>
  <DropdownMenu.Content
    class="min-w-56 rounded-lg"
    side="bottom"
    align="end"
    sideOffset={6}
  >
    <DropdownMenu.Label class="p-0 font-normal">
      <div class="flex items-center gap-2 px-1 py-1.5 text-start text-sm">
        <Avatar.Root>
          <Avatar.Image src={user.avatar ?? undefined} alt="" />
          <Avatar.Fallback seed={user.name}>{initials(user.name)}</Avatar.Fallback>
        </Avatar.Root>
        <div class="grid flex-1 text-start text-sm leading-tight">
          <span class="truncate font-medium">{user.name}</span>
          <span class="truncate text-muted-foreground">{user.email}</span>
        </div>
      </div>
    </DropdownMenu.Label>
    <DropdownMenu.Separator />
    <DropdownMenu.Group>
      <DropdownMenu.Item onclick={openProfile}>
        <UserIcon />
        Profile
      </DropdownMenu.Item>
    </DropdownMenu.Group>
    <DropdownMenu.Separator />
    <DropdownMenu.Group>
      <DropdownMenu.Item variant="destructive" onclick={logout}>
        <LogOutIcon />
        Log out
      </DropdownMenu.Item>
    </DropdownMenu.Group>
  </DropdownMenu.Content>
</DropdownMenu.Root>
