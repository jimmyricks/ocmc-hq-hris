<script lang="ts">
  import { onDestroy, tick } from "svelte";
  import CheckIcon from "@lucide/svelte/icons/check";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import UsersIcon from "@lucide/svelte/icons/users";
  import * as Command from "$lib/components/ui/command/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import * as Popover from "$lib/components/ui/popover/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import type { User } from "$lib/task-manager/types.js";
  import { cn } from "$lib/utils.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";

  let {
    value = $bindable(""),
    selectedLabel = "",
    fetchOptions,
    onSelect,
    onSelectAll,
    id = "user-lookup",
    placeholder = "Search users...",
    disabled = false,
    includeAllOption = false,
    allLabel = "All",
    showAvatars = false,
    ariaLabel,
    name,
    size = "sm",
    invalid = false,
    ariaDescribedby,
    clearOnInput = false,
  }: {
    value?: string;
    selectedLabel?: string;
    fetchOptions: (search: string) => Promise<User[]>;
    onSelect?: (user: User) => void;
    onSelectAll?: () => void;
    id?: string;
    placeholder?: string;
    disabled?: boolean;
    includeAllOption?: boolean;
    allLabel?: string;
    showAvatars?: boolean;
    ariaLabel?: string;
    name?: string;
    size?: "sm" | "md";
    invalid?: boolean;
    ariaDescribedby?: string;
    clearOnInput?: boolean;
  } = $props();

  let query = $state("");
  let options = $state<User[]>([]);
  let open = $state(false);
  let searching = $state(false);
  let lookupError = $state(false);
  let selectedUser = $state<User | null>(null);
  let requestId = 0;
  let debounceTimer: ReturnType<typeof setTimeout> | undefined;
  let triggerRef = $state<HTMLButtonElement>(null!);

  const selectedName = $derived(
    selectedUser?.id === value
      ? selectedUser.full_name || selectedUser.username || selectedUser.email
      : "",
  );
  const displayLabel = $derived(
    value === "all" ? allLabel : selectedLabel || selectedName,
  );

  onDestroy(() => {
    clearTimeout(debounceTimer);
    requestId += 1;
  });

  async function loadOptions(search: string) {
    const request = ++requestId;
    searching = true;
    lookupError = false;
    try {
      const results = await fetchOptions(search);
      if (request === requestId) options = results;
    } catch {
      if (request === requestId) {
        options = [];
        lookupError = true;
      }
    } finally {
      if (request === requestId) searching = false;
    }
  }

  function scheduleSearch(search: string) {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => void loadOptions(search), 250);
  }

  function handleInput(event: Event) {
    query = (event.currentTarget as HTMLInputElement).value;
    if (clearOnInput && value) value = "";
    scheduleSearch(query);
  }

  function closeAndFocusTrigger() {
    open = false;
    tick().then(() => triggerRef?.focus());
  }

  function selectOption(user: User) {
    clearTimeout(debounceTimer);
    requestId += 1;
    selectedUser = user;
    value = user.id;
    query = "";
    onSelect?.(user);
    closeAndFocusTrigger();
  }

  function selectAll() {
    clearTimeout(debounceTimer);
    requestId += 1;
    selectedUser = null;
    value = "all";
    query = "";
    onSelectAll?.();
    closeAndFocusTrigger();
  }

  function handleOpenChange(next: boolean) {
    open = next;
    if (next) {
      query = "";
      void loadOptions("");
    }
  }

  function initials(name: string): string {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "?";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return parts
      .slice(0, 2)
      .map((part) => part[0])
      .join("")
      .toUpperCase();
  }
</script>

<div class="w-full">
  <Popover.Root bind:open onOpenChange={handleOpenChange}>
    <Popover.Trigger bind:ref={triggerRef}>
      {#snippet child({ props })}
        <Button
          {...props}
          {id}
          variant="outline"
          size={size === "sm" ? "sm" : "default"}
          role="combobox"
          aria-label={ariaLabel}
          aria-expanded={open}
          aria-invalid={invalid}
          aria-describedby={ariaDescribedby}
          {disabled}
          class={cn(
            "w-full justify-between font-normal",
            !displayLabel && "text-muted-foreground",
            invalid && "border-destructive text-destructive",
          )}
        >
          <span class="flex min-w-0 flex-1 items-center gap-2 text-start">
            {#if showAvatars && displayLabel}
              {@const triggerAvatar = avatarUrlForUser(value)}
              <Avatar.Root class="size-5" aria-hidden="true">
                {#if triggerAvatar}
                  <Avatar.Image src={triggerAvatar} alt={displayLabel} />
                {/if}
                <Avatar.Fallback seed={displayLabel} class="text-[10px]">{initials(displayLabel)}</Avatar.Fallback>
              </Avatar.Root>
            {/if}
            <span class="truncate">{displayLabel || placeholder}</span>
          </span>
          <ChevronDownIcon class="text-muted-foreground" aria-hidden="true" />
        </Button>
      {/snippet}
    </Popover.Trigger>
    <Popover.Content class="w-80 max-w-[calc(100vw-2rem)] p-0" align="start">
      <Command.Root shouldFilter={false}>
        <Command.Input
          bind:value={query}
          placeholder={placeholder}
          oninput={handleInput}
          autocomplete="off"
          autocorrect="off"
          autocapitalize="none"
          spellcheck={false}
        />
        <Command.List>
          {#if searching && !options.length}
            <Command.Loading>
              <span class="flex items-center gap-2 text-muted-foreground">
                <Spinner class="size-3.5" /> Searching...
              </span>
            </Command.Loading>
          {:else if lookupError}
            <Command.Empty>Unable to load users.</Command.Empty>
          {:else if !options.length}
            <Command.Empty>No members found.</Command.Empty>
          {/if}
          <Command.Group>
            {#if includeAllOption}
              <Command.Item value="__all" data-checked={value === "all"} onSelect={selectAll}>
                <UsersIcon class="text-muted-foreground" aria-hidden="true" />
                <span class="min-w-0 flex-1 truncate font-medium">{allLabel}</span>
                {#if value === "all"}
                  <CheckIcon class="ml-auto text-primary" aria-hidden="true" />
                {/if}
              </Command.Item>
            {/if}
            {#each options as user (user.id)}
              {@const label = user.full_name || user.username || user.email}
              <Command.Item
                value={user.id}
                keywords={[label, user.username, user.email].filter((keyword): keyword is string => Boolean(keyword))}
                data-checked={value === user.id}
                onSelect={() => selectOption(user)}
              >
                {#if showAvatars}
                  <Avatar.Root class="size-7">
                    {#if user.avatar_url}
                      <Avatar.Image src={user.avatar_url} alt={label} />
                    {/if}
                    <Avatar.Fallback seed={label} class="text-xs">{initials(label)}</Avatar.Fallback>
                  </Avatar.Root>
                {/if}
                <span class="min-w-0 flex-1 truncate font-medium">{label}</span>
                {#if value === user.id}
                  <CheckIcon class="ml-auto text-primary" aria-hidden="true" />
                {/if}
              </Command.Item>
            {/each}
          </Command.Group>
        </Command.List>
      </Command.Root>
    </Popover.Content>
  </Popover.Root>
  {#if name}
    <input type="hidden" {name} {value} {disabled} />
  {/if}
</div>
