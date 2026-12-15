<script lang="ts">
  import * as Select from "$lib/components/ui/select/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import ArrowDownIcon from "@lucide/svelte/icons/arrow-down";
  import ArrowUpIcon from "@lucide/svelte/icons/arrow-up";

  let {
    label = "Sort by",
    options,
    field,
    order,
    onfieldchange,
    onorderchange,
  }: {
    label?: string;
    options: { value: string; label: string }[];
    field: string;
    order: "asc" | "desc";
    onfieldchange: (field: string) => void;
    onorderchange: (order: "asc" | "desc") => void;
  } = $props();
</script>

<div class="flex items-center gap-2">
  <Select.Root
    type="single"
    value={field}
    items={options}
    onValueChange={(value) => onfieldchange(value ?? field)}
  >
    <Select.Trigger size="sm" class="w-40 min-w-0" aria-label={label}>
      <Select.Value />
    </Select.Trigger>
    <Select.Content>
      {#each options as option (option.value)}
        <Select.Item value={option.value} label={option.label}>
          {option.label}
        </Select.Item>
      {/each}
    </Select.Content>
  </Select.Root>
  <Button
    variant="outline"
    size="icon-sm"
    type="button"
    aria-label={`Sort ${order === "asc" ? "descending" : "ascending"}`}
    title={order === "asc" ? "Ascending" : "Descending"}
    onclick={() => onorderchange(order === "asc" ? "desc" : "asc")}
  >
    {#if order === "asc"}
      <ArrowUpIcon aria-hidden="true" />
    {:else}
      <ArrowDownIcon aria-hidden="true" />
    {/if}
  </Button>
</div>
