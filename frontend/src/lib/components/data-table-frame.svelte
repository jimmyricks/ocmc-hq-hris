<script lang="ts">
  import type { Snippet } from "svelte";
  import { cn } from "$lib/utils.js";

  let {
    caption,
    children,
    class: className,
  }: {
    caption: string;
    children?: Snippet;
    class?: string;
  } = $props();
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div
  class={cn(
    "data-table-frame max-w-full overflow-x-auto rounded-xl border border-border bg-card",
    className,
  )}
  role="region"
  aria-label={caption}
  tabindex="0"
>
  {@render children?.()}
</div>

<style>
  .data-table-frame {
    container: data-table / inline-size;
  }

  :global(.data-table-frame > [data-slot="table-container"] > table) {
    min-inline-size: max-content;
  }

  :global(.data-table-mobile-summary) {
    display: none;
  }

  @container data-table (inline-size < 40rem) {
    :global(.data-table-frame > [data-slot="table-container"] > table.data-table-responsive) {
      inline-size: 100%;
      min-inline-size: 100%;
      table-layout: fixed;
    }

    :global(.data-table-responsive th:not(:first-child):not(.data-table-primary-col)),
    :global(.data-table-responsive td:not(:first-child):not(.data-table-primary-col)) {
      display: none;
    }

    :global(.data-table-responsive th.data-table-select-col),
    :global(.data-table-responsive td.data-table-select-col) {
      inline-size: 2.75rem;
    }

    :global(.data-table-mobile-summary) {
      display: flex;
      min-inline-size: 0;
      align-items: center;
      gap: 0.75rem;
      line-height: 1.375;
    }

    :global(.data-table-desktop-value) {
      display: none;
    }
  }
</style>
