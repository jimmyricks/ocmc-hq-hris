<script lang="ts">
  import { onDestroy } from "svelte";
  import CheckIcon from "@lucide/svelte/icons/check";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import UsersIcon from "@lucide/svelte/icons/users";
  import type { User } from "$lib/task-manager/types.js";
  import { cn } from "$lib/utils.js";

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
  let activeIndex = $state(-1);
  let open = $state(false);
  let searching = $state(false);
  let lookupError = $state(false);
  let syncedValue = $state("");
  let selectedUser = $state<User | null>(null);
  let selectedInputName = $derived(
    selectedUser?.id === value
      ? selectedUser.full_name || selectedUser.username || selectedUser.email
      : "",
  );
  let effectiveSelectedLabel = $derived(selectedLabel || selectedInputName);
  let showSelectedAvatar = $derived(
    Boolean(
      showAvatars && value && query && query === effectiveSelectedLabel,
    ),
  );
  let optionOffset = $derived(includeAllOption ? 1 : 0);
  let optionCount = $derived(options.length + optionOffset);
  let requestId = 0;
  let debounceTimer: ReturnType<typeof setTimeout> | undefined;
  const instanceId = $props.id();
  const anchorName = `--user-combobox-${instanceId}`;
  let listEl = $state<HTMLUListElement>() as HTMLUListElement;
  let inputEl = $state<HTMLInputElement>() as HTMLInputElement;

  $effect(() => {
    const el = listEl;
    if (!el) return;
    if (open && !el.matches(":popover-open")) el.showPopover();
  });

  onDestroy(() => {
    clearTimeout(debounceTimer);
    requestId += 1;
  });

  $effect(() => {
    const currentValue = value;
    const label = effectiveSelectedLabel;
    if (currentValue !== syncedValue) {
      syncedValue = currentValue;
      selectedUser = null;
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
    selectedUser = null;
    if (clearOnInput && value) {
      value = "";
      syncedValue = "";
    }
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
    selectedUser = user;
    query = user.full_name || user.username || user.email;
    syncedValue = user.id;
    value = user.id;
    open = false;
    onSelect?.(user);
  }

  function selectAll() {
    clearTimeout(debounceTimer);
    requestId += 1;
    selectedUser = null;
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
    const search = value && query === effectiveSelectedLabel ? "" : query;
    void loadOptions(search);
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.isComposing) return;
    if (event.key === "Escape") {
      if (open) {
        event.preventDefault();
        event.stopPropagation();
      }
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
  <div
    class={cn(
      "input w-full border-base-300",
      size === "sm" && "input-sm",
      invalid && "border-error text-error",
    )}
    style={`anchor-name:${anchorName}`}
  >
    {#if showSelectedAvatar}
      <div class="avatar avatar-placeholder shrink-0">
        <div class="w-6 rounded-full bg-primary/10 text-[10px] text-primary">
          <span>{initials(query)}</span>
        </div>
      </div>
    {/if}
    <input
      bind:this={inputEl}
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
      aria-invalid={invalid}
      aria-describedby={ariaDescribedby}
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
    <button
      type="button"
      tabindex="-1"
      class="grid size-5 shrink-0 place-items-center opacity-60 transition-opacity hover:opacity-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
      aria-label={open ? "Close user options" : "Open user options"}
      aria-expanded={open}
      aria-controls="{id}-options"
      {disabled}
      onmousedown={(event) => event.preventDefault()}
      onclick={() => {
        inputEl?.focus();
        open = !open;
        if (open) openOptions();
      }}
    >
      <ChevronDownIcon
        size={16}
        class={`transition-transform duration-150 ${open ? "rotate-180" : ""}`}
        aria-hidden="true"
      />
    </button>
  </div>
  {#if open}
    <ul
      id="{id}-options"
      role="listbox"
      tabindex="-1"
      bind:this={listEl}
      class="user-combobox-listbox dropdown-content menu z-50 mt-1 max-h-60 w-full flex-nowrap overflow-y-auto rounded-box border border-base-300 bg-base-100 p-1 shadow-lg"
      style={`position-anchor:${anchorName}`}
      {...{ popover: "manual" } as any}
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
                <div class="avatar avatar-placeholder">
                  <div class="w-8 rounded-full bg-primary/10 text-xs text-primary">
                    <span>{initials(user.full_name || user.username || user.email)}</span>
                  </div>
                </div>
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

<style>
  .user-combobox-listbox {
    width: 20rem;
    max-width: calc(100vw - 2rem);
    z-index: 50;
  }

  .user-combobox-listbox:not(:popover-open) {
    display: none;
  }

  @supports (position-area: block-end) {
    .user-combobox-listbox {
      inset: auto;
      margin: 0;
      margin-block-start: 4px;
      position-area: block-end span-inline-end;
      width: anchor-size(width);
      position-try-fallbacks:
        flip-block,
        flip-inline,
        flip-block flip-inline;
    }
  }
</style>
