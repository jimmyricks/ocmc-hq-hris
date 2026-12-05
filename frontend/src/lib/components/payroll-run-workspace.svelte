<script lang="ts">
  import { payTypeLabel } from "$lib/payroll/pay-type.js";
  import { goto } from "$app/navigation";
  import { toast } from "$lib/notifications";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { payrollApi } from "$lib/payroll/api.js";
  import type {
    PayrollDtrRow,
    PayrollPeriod,
    PayrollRunDetail,
    PayrollRunFinal,
    PayrollRunSummary,
    PayrollTaskRow,
  } from "$lib/payroll/types.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";

  let { periodId }: { periodId: string } = $props();
  const appState = useAppState();
  let period = $state<PayrollPeriod | null>(null);
  let periods = $state<PayrollPeriod[]>([]);
  let runs = $state<PayrollRunSummary[]>([]);
  let selectedRunId = $state("");
  let detailOpen = $state(false);
  let detail = $state<PayrollRunDetail | null>(null);
  let dtrRows = $state<PayrollDtrRow[]>([]);
  let dtrAnomalies = $state<Array<{ work_date: string; code: string }>>([]);
  let tasks = $state<PayrollTaskRow[]>([]);
  let finalPay = $state<PayrollRunFinal | null>(null);
  let loading = $state(true);
  let detailLoading = $state(false);
  let saving = $state(false);
  let statusMessage = $state("");
  let error = $state("");
  let search = $state("");
  let statusFilter = $state("");
  let statusAscending = $state(true);
  let activeTab = $state("tasks");
  let adjustmentDate = $state("");
  let adjustmentType = $state("add_minutes");
  let adjustmentMinutes = $state("15");
  let adjustmentReason = $state("");
  let acknowledgeAnomalies = $state(false);
  let acknowledgementReason = $state("");
  let taskReason = $state("");
  let carryOverReason = $state("");
  let overrideType = $state<"earning" | "deduction">("earning");
  let overrideDescription = $state("");
  let overrideAmount = $state("");
  let overrideReason = $state("");

  const selectedRun = $derived(
    runs.find((run) => run.id === selectedRunId) ?? null,
  );
  const roles = $derived(
    new Set((appState.user?.roles ?? []).map((role) => String(role).toLowerCase())),
  );
  const canManage = $derived(
    Boolean(
      appState.user?.is_superuser ||
        roles.has("hr") ||
        roles.has("hr_admin") ||
        roles.has("administrator") ||
        roles.has("systemmanager"),
    ),
  );
  const canMarkPaid = $derived(
    Boolean(
      appState.user?.is_superuser ||
        roles.has("finance") ||
        roles.has("hr") ||
        roles.has("hr_admin") ||
        roles.has("administrator") ||
        roles.has("systemmanager"),
    ),
  );
  const visibleRuns = $derived.by(() => {
    const query = search.trim().toLowerCase();
    return runs
      .filter((run) => {
        const matchesSearch =
          !query ||
          run.employee_name.toLowerCase().includes(query) ||
          payTypeLabel(run).toLowerCase().includes(query);
        return matchesSearch && (!statusFilter || run.status === statusFilter);
      })
      .sort((a, b) => {
        const status = a.status.localeCompare(b.status);
        return (statusAscending ? status : -status) || a.employee_name.localeCompare(b.employee_name);
      });
  });
  const includedTaskTotal = $derived(
    tasks.reduce(
      (total, task) => total + (task.included ? Number(task.amount) || 0 : 0),
      0,
    ),
  );
  const basePay = $derived(
    finalPay?.lines.find((line) => line.source === "base")?.amount ?? 0,
  );
  const attendanceDeductions = $derived(
    (finalPay?.lines ?? [])
      .filter((line) => ["absence", "late", "undertime"].includes(line.source))
      .reduce((total, line) => total + (Number(line.amount) || 0), 0),
  );

  function formatCurrency(value: number | string | undefined): string {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
    }).format(Number(value ?? 0));
  }

  function formatMinutes(value: number): string {
    const hours = Math.floor(value / 60);
    const minutes = value % 60;
    return hours ? `${hours}h ${minutes}m` : `${minutes}m`;
  }

  function formatPunch(value: string | null): string {
    if (!value) return "—";
    return new Intl.DateTimeFormat("en-PH", {
      hour: "numeric",
      minute: "2-digit",
      timeZone: detail?.timezone ?? "Asia/Manila",
    }).format(new Date(value));
  }

  async function reload() {
    if (!periodId) return;
    loading = true;
    error = "";
    try {
      const [nextPeriod, nextRuns, allPeriods] = await Promise.all([
        payrollApi.getPeriod(periodId),
        payrollApi.getRuns(periodId),
        payrollApi.getPeriods(),
      ]);
      period = nextPeriod;
      runs = nextRuns;
      periods = allPeriods;
      if (selectedRunId && !nextRuns.some((run) => run.id === selectedRunId)) {
        selectedRunId = "";
      }
    } catch (err) {
      error = err instanceof Error ? err.message : "Payroll period could not load.";
    } finally {
      loading = false;
    }
  }

  async function openRun(runId: string) {
    selectedRunId = runId;
    detailOpen = true;
    detail = null;
    detailLoading = true;
    error = "";
    activeTab =
      runs.find((run) => run.id === runId)?.is_monthly
        ? "dtr"
        : "tasks";
    try {
      const nextDetail = await payrollApi.getRun(runId);
      const [nextTasks, nextFinal, nextDtr] = await Promise.all([
        payrollApi.getRunTasks(runId),
        payrollApi.getRunFinal(runId),
        nextDetail.employee.is_monthly
          ? payrollApi.getRunDtr(runId)
          : Promise.resolve({ dtr_status: "N/A", rows: [], anomalies: [] }),
      ]);
      if (selectedRunId !== runId) return;
      detail = nextDetail;
      tasks = nextTasks;
      finalPay = nextFinal;
      dtrRows = nextDtr.rows;
      dtrAnomalies = nextDtr.anomalies;
      activeTab = nextDetail.employee.is_monthly ? "dtr" : "tasks";
    } catch (err) {
      error = err instanceof Error ? err.message : "Employee payroll detail could not load.";
    } finally {
      detailLoading = false;
    }
  }

  async function refreshRun() {
    if (!selectedRunId) return;
    const runId = selectedRunId;
    await reload();
    if (runs.some((run) => run.id === runId)) await openRun(runId);
  }

  async function lockPeriod() {
    if (!period) return;
    saving = true;
    try {
      await payrollApi.lockPeriod(period.id);
      statusMessage = "Payroll period locked for review.";
      toast.success("Payroll period locked for review.");
      await reload();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not lock the period.");
    } finally {
      saving = false;
    }
  }

  async function approvePeriod() {
    if (!period) return;
    saving = true;
    try {
      await payrollApi.approvePeriod(period.id);
      statusMessage = "Payroll period approved.";
      toast.success("Payroll period approved.");
      await reload();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not approve the period.");
    } finally {
      saving = false;
    }
  }

  async function markPaid() {
    if (!period) return;
    saving = true;
    try {
      await payrollApi.markPeriodPaid(period.id);
      statusMessage = "Payroll period marked paid.";
      toast.success("Payroll period marked paid.");
      await reload();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not mark the period paid.");
    } finally {
      saving = false;
    }
  }

  async function submitAdjustment(event: SubmitEvent) {
    event.preventDefault();
    if (!selectedRunId) return;
    saving = true;
    try {
      await payrollApi.addDtrAdjustment(selectedRunId, {
        work_date: adjustmentDate,
        adjustment_type: adjustmentType,
        minutes:
          adjustmentType === "mark_present" || adjustmentType === "mark_absent"
            ? undefined
            : Number(adjustmentMinutes),
        reason: adjustmentReason,
      });
      statusMessage = "DTR adjustment saved.";
      adjustmentReason = "";
      await refreshRun();
      toast.success("DTR adjustment saved.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not save DTR adjustment.");
    } finally {
      saving = false;
    }
  }

  async function approveDtr() {
    if (!selectedRunId) return;
    saving = true;
    try {
      await payrollApi.approveRunDtr(
        selectedRunId,
        acknowledgeAnomalies,
        acknowledgementReason,
      );
      statusMessage = "DTR approved.";
      acknowledgementReason = "";
      await refreshRun();
      toast.success("DTR approved.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not approve DTR.");
    } finally {
      saving = false;
    }
  }

  async function saveTaskSelection(event: SubmitEvent) {
    event.preventDefault();
    if (!selectedRunId) return;
    saving = true;
    try {
      await payrollApi.setRunTasks(
        selectedRunId,
        tasks.map((task) => ({
          task_id: task.task_id,
          included: task.included,
          reason: taskReason,
        })),
      );
      statusMessage = "Task inclusion saved.";
      taskReason = "";
      await refreshRun();
      toast.success("Task inclusion saved.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not save task inclusion.");
    } finally {
      saving = false;
    }
  }

  async function addOverride(event: SubmitEvent) {
    event.preventDefault();
    if (!selectedRunId) return;
    saving = true;
    try {
      await payrollApi.addRunOverride(selectedRunId, {
        line_type: overrideType,
        description: overrideDescription,
        amount: overrideAmount,
        reason: overrideReason,
      });
      statusMessage = "Pay override added.";
      overrideDescription = "";
      overrideAmount = "";
      overrideReason = "";
      await refreshRun();
      toast.success("Override added.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not add override.");
    } finally {
      saving = false;
    }
  }

  async function approvePayslip() {
    if (!selectedRunId) return;
    saving = true;
    try {
      await payrollApi.approveRun(selectedRunId);
      statusMessage = "Payslip approved and snapshot saved.";
      await refreshRun();
      toast.success("Payslip approved and snapshot saved.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not approve payslip.");
    } finally {
      saving = false;
    }
  }

  async function carryOver(taskId: string) {
    if (!selectedRunId) return;
    saving = true;
    try {
      await payrollApi.carryOverTask(selectedRunId, taskId, carryOverReason);
      statusMessage = "Task carried over to the next payroll pool.";
      carryOverReason = "";
      await refreshRun();
      toast.success("Task carried over to the next payroll pool.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not carry over task.");
    } finally {
      saving = false;
    }
  }

  $effect(() => {
    if (periodId) {
      selectedRunId = "";
      detailOpen = false;
      detail = null;
      void reload();
    }
  });
</script>

<div class="space-y-6">
  <p class="sr-only" role="status" aria-live="polite">{statusMessage}</p>
  {#if error}
    <div class="alert alert-error" role="alert">
      <span>{error}</span>
      <button class="btn btn-ghost btn-sm" type="button" onclick={() => void reload()}>Try again</button>
    </div>
  {/if}

  {#if loading}
    <div class="skeleton h-20 w-full rounded-box" aria-hidden="true"></div>
    <div class="skeleton h-72 w-full rounded-box" aria-hidden="true"></div>
  {:else if period}
    <header class="flex flex-wrap items-center justify-between gap-4">
      <div class="space-y-2">
        <a class="link link-hover text-sm" href="/payroll">Payroll periods</a>
        <div class="flex flex-wrap items-center gap-3">
          <h1 class="text-2xl font-bold tracking-tight">{period.label}</h1>
          <span class="badge badge-primary">{period.status.replaceAll("_", " ")}</span>
        </div>
        <label class="flex items-center gap-2 text-sm">
          <span>Period</span>
          <select
            class="select select-bordered select-sm min-h-11"
            value={periodId}
            onchange={(event) => void goto(`/payroll/${event.currentTarget.value}`)}
          >
            {#each periods as item (item.id)}
              <option value={item.id}>{item.label} · {item.status.replaceAll("_", " ")}</option>
            {/each}
          </select>
        </label>
      </div>
      {#if canManage && period.status === "OPEN"}
        <button class="btn btn-primary min-h-11" type="button" onclick={lockPeriod} disabled={saving}>
          Lock period
        </button>
      {:else if canManage && period.status === "IN_REVIEW" && runs.every((run) => run.status === "APPROVED")}
        <button class="btn btn-primary min-h-11" type="button" onclick={approvePeriod} disabled={saving}>
          Approve period
        </button>
      {:else if canMarkPaid && period.status === "APPROVED"}
        <button class="btn btn-primary min-h-11" type="button" onclick={markPaid} disabled={saving}>
          Mark paid
        </button>
      {/if}
    </header>

    <section class="space-y-4">
      <div class="space-y-3">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 class="text-lg font-semibold">Employee pay runs</h2>
            <p class="text-sm text-base-content/70">Review DTR, approved tasks, and final pay for each employee.</p>
          </div>
          <div class="flex flex-wrap items-end gap-2">
            <label class="form-control">
              <span class="label-text mb-1">Find employee</span>
              <input class="input input-bordered min-h-11 w-48" bind:value={search} type="search" />
            </label>
            <label class="form-control">
              <span class="label-text mb-1">Run status</span>
              <select class="select select-bordered min-h-11" bind:value={statusFilter}>
                <option value="">All statuses</option>
                <option value="DRAFT">Draft</option>
                <option value="APPROVED">Approved</option>
              </select>
            </label>
            <button
              class="btn btn-outline min-h-11"
              type="button"
              aria-label={`Sort by status ${statusAscending ? "ascending" : "descending"}`}
              onclick={() => (statusAscending = !statusAscending)}
            >
              Status: {statusAscending ? "Asc" : "Desc"}
            </button>
          </div>
        </div>

        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div class="overflow-x-auto rounded-box border border-base-300" role="region" aria-label="Employee payroll runs" tabindex="0">
          <table class="table min-w-[760px]">
            <caption class="sr-only">Employee payroll runs for {period.label}</caption>
            <thead>
              <tr>
                <th scope="col">Employee</th>
                <th scope="col">Type</th>
                <th scope="col">DTR</th>
                <th scope="col">Tasks</th>
                <th scope="col">Run status</th>
                <th scope="col" class="text-right">Draft net</th>
              </tr>
            </thead>
            <tbody>
              {#each visibleRuns as run (run.id)}
                <tr class:active={selectedRunId === run.id}>
                  <th scope="row">
                    <button
                      class="link link-hover font-semibold"
                      type="button"
                      aria-haspopup="dialog"
                      aria-controls="employee-payroll-dialog"
                      onclick={() => void openRun(run.id)}
                    >
                      {run.employee_name}
                    </button>
                  </th>
                  <td>{payTypeLabel(run)}</td>
                  <td>{run.dtr_status}</td>
                  <td>{run.tasks_pending_count} pending</td>
                  <td><span class="badge badge-soft">{run.status}</span></td>
                  <td class="text-right tabular-nums">{formatCurrency(run.draft_net)}</td>
                </tr>
              {:else}
                <tr><td colspan="6" class="py-10 text-center text-base-content/70">No employee runs yet. Lock this period to prepare eligible payroll.</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
      </div>

      <Dialog.Root bind:open={detailOpen}>
        <Dialog.Content
          id="employee-payroll-dialog"
          aria-labelledby="employee-payroll-title"
          aria-describedby="employee-payroll-description"
          class="max-h-[90dvh] w-[calc(100vw-1rem)] max-w-6xl overflow-y-auto overscroll-contain p-0"
        >
          <section class="min-w-0" aria-busy={detailLoading}>
            <header class="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-base-300 bg-base-100 p-4 sm:p-6">
              <div class="min-w-0 flex-1">
                <Dialog.Title id="employee-payroll-title" class="break-words text-xl font-semibold">
                  {detail?.employee.full_name ?? selectedRun?.employee_name ?? "Employee payroll"}
                </Dialog.Title>
                <Dialog.Description id="employee-payroll-description">
                  {#if detail}
                    {payTypeLabel(detail.employee)} · {detail.run.status} · {period.label}
                  {:else if selectedRun}
                    {payTypeLabel(selectedRun)} · Loading pay details
                  {:else}
                    Loading employee payroll details
                  {/if}
                </Dialog.Description>
              </div>
              {#if finalPay}
                <span class="badge badge-soft mt-1">Net {formatCurrency(finalPay.net_pay)}</span>
              {/if}
              <button
                class="btn btn-ghost btn-sm min-h-11"
                type="button"
                aria-label="Close employee payroll detail"
                onclick={() => (detailOpen = false)}
              >
                Close
              </button>
            </header>

            <div class="space-y-4 p-4 sm:p-6">
              {#if detailLoading}
                <div class="skeleton h-64 w-full" aria-hidden="true"></div>
              {:else if error}
                <div class="alert alert-error" role="alert">
                  <span>{error}</span>
                  <button class="btn btn-outline min-h-11" type="button" onclick={() => void openRun(selectedRunId)}>
                    Try again
                  </button>
                </div>
              {:else if detail}
          <Tabs.Root bind:value={activeTab}>
            <Tabs.List aria-label="Employee payroll details" class="max-w-full flex-nowrap overflow-x-auto">
              {#if detail.employee.is_monthly}
                <Tabs.Trigger id="employee-dtr-tab" value="dtr" class="flex-none">DTR</Tabs.Trigger>
              {/if}
              <Tabs.Trigger id="employee-tasks-tab" value="tasks" class="flex-none">Tasks</Tabs.Trigger>
              <Tabs.Trigger id="employee-final-tab" value="final" class="flex-none">Final Pay</Tabs.Trigger>
            </Tabs.List>

            {#if detail.employee.is_monthly}
              <Tabs.Content id="employee-dtr-panel" aria-labelledby="employee-dtr-tab" tabindex={0} value="dtr" class="space-y-4 pt-4">
                <div class="grid gap-3 rounded-box border border-base-300 bg-base-200 p-4 sm:grid-cols-3">
                  <div>
                    <span class="block text-sm text-base-content/70">Semi-monthly base pay</span>
                    <strong class="text-lg tabular-nums">{formatCurrency(basePay)}</strong>
                  </div>
                  <div>
                    <span class="block text-sm text-base-content/70">Attendance deductions</span>
                    <strong class="text-lg tabular-nums">−{formatCurrency(attendanceDeductions)}</strong>
                  </div>
                  <div>
                    <span class="block text-sm text-base-content/70">Base pay after DTR</span>
                    <strong class="text-lg tabular-nums">{formatCurrency(Number(basePay) - attendanceDeductions)}</strong>
                  </div>
                </div>
                <p class="text-sm text-base-content/70">Potential overtime is unpaid unless HR explicitly approves it.</p>
                <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                <div class="overflow-x-auto rounded-box border border-base-300" role="region" aria-label="Daily attendance detail" tabindex="0">
                  <table class="table table-sm min-w-[980px]">
                    <caption class="sr-only">Daily attendance detail for {detail.employee.full_name}</caption>
                    <thead><tr><th scope="col">Date</th><th scope="col">In</th><th scope="col">Out</th><th scope="col">Worked</th><th scope="col">Late</th><th scope="col">Undertime</th><th scope="col">Potential OT</th><th scope="col">Flags</th><th scope="col">Action</th></tr></thead>
                    <tbody>
                      {#each dtrRows as row (row.work_date)}
                        <tr>
                          <th scope="row">{row.work_date}</th>
                          <td>{formatPunch(row.punch_in)}</td>
                          <td>{formatPunch(row.punch_out)}</td>
                          <td>{formatMinutes(row.worked_minutes)}</td>
                          <td>{formatMinutes(row.late_minutes)}</td>
                          <td>{formatMinutes(row.undertime_minutes)}</td>
                          <td>{formatMinutes(row.potential_overtime_minutes)}</td>
                          <td>{[...(row.absent ? ["Absent"] : []), ...row.anomalies].join(", ") || "—"}</td>
                          <td>
                            {#if canManage && period.status === "IN_REVIEW" && detail.run.dtr_status !== "APPROVED"}
                              <button class="btn btn-ghost btn-sm min-h-11" type="button" onclick={() => {
                                adjustmentDate = row.work_date;
                                document.querySelector<HTMLInputElement>("#dtr-adjustment-form input[type='date']")?.focus();
                              }}>Adjust</button>
                            {:else}
                              —
                            {/if}
                          </td>
                        </tr>
                      {:else}
                        <tr><td colspan="9" class="py-6 text-center">No punch records or working days.</td></tr>
                      {/each}
                    </tbody>
                  </table>
                </div>
                {#if dtrAnomalies.length > 0}
                  <div class="alert alert-warning" role="status">
                    <span>{dtrAnomalies.length} open punch anomaly{dtrAnomalies.length === 1 ? "" : "ies"} need acknowledgement.</span>
                  </div>
                {/if}
                {#if canManage && period.status === "IN_REVIEW" && detail.run.dtr_status !== "APPROVED"}
                  <form id="dtr-adjustment-form" class="space-y-3 rounded-box border border-base-300 p-4" aria-labelledby="dtr-adjustment-heading" onsubmit={submitAdjustment}>
                    <h3 id="dtr-adjustment-heading" class="font-semibold">Add DTR adjustment</h3>
                    <div class="grid gap-3 sm:grid-cols-2">
                      <label class="form-control gap-1"><span class="label-text">Work date</span><input class="input input-bordered min-h-11" type="date" bind:value={adjustmentDate} required /></label>
                      <label class="form-control gap-1"><span class="label-text">Adjustment</span><select class="select select-bordered min-h-11" bind:value={adjustmentType}><option value="add_minutes">Add minutes</option><option value="deduct_minutes">Deduct minutes</option><option value="mark_present">Mark present</option><option value="mark_absent">Mark absent</option><option value="approve_overtime">Approve overtime</option></select></label>
                      {#if !["mark_present", "mark_absent"].includes(adjustmentType)}
                        <label class="form-control gap-1"><span class="label-text">Minutes</span><input class="input input-bordered min-h-11" type="number" min="1" max="1440" bind:value={adjustmentMinutes} required /></label>
                      {/if}
                      <label class="form-control gap-1 sm:col-span-2"><span class="label-text">Reason</span><textarea class="textarea textarea-bordered min-h-20" bind:value={adjustmentReason} minlength="3" maxlength="1000" required></textarea></label>
                    </div>
                    <button class="btn btn-outline min-h-11" type="submit" disabled={saving}>Save adjustment</button>
                  </form>
                  <label class="flex items-start gap-3 text-sm">
                    <input class="checkbox mt-0.5" type="checkbox" bind:checked={acknowledgeAnomalies} />
                    <span>I reviewed and acknowledge the listed open-punch anomalies.</span>
                  </label>
                  {#if dtrAnomalies.length > 0}
                    <label class="form-control gap-1">
                      <span class="label-text">Acknowledgement reason</span>
                      <textarea class="textarea textarea-bordered min-h-16" bind:value={acknowledgementReason} minlength="3" maxlength="1000" required></textarea>
                    </label>
                  {/if}
                  <button class="btn btn-primary min-h-11" type="button" onclick={approveDtr} disabled={saving || (dtrAnomalies.length > 0 && (!acknowledgeAnomalies || acknowledgementReason.trim().length < 3))}>
                    Approve DTR
                  </button>
                {/if}
              </Tabs.Content>
            {/if}

            <Tabs.Content id="employee-tasks-panel" aria-labelledby="employee-tasks-tab" tabindex={0} value="tasks" class="space-y-4 pt-4">
              <form class="space-y-4" aria-label="Save task inclusion choices" onsubmit={saveTaskSelection}>
                <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                <div class="overflow-x-auto rounded-box border border-base-300" role="region" aria-label="Eligible approved tasks" tabindex="0">
                  <table class="table min-w-[620px]">
                    <caption class="sr-only">Locked approved tasks for {detail.employee.full_name}</caption>
                    <thead><tr><th scope="col">Include</th><th scope="col">Task</th><th scope="col">Project</th><th scope="col">Approved by / date</th><th scope="col" class="text-right">Amount</th></tr></thead>
                    <tbody>
                    {#each tasks as task (task.task_id)}
                      <tr>
                        <td>
                          {#if task.carried_over}
                            <span class="badge badge-soft">Carried over</span>
                          {:else}
                            <div class="flex flex-col gap-1">
                              <label class="inline-flex min-h-11 min-w-11 items-center gap-2">
                                <input class="checkbox" type="checkbox" bind:checked={task.included} disabled={!canManage || period.status !== "IN_REVIEW" || detail.run.status === "APPROVED"} />
                                <span>{task.included ? "Include" : "Exclude"}</span>
                              </label>
                              <span class="badge badge-soft">{task.included_at ? "Reviewed" : "Needs decision"}</span>
                            </div>
                          {/if}
                        </td>
                          <th scope="row">{task.task_name}</th>
                          <td>{task.project_name ?? "—"}</td>
                          <td>{task.approved_by ?? "—"}<br /><span class="text-sm text-base-content/70">{task.approved_at ? new Date(task.approved_at).toLocaleDateString() : "—"}</span></td>
                          <td class="text-right tabular-nums">{formatCurrency(task.amount)}</td>
                        </tr>
                      {:else}
                        <tr><td colspan="5" class="py-6 text-center text-base-content/70">No eligible approved tasks were locked into this run.</td></tr>
                      {/each}
                    </tbody>
                    <tfoot><tr><th colspan="4">Included task total</th><td class="text-right tabular-nums">{formatCurrency(includedTaskTotal)}</td></tr></tfoot>
                  </table>
                </div>
                {#if canManage && period.status === "IN_REVIEW" && detail.run.status !== "APPROVED" && tasks.length > 0}
                  <label class="form-control gap-1"><span class="label-text">Reason for these inclusion and exclusion decisions</span><textarea class="textarea textarea-bordered min-h-16" bind:value={taskReason} minlength="3" maxlength="1000" required></textarea></label>
                  <button class="btn btn-outline min-h-11" type="submit" disabled={saving || taskReason.trim().length < 3}>Save task choices</button>
                {/if}
              </form>
              {#if canManage && detail.run.status === "APPROVED" && tasks.some((task) => !task.included && !task.carried_over)}
                <form class="space-y-3 rounded-box border border-base-300 p-4">
                  <label class="form-control gap-1">
                    <span class="label-text">Reason for task carry-over</span>
                    <textarea class="textarea textarea-bordered min-h-16" bind:value={carryOverReason} minlength="3" maxlength="1000" required></textarea>
                  </label>
                  {#each tasks.filter((task) => !task.included && !task.carried_over) as task (task.task_id)}
                    <button class="btn btn-outline btn-sm min-h-11" type="button" onclick={() => void carryOver(task.task_id)} disabled={saving || carryOverReason.trim().length < 3}>
                      Carry over {task.task_name}
                    </button>
                  {/each}
                </form>
              {/if}
            </Tabs.Content>

            <Tabs.Content id="employee-final-panel" aria-labelledby="employee-final-tab" tabindex={0} value="final" class="space-y-4 pt-4">
              {#if detail.employee.is_monthly}
                <p class="rounded-box bg-base-200 p-3 text-sm">
                  Base pay {formatCurrency(basePay)} minus attendance deductions
                  {formatCurrency(attendanceDeductions)} equals
                  {formatCurrency(Number(basePay) - attendanceDeductions)} before tasks and overrides.
                </p>
              {/if}
              <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
              <div class="overflow-x-auto rounded-box border border-base-300" role="region" aria-label="Final pay lines" tabindex="0">
                <table class="table">
                  <caption class="sr-only">Final pay calculation for {detail.employee.full_name}</caption>
                  <thead><tr><th scope="col">Line</th><th scope="col">Type</th><th scope="col" class="text-right">Amount</th></tr></thead>
                  <tbody>
                    {#each finalPay?.lines ?? [] as line (line.id)}
                      <tr><th scope="row">{line.description}{#if line.override_reason}<span class="block text-sm font-normal text-base-content/70">{line.override_reason}</span>{/if}</th><td>{line.line_type} · {line.source}</td><td class="text-right tabular-nums">{formatCurrency(line.amount)}</td></tr>
                    {:else}
                      <tr><td colspan="3" class="py-6 text-center text-base-content/70">No pay lines are ready yet.</td></tr>
                    {/each}
                  </tbody>
                  <tfoot>
                    <tr><th colspan="2">Gross pay after attendance deductions</th><td class="text-right tabular-nums">{formatCurrency(finalPay?.gross_pay)}</td></tr>
                    <tr><th colspan="2">Other deductions</th><td class="text-right tabular-nums">{formatCurrency(Number(finalPay?.gross_pay ?? 0) - Number(finalPay?.net_pay ?? 0))}</td></tr>
                    <tr><th colspan="2">Net pay</th><td class="text-right font-bold tabular-nums">{formatCurrency(finalPay?.net_pay)}</td></tr>
                  </tfoot>
                </table>
              </div>
              {#if canManage && period.status === "IN_REVIEW" && detail.run.status !== "APPROVED"}
                {#if tasks.some((task) => !task.included_at && !task.carried_over)}
                  <p class="rounded-box bg-warning/10 p-3 text-sm">Review every eligible task and save an inclusion or exclusion reason before approving this payslip.</p>
                {/if}
                <form class="space-y-3 rounded-box border border-base-300 p-4" aria-labelledby="override-heading" onsubmit={addOverride}>
                  <h3 id="override-heading" class="font-semibold">Add pay override</h3>
                  <div class="grid gap-3 sm:grid-cols-2">
                    <label class="form-control gap-1"><span class="label-text">Line type</span><select class="select select-bordered min-h-11" bind:value={overrideType}><option value="earning">Earning</option><option value="deduction">Deduction</option></select></label>
                    <label class="form-control gap-1"><span class="label-text">Amount</span><input class="input input-bordered min-h-11" type="number" min="0.01" step="0.01" bind:value={overrideAmount} required /></label>
                    <label class="form-control gap-1 sm:col-span-2"><span class="label-text">Description</span><input class="input input-bordered min-h-11" bind:value={overrideDescription} required maxlength="500" /></label>
                    <label class="form-control gap-1 sm:col-span-2"><span class="label-text">Reason</span><textarea class="textarea textarea-bordered min-h-20" bind:value={overrideReason} minlength="3" maxlength="1000" required></textarea></label>
                  </div>
                  <button class="btn btn-outline min-h-11" type="submit" disabled={saving}>Add override</button>
                </form>
                <button
                  class="btn btn-primary min-h-11"
                  type="button"
                  onclick={approvePayslip}
                  disabled={saving || (detail.employee.is_monthly && detail.run.dtr_status !== "APPROVED") || tasks.some((task) => !task.included_at && !task.carried_over)}
                >
                  Approve payslip
                </button>
              {:else if finalPay?.payslip}
                <section class="rounded-box border border-base-300 p-4" aria-labelledby="snapshot-heading">
                  <h3 id="snapshot-heading" class="font-semibold">Approved payslip snapshot</h3>
                  <p class="mt-1 text-sm text-base-content/70">Snapshot {finalPay.payslip.id} is read-only and does not change when employee rates are updated.</p>
                  <details class="mt-3">
                    <summary class="cursor-pointer font-medium">View calculation snapshot</summary>
                    <pre class="mt-3 max-h-80 overflow-auto rounded-box bg-base-200 p-3 text-sm">{JSON.stringify(finalPay.payslip.snapshot, null, 2)}</pre>
                  </details>
                </section>
              {/if}
            </Tabs.Content>
          </Tabs.Root>
              {:else}
                <p class="py-10 text-center text-base-content/70">Employee payroll detail is unavailable.</p>
              {/if}
            </div>
          </section>
        </Dialog.Content>
      </Dialog.Root>
    </section>
  {/if}
</div>

<style>
  :global(dialog:modal) {
    overscroll-behavior: contain;
  }

  :global(dialog::backdrop) {
    overflow: hidden;
    overscroll-behavior: contain;
  }
</style>
