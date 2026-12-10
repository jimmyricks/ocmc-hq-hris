<script lang="ts">
  import { browser } from "$app/environment";
  import { goto } from "$app/navigation";
  import { toast } from "$lib/notifications";
  import { payrollApi } from "$lib/payroll/api.js";
  import type {
    PayrollOverviewSummary,
    PayrollPeriodOverview,
  } from "$lib/payroll/types.js";
  import { getToken } from "$lib/auth";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";

  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Select from "$lib/components/ui/select/index.js";

  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import CheckIcon from "@lucide/svelte/icons/check";
  import PlusIcon from "@lucide/svelte/icons/plus";

  const appState = useAppState();
  const canManagePayroll = $derived(
    Boolean(appState.workspaceContext?.capabilities?.can_manage_payroll),
  );
  const pageSizeOptions = [25, 50, 100];
  const now = new Date();
  const currentYear = now.getFullYear();
  const currentMonth = String(now.getMonth() + 1).padStart(2, "0");
  const earliestFilterYear = 2025;
  const monthOptions = [
    { value: "01", label: "January" },
    { value: "02", label: "February" },
    { value: "03", label: "March" },
    { value: "04", label: "April" },
    { value: "05", label: "May" },
    { value: "06", label: "June" },
    { value: "07", label: "July" },
    { value: "08", label: "August" },
    { value: "09", label: "September" },
    { value: "10", label: "October" },
    { value: "11", label: "November" },
    { value: "12", label: "December" },
  ];
  const yearOptions = Array.from(
    { length: currentYear - earliestFilterYear + 1 },
    (_, index) => String(earliestFilterYear + index),
  );
  let periods = $state<PayrollPeriodOverview[]>([]);
  let summary = $state<PayrollOverviewSummary | null>(null);
  let total = $state(0);
  let page = $state(1);
  let pageSize = $state(25);
  let statusFilters = $state<string[]>([]);
  let periodMonthFilter = $state("");
  let draftPeriodMonth = $state(currentMonth);
  let draftPeriodYear = $state(String(currentYear));
  let periodFilterOpen = $state(false);
  let periodFilterTrigger: HTMLButtonElement;
  let periodFilterPopover: HTMLDivElement;
  let loading = $state(true);
  let error = $state("");
  let requestId = 0;

  let createOpen = $state(false);
  let creating = $state(false);
  let selectedMonth = $state("");
  let selectedHalf = $state<"first" | "second">("first");
  let newPeriod = $state({
    label: "",
    start_date: "",
    end_date: "",
    cutoff: "",
  });
  const PERIOD_STATUS_META: Record<
    PayrollPeriodOverview["status"],
    { label: string; badgeClass: string }
  > = {
    OPEN: { label: "Open", badgeClass: "badge-soft badge-secondary" },
    LOCKED: { label: "Locked", badgeClass: "badge-soft badge-warning" },
    IN_REVIEW: { label: "In review", badgeClass: "badge-soft badge-warning" },
    APPROVED: { label: "Approved", badgeClass: "badge-soft badge-secondary" },
    PAID: { label: "Paid", badgeClass: "badge-soft badge-success" },
  };
  const periodStatusOptions = Object.entries(PERIOD_STATUS_META).map(
    ([value, meta]) => ({ value, label: meta.label }),
  );

  function formatCurrency(value: number | string) {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
      maximumFractionDigits: 2,
    }).format(Number(value) || 0);
  }

  function formatDate(value: string | null | undefined) {
    if (!value) return "—";
    const [year, month, day] = value.slice(0, 10).split("-").map(Number);
    if (!year || !month || !day) return value.slice(0, 10);
    return new Intl.DateTimeFormat("en-PH", {
      month: "short",
      day: "numeric",
      year: "numeric",
    }).format(new Date(year, month - 1, day));
  }

  async function loadOverview(
    targetPage: number,
    targetPageSize: number,
    targetStatuses: string[],
    targetPeriodMonth: string,
  ) {
    const currentRequest = ++requestId;
    loading = true;
    error = "";
    try {
      const result = await payrollApi.getPeriodsOverviewPage(
        targetPage,
        targetPageSize,
        targetStatuses,
        targetPeriodMonth,
      );
      if (currentRequest !== requestId) return;
      periods = result.items;
      summary = result.summary;
      total = result.total;
    } catch (err) {
      if (currentRequest !== requestId) return;
      error = err instanceof Error ? err.message : "Payroll could not load.";
    } finally {
      if (currentRequest === requestId) loading = false;
    }
  }

  $effect(() => {
    if (!browser) return;
    if (!getToken()) {
      void goto("/login");
      return;
    }
    void loadOverview(page, pageSize, statusFilters, periodMonthFilter);
  });

  const periodColumns = [
    {
      id: "period",
      label: "Pay Period",
      value: (period: PayrollPeriodOverview) =>
        period.label ||
        `${formatDate(period.start_date)} – ${formatDate(period.end_date)}`,
      sortable: false,
    },
    {
      id: "status",
      label: "Status",
      value: (period: PayrollPeriodOverview) =>
        PERIOD_STATUS_META[period.status].label,
      badgeClass: (period: PayrollPeriodOverview) =>
        PERIOD_STATUS_META[period.status].badgeClass,
      sortable: false,
    },
    {
      id: "employees",
      label: "Employees",
      value: (period: PayrollPeriodOverview) => period.run_count,
      sortable: false,
    },
    {
      id: "tasks",
      label: "Tasks",
      value: (period: PayrollPeriodOverview) => period.task_count,
      sortable: false,
    },
    {
      id: "payroll",
      label: "Payroll Total",
      value: (period: PayrollPeriodOverview) =>
        formatCurrency(period.payroll_total),
      sortable: false,
    },
    {
      id: "paid",
      label: "Paid Runs",
      value: (period: PayrollPeriodOverview) =>
        `${period.paid_run_count} of ${period.run_count}`,
      sortable: false,
    },
  ];

  function openCreateDialog() {
    const now = new Date();
    let candidate: { month: string; half: "first" | "second" } | undefined;
    for (let offset = 0; offset < 24 && !candidate; offset += 1) {
      const date = new Date(now.getFullYear(), now.getMonth() + offset, 1);
      const month = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
      for (const half of ["first", "second"] as const) {
        const range = periodRange(month, half);
        if (
          !periods.some(
            (period) =>
              period.start_date?.slice(0, 10) === range.start_date &&
              period.end_date?.slice(0, 10) === range.end_date,
          )
        ) {
          candidate = { month, half };
          break;
        }
      }
    }
    selectedMonth =
      candidate?.month ??
      `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
    selectedHalf = candidate?.half ?? "first";
    updateNewPeriod();
    createOpen = true;
  }

  function periodRange(month: string, half: "first" | "second") {
    const [year, monthNumber] = month.split("-").map(Number);
    const lastDay = new Date(year, monthNumber, 0).getDate();
    const startDay = half === "first" ? 1 : 15;
    const endDay = half === "first" ? 14 : lastDay;
    const dateString = (day: number) =>
      `${year}-${String(monthNumber).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    return {
      start_date: dateString(startDay),
      end_date: dateString(endDay),
      label: `${new Date(year, monthNumber - 1).toLocaleString("en-PH", { month: "long" })} ${startDay}-${endDay}, ${year}`,
    };
  }

  function updateNewPeriod() {
    if (!selectedMonth) return;
    const range = periodRange(selectedMonth, selectedHalf);
    newPeriod = { ...range, cutoff: range.end_date };
  }

  async function handleCreate() {
    creating = true;
    try {
      await payrollApi.createPeriod(newPeriod);
      createOpen = false;
      page = 1;
      statusFilters = [];
      periodMonthFilter = "";
      toast.success("Payroll period created.");
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Failed to create period.",
      );
    } finally {
      creating = false;
    }
  }
</script>

<svelte:head>
  <title>Payroll · OCMC HQ</title>
  <meta
    name="description"
    content="Prepare, review, and record payroll period by period."
  />
</svelte:head>

<div class="flex flex-col gap-6">
  <header class="flex flex-wrap items-center justify-between gap-4">
    <div class="flex w-full flex-wrap items-center justify-between gap-4">
      <div>
        <h2 class="text-xl font-bold">Payroll</h2>
      </div>
      {#if canManagePayroll}
        <button
          type="button"
          onclick={openCreateDialog}
          class="btn btn-primary btn-sm gap-2"
        >
          <PlusIcon class="size-4" aria-hidden="true" />
          New Pay Period
        </button>
      {/if}
    </div>
  </header>

  {#if summary}
    <ul
      role="list"
      class="list grid gap-2 sm:grid-cols-3"
      aria-label="Payroll Summary"
    >
      <li
        class="flex items-center justify-between gap-4 rounded-box border border-base-300 bg-base-100 px-4 py-3"
      >
        <span class="text-base-content/70">Open Periods</span>
        <strong class="text-lg tabular-nums">{summary.open_period_count}</strong
        >
      </li>
      <li
        class="flex items-center justify-between gap-4 rounded-box border border-base-300 bg-base-100 px-4 py-3"
      >
        <span class="text-base-content/70">Runs to Review</span>
        <strong class="text-lg tabular-nums">
          {summary.review_run_count}
        </strong>
      </li>
      <li
        class="flex items-center justify-between gap-4 rounded-box border border-base-300 bg-base-100 px-4 py-3"
      >
        <span class="text-base-content/70">Payments to Record</span>
        <strong class="text-lg tabular-nums">
          {summary.awaiting_payment_run_count}
        </strong>
      </li>
    </ul>
  {/if}

  <section class="space-y-4" aria-label="Pay Periods">
    <search aria-label="Filter Pay Periods" class="w-full">
      <div class="flex w-full min-w-0 items-center gap-2">
        <div class="shrink-0">
          <DataTableFilter
            label="Status"
            options={periodStatusOptions}
            selected={statusFilters}
            onclear={() => {
              statusFilters = [];
              page = 1;
            }}
            onchange={(value, checked) => {
              statusFilters = checked
                ? [...statusFilters, value]
                : statusFilters.filter((status) => status !== value);
              page = 1;
            }}
          />
        </div>
        <div class="relative min-w-0 flex-1 sm:ml-auto sm:w-48 sm:flex-none">
          <button
            bind:this={periodFilterTrigger}
            id="period-month-filter-trigger"
            type="button"
            class="btn btn-soft btn-sm w-full min-w-0 justify-between whitespace-nowrap"
            style="anchor-name: --payroll-month-filter"
            {...{ popovertarget: "period-month-filter-popover" } as any}
            aria-haspopup="dialog"
            aria-controls="period-month-filter-popover"
            aria-expanded={periodFilterOpen}
          >
            <span class="flex min-w-0 items-center gap-2">
              <CalendarDaysIcon class="size-4 shrink-0" aria-hidden="true" />
              <span class="truncate">
                {#if periodMonthFilter}
                  {monthOptions[Number(periodMonthFilter.slice(5, 7)) - 1]
                    ?.label}
                  {periodMonthFilter.slice(0, 4)}
                {:else}
                  Filter by Date
                {/if}
              </span>
            </span>
            <ChevronDownIcon class="size-4 shrink-0" aria-hidden="true" />
          </button>
          <div
            bind:this={periodFilterPopover}
            id="period-month-filter-popover"
            class="dropdown dropdown-end pay-period-month-filter card w-80 max-w-[calc(100vw-2rem)] rounded-box border border-base-300 bg-base-100 shadow-lg"
            style="position-anchor: --payroll-month-filter"
            {...{ popover: "auto" } as any}
            role="dialog"
            aria-label="Filter by Month and Year"
            ontoggle={(event) => {
              periodFilterOpen = (event as ToggleEvent).newState === "open";
            }}
          >
            <div class="card-body w-80 max-w-[calc(100vw-2rem)] gap-4 p-4">
              <div class="grid grid-cols-2 gap-3">
                <div class="fieldset min-w-0 gap-1">
                  <label
                    class="label font-semibold text-base-content sr-only"
                    for="period-filter-month">Month</label
                  >
                  <Select.Root
                    type="single"
                    value={draftPeriodMonth}
                    onValueChange={(value) => (draftPeriodMonth = value)}
                  >
                    <Select.Trigger id="period-filter-month" class="w-full">
                      {monthOptions[Number(draftPeriodMonth) - 1]?.label}
                    </Select.Trigger>
                    <Select.Content class="!z-[999]">
                      {#each monthOptions as month (month.value)}
                        <Select.Item value={month.value} label={month.label}>
                          {month.label}
                        </Select.Item>
                      {/each}
                    </Select.Content>
                  </Select.Root>
                </div>
                <div class="fieldset min-w-0 gap-1">
                  <label
                    class="label font-semibold text-base-content sr-only"
                    for="period-filter-year">Year</label
                  >
                  <Select.Root
                    type="single"
                    value={draftPeriodYear}
                    onValueChange={(value) => (draftPeriodYear = value)}
                  >
                    <Select.Trigger id="period-filter-year" class="w-full">
                      {draftPeriodYear}
                    </Select.Trigger>
                    <Select.Content class="!z-[999]">
                      {#each yearOptions as year (year)}
                        <Select.Item value={year} label={year}
                          >{year}</Select.Item
                        >
                      {/each}
                    </Select.Content>
                  </Select.Root>
                </div>
              </div>
              <div class="card-actions justify-between">
                <button
                  type="button"
                  class="btn btn-ghost btn-sm"
                  onclick={() => {
                    periodMonthFilter = "";
                    draftPeriodMonth = currentMonth;
                    draftPeriodYear = String(currentYear);
                    page = 1;
                    periodFilterPopover?.hidePopover();
                    periodFilterTrigger?.focus();
                  }}
                >
                  Clear
                </button>
                <button
                  type="button"
                  class="btn btn-primary btn-sm"
                  onclick={() => {
                    periodMonthFilter = `${draftPeriodYear}-${draftPeriodMonth}`;
                    page = 1;
                    periodFilterPopover?.hidePopover();
                    periodFilterTrigger?.focus();
                  }}
                >
                  Apply
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </search>

    {#if error}
      <div
        class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-error/20 bg-error/5 px-4 py-3 text-error"
        role="alert"
      >
        <p>{error}</p>
        <button
          type="button"
          class="btn btn-ghost btn-sm"
          onclick={() =>
            void loadOverview(page, pageSize, statusFilters, periodMonthFilter)}
        >
          Try Again
        </button>
      </div>
    {:else if loading}
      <div class="grid gap-3 pt-2">
        {#each Array.from({ length: 3 }) as _, index (index)}
          <div class="skeleton h-12 w-full" aria-hidden="true"></div>
        {/each}
      </div>
    {:else}
      <div class="payroll-period-table">
        <DataTable
          data={periods}
          columns={periodColumns}
          caption="Payroll Pay Periods"
          size="sm"
          hideMobileDetailLabels={true}
          mobileColumns={["status", "employees", "payroll", "paid"]}
          onRowClick={(period) => void goto(`/payroll/${period.id}`)}
          emptyText={statusFilters.length || periodMonthFilter
            ? "No Matching Pay Periods"
            : "No Pay Periods Yet"}
          emptyDescription={statusFilters.length || periodMonthFilter
            ? "Try a different status or month."
            : "Create a period to begin reviewing approved work."}
        />
      </div>
      <!-- TODO: Revisit Payroll period pagination behavior in a later sprint. -->
      {#if total > pageSize}
        <Pagination
          {page}
          {pageSize}
          {total}
          {loading}
          {pageSizeOptions}
          onchange={(nextPage) => (page = nextPage)}
          onpagesizechange={(size) => {
            pageSize = size;
            page = 1;
          }}
        />
      {/if}
    {/if}
  </section>
</div>

<Dialog.Root bind:open={createOpen}>
  <Dialog.Content class="max-w-lg">
    <Dialog.Header>
      <Dialog.Title>Create a Pay Period</Dialog.Title>
      <Dialog.Description>
        Payroll periods follow the 1st-14th and 15th-to-month-end schedule.
      </Dialog.Description>
    </Dialog.Header>
    <div class="flex min-w-0 flex-col gap-4">
      <div class="grid grid-cols-2 gap-4">
        <div class="fieldset min-w-0">
          <label class="label font-semibold text-base-content" for="period-month"
            >Month</label
          >
          <input
            id="period-month"
            type="month"
            class="input border-base-300 w-full input-sm"
            bind:value={selectedMonth}
            oninput={updateNewPeriod}
          />
        </div>
        <div class="fieldset min-w-0">
          <label class="label font-semibold text-base-content" for="period-half"
            >Pay Period</label
          >
          <Select.Root
            type="single"
            value={selectedHalf}
            onValueChange={(value) => {
              selectedHalf = value as "first" | "second";
              updateNewPeriod();
            }}
          >
            <Select.Trigger id="period-half" class="w-full">
              {selectedHalf === "first" ? "1st-14th" : "15th-Month-End"}
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="first" label="1st-14th">1st-14th</Select.Item>
              <Select.Item value="second" label="15th-Month-End"
                >15th-Month-End</Select.Item
              >
            </Select.Content>
          </Select.Root>
        </div>
      </div>
      <p class="text-base text-base-content/65">
        {newPeriod.start_date} – {newPeriod.end_date}. Work is assigned by its
        recorded transition to Done.
      </p>
      <div class="fieldset min-w-0">
        <label class="label font-semibold text-base-content" for="period-label"
          >Period Name</label
        >
        <input
          id="period-label"
          class="input border-base-300 w-full input-sm"
          bind:value={newPeriod.label}
        />
      </div>
    </div>
    <Dialog.Footer>
      <button
        type="button"
        onclick={() => (createOpen = false)}
        class="btn btn-ghost btn-sm">Cancel</button
      >
      <button
        type="button"
        disabled={creating}
        onclick={handleCreate}
        class="btn btn-primary btn-sm gap-2"
      >
        {#if creating}<span class="loading loading-spinner loading-sm"
          ></span>{:else}<CheckIcon class="size-4" aria-hidden="true" />{/if}
        {creating ? "Creating..." : "Create Period"}
      </button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<style>
  :global(.payroll-period-table tbody) {
    font-weight: 400;
    text-transform: capitalize;
  }

  :global(.payroll-period-table tbody .font-medium) {
    font-weight: 400;
  }

  .pay-period-month-filter {
    overflow: visible;
  }

  @supports (position-area: block-end) {
    .pay-period-month-filter {
      inset: auto;
      margin: 0;
      position-area: block-end span-inline-end;
      position-try-fallbacks:
        flip-block,
        flip-inline,
        flip-block flip-inline;
    }
  }

  @supports not (position-area: block-end) {
    .pay-period-month-filter {
      position: fixed;
      inset: auto 1rem 1rem;
      margin: 0 auto;
    }
  }
</style>
