<script lang="ts">
  import { createQuery } from "@tanstack/svelte-query";
  import { page } from "$app/state";
  import { browser } from "$app/environment";
  import { goto } from "$app/navigation";
  import { toast } from "$lib/notifications";
  import { payrollApi } from "$lib/payroll/api.js";
  import { taskApi } from "$lib/task-manager/api.js";
  import type {
    PayrollEntry,
    PayrollPeriod,
    PayrollPreview,
  } from "$lib/payroll/types.js";
  import type { User } from "$lib/task-manager/types.js";
  import { getToken } from "$lib/auth";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { queryKeys } from "$lib/api/query-keys.js";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";

  import PayrollAttendanceReview from "$lib/components/payroll-attendance-review.svelte";
  import PayrollEntryDialog from "$lib/components/payroll-entry-dialog.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import DataTable from "$lib/components/data-table.svelte";

  import EyeIcon from "@lucide/svelte/icons/eye";
  import ChevronLeftIcon from "@lucide/svelte/icons/chevron-left";
  import SearchIcon from "@lucide/svelte/icons/search";
  import CheckIcon from "@lucide/svelte/icons/check";

  let periodId = $derived(page.params.periodId ?? "");
  let period = $state<PayrollPeriod | null>(null);
  let entries = $state<PayrollEntry[]>([]);
  let users = $state<User[]>([]);
  let loading = $state(true);
  let entriesLoading = $state(true);
  let entrySearch = $state("");
  let entryStatusFilter = $state("");
  let selectedEntryId = $state("");
  let entryDialogOpen = $state(false);
  let dismissedEntryId = $state("");
  let error = $state("");
  let previewOpen = $state(false);
  let previewLoading = $state(false);
  let preview = $state<PayrollPreview | null>(null);
  let approvePayOpen = $state(false);
  let approvePayLoading = $state(false);
  let pendingDtrEmployees = $state<number | null>(null);
  const entrySearchId = $props.id();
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
    under_review: {
      label: "Under Review",
      badgeClass: "badge-soft badge-warning",
    },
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
      label: "Work Items",
      value: (entry: PayrollEntry) => entry.total_tasks ?? 0,
    },
    {
      id: "amount",
      label: "Task Pay",
      value: (entry: PayrollEntry) => formatCurrency(entry.total_amount),
      sortable: false,
    },
    {
      id: "status",
      label: "Payroll Stage",
      value: (entry: PayrollEntry) =>
        (ENTRY_STATUS_META[entry.status] ?? ENTRY_STATUS_META.draft).label,
      badgeClass: (entry: PayrollEntry) =>
        (ENTRY_STATUS_META[entry.status] ?? ENTRY_STATUS_META.draft).badgeClass,
      sortable: false,
    },
  ];
  const visibleEntries = $derived(
    entries.filter((entry) => {
      const query = entrySearch.trim().toLowerCase();
      const matchesSearch = entryColumns.some((column) =>
        String(column.value(entry)).toLowerCase().includes(query),
      );
      return (
        matchesSearch &&
        (!entryStatusFilter || entry.status === entryStatusFilter)
      );
    }),
  );
  const entryStatusCounts = $derived({
    all: entries.length,
    draft: entries.filter((entry) => entry.status === "draft").length,
    under_review: entries.filter((entry) => entry.status === "under_review")
      .length,
    approved: entries.filter((entry) => entry.status === "approved").length,
    paid: entries.filter((entry) => entry.status === "paid").length,
  });
  const allEntriesApproved = $derived(
    entries.length > 0 &&
      entries.every((entry) => ["approved", "paid"].includes(entry.status)),
  );
  const canPreviewPayroll = $derived(
    period?.status === "open" &&
      (entries.length === 0 ||
        entries.every((entry) => entry.status === "draft")),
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
      error =
        queryError instanceof Error
          ? queryError.message
          : "Payroll could not load";
    } else {
      error = "";
    }
  });

  $effect(() => {
    const routedEntryId = page.url.searchParams.get("entry");
    if (!routedEntryId) {
      dismissedEntryId = "";
      return;
    }
    if (routedEntryId === dismissedEntryId) return;
    selectedEntryId = routedEntryId;
    entryDialogOpen = true;
  });

  function openEntry(entry: PayrollEntry) {
    selectedEntryId = entry.id;
    entryDialogOpen = true;
  }

  function closeEntryDialog() {
    selectedEntryId = "";
    const routedEntryId = page.url.searchParams.get("entry");
    if (!routedEntryId) return;

    dismissedEntryId = routedEntryId;
    const url = new URL(page.url);
    url.searchParams.delete("entry");
    void goto(url, { replaceState: true, noScroll: true });
  }

  async function refreshPeriodData() {
    if (!period) return;
    await Promise.all([loadEntries(period.id), loadPeriod(period.id)]);
  }

  async function loadPeriod(currentPeriodId: string) {
    if (page.params.periodId !== currentPeriodId) return;
    const result = await periodQuery.refetch();
    if (result.data && page.params.periodId === currentPeriodId)
      period = result.data;
  }

  async function loadEntries(currentPeriodId: string) {
    if (page.params.periodId !== currentPeriodId) return;
    const result = await entriesQuery.refetch();
    if (result.data && page.params.periodId === currentPeriodId)
      entries = result.data;
    if (result.error) {
      error =
        result.error instanceof Error
          ? result.error.message
          : "Payroll entries could not load";
    }
  }

  async function handleGenerate() {
    if (!period || !canPreviewPayroll) return;
    previewLoading = true;
    try {
      preview = await payrollApi.getPayrollPreview(period.id);
      previewOpen = true;
    } catch (err: any) {
      toast.error(err.message || "Could not prepare a payroll preview");
    } finally {
      previewLoading = false;
    }
  }

  async function confirmGenerate() {
    if (!period || !canPreviewPayroll || !preview?.can_generate) return;
    try {
      const result = await payrollApi.generate(period.id);
      previewOpen = false;
      toast.success(`Generated ${result.count} payroll entries.`);
      await loadEntries(period.id);
      await loadPeriod(period.id);
    } catch (err: any) {
      toast.error(err.message || "Failed to generate payroll");
    }
  }

  async function handleApprovePay() {
    if (
      !period ||
      !allEntriesApproved ||
      period.status !== "open" ||
      pendingDtrEmployees !== 0
    ) return;
    approvePayLoading = true;
    try {
      period = await payrollApi.approvePeriod(period.id);
      approvePayOpen = false;
      toast.success("Payroll approved, closed, and invoices issued.");
      await refreshPeriodData();
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not approve payroll.",
      );
    } finally {
      approvePayLoading = false;
    }
  }
</script>

<div class="flex flex-col gap-6">
  {#if error}
    <div
      class="flex flex-wrap items-center justify-between gap-3 rounded-box border border-error/20 bg-error/5 px-4 py-3 text-error"
      role="alert"
    >
      <p>{error}</p>
      <button
        type="button"
        class="btn btn-ghost btn-sm"
        onclick={() => {
          void loadPeriod(periodId);
          void loadEntries(periodId);
        }}
      >
        Try Again
      </button>
    </div>
  {/if}

  {#if period}
    {@const periodStatus =
      PERIOD_STATUS_META[period.status] ?? PERIOD_STATUS_META.open}
    <header
      class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
    >
      <div class="flex min-w-0 items-center gap-2">
        <a
          href="/payroll"
          class="btn btn-ghost btn-sm btn-square shrink-0"
          aria-label="Back to Payroll"
        >
          <ChevronLeftIcon class="size-4" aria-hidden="true" />
        </a>
        <div class="flex min-w-0 flex-wrap items-center gap-2">
          <h2 class="text-xl font-bold tracking-tight">{period.label}</h2>
          <div class="badge badge-md badge-primary">{periodStatus.label}</div>
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        {#if period.status === "open" &&
          allEntriesApproved &&
          pendingDtrEmployees === 0}
          <button
            type="button"
            onclick={() => (approvePayOpen = true)}
            class="btn btn-primary btn-sm gap-1.5"
            disabled={approvePayLoading}
          >
            <CheckIcon class="size-4" aria-hidden="true" />
            Approve Pay
          </button>
        {:else if canPreviewPayroll}
          <button
            type="button"
            onclick={handleGenerate}
            class="btn btn-primary btn-sm gap-1.5"
            disabled={previewLoading}
          >
            <EyeIcon class="size-4" aria-hidden="true" />
            {previewLoading
              ? "Checking Payroll..."
              : entries.length
                ? "Review Payroll Preview"
                : "Preview Eligible Work"}
          </button>
        {/if}
      </div>
    </header>

    <p class="text-base-content/75">
      Review attendance and eligible task pay for this period. Approve each
      employee's task pay before approving the period and issuing invoices.
      Record payments only after they happen outside OCMC HQ.
    </p>

    <dl
      class="grid divide-y divide-base-300 rounded-box border border-base-300 bg-base-100 sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x"
      aria-label="Pay Period Totals"
    >
      <div class="flex items-center justify-between gap-4 px-4 py-3">
        <dt class="text-base-content/70">Task-pay employees</dt>
        <dd class="font-semibold tabular-nums">{entries.length}</dd>
      </div>
      <div class="flex items-center justify-between gap-4 px-4 py-3">
        <dt class="text-base-content/70">Work Items</dt>
        <dd class="font-semibold tabular-nums">{periodTaskCount()}</dd>
      </div>
      <div class="flex items-center justify-between gap-4 px-4 py-3">
        <dt class="text-base-content/70">DTR reviews</dt>
        <dd class="font-semibold tabular-nums">
          {pendingDtrEmployees ?? "Checking"}
        </dd>
      </div>
      <div class="flex items-center justify-between gap-4 px-4 py-3">
        <dt class="text-base-content/70">Task pay total</dt>
        <dd class="font-semibold tabular-nums">
          {formatCurrency(periodTotal())}
        </dd>
      </div>
    </dl>
  {:else if loading}
    <Skeleton class="h-16 w-full" />
  {/if}

  {#if period}
    <PayrollAttendanceReview
      {periodId}
      periodStatus={period.status}
      onPendingChange={(count) => (pendingDtrEmployees = count)}
      onupdated={refreshPeriodData}
    />
  {/if}

  {#if period && !entriesLoading && entries.length > 0}
    {#if period.status === "open"}
      <section
        class="flex flex-wrap items-center justify-between gap-3 rounded-box border border-base-300 bg-base-100 px-4 py-3"
        aria-label="Employee Pay Review Progress"
      >
        <div>
          <h3 class="font-semibold">Employee Pay Review</h3>
          <p class="text-sm text-base-content/75">
            {#if allEntriesApproved && pendingDtrEmployees === 0}
              All {entries.length} employee entries and DTR reviews are
              complete. Approve Pay to close this period and issue invoices.
            {:else if allEntriesApproved && pendingDtrEmployees !== null}
              Task pay is approved, but {pendingDtrEmployees} employee DTR
              {pendingDtrEmployees === 1 ? "review remains" : "reviews remain"}.
            {:else if allEntriesApproved}
              Checking DTR review status before period approval.
            {:else}
              {entryStatusCounts.approved} of {entries.length} entries approved.
              Open each employee row to review, adjust, and approve task pay.
            {/if}
          </p>
        </div>
        <span class="badge badge-soft badge-secondary tabular-nums">
          {entryStatusCounts.approved} / {entries.length} Approved
        </span>
      </section>
    {:else if period.status === "closed"}
      <p
        class="rounded-box border border-base-300 bg-base-100 px-4 py-3 text-base-content/75"
        role="status"
      >
        Payroll is approved and closed. Invoices are issued; record each payment
        after it happens outside OCMC HQ.
      </p>
    {:else if period.status === "paid"}
      <p
        class="rounded-box border border-base-300 bg-base-100 px-4 py-3 text-base-content/75"
        role="status"
      >
        All employee payments are recorded for this period.
      </p>
    {/if}
  {/if}

  <section class="space-y-3" aria-label="Employee Payroll Entries">
    {#if entriesLoading}
      <ul class="grid gap-2" aria-label="Loading payroll entries">
        {#each Array.from({ length: 3 }) as _, i (i)}
          <li>
            <Skeleton class="h-12 w-full rounded-box" />
          </li>
        {/each}
      </ul>
    {:else}
      {#snippet countBadge(count: number)}
        <span
          class="badge badge-sm badge-secondary text-base-100 tabular-nums ml-2 rounded-full"
          >{count}</span
        >
      {/snippet}

      <Tabs.Root bind:value={entryStatusFilter} class="">
        <div
          class="flex min-w-0 flex-row flex-wrap items-center justify-between gap-3"
        >
          <Tabs.List
            size="sm"
            aria-label="Filter Employee Payroll Entries by Stage"
            class="max-w-full flex-nowrap self-center overflow-x-auto sm:w-fit"
          >
            <Tabs.Trigger
              id="entry-status-all"
              value=""
              class="flex-none whitespace-nowrap"
            >
              All {@render countBadge(entryStatusCounts.all)}
            </Tabs.Trigger>
            <Tabs.Trigger
              id="entry-status-draft"
              value="draft"
              class="flex-none whitespace-nowrap"
            >
              Draft {@render countBadge(entryStatusCounts.draft)}
            </Tabs.Trigger>
            <Tabs.Trigger
              id="entry-status-under_review"
              value="under_review"
              class="flex-none whitespace-nowrap"
            >
              Under Review {@render countBadge(entryStatusCounts.under_review)}
            </Tabs.Trigger>
            <Tabs.Trigger
              id="entry-status-approved"
              value="approved"
              class="flex-none whitespace-nowrap"
            >
              Approved {@render countBadge(entryStatusCounts.approved)}
            </Tabs.Trigger>
            <Tabs.Trigger
              id="entry-status-paid"
              value="paid"
              class="flex-none whitespace-nowrap"
            >
              Paid {@render countBadge(entryStatusCounts.paid)}
            </Tabs.Trigger>
          </Tabs.List>
          <search
            aria-label="Search Payroll Entries"
            class="w-full min-w-0 self-center sm:ml-auto sm:w-72"
          >
            <label class="sr-only" for={entrySearchId}
              >Search Employees or Payroll Stages</label
            >
            <div class="input input-sm w-full">
              <SearchIcon
                size={14}
                class="shrink-0 text-base-content/60"
                aria-hidden="true"
              />
              <input
                id={entrySearchId}
                type="search"
                placeholder="Search Employee or Stage"
                value={entrySearch}
                class="grow min-w-0"
                oninput={(event) => (entrySearch = event.currentTarget.value)}
              />
            </div>
          </search>
        </div>

        <Tabs.Content
          value={entryStatusFilter}
          id="employee-payroll-entries"
          aria-labelledby={entryStatusFilter
            ? `entry-status-${entryStatusFilter}`
            : "entry-status-all"}
          class="min-w-0"
        >
          <DataTable
            data={visibleEntries}
            columns={entryColumns}
            caption={`Payroll Entries for ${period?.label ?? "This Period"}`}
            size="sm"
            hideMobileDetailLabels={true}
            mobileColumns={["tasks", "amount", "status"]}
            emptyText={entries.length
              ? "No Matching Payroll Entries"
              : "No Payroll Entries Yet"}
            emptyDescription={entries.length
              ? "Try a different search or stage."
              : "Preview eligible work to generate draft entries for this period."}
            onRowClick={openEntry}
          />
        </Tabs.Content>
      </Tabs.Root>
    {/if}
  </section>
</div>

<Dialog.Root bind:open={approvePayOpen}>
  <Dialog.Content class="max-w-lg">
    <Dialog.Header>
      <Dialog.Title>Approve Pay for {period?.label ?? "This Period"}?</Dialog.Title>
      <Dialog.Description>
        This closes the period and issues invoices for {entries.length}
        employees totalling {formatCurrency(periodTotal())}. It does not transfer
        money. Record each payment only after it happens outside OCMC HQ.
      </Dialog.Description>
    </Dialog.Header>
    <Dialog.Footer>
      <button
        type="button"
        class="btn btn-ghost btn-sm"
        onclick={() => (approvePayOpen = false)}
        disabled={approvePayLoading}
      >
        Cancel
      </button>
      <button
        type="button"
        class="btn btn-primary btn-sm"
        onclick={handleApprovePay}
        disabled={approvePayLoading || !allEntriesApproved}
      >
        {approvePayLoading ? "Approving Pay..." : "Approve Pay"}
      </button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<Dialog.Root bind:open={previewOpen}>
  <Dialog.Content class="max-h-[85dvh] max-w-3xl overflow-y-auto">
    <Dialog.Header>
      <Dialog.Title>Review Payroll Preview</Dialog.Title>
      <Dialog.Description>
        Eligible work uses the rate saved at approval and the recorded date the
        task moved to Done.
      </Dialog.Description>
    </Dialog.Header>
    {#if preview}
      <dl
        class="grid divide-y divide-base-300 rounded-box border border-base-300 sm:grid-cols-3 sm:divide-x sm:divide-y-0"
        aria-label="Payroll Preview Totals"
      >
        <div class="flex items-center justify-between gap-3 px-4 py-3">
          <dt class="text-base-content/70">Employees in Payroll</dt>
          <dd class="font-semibold tabular-nums">{preview.employee_count}</dd>
        </div>
        <div class="flex items-center justify-between gap-3 px-4 py-3">
          <dt class="text-base-content/70">Work Items</dt>
          <dd class="font-semibold tabular-nums">{preview.task_count}</dd>
        </div>
        <div class="flex items-center justify-between gap-3 px-4 py-3">
          <dt class="text-base-content/70">Payroll Total</dt>
          <dd class="font-semibold tabular-nums">
            {formatCurrency(preview.total_amount)}
          </dd>
        </div>
      </dl>
      {#if entries.length}
        <p
          class="rounded-box border border-base-300 px-4 py-3 text-base-content/75"
        >
          Generating again replaces this period's draft or under-review entries.
          Approved and paid entries prevent regeneration.
        </p>
      {/if}
      {#if preview.blockers.length}
        <section class="space-y-2" aria-labelledby="preview-blockers-heading">
          <h3 id="preview-blockers-heading" class="font-semibold text-error">
            Resolve These Items Before Generating
          </h3>
          <ul class="list-disc space-y-2 pl-5">
            {#each preview.blockers as blocker, index (`${blocker.code}-${blocker.submission_id ?? index}`)}
              <li>
                {blocker.message}
                {#if blocker.employee_name || blocker.task_title}
                  <span class="block text-base-content/65"
                    >{[blocker.employee_name, blocker.task_title]
                      .filter(Boolean)
                      .join(" · ")}</span
                  >
                {/if}
              </li>
            {/each}
          </ul>
        </section>
      {/if}
      {#if preview.entries.length}
        <section class="space-y-3" aria-labelledby="preview-entries-heading">
          <h3 id="preview-entries-heading" class="font-semibold">
            Eligible Work by Employee
          </h3>
          <ul class="divide-y divide-base-300" role="list">
            {#each preview.entries as entry (entry.user_id)}
              <li class="py-3">
                <details>
                  <summary
                    class="flex cursor-pointer flex-wrap items-center justify-between gap-2"
                  >
                    <span>
                      <span class="block font-medium"
                        >{entry.employee_name}</span
                      >
                      <span class="text-base-content/70">
                        {entry.task_count}
                        {entry.task_count === 1 ? "work item" : "work items"}
                        · Show approved rates
                      </span>
                    </span>
                    <span class="font-semibold tabular-nums"
                      >{formatCurrency(entry.total_amount)}</span
                    >
                  </summary>
                  <ul class="mt-3 space-y-2 border-l border-base-300 pl-4">
                    {#each entry.tasks as task (task.submission_id)}
                      <li
                        class="grid gap-1 text-sm sm:grid-cols-[minmax(0,1fr)_auto_auto] sm:items-center sm:gap-4"
                      >
                        <span>{task.task_title}</span>
                        <span class="text-base-content/65"
                          >{formatCurrency(task.rate)} × {task.quantity}</span
                        >
                        <span class="font-medium tabular-nums"
                          >{formatCurrency(task.amount)}</span
                        >
                      </li>
                    {/each}
                  </ul>
                </details>
              </li>
            {/each}
          </ul>
        </section>
      {:else if !preview.blockers.length}
        <p class="rounded-box border border-base-300 p-4">
          No approved work moved to Done during this period.
        </p>
      {/if}
    {/if}
    <Dialog.Footer>
      <button
        type="button"
        class="btn btn-ghost btn-sm"
        onclick={() => (previewOpen = false)}
      >
        Close
      </button>
      <button
        type="button"
        class="btn btn-primary btn-sm"
        disabled={!preview?.can_generate}
        onclick={confirmGenerate}
      >
        Generate Draft Entries
      </button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<PayrollEntryDialog
  bind:open={entryDialogOpen}
  {periodId}
  entryId={selectedEntryId}
  {period}
  {users}
  onupdated={refreshPeriodData}
  onclose={closeEntryDialog}
/>
