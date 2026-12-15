<script lang="ts">
  import type { ComponentProps } from "svelte";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

  let {
    checked = false,
    indeterminate = false,
    onCheckedChange = (value) => (checked = value),
    ...restProps
  }: ComponentProps<typeof Checkbox> = $props();
</script>

<Checkbox
  bind:checked={() => checked, onCheckedChange}
  {indeterminate}
  onclick={(event) => event.stopPropagation()}
  {...restProps}
/>
