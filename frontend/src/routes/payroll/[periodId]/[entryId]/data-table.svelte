<script lang="ts">
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";

  type LineItemRow = {
    id: string;
    taskTitle: string;
    taskTypeName?: string;
    submissionNotes?: string;
    rate: string;
    quantity: number;
    amount: string;
  };

  let { data, totalAmount }: { data: LineItemRow[]; totalAmount: string } =
    $props();
</script>

<DataTableFrame caption="Payroll Line Items">
    <table class="table table-zebra">
      <caption class="px-3 py-2 text-left text-xs text-base-content/60 sr-only">Payroll Line Items</caption>
      <thead
        class="bg-base-200 text-xs font-semibold uppercase tracking-normal text-base-content/60"
      >
        <tr class="border-base-300 hover:bg-base-200/50">
          <th
            class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60"
            >Task</th
          >
          <th
            class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60"
            >Submission Notes</th
          >
          <th
            class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60 text-right"
            >Rate</th
          >
          <th
            class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60 text-right"
            >Qty</th
          >
          <th
            class="h-9 px-3 text-left text-xs font-semibold uppercase tracking-normal text-base-content/60 text-right"
            >Amount</th
          >
        </tr>
      </thead>
      <tbody>
        {#each data as row (row.id)}
          <tr class="border-base-300 hover:bg-base-200/50">
            <td class="px-3 py-2.5 align-middle">
              <div class="flex flex-col gap-0.5">
                <span class="font-medium">{row.taskTitle}</span>
                {#if row.taskTypeName}
                  <span class="text-xs text-base-content/60">
                    {row.taskTypeName}
                  </span>
                {/if}
              </div>
            </td>
            <td class="px-3 py-2.5 align-middle">
              <span class="block max-w-64 truncate text-base-content/60">
                {row.submissionNotes ?? "—"}
              </span>
            </td>
            <td class="px-3 py-2.5 align-middle text-right tabular-nums">{row.rate}</td>
            <td class="px-3 py-2.5 align-middle text-right tabular-nums"
              >{row.quantity}</td
            >
            <td class="px-3 py-2.5 align-middle text-right font-medium tabular-nums">
              {row.amount}
            </td>
          </tr>
        {:else}
          <tr class="border-base-300 hover:bg-base-200/50">
            <td colspan={5} class="px-3 py-2.5 align-middle text-center">
              <DataTableEmptyState
                title="No line items"
                description="This entry has no payable tasks."
              />
            </td>
          </tr>
        {/each}
      </tbody>
      <tfoot class="border-t border-base-300">
        <tr class="border-base-300 hover:bg-base-200/50 bg-base-200/60 font-semibold">
          <td colspan={4} class="px-3 py-2.5 align-middle">Total</td>
          <td class="px-3 py-2.5 align-middle text-right text-base tabular-nums">
            {totalAmount}
          </td>
        </tr>
      </tfoot>
    </table>
</DataTableFrame>
