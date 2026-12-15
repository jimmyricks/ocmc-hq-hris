<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { toast } from "svelte-sonner";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";
  import { payrollApi } from "$lib/payroll/api.js";
  import type { PayrollPayslip } from "$lib/payroll/types.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";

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

<section class="flex flex-col gap-4">
  {#if loading}
    {#each Array.from({ length: 2 }) as _, index (index)}
      <Skeleton class="h-48 w-full" aria-hidden="true"></Skeleton>
    {/each}
  {:else if payslips.length === 0}
    <Card.Root role="region" class="py-0">
      <div class="px-5 pb-5 pt-6">
        <Empty.Root class="p-9">
          <Empty.Header>
            <Empty.Media variant="icon">
              <ReceiptTextIcon />
            </Empty.Media>
            <Empty.Title>No payslips yet</Empty.Title>
            <Empty.Description>Approved payroll snapshots will appear here.</Empty.Description>
          </Empty.Header>
        </Empty.Root>
      </div>
    </Card.Root>
  {:else}
    <div class="flex flex-col gap-4">
      {#each payslips as payslip (payslip.id)}
        <Card.Root role="region" class="py-0">
          <Card.Header class="flex flex-col gap-2 p-5 pb-4">
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div>
                <Card.Title>
                  Payslip {payslip.id}
                </Card.Title>
                <Card.Description>
                  {payslip.period_label}
                  · {formatDate(payslip.period_start_date)}–{formatDate(
                    payslip.period_end_date,
                  )}
                  · Approved {formatDate(payslip.created_at)}
                </Card.Description>
              </div>
              <Badge variant={payslip.status === "paid" ? "success" : "secondary"}
              >
                {payslip.status === "paid" ? "Paid" : "Approved"}
              </Badge>
            </div>
          </Card.Header>
          <Card.Content class="px-5 pb-5">
            <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
            <div
              class="overflow-x-auto rounded-xl border border-border"
              role="region"
              aria-label={`Payslip ${payslip.id} earnings and deductions`}
              tabindex="0"
            >
              <Table.Root>
                <Table.Caption class="sr-only">
                  Earnings and deductions for payslip {payslip.id}
                </Table.Caption>
                <Table.Header>
                  <Table.Row>
                    <Table.Head scope="col">Description</Table.Head>
                    <Table.Head scope="col">Type</Table.Head>
                    <Table.Head scope="col">Source</Table.Head>
                    <Table.Head scope="col" class="text-right">Amount</Table.Head>
                  </Table.Row>
                </Table.Header>
                <Table.Body>
                  {#each payslip.line_items as line (line.id)}
                    <Table.Row>
                      <Table.Head scope="row" class="font-medium">{line.description}</Table.Head>
                      <Table.Cell class="capitalize">{line.line_type}</Table.Cell>
                      <Table.Cell class="capitalize">{line.source.replaceAll("_", " ")}</Table.Cell>
                      <Table.Cell class="text-right font-medium tabular-nums">
                        {formatCurrency(line.amount)}
                      </Table.Cell>
                    </Table.Row>
                  {:else}
                    <Table.Row>
                      <Table.Cell colspan={4} class="text-center">
                        <DataTableEmptyState
                          title="No line items"
                          description="This payslip has no earnings or deductions."
                        />
                      </Table.Cell>
                    </Table.Row>
                  {/each}
                </Table.Body>
              </Table.Root>
            </div>
            <div
              class="mt-4 flex justify-end gap-8 border-t border-border pt-4"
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
