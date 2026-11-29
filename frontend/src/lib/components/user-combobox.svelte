<script lang="ts">
  import { onDestroy } from "svelte";
  import CheckIcon from "@lucide/svelte/icons/check";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import UsersIcon from "@lucide/svelte/icons/users";
  import {
    Avatar,
    AvatarFallback,
  } from "$lib/components/ui/avatar/index.js";
  import type { User } from "$lib/task-manager/types.js";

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
  } = $props();

  let query = $state("");
  let options = $state<User[]>([]);
  let activeIndex = $state(-1);
  let open = $state(false);
  let searching = $state(false);
  let lookupError = $state(false);
  let syncedValue = $state("");
  let optionOffset = $derived(includeAllOption ? 1 : 0);
  let optionCount = $derived(options.length + optionOffset);
  let requestId = 0;
  let debounceTimer: ReturnType<typeof setTimeout> | undefined;

  onDestroy(() => {
    clearTimeout(debounceTimer);
    requestId += 1;
  });

  $effect(() => {
    const currentValue = value;
    const label = selectedLabel;
    if (currentValue !== syncedValue) {
      syncedValue = currentValue;
      query = label;
    } else if (!open && query !== label) {
      query = label;
    }
  });

  async function loadOptions(search: string) {
    const request = ++requestId;
    searching = true;
    lookupError = false;
    try {
      const results = await fetchOptions(search);
      if (request === requestId) {
        options = results;
        activeIndex = includeAllOption
          ? results.length
            ? 1
            : 0
          : results.length
            ? 0
            : -1;
      }
    } catch {
      if (request === requestId) {
        options = [];
        activeIndex = includeAllOption ? 0 : -1;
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
    requestId += 1;
    options = [];
    activeIndex = -1;
    searching = true;
    open = true;
    scheduleSearch(query);
  }

  function selectOption(user: User) {
    clearTimeout(debounceTimer);
    requestId += 1;
    query = user.full_name || user.username || user.email;
    syncedValue = user.id;
    value = user.id;
    open = false;
    onSelect?.(user);
  }

  function selectAll() {
    clearTimeout(debounceTimer);
    requestId += 1;
    options = [];
    activeIndex = -1;
    query = allLabel;
    syncedValue = "all";
    value = "all";
    open = false;
    onSelectAll?.();
  }

  function openOptions() {
    if (disabled) return;
    open = true;
    const search = value && query === selectedLabel ? "" : query;
    void loadOptions(search);
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.isComposing) return;
    if (event.key === "Escape") {
      open = false;
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) {
        openOptions();
      } else if (optionCount) {
        const direction = event.key === "ArrowDown" ? 1 : -1;
        activeIndex =
          activeIndex < 0
            ? direction > 0
              ? 0
              : optionCount - 1
            : (activeIndex + direction + optionCount) % optionCount;
      }
    } else if (event.key === "Enter" && open && activeIndex >= 0) {
      event.preventDefault();
      if (includeAllOption && activeIndex === 0) {
        selectAll();
        return;
      }
      const user = options[activeIndex - optionOffset];
      if (user) selectOption(user);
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

<div
  class="dropdown dropdown-bottom relative w-full"
  class:dropdown-open={open}
>
  <div class="input input-sm w-full border-base-300">
    <input
      {id}
      type="text"
      {name}
      role="combobox"
      aria-label={ariaLabel}
      aria-autocomplete="list"
      aria-haspopup="listbox"
      aria-expanded={open}
      aria-controls="{id}-options"
      aria-activedescendant={open && activeIndex >= 0
        ? `${id}-option-${activeIndex}`
        : undefined}
      autocomplete="off"
      autocorrect="off"
      autocapitalize="none"
      spellcheck={false}
      {placeholder}
      {disabled}
      bind:value={query}
      class="min-w-0 grow"
      oninput={handleInput}
      onclick={() => {
        if (!open) openOptions();
      }}
      onkeydown={handleKeydown}
      onblur={() => {
        setTimeout(() => (open = false), 100);
      }}
    />
    <ChevronDownIcon
      size={16}
      class={`pointer-events-none shrink-0 opacity-60 transition-transform duration-150 ${
        open ? "rotate-180" : ""
      }`}
      aria-hidden="true"
    />
  </div>
  {#if open}
    <ul
      id="{id}-options"
      role="listbox"
      tabindex="-1"
      class="dropdown-content menu z-50 mt-1 max-h-60 w-full flex-nowrap overflow-y-auto rounded-box border border-base-300 bg-base-100 p-1 shadow-lg"
    >
      {#if includeAllOption}
        <li>
          <button
            id="{id}-option-0"
            type="button"
            tabindex="-1"
            role="option"
            aria-selected={value === "all"}
            class="flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm hover:bg-base-200"
            class:bg-base-200={activeIndex === 0}
            onmousedown={(event) => event.preventDefault()}
            onclick={selectAll}
            onmouseenter={() => (activeIndex = 0)}
          >
            <UsersIcon
              class="size-5 shrink-0 text-base-content/60"
              aria-hidden="true"
            />
            <span class="min-w-0 flex-1 truncate font-medium">{allLabel}</span>
            {#if value === "all"}
              <CheckIcon
                class="size-4 shrink-0 text-primary"
                aria-hidden="true"
              />
            {/if}
          </button>
        </li>
      {/if}
      {#if searching && !options.length}
        <li
          class="px-3 py-2 text-sm text-base-content/60"
          role="status"
          aria-live="polite"
        >
          Searching...
        </li>
      {:else if lookupError}
        <li
          class="px-3 py-2 text-sm text-error"
          role="status"
          aria-live="polite"
        >
          Unable to load users.
        </li>
      {:else}
        {#if !options.length}
          <li class="px-3 py-2 text-sm text-base-content/60" role="status">
            No members found.
          </li>
        {/if}
        {#each options as user, index (user.id)}
          <li>
            <button
              id="{id}-option-{index + optionOffset}"
              type="button"
              tabindex="-1"
              role="option"
              aria-selected={value === user.id}
              class="flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm hover:bg-base-200"
              class:bg-base-200={index + optionOffset === activeIndex}
              onmousedown={(event) => event.preventDefault()}
              onclick={() => selectOption(user)}
              onmouseenter={() => (activeIndex = index + optionOffset)}
            >
              {#if showAvatars}
                <Avatar class="size-8 bg-primary/10 text-xs text-primary">
                  <AvatarFallback>
                    {initials(user.full_name || user.username || user.email)}
                  </AvatarFallback>
                </Avatar>
              {/if}
              <span class="min-w-0 flex-1">
                <span class="block truncate font-medium">
                  {user.full_name || user.username || user.email}
                </span>
                {#if user.email}
                  <span class="block truncate text-xs text-base-content/60">
                    {user.email}
                  </span>
                {/if}
              </span>
              {#if value === user.id}
                <CheckIcon
                  class="size-4 shrink-0 text-primary"
                  aria-hidden="true"
                />
              {/if}
            </button>
          </li>
        {/each}
      {/if}
    </ul>
  {/if}
</div>
