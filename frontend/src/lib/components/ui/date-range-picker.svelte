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
  import { RangeCalendar } from "$lib/components/ui/range-calendar/index.js";
  import { cn } from "$lib/utils.js";
  import type { DateRange } from "bits-ui";

  interface Props {
    id: string;
    label: string;
    start?: string;
    end?: string;
    min?: string;
    max?: string;
    placeholder?: string;
    disabled?: boolean;
    class?: string;
    invalid?: boolean;
    ariaDescribedby?: string;
    onValueChange?: (start: string, end: string) => void;
  }

  let {
    id,
    label,
    start = $bindable(""),
    end = $bindable(""),
    min,
    max,
    placeholder = "Select dates",
    disabled = false,
    class: className,
    invalid = false,
    ariaDescribedby,
    onValueChange,
  }: Props = $props();

  const df = new DateFormatter("en-US", {
    dateStyle: "medium",
  });

  let open = $state(false);

  function parseDate(iso: string | undefined): DateValue | undefined {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? "");
    if (!match) return undefined;
    return new CalendarDate(Number(match[1]), Number(match[2]), Number(match[3]));
  }

  function isoDate(date: DateValue | undefined): string {
    return date ? date.toString() : "";
  }

  let range = $state<DateRange>({ start: parseDate(start), end: parseDate(end) });

  // keep the calendar in sync when the value is changed externally
  $effect(() => {
    range = { start: parseDate(start), end: parseDate(end) };
  });

  const displayValue = $derived(() => {
    if (!range?.start) return "";
    const from = df.format(range.start.toDate(getLocalTimeZone()));
    if (!range.end) return from;
    return `${from} – ${df.format(range.end.toDate(getLocalTimeZone()))}`;
  });

  const hasValue = $derived(Boolean(start) && Boolean(end));

  function handleValueChange(next: DateRange | undefined) {
    range = next ?? { start: undefined, end: undefined };
    start = isoDate(range.start);
    end = isoDate(range.end);
    onValueChange?.(start, end);
    if (range.start && range.end) open = false;
  }

  function clearDates(event: MouseEvent) {
    event.stopPropagation();
    range = { start: undefined, end: undefined };
    start = "";
    end = "";
    onValueChange?.("", "");
  }
</script>

<div class={cn("relative w-full", className)}>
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
            hasValue && "pe-9",
            !hasValue && "text-muted-foreground",
            invalid && "border-destructive text-destructive",
          )}
        >
          <span class="flex min-w-0 flex-1 items-center gap-2 truncate">
            <CalendarDaysIcon class="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
            <span class="min-w-0 flex-1 truncate">{displayValue() || placeholder}</span>
          </span>
        </Button>
      {/snippet}
    </Popover.Trigger>
    <Popover.Content class="w-auto p-0" align="start">
      <RangeCalendar
        bind:value={range}
        onValueChange={handleValueChange}
        minValue={parseDate(min)}
        maxValue={parseDate(max)}
        numberOfMonths={2}
      />
    </Popover.Content>
  </Popover.Root>
  {#if hasValue && !disabled}
    <Button
      type="button"
      variant="ghost"
      size="icon-sm"
      class="absolute end-1 top-1/2 -translate-y-1/2"
      aria-label="Clear dates"
      onclick={clearDates}
    >
      <XIcon aria-hidden="true" />
    </Button>
  {/if}
</div>
