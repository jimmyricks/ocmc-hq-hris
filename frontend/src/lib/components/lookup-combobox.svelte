<script lang="ts">
  import { onDestroy } from "svelte";
  import CheckIcon from "@lucide/svelte/icons/check";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import SearchIcon from "@lucide/svelte/icons/search";

  export interface LookupOption {
    id: string;
    label: string;
    description?: string;
  }

  let {
    value = $bindable(""),
    selectedLabel = "",
    fetchOptions,
    onSelect,
    id = "lookup",
    placeholder = "Search...",
    disabled = false,
    emptyLabel = "No results found.",
    ariaLabel,
    name,
  }: {
    value?: string;
    selectedLabel?: string;
    fetchOptions: (search: string) => Promise<LookupOption[]>;
    onSelect?: (option: LookupOption) => void;
    id?: string;
    placeholder?: string;
    disabled?: boolean;
    emptyLabel?: string;
    ariaLabel?: string;
    name?: string;
  } = $props();

  let query = $state("");
  let options = $state<LookupOption[]>([]);
  let activeIndex = $state(-1);
  let open = $state(false);
  let searching = $state(false);
  let lookupError = $state(false);
  let syncedValue = $state("");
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
        activeIndex = results.length ? 0 : -1;
      }
    } catch {
      if (request === requestId) {
        options = [];
        activeIndex = -1;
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

  function selectOption(option: LookupOption) {
    clearTimeout(debounceTimer);
    requestId += 1;
    query = option.label;
    syncedValue = option.id;
    value = option.id;
    open = false;
    onSelect?.(option);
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
      } else if (options.length) {
        const direction = event.key === "ArrowDown" ? 1 : -1;
        activeIndex =
          activeIndex < 0
            ? direction > 0
              ? 0
              : options.length - 1
            : (activeIndex + direction + options.length) % options.length;
      }
    } else if (event.key === "Enter" && open && activeIndex >= 0) {
      event.preventDefault();
      const option = options[activeIndex];
      if (option) selectOption(option);
    }
  }
</script>

<div
  class="dropdown dropdown-bottom relative w-full"
  class:dropdown-open={open}
>
  <div class="input input-sm w-full border-base-300">
    <SearchIcon
      size={16}
      class="pointer-events-none shrink-0 text-base-content/50"
      aria-hidden="true"
    />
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
      class="dropdown-content menu z-50 mt-1 max-h-60 w-full flex-nowrap overflow-y-auto rounded-box border border-base-200 bg-base-100 p-1 shadow-xl"
    >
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
          Unable to load results.
        </li>
      {:else}
        {#if !options.length}
          <li class="px-3 py-2 text-sm text-base-content/60" role="status">
            {emptyLabel}
          </li>
        {/if}
        {#each options as option, index (option.id)}
          <li>
            <button
              id="{id}-option-{index}"
              type="button"
              tabindex="-1"
              role="option"
              aria-selected={value === option.id}
              class="flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm hover:bg-base-200"
              class:bg-base-200={index === activeIndex}
              onmousedown={(event) => event.preventDefault()}
              onclick={() => selectOption(option)}
              onmouseenter={() => (activeIndex = index)}
            >
              <span class="min-w-0 flex-1">
                <span class="block truncate font-medium">{option.label}</span>
                {#if option.description}
                  <span class="block truncate text-xs text-base-content/60">
                    {option.description}
                  </span>
                {/if}
              </span>
              {#if value === option.id}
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
