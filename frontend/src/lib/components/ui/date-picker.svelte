<script lang="ts">
  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import XIcon from "@lucide/svelte/icons/x";
  import {
    CalendarDate,
    DateFormatter,
    getLocalTimeZone,
    type DateValue,
  } from "@internationalized/date";
  import * as Popover from "$lib/components/ui/popover/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Calendar } from "$lib/components/ui/calendar/index.js";
  import { cn } from "$lib/utils.js";

  interface Props {
    id: string;
    label: string;
    value?: string;
    name?: string;
    min?: string;
    max?: string;
    placeholder?: string;
    disabled?: boolean;
    class?: string;
    onValueChange?: (value: string) => void;
    invalid?: boolean;
    ariaDescribedby?: string;
  }

  let {
    id,
    label,
    value = $bindable(""),
    name,
    min,
    max,
    placeholder = "Select date",
    disabled = false,
    class: className,
    invalid = false,
    ariaDescribedby,
    onValueChange,
  }: Props = $props();

  const df = new DateFormatter("en-US", {
    dateStyle: "long",
  });

  let open = $state(false);
  let selected = $state<DateValue | undefined>(parseDate(value));

  const displayValue = $derived(
    selected ? df.format(selected.toDate(getLocalTimeZone())) : "",
  );
  const showClear = $derived(Boolean(value) && !disabled);

  function parseDate(iso: string | undefined): DateValue | undefined {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? "");
    if (!match) return undefined;
    return new CalendarDate(Number(match[1]), Number(match[2]), Number(match[3]));
  }

  function isoDate(date: DateValue | undefined): string {
    return date ? date.toString() : "";
  }

  $effect(() => {
    selected = parseDate(value);
  });

  function handleValueChange(next: DateValue | undefined) {
    selected = next;
    value = isoDate(next);
    onValueChange?.(value);
    if (next) open = false;
  }

  function clearDate() {
    selected = undefined;
    value = "";
    onValueChange?.("");
    open = false;
  }
</script>

<div class="relative w-full">
  <Popover.Root bind:open>
    <Popover.Trigger>
      {#snippet child({ props })}
        <Button
          {...props}
          {id}
          type="button"
          variant="outline"
          aria-label={label}
          aria-describedby={ariaDescribedby}
          aria-invalid={invalid}
          {disabled}
          class={cn(
            "w-full justify-between text-start font-normal",
            showClear && "pe-9",
            !value && "text-muted-foreground",
            invalid && "border-destructive text-destructive",
            className,
          )}
        >
          <span class="min-w-0 flex-1 truncate">{displayValue || placeholder}</span>
          {#if !showClear}
            <CalendarDaysIcon data-icon="inline-end" class="text-muted-foreground" aria-hidden="true" />
          {/if}
        </Button>
      {/snippet}
    </Popover.Trigger>
    <Popover.Content class="w-auto p-0" align="start">
      <Calendar
        type="single"
        bind:value={selected}
        onValueChange={handleValueChange}
        minValue={parseDate(min)}
        maxValue={parseDate(max)}
        captionLayout="dropdown"
        initialFocus
      />
    </Popover.Content>
  </Popover.Root>
  {#if showClear}
    <Button
      type="button"
      variant="ghost"
      size="icon-sm"
      class="absolute end-1 top-1/2 -translate-y-1/2"
      aria-label="Clear Date"
      onclick={clearDate}
    >
      <XIcon aria-hidden="true" />
    </Button>
  {/if}
</div>
{#if name}
  <input type="hidden" {name} {value} {disabled} />
{/if}
