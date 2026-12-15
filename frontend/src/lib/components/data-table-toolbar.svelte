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
    children,
  }: {
    label: string;
    searchLabel: string;
    placeholder: string;
    value: string;
    onsearch: (value: string) => void;
    children?: Snippet;
  } = $props();

  const searchId = $props.id();
</script>

<search
  aria-label={label}
  class="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between"
>
  <div class="flex flex-wrap items-center gap-2">
    {@render children?.()}
  </div>
  <div class="w-full sm:ml-auto sm:w-64 lg:w-72">
    <label class="sr-only" for={searchId}>{searchLabel}</label>
    <InputGroup.Root>
      <InputGroup.Addon align="inline-start">
        <SearchIcon aria-hidden="true" />
      </InputGroup.Addon>
      <InputGroup.Input
        id={searchId}
        type="search"
        {placeholder}
        value={value}
        oninput={(event) => onsearch(event.currentTarget.value)}
      />
    </InputGroup.Root>
  </div>
</search>
