<script lang="ts">
  import { onDestroy, tick } from "svelte";
  import CheckIcon from "@lucide/svelte/icons/check";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import * as Command from "$lib/components/ui/command/index.js";
  import * as Popover from "$lib/components/ui/popover/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";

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
  let open = $state(false);
  let searching = $state(false);
  let lookupError = $state(false);
  let requestId = 0;
  let debounceTimer: ReturnType<typeof setTimeout> | undefined;
  let triggerRef = $state<HTMLButtonElement>(null!);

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
    scheduleSearch(query);
  }

  function closeAndFocusTrigger() {
    open = false;
    tick().then(() => triggerRef?.focus());
  }

  function selectOption(option: LookupOption) {
    clearTimeout(debounceTimer);
    requestId += 1;
    value = option.id;
    query = "";
    onSelect?.(option);
    closeAndFocusTrigger();
  }

  function handleOpenChange(next: boolean) {
    open = next;
    if (next) {
      query = "";
      void loadOptions("");
    }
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
          size="sm"
          role="combobox"
          aria-label={ariaLabel}
          aria-expanded={open}
          {disabled}
          class="w-full justify-between font-normal data-[empty=true]:text-muted-foreground"
          data-empty={!selectedLabel}
        >
          <span class="truncate">{selectedLabel || placeholder}</span>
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
            <Command.Empty>Unable to load results.</Command.Empty>
          {:else if !options.length}
            <Command.Empty>{emptyLabel}</Command.Empty>
          {/if}
          <Command.Group>
            {#each options as option (option.id)}
              <Command.Item
                value={option.id}
                keywords={[option.label, option.description].filter((keyword): keyword is string => Boolean(keyword))}
                data-checked={value === option.id}
                onSelect={() => selectOption(option)}
              >
                <span class="min-w-0 flex-1">
                  <span class="block truncate font-medium">{option.label}</span>
                  {#if option.description}
                    <span class="block truncate text-xs text-muted-foreground">
                      {option.description}
                    </span>
                  {/if}
                </span>
                {#if value === option.id}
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
