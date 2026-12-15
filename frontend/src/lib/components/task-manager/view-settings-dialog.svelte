<script lang="ts">
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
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
            <Field.Field orientation="horizontal">
              <Checkbox
                id={`vs-col-${key}`}
                checked={viewSettings.table[key]}
                onCheckedChange={() => toggleTableColumn(key)}
              />
              <Field.Label for={`vs-col-${key}`} class="font-normal">{TABLE_COLUMN_LABELS[key]}</Field.Label>
            </Field.Field>
          {/each}
        </div>
      </section>
      <section class="flex flex-col gap-2">
        <h3 class="text-sm font-semibold">Kanban columns</h3>
        <div class="flex flex-col gap-1.5">
          {#each KANBAN_COLUMNS as column (column.slug)}
            <Field.Field orientation="horizontal">
              <Checkbox
                id={`vs-kanban-${column.slug}`}
                checked={!viewSettings.kanbanHidden.includes(column.slug)}
                onCheckedChange={() => toggleKanbanColumn(column.slug)}
              />
              <Field.Label for={`vs-kanban-${column.slug}`} class="font-normal">{column.label}</Field.Label>
            </Field.Field>
          {/each}
        </div>
      </section>
    </div>
  </Dialog.Content>
</Dialog.Root>
