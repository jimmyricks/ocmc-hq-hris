<script lang="ts">
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { toast } from "$lib/notifications";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";
  import { payrollApi } from "$lib/payroll/api.js";
  import type { PayrollPayslip } from "$lib/payroll/types.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";

  import * as Card from "$lib/components/ui/card/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import ReceiptTextIcon from "@lucide/svelte/icons/receipt-text";

  let payslips = $state<PayrollPayslip[]>([]);
  let page = $state(1);
  let pageSize = $state(25);
  let total = $state(0);
  let loading = $state(true);

  function formatCurrency(value: number | string | undefined): string {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
    }).format(Number(value ?? 0));
  }

  function formatDate(value?: string | null): string {
    return value ? value.split("T")[0] : "—";
  }

  onMount(() => {
    if (!getToken()) {
      void goto("/login");
      return;
    }
    void loadPayslips(page, pageSize);
  });

  async function loadPayslips(currentPage: number, currentPageSize: number) {
    loading = true;
    try {
      const result = await payrollApi.getMyPayslipsPage(
        currentPage,
        currentPageSize,
      );
      if (page === currentPage && pageSize === currentPageSize) {
        payslips = result.items;
        total = result.total;
        page = result.page;
      }
    } catch (error: any) {
      toast.error(error.message || "Failed to load payslips");
    } finally {
      if (page === currentPage && pageSize === currentPageSize) loading = false;
    }
  }

  function setPage(targetPage: number) {
    page = targetPage;
    void loadPayslips(targetPage, pageSize);
  }

  function setPageSize(size: number) {
    pageSize = size;
    page = 1;
    void loadPayslips(1, size);
  }
</script>

<section class="flex flex-col gap-4" aria-labelledby="payslips-heading">
  <header class="flex items-center gap-2.5">
    <ReceiptTextIcon class="size-5 text-primary" aria-hidden="true" />
    <div>
      <h2 id="payslips-heading" class="text-xl font-semibold tracking-tight">
        My Payslips
      </h2>
      <p class="mt-1 text-sm text-base-content/60">
        Approved payroll snapshots and their earnings and deductions.
      </p>
    </div>
  </header>

  {#if loading}
    {#each Array.from({ length: 2 }) as _, index (index)}
      <div class="skeleton h-48 w-full" aria-hidden="true"></div>
    {/each}
  {:else if payslips.length === 0}
    <Card.Root>
      <Card.Content class="pt-6">
        <Empty.Root>
          <Empty.Media variant="icon"><ReceiptTextIcon /></Empty.Media>
          <Empty.Header>
            <Empty.Title>No payslips yet</Empty.Title>
            <Empty.Description>
              Approved payroll snapshots will appear here.
            </Empty.Description>
          </Empty.Header>
        </Empty.Root>
      </Card.Content>
    </Card.Root>
  {:else}
    <div class="flex flex-col gap-4">
      {#each payslips as payslip (payslip.id)}
        <Card.Root>
          <Card.Header>
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div>
                <Card.Title>Payslip {payslip.id}</Card.Title>
                <Card.Description>
                  {payslip.period_label}
                  · {formatDate(payslip.period_start_date)}–{formatDate(
                    payslip.period_end_date,
                  )}
                  · Approved {formatDate(payslip.created_at)}
                </Card.Description>
              </div>
              <div
                class={`badge badge-soft ${payslip.status === "paid" ? "badge-success" : "badge-secondary"}`}
              >
                {payslip.status === "paid" ? "Paid" : "Approved"}
              </div>
            </div>
          </Card.Header>
          <Card.Content>
            <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
            <div
              class="overflow-x-auto rounded-box border border-base-300"
              role="region"
              aria-label={`Payslip ${payslip.id} earnings and deductions`}
              tabindex="0"
            >
              <table class="table table-zebra">
                <caption class="sr-only">
                  Earnings and deductions for payslip {payslip.id}
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Description</th>
                    <th scope="col">Type</th>
                    <th scope="col">Source</th>
                    <th scope="col" class="text-right">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {#each payslip.line_items as line (line.id)}
                    <tr>
                      <th scope="row" class="font-medium">{line.description}</th>
                      <td class="capitalize">{line.line_type}</td>
                      <td class="capitalize">{line.source.replaceAll("_", " ")}</td>
                      <td class="text-right font-medium tabular-nums">
                        {formatCurrency(line.amount)}
                      </td>
                    </tr>
                  {:else}
                    <tr>
                      <td colspan={4} class="text-center">
                        <DataTableEmptyState
                          title="No line items"
                          description="This payslip has no earnings or deductions."
                        />
                      </td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
            <div
              class="mt-4 flex justify-end gap-8 border-t border-base-300 pt-4"
            >
              <div class="text-right text-sm">
                <p>Gross {formatCurrency(payslip.gross_pay)}</p>
                <p>Deductions {formatCurrency(payslip.total_deductions)}</p>
                <p class="text-lg font-bold tabular-nums">
                  Net {formatCurrency(payslip.net_pay)}
                </p>
              </div>
            </div>
          </Card.Content>
        </Card.Root>
      {/each}
      <Pagination
        {page}
        {pageSize}
        {total}
        {loading}
        pageSizeOptions={[10, 25, 50]}
        onchange={setPage}
        onpagesizechange={setPageSize}
      />
    </div>
  {/if}
</section>
