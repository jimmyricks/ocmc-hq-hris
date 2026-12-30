<script lang="ts">
  import CheckIcon from "@lucide/svelte/icons/check";
  import CirclePlusIcon from "@lucide/svelte/icons/circle-plus";
  import * as Command from "$lib/components/ui/command/index.js";
  import * as Popover from "$lib/components/ui/popover/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Separator } from "$lib/components/ui/separator/index.js";
  import { cn } from "$lib/utils.js";

  let {
    label,
    options,
    selected,
    onchange,
    onclear,
    maxInlineSize = "20rem",
    triggerClass = "",
    loading = false,
    error = false,
    emptyMessage = "No options found.",
    loadingMessage = "Loading options...",
    errorMessage = "Could not load options.",
    onretry,
    onopenchange,
  }: {
    label: string;
    options: { value: string; label: string }[];
    selected: string[];
    onchange: (value: string, checked: boolean) => void;
    onclear?: () => void;
    maxInlineSize?: string;
    triggerClass?: string;
    loading?: boolean;
    error?: boolean;
    emptyMessage?: string;
    loadingMessage?: string;
    errorMessage?: string;
    onretry?: () => void;
    onopenchange?: (open: boolean) => void;
  } = $props();

  let open = $state(false);

  function toggleOption(value: string) {
    onchange(value, !selected.includes(value));
  }

  function clearFilters() {
    if (onclear) {
      onclear();
    } else {
      for (const value of selected) onchange(value, false);
    }
  }
</script>

<Popover.Root
  bind:open
  onOpenChange={(nextOpen) => onopenchange?.(nextOpen)}
>
  <Popover.Trigger>
    {#snippet child({ props })}
      <Button
        {...props}
        type="button"
        variant="outline"
        size="sm"
        aria-expanded={open}
        class={cn(
          "border-dashed bg-transparent dark:bg-transparent",
          triggerClass,
          selected.length > 0 && "max-[49.999rem]:bg-primary/10 max-[49.999rem]:text-primary",
        )}
      >
        <CirclePlusIcon />
        {label}
        {#if selected.length > 0}
          <Separator
            orientation="vertical"
            class="mx-1 data-vertical:h-4 data-vertical:self-auto"
          />
          <Badge variant="secondary" class="rounded-sm px-1 font-normal lg:hidden">
            {selected.length}
          </Badge>
          <div class="hidden space-x-1 lg:flex">
            {#if selected.length > 2}
              <Badge variant="secondary" class="rounded-sm px-1 font-normal">
                {selected.length} selected
              </Badge>
            {:else}
              {#each options.filter((option) => selected.includes(option.value)) as option (option.value)}
                <Badge variant="secondary" class="rounded-sm px-1 font-normal">
                  {option.label}
                </Badge>
              {/each}
            {/if}
          </div>
        {/if}
      </Button>
    {/snippet}
  </Popover.Trigger>
  <Popover.Content
    align="start"
    class="w-72 max-w-[calc(100vw-2rem)] p-0"
    style={`max-width: min(${maxInlineSize}, calc(100vw - 2rem))`}
  >
    <Command.Root>
      <Command.Input placeholder={label} />
      <Command.List>
        {#if loading}
          <p class="px-2 py-3 text-sm text-muted-foreground" role="status">
            {loadingMessage}
          </p>
        {:else if error}
          <div class="flex flex-col items-start gap-2 px-2 py-3">
            <p class="text-sm text-muted-foreground">{errorMessage}</p>
            {#if onretry}
              <Button type="button" variant="ghost" size="sm" onclick={onretry}>
                Try again
              </Button>
            {/if}
          </div>
        {:else}
          <Command.Empty>{emptyMessage}</Command.Empty>
          <Command.Group>
            {#each options as option (option.value)}
              {@const isSelected = selected.includes(option.value)}
              <Command.Item
                value={option.label}
                onSelect={() => toggleOption(option.value)}
              >
                <div
                  class={cn(
                    "me-2 flex size-4 items-center justify-center rounded-sm border border-primary",
                    isSelected
                      ? "bg-primary text-primary-foreground"
                      : "opacity-50 [&_svg]:invisible",
                  )}
                >
                  <CheckIcon class="size-4" />
                </div>
                <span class="truncate">{option.label}</span>
              </Command.Item>
            {/each}
          </Command.Group>
          {#if selected.length > 0}
            <Command.Separator />
            <Command.Group>
              <Command.Item
                value="__clear_filters__"
                onSelect={clearFilters}
                class="justify-center text-center"
              >
                Clear filters
              </Command.Item>
            </Command.Group>
          {/if}
        {/if}
      </Command.List>
    </Command.Root>
  </Popover.Content>
</Popover.Root>
