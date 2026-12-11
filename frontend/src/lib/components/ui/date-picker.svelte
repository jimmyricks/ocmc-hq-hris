<script lang="ts">
  import { onMount } from "svelte";
  import { on } from "svelte/events";
  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import XIcon from "@lucide/svelte/icons/x";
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

  let popoverId = $derived(`${id}-calendar-popover`);
  let trigger: HTMLButtonElement;
  let popover: HTMLDivElement;
  let calendarReady = $state(false);
  let isOpen = $state(false);

  onMount(() => {
    void import("cally").then(() => {
      calendarReady = true;
    });
  });

  function closePopover() {
    popover?.hidePopover();
    trigger?.focus();
  }

  function clearDate() {
    value = "";
    onValueChange?.("");
    if (isOpen && popover?.matches(":popover-open")) {
      popover.hidePopover();
    }
    trigger?.focus();
  }

  function handleCalendarChange(event: Event) {
    const calendar = event.currentTarget as HTMLElement & { value: string };
    value = calendar.value;
    onValueChange?.(value);
    closePopover();
  }

  function listenForCalendarChange(node: HTMLElement) {
    // Cally emits a non-bubbling change event, so attach the listener directly.
    return { destroy: on(node, "change", handleCalendarChange) };
  }

  function handlePopoverToggle(event: Event) {
    isOpen = (event as ToggleEvent).newState === "open";
  }
</script>

<div class="date-picker-field relative w-full">
  <button
    bind:this={trigger}
    {id}
    type="button"
    class={cn(
      "input border-base-300 flex w-full items-center text-start pe-16",
      invalid && "border-error text-error",
      className,
    )}
    {...{ popovertarget: popoverId } as any}
    aria-haspopup="dialog"
    aria-controls={popoverId}
    aria-expanded={isOpen}
    aria-describedby={ariaDescribedby}
    disabled={disabled || !calendarReady}
  >
    <span
      class={cn("min-w-0 flex-1 truncate", !value && "text-base-content/60")}
    >
      {value || placeholder}
    </span>
  </button>
  <div
    class={cn(
      "swap date-picker-icon-swap pointer-events-none absolute end-3 top-1/2 z-10 size-5 -translate-y-1/2",
      value && "swap-active",
    )}
  >
    <CalendarDaysIcon
      class="swap-off pointer-events-none size-4 text-base-content/60"
      aria-hidden="true"
    />
    {#if value}
      <button
        type="button"
        class="swap-on date-picker-clear pointer-events-auto grid size-8 place-items-center text-base-content/60"
        aria-label="Clear Date"
        title="Clear Date"
        {disabled}
        onclick={clearDate}
      >
        <XIcon class="size-4" aria-hidden="true" />
      </button>
    {/if}
  </div>
</div>
{#if name}
  <input type="hidden" {name} {value} {disabled} />
{/if}

<div
  bind:this={popover}
  id={popoverId}
  class="date-picker-popover dropdown rounded-box border border-base-200 bg-base-100 shadow-xl"
  {...{ popover: "auto" } as any}
  role="dialog"
  aria-label={`${label} calendar`}
  ontoggle={handlePopoverToggle}
>
  {#if calendarReady}
    <calendar-date
      class="cally"
      use:listenForCalendarChange
      {value}
      {min}
      {max}
    >
      <svg
        aria-label="Previous Month"
        {...{ slot: "previous" } as any}
        class="size-4 fill-current"
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
      >
        <path d="M15.75 19.5 8.25 12l7.5-7.5"></path>
      </svg>
      <svg
        aria-label="Next Month"
        {...{ slot: "next" } as any}
        class="size-4 fill-current"
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
      >
        <path d="m8.25 4.5 7.5 7.5-7.5 7.5"></path>
      </svg>
      <calendar-month></calendar-month>
    </calendar-date>
  {/if}
</div>

<style>
  .date-picker-clear {
    appearance: none;
    padding: 0;
    border: 0;
    background: transparent;
    box-shadow: none;
    cursor: pointer;
  }

  .date-picker-clear:hover,
  .date-picker-clear:active {
    background: transparent;
  }

  .date-picker-clear:focus-visible {
    outline: 2px solid currentColor;
    outline-offset: 2px;
  }

  @media (prefers-reduced-motion: reduce) {
    .date-picker-icon-swap :global(.swap-on),
    .date-picker-icon-swap :global(.swap-off) {
      transition: none;
    }
  }

  .date-picker-popover {
    max-width: calc(100vw - 2rem);
    overflow: visible;
    padding: 0;
    color: inherit;
  }

  @supports (position-area: block-end) {
    .date-picker-popover {
      inset: auto;
      margin: 0;
      position-area: block-end span-inline-end;
      position-try-fallbacks:
        flip-block,
        flip-inline,
        flip-block flip-inline;
    }
  }

  @supports not (position-area: block-end) {
    .date-picker-popover {
      position: fixed;
      inset: auto 1rem 1rem;
      width: min(24rem, calc(100vw - 2rem));
      max-height: min(80dvh, 30rem);
      margin: 0 auto;
      overflow: auto;
    }
  }
</style>
