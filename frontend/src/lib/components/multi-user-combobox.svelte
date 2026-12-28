<script lang="ts">
  import { tick } from "svelte";
  import { Combobox } from "bits-ui";
  import CheckIcon from "@lucide/svelte/icons/check";
  import ChevronsUpDownIcon from "@lucide/svelte/icons/chevrons-up-down";
  import XIcon from "@lucide/svelte/icons/x";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import type { User } from "$lib/task-manager/types.js";
  import { cn } from "$lib/utils.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";

  let {
    values = $bindable<string[]>([]),
    options = [],
    onchange,
    id = "user-multi-lookup",
    placeholder = "Select project members...",
    disabled = false,
    ariaLabel,
    invalid = false,
    ariaDescribedby,
  }: {
    values?: string[];
    options?: User[];
    onchange?: (values: string[]) => void;
    id?: string;
    placeholder?: string;
    disabled?: boolean;
    ariaLabel?: string;
    invalid?: boolean;
    ariaDescribedby?: string;
  } = $props();

  let open = $state(false);
  let searchValue = $state("");
  let anchorRef = $state<HTMLDivElement | null>(null);
  let inputRef = $state<HTMLInputElement | null>(null);

  function userLabel(user: User): string {
    return user.full_name || user.username || user.email;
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

  const selectedUsers = $derived(
    options.filter((user) => values.includes(user.id)),
  );
  const filteredUsers = $derived.by(() => {
    const query = searchValue.trim().toLowerCase();
    if (!query) return options;
    return options.filter((user) =>
      [userLabel(user), user.username, user.email]
        .filter((keyword): keyword is string => Boolean(keyword))
        .some((keyword) => keyword.toLowerCase().includes(query)),
    );
  });

  function setValues(next: string[]) {
    values = next;
    onchange?.(next);
  }

  function handleValueChange(next: string[]) {
    setValues(next);
    searchValue = "";
    void tick().then(() => {
      if (!inputRef?.value) return;
      inputRef.value = "";
      inputRef.dispatchEvent(new Event("input", { bubbles: true }));
    });
  }

  function removeUser(userId: string) {
    if (disabled) return;
    setValues(values.filter((id) => id !== userId));
  }

</script>

<div class="w-full">
  <Combobox.Root
    type="multiple"
    bind:value={values}
    onValueChange={handleValueChange}
    bind:open
    {disabled}
    onOpenChangeComplete={(nextOpen) => {
      if (!nextOpen) searchValue = "";
    }}
  >
    <div
      bind:this={anchorRef}
      class={cn(
        "flex min-h-8 w-full min-w-0 flex-wrap items-center gap-1 rounded-lg border border-input bg-transparent px-2 py-1 text-base shadow-xs transition-colors focus-within:border-ring focus-within:ring-3 focus-within:ring-ring/50 md:text-sm dark:bg-input/30",
        invalid &&
          "border-destructive focus-within:ring-destructive/20 dark:focus-within:ring-destructive/40",
        disabled && "cursor-not-allowed opacity-50",
      )}
    >
      {#each selectedUsers as user (user.id)}
        {@const label = userLabel(user)}
        <Badge variant="secondary" class="h-6 max-w-48 gap-1 pr-0.5">
          <span class="truncate">{label}</span>
          {#if !disabled}
            <button
              type="button"
              class="inline-flex size-5 shrink-0 items-center justify-center rounded-full text-muted-foreground transition-colors hover:bg-foreground/10 hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring"
              aria-label={`Remove ${label}`}
              onclick={(event) => {
                event.stopPropagation();
                removeUser(user.id);
                inputRef?.focus();
              }}
            >
              <XIcon class="size-3" aria-hidden="true" />
            </button>
          {/if}
        </Badge>
      {/each}
      <Combobox.Input
        bind:ref={inputRef}
        {id}
        aria-label={ariaLabel}
        aria-invalid={invalid || undefined}
        aria-describedby={ariaDescribedby}
        class="min-w-24 flex-1 border-0 bg-transparent px-1 py-0.5 text-base outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed md:text-sm"
        {placeholder}
        autocomplete="off"
        autocorrect="off"
        autocapitalize="none"
        spellcheck={false}
        oninput={(event) => (searchValue = event.currentTarget.value)}
      />
      <Combobox.Trigger
        type="button"
        class="inline-flex size-6 shrink-0 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring disabled:pointer-events-none"
        aria-label="Toggle assignee options"
      >
        <ChevronsUpDownIcon class="size-4" aria-hidden="true" />
      </Combobox.Trigger>
    </div>

    <Combobox.Portal>
      <Combobox.Content
        customAnchor={anchorRef}
        align="start"
        sideOffset={4}
        class="z-50 max-h-64 w-(--bits-combobox-anchor-width) min-w-64 overflow-hidden rounded-lg border bg-popover text-popover-foreground shadow-md ring-1 ring-foreground/10 outline-hidden data-[side=bottom]:slide-in-from-top-2 data-[side=left]:slide-in-from-right-2 data-[side=right]:slide-in-from-left-2 data-[side=top]:slide-in-from-bottom-2 data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=closed]:zoom-out-95 data-[state=open]:animate-in data-[state=open]:fade-in-0 data-[state=open]:zoom-in-95"
      >
        <Combobox.Viewport class="max-h-64 overflow-y-auto p-1">
          {#each filteredUsers as user (user.id)}
            {@const label = userLabel(user)}
            {@const avatarUrl = avatarUrlForUser(user.id)}
            <Combobox.Item
              value={user.id}
              label={`${label} ${user.username ?? ""} ${user.email ?? ""}`}
              class="flex min-h-10 w-full cursor-default items-center gap-2 rounded-md px-2 py-1.5 text-sm outline-hidden select-none data-highlighted:bg-muted data-highlighted:text-foreground"
            >
              {#snippet children({ selected })}
                <Avatar.Root class="size-7 shrink-0">
                  {#if avatarUrl}
                    <Avatar.Image src={avatarUrl} alt={label} />
                  {/if}
                  <Avatar.Fallback seed={label} class="text-xs">{initials(label)}</Avatar.Fallback>
                </Avatar.Root>
                <span class="min-w-0 flex-1 truncate font-medium">{label}</span>
                {#if selected}
                  <CheckIcon class="size-4 shrink-0 text-primary" aria-hidden="true" />
                {/if}
              {/snippet}
            </Combobox.Item>
          {:else}
            <div class="px-3 py-2 text-sm text-muted-foreground">
              No project members found.
            </div>
          {/each}
        </Combobox.Viewport>
      </Combobox.Content>
    </Combobox.Portal>
  </Combobox.Root>
</div>
