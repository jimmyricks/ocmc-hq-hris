<script lang="ts" module>
  import type { Component } from "svelte";

  export type FloatingTabItem<T extends string> = {
    key: T;
    label: string;
    icon: Component<{ class?: string; strokeWidth?: number; "aria-hidden"?: "true" }>;
  };
</script>

<script lang="ts" generics="T extends string">
  import { cn } from "$lib/utils.js";

  let {
    items,
    value = $bindable(),
    label,
    class: className,
  }: {
    items: FloatingTabItem<T>[];
    value: T;
    label: string;
    class?: string;
  } = $props();
</script>

<nav class={cn("floating-tab-bar", className)} aria-label={label}>
  {#each items as item (item.key)}
    {@const Icon = item.icon}
    {@const active = value === item.key}
    <button
      type="button"
      class={cn(
        "flex h-11 min-w-11 items-center justify-center rounded-full text-muted-foreground transition-colors hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
        active && "bg-primary text-primary-foreground hover:bg-primary hover:text-primary-foreground",
      )}
      aria-label={item.label}
      aria-pressed={active}
      title={item.label}
      onclick={() => (value = item.key)}
    >
      <Icon class="size-5" strokeWidth={1.75} aria-hidden="true" />
    </button>
  {/each}
</nav>

<style>
  .floating-tab-bar {
    position: fixed;
    inset-block-end: 0.75rem;
    inset-block-end: calc(0.75rem + env(safe-area-inset-bottom, 0px));
    inset-inline-start: 50%;
    z-index: 40;
    display: flex;
    width: max-content;
    gap: 0.25rem;
    padding: 0.25rem;
    border: 1px solid color-mix(in oklab, var(--foreground) 10%, transparent);
    border-radius: 999px;
    background: color-mix(in oklab, var(--background) 76%, transparent);
    box-shadow: 0 0.75rem 2rem color-mix(in oklab, var(--foreground) 13%, transparent);
    transform: translateX(-50%);
    -webkit-backdrop-filter: blur(18px) saturate(1.2);
    backdrop-filter: blur(18px) saturate(1.2);
  }

  @media (min-width: 50rem) {
    .floating-tab-bar {
      display: none;
    }
  }
</style>
