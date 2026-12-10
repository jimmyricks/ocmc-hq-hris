<script lang="ts">
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import Checkbox from "$lib/components/ui/checkbox/checkbox.svelte";
  import {
    KANBAN_COLUMNS,
    TABLE_COLUMN_LABELS,
    toggleKanbanColumn,
    toggleTableColumn,
    viewSettings,
    type TableColumnKey,
  } from "$lib/task-manager/view-settings.svelte.js";

  let { open = $bindable(false) }: { open?: boolean } = $props();

  const tableKeys = Object.keys(TABLE_COLUMN_LABELS) as TableColumnKey[];
</script>

<Dialog.Root bind:open>
  <Dialog.Content class="max-w-sm">
    <Dialog.Header>
      <Dialog.Title>View Settings</Dialog.Title>
      <Dialog.Description>
        Choose which columns to show. Saved on this device.
      </Dialog.Description>
    </Dialog.Header>
    <div class="flex flex-col gap-5 py-2">
      <section class="flex flex-col gap-2">
        <h3 class="text-sm font-semibold">Table columns</h3>
        <div class="flex flex-col gap-1.5">
          {#each tableKeys as key (key)}
            <label class="flex cursor-pointer items-center gap-2.5">
              <Checkbox
                checked={viewSettings.table[key]}
                onCheckedChange={() => toggleTableColumn(key)}
                aria-label={`Show ${TABLE_COLUMN_LABELS[key]} column`}
              />
              <span class="text-sm">{TABLE_COLUMN_LABELS[key]}</span>
            </label>
          {/each}
        </div>
      </section>
      <section class="flex flex-col gap-2">
        <h3 class="text-sm font-semibold">Kanban columns</h3>
        <div class="flex flex-col gap-1.5">
          {#each KANBAN_COLUMNS as column (column.slug)}
            <label class="flex cursor-pointer items-center gap-2.5">
              <Checkbox
                checked={!viewSettings.kanbanHidden.includes(column.slug)}
                onCheckedChange={() => toggleKanbanColumn(column.slug)}
                aria-label={`Show ${column.label} column`}
              />
              <span class="text-sm">{column.label}</span>
            </label>
          {/each}
        </div>
      </section>
    </div>
  </Dialog.Content>
</Dialog.Root>
