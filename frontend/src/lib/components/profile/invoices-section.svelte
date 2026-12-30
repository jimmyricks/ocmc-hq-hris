<script lang="ts">
  import * as Empty from "$lib/components/ui/empty/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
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
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts } from "$lib/components/responsive-dialog-parts.svelte.js";
  import { useAppState } from "$lib/app-state.svelte.js";

  import ReceiptTextIcon from "@lucide/svelte/icons/receipt-text";
  import logo from "$lib/assets/OCMClogo.png";

  const Ui = $derived(dialogParts());
  const appState = useAppState();

  let payslips = $state<PayrollPayslip[]>([]);
  let page = $state(1);
  let pageSize = $state(25);
  let total = $state(0);
  let loading = $state(true);
  let invoiceOpen = $state(false);
  let selected = $state<PayrollPayslip | null>(null);

  function formatCurrency(value: number | string | undefined): string {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
    }).format(Number(value ?? 0));
  }

  function formatDate(value?: string | null): string {
    if (!value) return "—";
    return new Date(`${value.split("T")[0]}T00:00:00`).toLocaleDateString("en-PH", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  }

  const earnings = $derived(
    (selected?.line_items ?? []).filter((line) => line.line_type === "earning"),
  );
  const deductions = $derived(
    (selected?.line_items ?? []).filter((line) => line.line_type === "deduction"),
  );

  function openInvoice(payslip: PayrollPayslip) {
    selected = payslip;
    invoiceOpen = true;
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
    <div class="rounded-xl border border-border bg-card px-5 pb-5 pt-6">
      <Empty.Root class="p-9">
        <Empty.Header>
          <Empty.Media variant="icon">
            <ReceiptTextIcon />
          </Empty.Media>
          <Empty.Title>No payslips yet</Empty.Title>
          <Empty.Description>Payslips appear here once a payroll period is marked paid.</Empty.Description>
        </Empty.Header>
      </Empty.Root>
    </div>
  {:else}
    <DataTableFrame caption="Your payslips by payroll period">
      <Table.Root class="min-w-max">
        <Table.Caption class="sr-only">Your payslips by payroll period</Table.Caption>
        <Table.Header>
          <Table.Row>
            <Table.Head scope="col">
              <div class="flex items-center">Payroll period</div>
            </Table.Head>
            <Table.Head scope="col">
              <div class="flex items-center">Pay date</div>
            </Table.Head>
            <Table.Head scope="col" class="text-right">
              <div class="flex items-center justify-end">Gross</div>
            </Table.Head>
            <Table.Head scope="col" class="text-right">
              <div class="flex items-center justify-end">Deductions</div>
            </Table.Head>
            <Table.Head scope="col" class="text-right">
              <div class="flex items-center justify-end">Net pay</div>
            </Table.Head>
          </Table.Row>
        </Table.Header>
        <Table.Body>
          {#each payslips as payslip (payslip.id)}
            <Table.Row
              class="cursor-pointer hover:bg-muted/55"
              onclick={() => openInvoice(payslip)}
            >
              <Table.Cell class="max-w-72">
                <div class="flex min-w-0 flex-col">
                  <span class="min-w-0 truncate font-medium">{payslip.period_label ?? "Payroll period"}</span>
                  <span class="text-sm text-foreground/60">
                    {formatDate(payslip.period_start_date)} – {formatDate(payslip.period_end_date)}
                  </span>
                </div>
              </Table.Cell>
              <Table.Cell class="whitespace-nowrap">{formatDate(payslip.period_pay_date)}</Table.Cell>
              <Table.Cell class="whitespace-nowrap text-right tabular-nums">{formatCurrency(payslip.gross_pay)}</Table.Cell>
              <Table.Cell class="whitespace-nowrap text-right tabular-nums">{formatCurrency(payslip.total_deductions)}</Table.Cell>
              <Table.Cell class="whitespace-nowrap text-right font-medium tabular-nums">{formatCurrency(payslip.net_pay)}</Table.Cell>
            </Table.Row>
          {:else}
            <Table.Row>
              <Table.Cell colspan={5} class="p-8">
                <DataTableEmptyState
                  title="No payslips yet"
                  description="Payslips appear here once a payroll period is marked paid."
                />
              </Table.Cell>
            </Table.Row>
          {/each}
        </Table.Body>
      </Table.Root>
    </DataTableFrame>
    <Pagination
      {page}
      {pageSize}
      {total}
      {loading}
      pageSizeOptions={[10, 25, 50]}
      onchange={setPage}
      onpagesizechange={setPageSize}
    />
  {/if}
</section>

<ResponsiveDialog bind:open={invoiceOpen} class="max-h-[90dvh] max-w-2xl! overflow-y-auto overscroll-contain">
  {#snippet body()}
    {#if selected}
      <Ui.Header class="sr-only">
        <Ui.Title>Payslip for {selected.period_label ?? "payroll period"}</Ui.Title>
      </Ui.Header>
      <article class="invoice-sheet" aria-label={`Payslip for ${selected.period_label ?? "payroll period"}`}>
        <header class="invoice-header">
          <p class="invoice-doc-title">Invoice</p>
          <img src={logo} alt="OCMC" class="invoice-logo" />
        </header>

        <p class="invoice-company">OCMC HQ</p>

        <div class="invoice-parties">
          <div class="invoice-billto">
            <p class="invoice-label">Bill to</p>
            <p class="invoice-employee">{appState.user?.full_name ?? "—"}</p>
          </div>
          <table class="invoice-meta" aria-label="Payslip details">
            <tbody>
              <tr>
                <th scope="row">Payroll period</th>
                <td>{selected.period_label ?? "—"}</td>
              </tr>
              <tr>
                <th scope="row">Period dates</th>
                <td>{formatDate(selected.period_start_date)} – {formatDate(selected.period_end_date)}</td>
              </tr>
              <tr>
                <th scope="row">Pay date</th>
                <td>{formatDate(selected.period_pay_date)}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <table class="invoice-lines" aria-label="Pay computation">
          <thead>
            <tr>
              <th scope="col">Item</th>
              <th scope="col" class="invoice-amount">Amount</th>
            </tr>
          </thead>
          <tbody>
            {#each earnings as line (line.id)}
              <tr>
                <td>{line.description}</td>
                <td class="invoice-amount">{formatCurrency(line.amount)}</td>
              </tr>
            {/each}
            {#each deductions as line (line.id)}
              <tr>
                <td>{line.description}</td>
                <td class="invoice-amount">−{formatCurrency(line.amount)}</td>
              </tr>
            {/each}
            {#if earnings.length === 0 && deductions.length === 0}
              <tr>
                <td class="text-foreground/55">No line items recorded</td>
                <td class="invoice-amount">—</td>
              </tr>
            {/if}
          </tbody>
        </table>

        <footer class="invoice-summary">
          <div class="invoice-summary-rows">
            <div class="invoice-summary-row">
              <span>Gross pay</span>
              <span class="tabular-nums">{formatCurrency(selected.gross_pay)}</span>
            </div>
            <div class="invoice-summary-row">
              <span>Total deductions</span>
              <span class="tabular-nums">−{formatCurrency(selected.total_deductions)}</span>
            </div>
          </div>
          <div class="invoice-net">
            <span>Net pay</span>
            <span class="tabular-nums">{formatCurrency(selected.net_pay)}</span>
          </div>
        </footer>
      </article>
    {/if}
  {/snippet}
</ResponsiveDialog>

<style>
  .invoice-sheet {
    display: flex;
    flex-direction: column;
    gap: 1.1rem;
    border: 1px solid color-mix(in oklab, var(--foreground) 14%, transparent);
    border-radius: 0.5rem;
    background: var(--card);
    padding: 2rem;
    box-shadow: 0 1.5rem 3rem -2.5rem color-mix(in oklab, var(--foreground) 40%, transparent);
  }

  .invoice-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 1rem;
  }

  .invoice-doc-title {
    margin: 0;
    font-size: 2.25rem;
    font-weight: 700;
    line-height: 1.1;
    text-transform: uppercase;
  }

  .invoice-logo {
    inline-size: 3rem;
    block-size: 3rem;
    object-fit: contain;
  }

  .invoice-company {
    margin: -0.65rem 0 0;
    font-size: 1rem;
    font-weight: 700;
  }

  .invoice-parties {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: start;
    gap: 1rem 2rem;
  }

  .invoice-billto .invoice-label {
    margin: 0 0 0.2rem;
    color: color-mix(in oklab, var(--foreground) 58%, transparent);
    font-size: 0.8rem;
    font-weight: 600;
    text-transform: uppercase;
  }

  .invoice-employee {
    margin: 0;
    font-size: 1rem;
    font-weight: 700;
  }

  .invoice-meta {
    border-collapse: collapse;
  }

  .invoice-meta th {
    padding: 0.2rem 0 0.2rem 1.5rem;
    font-size: 0.875rem;
    font-weight: 700;
    text-align: end;
    white-space: nowrap;
  }

  .invoice-meta td {
    padding: 0.2rem 0 0.2rem 1.75rem;
    color: color-mix(in oklab, var(--foreground) 62%, transparent);
    font-size: 0.875rem;
    text-align: end;
    white-space: nowrap;
  }

  .invoice-lines {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.925rem;
  }

  .invoice-lines th {
    border-bottom: 2px solid var(--foreground);
    padding: 0.5rem 0;
    font-size: 0.9rem;
    font-weight: 700;
    text-align: start;
  }

  .invoice-lines th.invoice-amount {
    text-align: end;
  }

  .invoice-lines td {
    border-bottom: 1px solid color-mix(in oklab, var(--foreground) 12%, transparent);
    padding: 0.65rem 0;
    vertical-align: top;
  }

  .invoice-amount {
    padding-inline-start: 1.5rem;
    text-align: end;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }

  .invoice-summary {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 0;
    margin-top: 0.25rem;
  }

  .invoice-summary-rows {
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    min-width: 16rem;
    padding-bottom: 0.75rem;
  }

  .invoice-summary-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 2.5rem;
    font-size: 0.9rem;
  }

  .invoice-summary-row span:first-child {
    color: color-mix(in oklab, var(--foreground) 62%, transparent);
  }

  .invoice-net {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 2.5rem;
    min-width: 16rem;
    background: var(--foreground);
    color: var(--background);
    padding: 0.7rem 1rem;
    font-size: 1.1rem;
    font-weight: 700;
  }

  @media (max-width: 40rem) {
    .invoice-sheet {
      padding: 1.25rem;
    }

    .invoice-doc-title {
      font-size: 1.65rem;
    }

    .invoice-parties {
      grid-template-columns: minmax(0, 1fr);
    }

    .invoice-meta th {
      padding-inline-start: 0;
      text-align: start;
    }

    .invoice-summary-rows,
    .invoice-net {
      min-width: 100%;
    }
  }
</style>
