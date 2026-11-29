<script lang="ts">
  import { createQuery } from "@tanstack/svelte-query";
  import { page } from "$app/state";
  import { browser } from "$app/environment";
  import { goto } from "$app/navigation";
  import { toast } from "$lib/notifications";
  import { payrollApi } from "$lib/payroll/api.js";
  import { taskApi } from "$lib/task-manager/api.js";
  import type { PayrollEntry, PayrollPeriod } from "$lib/payroll/types.js";
  import type { User } from "$lib/task-manager/types.js";
  import { getToken } from "$lib/auth";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { queryKeys } from "$lib/api/query-keys.js";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";

  import * as Card from "$lib/components/ui/card/index.js";

  import * as Stats from "$lib/components/ui/stat/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";

  import PlayIcon from "@lucide/svelte/icons/play";
  import ArrowLeftIcon from "@lucide/svelte/icons/arrow-left";
  import UsersIcon from "@lucide/svelte/icons/users";
  import ListTodoIcon from "@lucide/svelte/icons/list-todo";
  import DollarSignIcon from "@lucide/svelte/icons/dollar-sign";

  let periodId = $derived(page.params.periodId ?? "");
  let period = $state<PayrollPeriod | null>(null);
  let entries = $state<PayrollEntry[]>([]);
  let users = $state<User[]>([]);
  let loading = $state(true);
  let entriesLoading = $state(true);
  let entrySearch = $state("");
  let entryStatusFilters = $state<string[]>([]);
  let error = $state("");
  const appState = useAppState();
  const periodQuery = createQuery(() => ({
    queryKey: queryKeys.payroll.period(
      appState.user?.id ?? "anonymous",
      appState.workspaceContext?.active_workspace_id ?? "global",
      periodId,
    ),
    queryFn: () => payrollApi.getPeriod(periodId),
    enabled: browser && Boolean(getToken()) && Boolean(periodId),
  }));
  const entriesQuery = createQuery(() => ({
    queryKey: queryKeys.payroll.entries(
      appState.user?.id ?? "anonymous",
      appState.workspaceContext?.active_workspace_id ?? "global",
      periodId,
      1,
    ),
    queryFn: () => payrollApi.getEntriesForPeriod(periodId),
    enabled: browser && Boolean(getToken()) && Boolean(periodId),
  }));

  const PERIOD_STATUS_META: Record<
    string,
    { label: string; badgeClass: string }
  > = {
    open: { label: "Open", badgeClass: "badge-soft badge-secondary" },
    closed: { label: "Closed", badgeClass: "badge-soft badge-secondary" },
    paid: { label: "Paid", badgeClass: "badge-soft badge-success" },
  };

  const ENTRY_STATUS_META: Record<
    string,
    { label: string; badgeClass: string }
  > = {
    draft: { label: "Draft", badgeClass: "badge-soft badge-secondary" },
    under_review: { label: "Under Review", badgeClass: "badge-soft badge-secondary" },
    approved: { label: "Approved", badgeClass: "badge-soft badge-success" },
    paid: { label: "Paid", badgeClass: "badge-soft badge-success" },
  };

  function formatCurrency(value: number | string | undefined): string {
    const n = Number(value ?? 0);
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
    }).format(n);
  }

  function formatDate(d?: string): string {
    if (!d) return "—";
    return d.split("T")[0];
  }

  function userName(id: string): string {
    return users.find((u) => u.id === id)?.full_name ?? id;
  }

  const entryColumns = [
    {
      id: "employee",
      label: "Employee",
      value: (entry: PayrollEntry) => userName(entry.user_id),
    },
    {
      id: "tasks",
      label: "Tasks",
      value: (entry: PayrollEntry) =>
        `${entry.total_tasks ?? 0} ${(entry.total_tasks ?? 0) === 1 ? "task" : "tasks"}`,
    },
    {
      id: "amount",
      label: "Amount",
      value: (entry: PayrollEntry) => formatCurrency(entry.total_amount),
    },
    {
      id: "status",
      label: "Status",
      value: (entry: PayrollEntry) =>
        (ENTRY_STATUS_META[entry.status] ?? ENTRY_STATUS_META.draft).label,
    },
  ];
  const entryStatusOptions = Object.entries(ENTRY_STATUS_META).map(
    ([value, meta]) => ({ value, label: meta.label }),
  );
  const visibleEntries = $derived(
    entries.filter((entry) => {
      const matchesSearch = entryColumns.some((column) =>
        String(column.value(entry)).toLowerCase().includes(entrySearch.toLowerCase()),
      );
      return (
        matchesSearch &&
        (!entryStatusFilters.length || entryStatusFilters.includes(entry.status))
      );
    }),
  );

  function periodTotal(): number {
    return entries.reduce((sum, e) => sum + (Number(e.total_amount) || 0), 0);
  }

  function periodTaskCount(): number {
    return entries.reduce((sum, e) => sum + (Number(e.total_tasks) || 0), 0);
  }

  $effect(() => {
    if (!browser) return;
    if (!getToken()) {
      goto("/login");
      return;
    }
    taskApi
      .getUsers()
      .then((u) => (users = u))
      .catch(() => {});
  });

  $effect(() => {
    if (periodQuery.data) period = periodQuery.data;
    if (entriesQuery.data) entries = entriesQuery.data;
    loading = periodQuery.isPending || periodQuery.isFetching;
    entriesLoading = entriesQuery.isPending || entriesQuery.isFetching;
    const queryError = periodQuery.error ?? entriesQuery.error;
    if (queryError) {
      error = queryError instanceof Error ? queryError.message : "Payroll could not load";
    }
  });

  async function loadPeriod(currentPeriodId: string) {
    if (page.params.periodId !== currentPeriodId) return;
    const result = await periodQuery.refetch();
    if (result.data && page.params.periodId === currentPeriodId) period = result.data;
  }

  async function loadEntries(currentPeriodId: string) {
    if (page.params.periodId !== currentPeriodId) return;
    const result = await entriesQuery.refetch();
    if (result.data && page.params.periodId === currentPeriodId) entries = result.data;
    if (result.error) {
      error =
        result.error instanceof Error
          ? result.error.message
          : "Payroll entries could not load";
    }
  }

  async function handleGenerate() {
    if (!period) return;
    if (
      !confirm(
        `Generate payroll for "${period.label}"? This includes approved tasks completed during this period.`,
      )
    )
      return;
    try {
      const result = await payrollApi.generate(period.id);
      toast.success(`Generated ${result.count} payroll entries.`);
      await loadEntries(period.id);
      await loadPeriod(period.id);
    } catch (err: any) {
      toast.error(err.message || "Failed to generate payroll");
    }
  }
</script>

<div class="flex flex-col gap-6">
  <!-- Back link -->
  <button type="button"
    onclick={() => goto("/payroll")}
    class="btn btn-ghost btn-sm gap-1.5 text-base-content/60"
  >
    <ArrowLeftIcon class="size-4" />
    Back to Periods
  </button>

  {#if error}
    <p class="rounded-md bg-error/10 p-3 text-sm text-error">
      {error}
    </p>
  {/if}

  <!-- Period header + generate button -->
  {#if period}
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <div class="flex items-center gap-2">
          <h1 class="text-2xl font-bold tracking-tight">{period.label}</h1>
          <div class={`badge ${PERIOD_STATUS_META[period.status]?.badgeClass}`}>
            {PERIOD_STATUS_META[period.status]?.label}
          </div>
        </div>
        <p class="mt-1 text-sm text-base-content/60">
          Eligible work: {formatDate(period.start_date)} →
          {formatDate(period.end_date)} (inclusive)
        </p>
      </div>
      <button type="button"
        onclick={handleGenerate}
        class="btn btn-outline border-base-300 btn-sm gap-1.5"
        disabled={period.status === "paid"}
      >
        <PlayIcon class="size-4" />
        {entries.length > 0 ? "Regenerate" : "Generate Payroll"}
      </button>
    </div>

    <!-- Summary stats -->
    <Stats.Root
      class="w-full stats-vertical border border-base-300 bg-base-100 lg:stats-horizontal"
    >
      <Stats.Item>
        <Stats.Figure class="text-primary"
          ><UsersIcon class="size-6" /></Stats.Figure
        >
        <Stats.Title>Users</Stats.Title>
        <Stats.Value class="tabular-nums">{entries.length}</Stats.Value>
      </Stats.Item>
      <Stats.Item>
        <Stats.Figure class="text-primary"
          ><ListTodoIcon class="size-6" /></Stats.Figure
        >
        <Stats.Title>Total Tasks</Stats.Title>
        <Stats.Value class="tabular-nums">{periodTaskCount()}</Stats.Value>
      </Stats.Item>
      <Stats.Item>
        <Stats.Figure class="text-primary"
          ><DollarSignIcon class="size-6" /></Stats.Figure
        >
        <Stats.Title>Period Total</Stats.Title>
        <Stats.Value class="tabular-nums"
          >{formatCurrency(periodTotal())}</Stats.Value
        >
      </Stats.Item>
    </Stats.Root>
  {:else if loading}
    <Skeleton class="h-16 w-full" />
  {/if}

  <!-- Per-user entries list -->
  {#if entriesLoading}
    <ul class="list w-full rounded-box bg-base-100 shadow-md">
      {#each Array.from({ length: 3 }) as _, i (i)}
        <li class="list-row items-center">
          <div><Skeleton class="size-10 rounded-xl" /></div>
          <div>
            <Skeleton class="h-4 w-32" />
            <Skeleton class="mt-1 h-3 w-20" />
          </div>
          <Skeleton class="h-6 w-16" />
        </li>
      {/each}
    </ul>
  {:else}
    <DataTableToolbar
      label="Filter Payroll Entries"
      searchLabel="Search Payroll Entries"
      placeholder="Search employees, tasks, or status..."
      value={entrySearch}
      onsearch={(value) => (entrySearch = value)}
    >
      <DataTableFilter
        label="Status"
        options={entryStatusOptions}
        selected={entryStatusFilters}
        onchange={(value, checked) => {
          entryStatusFilters = checked
            ? [...entryStatusFilters, value]
            : entryStatusFilters.filter((status) => status !== value);
        }}
      />
    </DataTableToolbar>
    <DataTable
      data={visibleEntries}
      columns={entryColumns}
      caption="Payroll Entries for {period?.label ?? 'current period'}"
      emptyText={entries.length ? "No matching payroll entries" : "No payroll entries"}
      emptyDescription={entries.length
        ? "Try another search term or status filter."
        : "Generate payroll to include approved tasks moved to Done during this cutoff."}
      onRowClick={(entry) => goto(`/payroll/${periodId}/${entry.id}`)}
    />
  {/if}
</div>
