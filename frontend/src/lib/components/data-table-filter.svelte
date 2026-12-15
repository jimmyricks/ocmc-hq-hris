<script lang="ts">
  import FilterPopover from "$lib/components/filter-popover.svelte";

  let {
    label,
    options,
    selected,
    onchange,
    onclear,
    maxInlineSize = "20rem",
  }: {
    label: string;
    options: { value: string; label: string }[];
    selected: string[];
    onchange: (value: string, checked: boolean) => void;
    onclear?: () => void;
    maxInlineSize?: string;
  } = $props();
</script>

<FilterPopover {label} {options} {selected} {onchange} {onclear} {maxInlineSize} />
