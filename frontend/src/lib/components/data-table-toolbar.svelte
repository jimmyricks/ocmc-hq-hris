<script lang="ts">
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
    <div class="input input-sm w-full">
      <SearchIcon
        size={14}
        class="shrink-0 text-base-content/60"
        aria-hidden="true"
      />
      <input
        id={searchId}
        type="search"
        {placeholder}
        value={value}
        class="grow min-w-0"
        oninput={(event) => onsearch(event.currentTarget.value)}
      />
    </div>
  </div>
</search>
