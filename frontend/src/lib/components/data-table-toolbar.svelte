<script lang="ts">
  import * as InputGroup from "$lib/components/ui/input-group/index.js";
  import type { Snippet } from "svelte";
  import SearchIcon from "@lucide/svelte/icons/search";

  let {
    label,
    searchLabel,
    placeholder,
    value,
    onsearch,
    searchClass = "",
    children,
  }: {
    label: string;
    searchLabel: string;
    placeholder: string;
    value: string;
    onsearch: (value: string) => void;
    searchClass?: string;
    children?: Snippet;
  } = $props();

  const searchId = $props.id();
</script>

<search aria-label={label} class="data-table-toolbar">
  <div class="data-table-toolbar-controls">
    {@render children?.()}
  </div>
  <div class="data-table-toolbar-search">
    <label class="sr-only" for={searchId}>{searchLabel}</label>
    <InputGroup.Root class={searchClass}>
      <InputGroup.Addon>
        <SearchIcon />
      </InputGroup.Addon>
      <InputGroup.Input
        class="h-full text-sm"
        id={searchId}
        type="search"
        {placeholder}
        value={value}
        oninput={(event) => onsearch(event.currentTarget.value)}
      />
    </InputGroup.Root>
  </div>
</search>

<style>
  .data-table-toolbar {
    container: data-table-toolbar / inline-size;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.75rem;
  }

  .data-table-toolbar-controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
  }

  .data-table-toolbar-search {
    flex: 1 1 100%;
    min-inline-size: 0;
  }

  @container data-table-toolbar (inline-size >= 44rem) {
    .data-table-toolbar-search {
      flex: 1 1 16rem;
      max-width: 22rem;
      margin-inline-start: auto;
    }
  }
</style>
