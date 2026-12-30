<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { browser } from "$app/environment";
  import { goto } from "$app/navigation";
  import { onMount } from "svelte";
  import { toast } from "svelte-sonner";
  import { payrollApi } from "$lib/payroll/api.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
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

  import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import * as Popover from "$lib/components/ui/popover/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import type { BadgeVariant } from "$lib/components/ui/badge/badge.svelte";

  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import CheckIcon from "@lucide/svelte/icons/check";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import { TOOLBAR_FILTER_CLASS, TOOLBAR_ICON_CLASS } from "$lib/components/toolbar-styles.js";
  import { MediaQuery } from "svelte/reactivity";

  const isMobileList = new MediaQuery("max-width: 49.999rem");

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
  let loading = $state(true);
  let error = $state("");
  let requestId = 0;

  let createOpen = $state(false);
  let creating = $state(false);
  let selectedMonth = $state("");
  let createPeriodMonth = $state(currentMonth);
  let createPeriodYear = $state(String(currentYear));
  let selectedHalf = $state<"first" | "second">("first");
  let newPeriod = $state({
    label: "",
    start_date: "",
    end_date: "",
    cutoff: "",
  });
  const PERIOD_STATUS_META: Record<
    PayrollPeriodOverview["status"],
    { label: string; badgeVariant: BadgeVariant }
  > = {
    OPEN: { label: "Open", badgeVariant: "secondary" },
    LOCKED: { label: "Locked", badgeVariant: "warning" },
    IN_REVIEW: { label: "In review", badgeVariant: "warning" },
    APPROVED: { label: "Approved", badgeVariant: "secondary" },
    PAID: { label: "Paid", badgeVariant: "success" },
  };
  const periodStatusOptions = Object.entries(PERIOD_STATUS_META).map(
    ([value, meta]) => ({ value, label: meta.label }),
  );

  function handlePeriodFilterOpenChange(nextOpen: boolean) {
    if (!nextOpen) return;
    if (periodMonthFilter) {
      draftPeriodYear = periodMonthFilter.slice(0, 4);
      draftPeriodMonth = periodMonthFilter.slice(5, 7);
    } else {
      draftPeriodYear = String(currentYear);
      draftPeriodMonth = currentMonth;
    }
  }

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
      badgeVariant: (period: PayrollPeriodOverview) =>
        PERIOD_STATUS_META[period.status].badgeVariant,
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
    createPeriodYear = selectedMonth.slice(0, 4);
    createPeriodMonth = selectedMonth.slice(5, 7);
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

  function updateSelectedPeriodMonth() {
    selectedMonth = `${createPeriodYear}-${createPeriodMonth}`;
    updateNewPeriod();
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
      await loadOverview(1, pageSize, [], "");
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Failed to create period.",
      );
    } finally {
      creating = false;
    }
  }

  onMount(() =>
    subscribeEntityInvalidation(
      (entity) => entity !== null && entity.startsWith("payroll"),
      () => void loadOverview(page, pageSize, statusFilters, periodMonthFilter),
    ),
  );
  const Ui = $derived(dialogParts());
</script>

<svelte:head>
  <title>Payroll · OCMC HQ</title>
  <meta
    name="description"
    content="Prepare, review, and record payroll period by period."
  />
</svelte:head>

<div class="page-canvas page-canvas-flat" data-layout-label="Payroll canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="flex flex-col gap-6">
  <PageHeader title="Payroll">
    {#if canManagePayroll}
      <Button size="sm"
        variant={isMobileList.current ? "outline" : "default"}
        type="button"
        aria-label="New Pay Period"
        class={TOOLBAR_ICON_CLASS}
        onclick={openCreateDialog}
      >
        <PlusIcon class="size-4 max-[49.999rem]:size-5" aria-hidden="true" />
        <span class="max-[49.999rem]:sr-only">New Pay Period</span>
      </Button>
    {/if}
  </PageHeader>

  {#if summary}
    <ul
      role="list"
      class="list grid gap-2 sm:grid-cols-3"
      aria-label="Payroll Summary"
    >
      <li
        class="flex items-center justify-between gap-4 rounded-xl border border-border bg-card px-4 py-3"
      >
        <span class="text-foreground/70">Open Periods</span>
        <strong class="text-lg tabular-nums">{summary.open_period_count}</strong
        >
      </li>
      <li
        class="flex items-center justify-between gap-4 rounded-xl border border-border bg-card px-4 py-3"
      >
        <span class="text-foreground/70">Runs to Review</span>
        <strong class="text-lg tabular-nums">
          {summary.review_run_count}
        </strong>
      </li>
      <li
        class="flex items-center justify-between gap-4 rounded-xl border border-border bg-card px-4 py-3"
      >
        <span class="text-foreground/70">Payments to Record</span>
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
            triggerClass={TOOLBAR_FILTER_CLASS}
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
        <div class="min-w-0 flex-1 sm:ml-auto sm:w-48 sm:flex-none">
          <Popover.Root
            bind:open={periodFilterOpen}
            onOpenChange={handlePeriodFilterOpenChange}
          >
            <Popover.Trigger>
              {#snippet child({ props })}
                <Button
                  {...props}
                  type="button"
                  variant="secondary"
                  size="sm"
                  class="w-full min-w-0 justify-between {TOOLBAR_FILTER_CLASS}"
                >
                  <span class="flex min-w-0 items-center gap-2">
                    <CalendarDaysIcon data-icon="inline-start" aria-hidden="true" />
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
                  <ChevronDownIcon data-icon="inline-end" aria-hidden="true" />
                </Button>
              {/snippet}
            </Popover.Trigger>
            <Popover.Content
              align="end"
              class="w-80 max-w-[calc(100vw-2rem)]"
              aria-label="Filter by Month and Year"
            >
              <div class="flex flex-col gap-4">
                <div class="grid grid-cols-2 gap-3">
                  <Field.Field>
                    <Field.Label for="period-filter-month">Month</Field.Label>
                    <Select.Root
                      type="single"
                      bind:value={draftPeriodMonth}
                      items={monthOptions}
                    >
                      <Select.Trigger size="sm" id="period-filter-month" class="w-full min-w-0">
                        <Select.Value />
                      </Select.Trigger>
                      <Select.Content>
                        {#each monthOptions as month (month.value)}
                          <Select.Item value={month.value} label={month.label}>{month.label}</Select.Item>
                        {/each}
                      </Select.Content>
                    </Select.Root>
                  </Field.Field>
                  <Field.Field>
                    <Field.Label for="period-filter-year">Year</Field.Label>
                    <Select.Root
                      type="single"
                      bind:value={draftPeriodYear}
                      items={yearOptions.map((year) => ({ value: year, label: year }))}
                    >
                      <Select.Trigger size="sm" id="period-filter-year" class="w-full min-w-0">
                        <Select.Value />
                      </Select.Trigger>
                      <Select.Content>
                        {#each yearOptions as year (year)}
                          <Select.Item value={year} label={year}>{year}</Select.Item>
                        {/each}
                      </Select.Content>
                    </Select.Root>
                  </Field.Field>
                </div>
                <div class="flex items-center justify-between gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onclick={() => {
                      periodMonthFilter = "";
                      draftPeriodMonth = currentMonth;
                      draftPeriodYear = String(currentYear);
                      page = 1;
                      periodFilterOpen = false;
                    }}
                  >
                    Clear
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    onclick={() => {
                      periodMonthFilter = `${draftPeriodYear}-${draftPeriodMonth}`;
                      page = 1;
                      periodFilterOpen = false;
                    }}
                  >
                    Apply
                  </Button>
                </div>
              </div>
            </Popover.Content>
          </Popover.Root>
        </div>
      </div>
    </search>

    {#if error}
      <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
        <p>{error}</p>
        <Button variant="ghost" size="sm"
          type="button"
          onclick={() =>
            void loadOverview(page, pageSize, statusFilters, periodMonthFilter)}
        >
          Try Again
        </Button>
      </Alert.Root>
    {:else if loading}
      <div class="grid gap-3 pt-2">
        {#each Array.from({ length: 3 }) as _, index (index)}
          <Skeleton class="h-12 w-full" aria-hidden="true"></Skeleton>
        {/each}
      </div>
    {:else}
      <div>
        <DataTable
          data={periods}
          columns={periodColumns}
          caption="Payroll Pay Periods"
          size="sm"
          hideMobileDetailLabels={true}
          mobileColumns={["payroll", "status"]}
          mobileLayout="stacked"
          rowAvatars={(period) => period.employees.map((person) => ({ id: person.user_id, name: person.name, avatar_url: person.avatar_url }))}
          onRowClick={(period) => void goto(`/payroll/${period.id}`)}
          emptyText={statusFilters.length || periodMonthFilter
            ? "No Matching Pay Periods"
            : "No Pay Periods Yet"}
          emptyDescription={statusFilters.length || periodMonthFilter
            ? "Try a different status or month."
            : "Create a period to begin reviewing approved work."}
          emptyCtaLabel={statusFilters.length || periodMonthFilter
            ? undefined
            : "Create Period"}
          onEmptyCta={openCreateDialog}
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
  </div>
</div>

<ResponsiveDialog bind:open={createOpen} class="max-w-lg">
  {#snippet body()}
    <form
      id="period-form"
      class="contents"
      onsubmit={(event) => {
        event.preventDefault();
        void handleCreate();
      }} novalidate>
    <Ui.Header class="max-[49.999rem]:p-0 max-[49.999rem]:pb-2">
      <Ui.Title>Create a Pay Period</Ui.Title>
      <Ui.Description>
        Payroll periods follow the 1st-14th and 15th-to-month-end schedule.
      </Ui.Description>
    </Ui.Header>
    <div class="flex min-w-0 flex-col gap-4">
      <div class="grid grid-cols-2 gap-4">
        <Field.Set>
          <Field.Legend variant="label">Month</Field.Legend>
          <div class="grid grid-cols-2 gap-2">
            <Field.Label class="sr-only" for="period-create-month">Month</Field.Label>
            <Select.Root
              type="single"
              value={createPeriodMonth}
              onValueChange={(v) => {
                createPeriodMonth = v;
                updateSelectedPeriodMonth();
              }}
              items={monthOptions}
            >
              <Select.Trigger id="period-create-month" class="w-full min-w-0">
                <Select.Value />
              </Select.Trigger>
              <Select.Content>
                {#each monthOptions as month (month.value)}
                  <Select.Item value={month.value} label={month.label}>{month.label}</Select.Item>
                {/each}
              </Select.Content>
            </Select.Root>
            <Field.Label class="sr-only" for="period-create-year">Year</Field.Label>
            <Select.Root
              type="single"
              value={createPeriodYear}
              onValueChange={(v) => {
                createPeriodYear = v;
                updateSelectedPeriodMonth();
              }}
              items={yearOptions.map((year) => ({ value: year, label: year }))}
            >
              <Select.Trigger id="period-create-year" class="w-full min-w-0">
                <Select.Value />
              </Select.Trigger>
              <Select.Content>
                {#each yearOptions as year (year)}
                  <Select.Item value={year} label={year}>{year}</Select.Item>
                {/each}
              </Select.Content>
            </Select.Root>
          </div>
        </Field.Set>
        <Field.Field>
          <Field.Label for="period-half"
            >Pay Period</Field.Label>
          <Select.Root
            type="single"
            value={selectedHalf}
            onValueChange={(v) => {
              selectedHalf = v as "first" | "second";
              updateNewPeriod();
            }}
            items={[
              { value: "first", label: "1st-14th" },
              { value: "second", label: "15th-Month-End" },
            ]}
          >
            <Select.Trigger id="period-half" class="w-full min-w-0">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="first" label="1st-14th">1st-14th</Select.Item>
              <Select.Item value="second" label="15th-Month-End">15th-Month-End</Select.Item>
            </Select.Content>
          </Select.Root>
        </Field.Field>
      </div>
      <p class="text-base text-foreground/65">
        {newPeriod.start_date} – {newPeriod.end_date}. Work is assigned by its
        recorded transition to Done.
      </p>
      <Field.Field>
        <Field.Label for="period-label"
          >Period Name</Field.Label>
        <Input
          id="period-label"
          class="text-sm"
          bind:value={newPeriod.label}
        />
      </Field.Field>
    </div>
    </form>
  {/snippet}

  {#snippet footer()}
    <Ui.Footer>
      <Button variant={isMobileDialog() ? "outline" : "ghost"}
        type="button"
        class="max-[49.999rem]:w-full"
        onclick={() => (createOpen = false)}>Cancel</Button>
      <Button
        type="submit"
        form="period-form"
        disabled={creating}
        class="max-[49.999rem]:order-first max-[49.999rem]:w-full"
      >
        {#if creating}<Spinner class="size-4" />{:else}<CheckIcon class="size-4" aria-hidden="true" />{/if}
        {creating ? "Creating..." : "Create Period"}
      </Button>
    </Ui.Footer>
  {/snippet}
</ResponsiveDialog>

