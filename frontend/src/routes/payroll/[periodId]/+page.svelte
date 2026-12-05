<script lang="ts">
  import { payTypeLabel } from "$lib/payroll/pay-type.js";
  import { untrack } from "svelte";
  import { page } from "$app/state";
  import { toast } from "$lib/notifications";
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
  import DataTable from "$lib/components/data-table.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import XIcon from "@lucide/svelte/icons/x";

  type DtrDraft = { punch_in: string; punch_out: string };
  type OverrideDraft = { description: string; amount: string };
  type FinalLine = PayrollRunFinal["lines"][number];
  type AdjustableRow = {
    id: string;
    key: string;
    label: string;
    source: string;
    line_type: string;
    total: number;
    final: number;
  };

  const periodId = $derived(page.params.periodId ?? "");
  const appState = useAppState();

  let period = $state<PayrollPeriod | null>(null);
  let runs = $state<PayrollRunSummary[]>([]);
  let selectedRunId = $state("");
  let detailOpen = $state(false);
  let detail = $state<PayrollRunDetail | null>(null);
  let dtrRows = $state<PayrollDtrRow[]>([]);
  let dtrAnomalies = $state<Array<{ work_date: string; code: string }>>([]);
  let dtrDraft = $state<Record<string, DtrDraft>>({});
  let reviewReason = $state("");
  let acknowledgeAnomalies = $state(false);
  let tasks = $state<PayrollTaskRow[]>([]);
  let taskBaseline = $state<Record<string, boolean>>({});
  let carryOverReason = $state("");
  let finalPay = $state<PayrollRunFinal | null>(null);
  let overrideDrafts = $state<Record<string, OverrideDraft>>({});
  let adjustDrafts = $state<Record<string, string>>({});
  let overrideReason = $state("");
  let overrideEditing = $state(false);
  let loading = $state(true);
  let detailLoading = $state(false);
  let saving = $state(false);
  let statusMessage = $state("");
  let error = $state("");
  let search = $state("");
  let statusFilter = $state("");
  let activeTab = $state("tasks");
  let selectAllTasks = $state<HTMLInputElement | undefined>();

  const selectedRun = $derived(
    runs.find((run) => run.id === selectedRunId) ?? null,
  );
  const roles = $derived(
    new Set(
      (appState.user?.roles ?? []).map((role) => String(role).toLowerCase()),
    ),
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
  const zone = $derived(detail?.timezone ?? "Asia/Manila");
  const reviewOpen = $derived(
    Boolean(
      canManage &&
        period?.status === "IN_REVIEW" &&
        detail &&
        detail.run.status !== "APPROVED",
    ),
  );
  const isMonthly = $derived(detail?.employee.is_monthly === true);
  const dtrApproved = $derived(detail?.run.dtr_status === "APPROVED");
  const dtrEditable = $derived(reviewOpen && !dtrApproved);
  const visibleRuns = $derived(
    runs
      .filter((run) => {
        const query = search.trim().toLowerCase();
        const matchesSearch =
          !query || run.employee_name.toLowerCase().includes(query);
        return matchesSearch && (!statusFilter || run.status === statusFilter);
      })
      .sort((a, b) => a.employee_name.localeCompare(b.employee_name)),
  );
  const runColumns: {
    id: string;
    label: string;
    value: (run: PayrollRunSummary) => string;
    sortable?: boolean;
    badgeClass?: (run: PayrollRunSummary) => string;
  }[] = [
    {
      id: "employee",
      label: "Employee",
      value: (run) => run.employee_name,
      sortable: true,
    },
    {
      id: "type",
      label: "Type",
      value: (run) => payTypeLabel(run),
    },
    { id: "dtr", label: "DTR", value: (run) => run.dtr_status },
    {
      id: "tasks",
      label: "Tasks",
      value: (run) => `${run.tasks_pending_count} pending`,
    },
    {
      id: "status",
      label: "Run status",
      value: (run) => run.status,
      sortable: true,
      badgeClass: () => "badge-soft",
    },
    {
      id: "net",
      label: "Draft net",
      value: (run) => formatCurrency(run.draft_net),
    },
  ];

  const eligibleTasks = $derived(tasks.filter((task) => !task.carried_over));
  const changedTasks = $derived(
    eligibleTasks.filter(
      (task) => task.included !== taskBaseline[task.task_id],
    ),
  );
  const includedTaskTotal = $derived(
    tasks.reduce(
      (total, task) => total + (task.included ? Number(task.amount) || 0 : 0),
      0,
    ),
  );
  const allTasksIncluded = $derived(
    eligibleTasks.length > 0 && eligibleTasks.every((task) => task.included),
  );
  const someTasksIncluded = $derived(
    eligibleTasks.some((task) => task.included),
  );
  const tasksEditable = $derived(reviewOpen);
  const tasksApproved = $derived(
    eligibleTasks.every((task) => Boolean(task.included_at)) &&
      changedTasks.length === 0,
  );

  const basePay = $derived(
    finalPay?.lines.find((line) => line.source === "base")?.amount ?? 0,
  );
  const attendanceDeductions = $derived(
    (finalPay?.lines ?? [])
      .filter((line) => ["absence", "late", "undertime"].includes(line.source))
      .reduce((total, line) => total + (Number(line.amount) || 0), 0),
  );
  const changedDtrRows = $derived(dtrRows.filter((row) => isDtrChanged(row)));
  const dtrReady = $derived(
    changedDtrRows.every(
      (row) =>
        dtrDraft[row.work_date]?.punch_in && dtrDraft[row.work_date]?.punch_out,
    ),
  );
  const reasonOk = $derived(reviewReason.trim().length >= 3);
  const dtrNeedsReason = $derived(
    changedDtrRows.length > 0 || dtrAnomalies.length > 0,
  );
  const canApproveDtr = $derived(
    reviewOpen &&
      isMonthly === true &&
      !dtrApproved &&
      !saving &&
      (changedDtrRows.length === 0 || dtrReady) &&
      (!dtrNeedsReason || reasonOk) &&
      (dtrAnomalies.length === 0 || acknowledgeAnomalies),
  );

  const overrideLines = $derived(
    (finalPay?.lines ?? []).filter((line) => line.source === "override"),
  );
  const changedOverrides = $derived(
    overrideLines.filter((line) => isOverrideChanged(line)),
  );
  const adjustableRows = $derived(adjustableGroups(finalPay?.lines ?? []));
  const adjustmentLineIds = $derived(
    new Set(
      adjustableRows.flatMap((row) =>
        overrideLines
          .filter((line) => line.description === `${row.label} adjustment`)
          .map((line) => line.id),
      ),
    ),
  );
  const otherLines = $derived(
    (finalPay?.lines ?? []).filter(
      (line) =>
        !["base", "absence", "task"].includes(line.source) &&
        !adjustmentLineIds.has(line.id),
    ),
  );
  const changedAdjustments = $derived(
    adjustableRows.filter(
      (row) => Math.abs(Number(adjustDrafts[row.key]) - row.final) >= 0.005,
    ),
  );
  const adjustmentOverrides = $derived(
    changedAdjustments.map((row) => {
      const delta = Number(adjustDrafts[row.key]) - row.final;
      const line_type: "earning" | "deduction" =
        (row.line_type === "earning") === delta >= 0 ? "earning" : "deduction";
      return { row, line_type, amount: Math.abs(delta) };
    }),
  );
  const overridePending = $derived(
    changedOverrides.length > 0 || changedAdjustments.length > 0,
  );
  const payDelta = $derived.by(() => {
    let gross = 0;
    let net = 0;
    for (const item of adjustmentOverrides) {
      if (item.line_type === "earning") {
        gross += item.amount;
        net += item.amount;
      } else {
        net -= item.amount;
      }
    }
    for (const line of changedOverrides) {
      const delta =
        Number(overrideDrafts[line.id].amount) - Number(line.amount);
      if (line.line_type === "earning") {
        gross += delta;
        net += delta;
      } else {
        net -= delta;
      }
    }
    return { gross, net };
  });
  const grossPay = $derived(Number(finalPay?.gross_pay ?? 0));
  const netPay = $derived(Number(finalPay?.net_pay ?? 0));
  const overrideEarnings = $derived(
    overrideLines.reduce(
      (total, line) =>
        line.line_type === "earning" ? total + Number(line.amount) : total,
      0,
    ),
  );
  const overrideDeductions = $derived(
    overrideLines.reduce(
      (total, line) =>
        line.line_type === "deduction" ? total + Number(line.amount) : total,
      0,
    ),
  );
  const calcGrossPay = $derived(grossPay - overrideEarnings);
  const calcNetPay = $derived(netPay - overrideEarnings + overrideDeductions);
  const calcOtherDeductions = $derived(calcGrossPay - calcNetPay);
  const showNewAmount = $derived(overrideEditing || overrideLines.length > 0);
  const newGrossPay = $derived(grossPay + payDelta.gross);
  const newNetPay = $derived(netPay + payDelta.net);
  const newOtherDeductions = $derived(newGrossPay - newNetPay);
  const canSaveOverrides = $derived(
    reviewOpen &&
      !saving &&
      overrideEditing &&
      overridePending &&
      overrideReason.trim().length >= 3 &&
      changedOverrides.every(
        (line) =>
          isAmount(overrideDrafts[line.id]?.amount, 0.01) &&
          overrideDrafts[line.id]?.description.trim().length > 0,
      ) &&
      changedAdjustments.every((row) => isAmount(adjustDrafts[row.key], 0)),
  );
  const payslipBlockers = $derived(
    [
      isMonthly && !dtrApproved ? "approve DTR" : null,
      !tasksApproved ? "approve tasks" : null,
      overridePending ? "save overrides" : null,
    ].filter((item): item is string => item !== null),
  );

  $effect(() => {
    if (selectAllTasks)
      selectAllTasks.indeterminate = someTasksIncluded && !allTasksIncluded;
  });

  function formatCurrency(value: number | string | undefined): string {
    return new Intl.NumberFormat("en-PH", {
      style: "currency",
      currency: OFFICIAL_CURRENCY,
    }).format(Number(value ?? 0));
  }

  function adjustableGroups(lines: FinalLine[]): AdjustableRow[] {
    const overrides = lines.filter((line) => line.source === "override");
    return (["base", "absence", "task"] as const).flatMap((source) => {
      const group = lines.filter((line) => line.source === source);
      if (group.length === 0) return [];
      const label =
        source === "base"
          ? "Semi-monthly base pay"
          : source === "absence"
            ? "Absence"
            : "Tasks";
      const line_type = group[0].line_type;
      const total = group.reduce((sum, line) => sum + Number(line.amount), 0);
      const adjustments = overrides.filter(
        (line) => line.description === `${label} adjustment`,
      );
      const final = adjustments.reduce(
        (sum, line) =>
          sum +
          (line.line_type === line_type ? 1 : -1) * Number(line.amount),
        total,
      );
      return [
        {
          id: `group-${source}`,
          key: source,
          label,
          source,
          line_type,
          total,
          final,
        },
      ];
    });
  }

  function adjustDraftsFrom(rows: AdjustableRow[]): Record<string, string> {
    return Object.fromEntries(
      rows.map((row) => [row.key, row.final.toFixed(2)]),
    );
  }

  type PayslipSnapshot = {
    period_start: string;
    period_end: string;
    pay_date: string | null;
    locked_at: string | null;
    is_monthly: boolean;
    is_task_based: boolean;
    base_rate: string | null;
    daily_rate: string;
    hourly_rate: string;
    dtr_adjustments: Array<{
      work_date: string;
      adjustment_type: string;
      minutes: number | null;
      reason: string;
    }>;
    included_tasks: Array<{ id: string; amount: string }>;
  };

  const snapshot = $derived(
    finalPay?.payslip
      ? (finalPay.payslip.snapshot as unknown as PayslipSnapshot)
      : null,
  );
  const snapshotTaskTotal = $derived(
    (snapshot?.included_tasks ?? []).reduce(
      (total, task) => total + Number(task.amount),
      0,
    ),
  );

  function formatDate(value: string): string {
    return new Date(`${value}T00:00:00`).toLocaleDateString("en-PH", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  }

  function formatDateTime(value: string): string {
    return new Intl.DateTimeFormat("en-PH", {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
      timeZone: zone,
    }).format(new Date(value));
  }

  function titleCase(value: string): string {
    return value
      .replaceAll("_", " ")
      .toLowerCase()
      .replace(/\b[a-z]/g, (letter) => letter.toUpperCase());
  }

  function formatMinutes(value: number): string {
    const hours = Math.floor(value / 60);
    const minutes = value % 60;
    return hours ? `${hours}h ${minutes}m` : `${minutes}m`;
  }

  function toTimeInput(value: string | null, timeZone: string): string {
    if (!value) return "";
    return new Intl.DateTimeFormat("en-GB", {
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
      timeZone,
    }).format(new Date(value));
  }

  function zonedToIso(
    workDate: string,
    time: string,
    timeZone: string,
  ): string {
    const guess = Date.parse(`${workDate}T${time}:00Z`);
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }).formatToParts(new Date(guess));
    const part = (type: string) =>
      Number(parts.find((item) => item.type === type)?.value);
    const shownAsUtc = Date.UTC(
      part("year"),
      part("month") - 1,
      part("day"),
      part("hour"),
      part("minute"),
      part("second"),
    );
    return new Date(guess - (shownAsUtc - guess)).toISOString();
  }

  function isDtrChanged(row: PayrollDtrRow): boolean {
    const draft = dtrDraft[row.work_date];
    return (
      Boolean(draft) &&
      (draft.punch_in !== toTimeInput(row.punch_in, zone) ||
        draft.punch_out !== toTimeInput(row.punch_out, zone))
    );
  }

  function isAmount(value: string | null | undefined, min: number): boolean {
    return value != null && value !== "" && Number(value) >= min;
  }

  function isOverrideChanged(line: FinalLine): boolean {
    const draft = overrideDrafts[line.id];
    return (
      Boolean(draft) &&
      (draft.description !== line.description ||
        Number(draft.amount) !== Number(line.amount))
    );
  }

  function formatPunch(value: string | null): string {
    if (!value) return "—";
    return new Intl.DateTimeFormat("en-PH", {
      hour: "numeric",
      minute: "2-digit",
      timeZone: zone,
    }).format(new Date(value));
  }

  async function reload() {
    if (!periodId) return;
    if (!period) loading = true;
    error = "";
    try {
      const [nextPeriod, nextRuns] = await Promise.all([
        payrollApi.getPeriod(periodId),
        payrollApi.getRuns(periodId),
      ]);
      period = nextPeriod;
      runs = nextRuns;
      if (selectedRunId && !nextRuns.some((run) => run.id === selectedRunId))
        selectedRunId = "";
    } catch (err) {
      error =
        err instanceof Error ? err.message : "Payroll period could not load.";
    } finally {
      loading = false;
    }
  }

  async function fetchDetail(runId: string) {
    const nextDetail = await payrollApi.getRun(runId);
    const [nextTasks, nextFinal, nextDtr] = await Promise.all([
      payrollApi.getRunTasks(runId),
      payrollApi.getRunFinal(runId),
      nextDetail.employee.is_monthly
        ? payrollApi.getRunDtr(runId)
        : Promise.resolve({ dtr_status: "N/A", rows: [], anomalies: [] }),
    ]);
    if (selectedRunId !== runId) return;
    const timeZone = nextDetail.timezone ?? "Asia/Manila";
    detail = nextDetail;
    tasks = nextTasks;
    taskBaseline = Object.fromEntries(
      nextTasks.map((task) => [task.task_id, task.included]),
    );
    finalPay = nextFinal;
    dtrRows = nextDtr.rows;
    dtrAnomalies = nextDtr.anomalies;
    dtrDraft = Object.fromEntries(
      nextDtr.rows.map((row) => [
        row.work_date,
        {
          punch_in: toTimeInput(row.punch_in, timeZone),
          punch_out: toTimeInput(row.punch_out, timeZone),
        },
      ]),
    );
    adjustDrafts = adjustDraftsFrom(adjustableGroups(nextFinal.lines));
    overrideDrafts = Object.fromEntries(
      nextFinal.lines
        .filter((line) => line.source === "override")
        .map((line) => [
          line.id,
          { description: line.description, amount: String(line.amount) },
        ]),
    );
  }

  async function openRun(runId: string) {
    selectedRunId = runId;
    detailOpen = true;
    detail = null;
    detailLoading = true;
    error = "";
    reviewReason = "";
    overrideReason = "";
    overrideEditing = false;
    carryOverReason = "";
    acknowledgeAnomalies = false;
    try {
      await fetchDetail(runId);
      activeTab =
        runs.find((run) => run.id === runId)?.is_monthly
          ? "dtr"
          : "tasks";
    } catch (err) {
      error =
        err instanceof Error
          ? err.message
          : "Employee payroll detail could not load.";
    } finally {
      detailLoading = false;
    }
  }

  async function refreshRun() {
    if (!selectedRunId) return;
    const runId = selectedRunId;
    await reload();
    if (runs.some((run) => run.id === runId)) await fetchDetail(runId);
  }

  async function runPeriodAction(
    action: () => Promise<unknown>,
    message: string,
  ) {
    if (!period) return;
    saving = true;
    try {
      await action();
      statusMessage = message;
      toast.success(message);
      await reload();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Action failed.");
    } finally {
      saving = false;
    }
  }

  async function approveDtr() {
    if (!selectedRunId || !detail) return;
    const runId = selectedRunId;
    const reason = reviewReason.trim();
    saving = true;
    try {
      for (const row of changedDtrRows) {
        const draft = dtrDraft[row.work_date];
        await payrollApi.addDtrAdjustment(runId, {
          work_date: row.work_date,
          adjustment_type: "set_punch",
          punch_in: zonedToIso(row.work_date, draft.punch_in, zone),
          punch_out: zonedToIso(row.work_date, draft.punch_out, zone),
          reason,
        });
      }
      await payrollApi.approveRunDtr(runId, acknowledgeAnomalies, reason);
      statusMessage = "DTR approved.";
      reviewReason = "";
      acknowledgeAnomalies = false;
      await refreshRun();
      toast.success("DTR approved.");
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not approve DTR.",
      );
      await refreshRun();
    } finally {
      saving = false;
    }
  }

  function toggleAllTasks(event: Event) {
    const included = (event.currentTarget as HTMLInputElement).checked;
    for (const task of eligibleTasks) task.included = included;
  }

  async function approveTasks() {
    if (!selectedRunId) return;
    saving = true;
    try {
      await payrollApi.setRunTasks(
        selectedRunId,
        eligibleTasks.map((task) => ({
          task_id: task.task_id,
          included: task.included,
        })),
      );
      statusMessage = "Tasks approved.";
      await refreshRun();
      toast.success("Tasks approved.");
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not approve tasks.",
      );
    } finally {
      saving = false;
    }
  }

  function startOverrideEdit() {
    overrideEditing = true;
  }

  function cancelOverrideEdit() {
    overrideDrafts = Object.fromEntries(
      overrideLines.map((line) => [
        line.id,
        { description: line.description, amount: String(line.amount) },
      ]),
    );
    adjustDrafts = adjustDraftsFrom(adjustableRows);
    overrideReason = "";
    overrideEditing = false;
  }

  async function saveOverrides() {
    if (!selectedRunId) return;
    const runId = selectedRunId;
    const reason = overrideReason.trim();
    saving = true;
    try {
      for (const line of changedOverrides) {
        const draft = overrideDrafts[line.id];
        await payrollApi.updateRunOverride(runId, line.id, {
          description: draft.description.trim(),
          amount: draft.amount,
          reason,
        });
      }
      for (const item of adjustmentOverrides) {
        await payrollApi.addRunOverride(runId, {
          line_type: item.line_type,
          description: `${item.row.label} adjustment`,
          amount: item.amount.toFixed(2),
          reason,
        });
      }
      statusMessage = "Overrides saved.";
      overrideReason = "";
      overrideEditing = false;
      await refreshRun();
      toast.success("Overrides saved.");
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Could not save overrides.",
      );
      await refreshRun();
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
      toast.error(
        err instanceof Error ? err.message : "Could not approve payslip.",
      );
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
      toast.error(
        err instanceof Error ? err.message : "Could not carry over task.",
      );
    } finally {
      saving = false;
    }
  }

  $effect(() => {
    if (!periodId) return;
    untrack(() => {
      selectedRunId = "";
      detailOpen = false;
      detail = null;
      void reload();
    });
  });
</script>

<svelte:head>
  <title>Payroll Review</title>
  <meta
    name="description"
    content="Review attendance, approved tasks, and final pay for a payroll period."
  />
</svelte:head>

<div class="space-y-6">
  <p class="sr-only" role="status" aria-live="polite">{statusMessage}</p>
  {#if error && !detailOpen}
    <div class="alert alert-error text-sm" role="alert">
      <span>{error}</span>
      <button
        class="btn btn-ghost btn-sm"
        type="button"
        onclick={() => void reload()}
      >
        Try again
      </button>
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
          <h1 class="text-xl font-semibold">{period.label}</h1>
          <span class="badge badge-primary badge-soft text-sm">
            {period.status.replaceAll("_", " ")}
          </span>
        </div>
      </div>
      {#if canManage && period.status === "OPEN"}
        <button
          class="btn btn-primary btn-sm"
          type="button"
          onclick={() =>
            runPeriodAction(
              () => payrollApi.lockPeriod(period!.id),
              "Payroll period locked for review.",
            )}
          disabled={saving}
        >
          Lock period
        </button>
      {:else if canManage && period.status === "IN_REVIEW" && runs.every((run) => run.status === "APPROVED")}
        <button
          class="btn btn-primary btn-sm"
          type="button"
          onclick={() =>
            runPeriodAction(
              () => payrollApi.approvePeriod(period!.id),
              "Payroll period approved.",
            )}
          disabled={saving}
        >
          Approve period
        </button>
      {:else if canMarkPaid && period.status === "APPROVED"}
        <button
          class="btn btn-primary btn-sm"
          type="button"
          onclick={() =>
            runPeriodAction(
              () => payrollApi.markPeriodPaid(period!.id),
              "Payroll period marked paid.",
            )}
          disabled={saving}
        >
          Mark paid
        </button>
      {/if}
    </header>

    <section class="space-y-4">
      <div class="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 class="text-base font-semibold">Employee pay runs</h2>
          <p class="text-sm text-base-content/70">
            Select an employee to review DTR, approved tasks, and final pay.
          </p>
        </div>
        <div class="flex flex-wrap items-end gap-2">
          <label class="form-control gap-1">
            <span class="text-sm">Find employee</span>
            <input
              class="input input-sm w-48"
              bind:value={search}
              type="search"
            />
          </label>
          <label class="form-control gap-1">
            <span class="text-sm">Run status</span>
            <select class="select select-sm" bind:value={statusFilter}>
              <option value="">All statuses</option>
              <option value="DRAFT">Draft</option>
              <option value="APPROVED">Approved</option>
            </select>
          </label>
        </div>
      </div>
      <DataTable
        class="border-base-content/5"
        data={visibleRuns}
        columns={runColumns}
        caption={`Employee payroll runs for ${period.label}`}
        size="sm"
        onRowClick={(run) => void openRun(run.id)}
        emptyText="No employee runs yet"
        emptyDescription="Lock this period to prepare eligible payroll."
      />
    </section>

    <Dialog.Root bind:open={detailOpen}>
      <Dialog.Content
        class="max-h-[90dvh] max-w-4xl! overflow-y-auto overscroll-contain"
      >
        <Dialog.Header>
          <div class="flex justify-between">
            <div class="flex flex-col gap-1">
              <Dialog.Title class="text-lg font-semibold">
                {detail?.employee.full_name ??
                  selectedRun?.employee_name ??
                  "Employee payroll"}
              </Dialog.Title>
              <Dialog.Description class="text-sm text-base-content/70">
                {#if detail}
                  {payTypeLabel(detail.employee)} · {titleCase(
                    detail.run.status,
                  )} · {period.label}
                {:else}
                  Loading employee payroll details
                {/if}
              </Dialog.Description>
            </div>
            <Dialog.Close
              class="btn btn-ghost btn-sm btn-square"
              aria-label="Close employee payroll"
            >
              <XIcon class="size-4" aria-hidden="true" />
            </Dialog.Close>
          </div>
        </Dialog.Header>

        <div class="space-y-4" aria-busy={detailLoading}>
          {#if detailLoading}
            <div class="skeleton h-64 w-full" aria-hidden="true"></div>
          {:else if error}
            <div class="alert alert-error text-sm" role="alert">
              <span>{error}</span>
              <button
                class="btn btn-outline btn-sm"
                type="button"
                onclick={() => void openRun(selectedRunId)}
              >
                Try again
              </button>
            </div>
          {:else if detail}
            <Tabs.Root bind:value={activeTab}>
              <Tabs.List
                aria-label="Employee payroll details"
                class="max-w-full flex-nowrap overflow-x-auto"
              >
                {#if isMonthly}
                  <Tabs.Trigger
                    id="employee-dtr-tab"
                    value="dtr"
                    class="flex-none text-sm"
                  >
                    DTR
                  </Tabs.Trigger>
                {/if}
                <Tabs.Trigger
                  id="employee-tasks-tab"
                  value="tasks"
                  class="flex-none text-sm"
                >
                  Tasks
                </Tabs.Trigger>
                <Tabs.Trigger
                  id="employee-final-tab"
                  value="final"
                  class="flex-none text-sm"
                >
                  Final Pay
                </Tabs.Trigger>
              </Tabs.List>

              {#if isMonthly}
                <Tabs.Content
                  id="employee-dtr-panel"
                  aria-labelledby="employee-dtr-tab"
                  tabindex={0}
                  value="dtr"
                  class="space-y-4 pt-4"
                >
                  {#if dtrAnomalies.length > 0 && !dtrApproved}
                    <div role="alert" class="alert alert-warning">
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        class="h-6 w-6 shrink-0 stroke-current"
                        fill="none"
                        viewBox="0 0 24 24"
                      >
                        <path
                          stroke-linecap="round"
                          stroke-linejoin="round"
                          stroke-width="2"
                          d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                        />
                      </svg>
                      <span>
                        {dtrAnomalies.length} open punch {dtrAnomalies.length ===
                        1
                          ? "anomaly"
                          : "anomalies"}. Enter the missing time or acknowledge
                        below.
                      </span>
                    </div>
                  {/if}

                  <div
                    class="overflow-x-auto rounded-box border border-base-content/5 bg-base-100"
                  >
                    <table class="table">
                      <caption class="sr-only">
                        Daily attendance detail for {detail.employee.full_name}
                      </caption>
                      <thead>
                        <tr>
                          <th scope="col">Date</th>
                          <th scope="col">In</th>
                          <th scope="col">Out</th>
                          <th scope="col">Worked</th>
                          <th scope="col">Late</th>
                          <th scope="col">Undertime</th>
                          <th scope="col">OT</th>
                          <th scope="col">Flags</th>
                        </tr>
                      </thead>
                      <tbody>
                        {#each dtrRows as row (row.work_date)}
                          <tr class={isDtrChanged(row) ? "bg-warning/15" : ""}>
                            <th scope="row" class="whitespace-nowrap">
                              {row.work_date}
                            </th>
                            <td>
                              {#if dtrEditable && dtrDraft[row.work_date]}
                                <input
                                  class="input input-sm w-32"
                                  type="time"
                                  step="60"
                                  aria-label="Time in on {row.work_date}"
                                  bind:value={dtrDraft[row.work_date].punch_in}
                                />
                              {:else}
                                {formatPunch(row.punch_in)}
                              {/if}
                            </td>
                            <td>
                              {#if dtrEditable && dtrDraft[row.work_date]}
                                <input
                                  class="input input-sm w-32"
                                  type="time"
                                  step="60"
                                  aria-label="Time out on {row.work_date}"
                                  bind:value={dtrDraft[row.work_date].punch_out}
                                />
                              {:else}
                                {formatPunch(row.punch_out)}
                              {/if}
                            </td>
                            <td class="tabular-nums">
                              {formatMinutes(row.worked_minutes)}
                            </td>
                            <td class="tabular-nums">
                              {formatMinutes(row.late_minutes)}
                            </td>
                            <td class="tabular-nums">
                              {formatMinutes(row.undertime_minutes)}
                            </td>
                            <td class="tabular-nums">
                              {formatMinutes(row.potential_overtime_minutes)}
                            </td>
                            <td>
                              {[
                                ...(row.absent ? ["Absent"] : []),
                                ...row.anomalies,
                              ].join(", ") || "—"}
                            </td>
                          </tr>
                        {:else}
                          <tr>
                            <td
                              colspan="8"
                              class="py-6 text-center text-base-content/70"
                            >
                              No punch records or working days.
                            </td>
                          </tr>
                        {/each}
                      </tbody>
                    </table>
                  </div>

                  {#if dtrEditable}
                    {#if changedDtrRows.length > 0}
                      <p class="text-sm italic text-base-content/70">
                        {changedDtrRows.length} time {changedDtrRows.length ===
                        1
                          ? "change"
                          : "changes"} will be saved when you approve DTR.
                      </p>
                    {/if}
                    {#if dtrNeedsReason}
                      <textarea
                        class="textarea mb-4 w-full"
                        bind:value={reviewReason}
                        placeholder="Enter reason for changes..."></textarea>
                    {/if}
                    <div class="flex items-center justify-between">
                      {#if dtrAnomalies.length > 0}
                        <label class="label text-sm">
                          <input
                            type="checkbox"
                            class="checkbox"
                            bind:checked={acknowledgeAnomalies}
                          />
                          I reviewed and acknowledge the open punch anomalies.
                        </label>
                      {/if}
                      <button
                        class="btn btn-primary btn-sm"
                        type="button"
                        onclick={approveDtr}
                        disabled={!canApproveDtr}
                      >
                        Approve DTR
                      </button>
                    </div>
                  {:else if dtrApproved}
                    <p class="text-sm">
                      <span class="badge badge-success badge-soft">
                        DTR approved
                      </span>
                    </p>
                  {/if}
                </Tabs.Content>
              {/if}

              <Tabs.Content
                id="employee-tasks-panel"
                aria-labelledby="employee-tasks-tab"
                tabindex={0}
                value="tasks"
                class="space-y-4 pt-4"
              >
                <div
                  class="overflow-x-auto rounded-box border border-base-content/5 bg-base-100"
                >
                  <table class="table min-w-[620px]">
                    <caption class="sr-only">
                      Locked approved tasks for {detail.employee.full_name}
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col" class="w-12">
                          <input
                            bind:this={selectAllTasks}
                            class="checkbox checkbox-sm"
                            type="checkbox"
                            aria-label="Include all eligible tasks"
                            checked={allTasksIncluded}
                            disabled={!tasksEditable ||
                              eligibleTasks.length === 0}
                            onchange={toggleAllTasks}
                          />
                        </th>
                        <th scope="col">Task</th>
                        <th scope="col">Project</th>
                        <th scope="col">Approved by / date</th>
                        <th scope="col">Status</th>
                        <th scope="col" class="text-right">Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {#each tasks as task (task.task_id)}
                        <tr
                          class={!task.carried_over &&
                          task.included !== taskBaseline[task.task_id]
                            ? "bg-warning/15"
                            : ""}
                        >
                          <td>
                            {#if !task.carried_over}
                              <input
                                class="checkbox checkbox-sm"
                                type="checkbox"
                                aria-label={`Include ${task.task_name}`}
                                bind:checked={task.included}
                                disabled={!tasksEditable}
                              />
                            {/if}
                          </td>
                          <th scope="row" class="font-medium">
                            {task.task_name}
                          </th>
                          <td>{task.project_name ?? "—"}</td>
                          <td>
                            {task.approved_by ?? "—"}
                            <span class="block text-base-content/70">
                              {task.approved_at
                                ? new Date(
                                    task.approved_at,
                                  ).toLocaleDateString()
                                : "—"}
                            </span>
                          </td>
                          <td>
                            {#if task.carried_over}
                              <span class="badge badge-soft">Carried over</span>
                            {:else if task.included !== taskBaseline[task.task_id]}
                              <span class="badge badge-warning badge-soft">
                                Unsaved
                              </span>
                            {:else if task.included_at}
                              <span class="badge badge-soft">Reviewed</span>
                            {:else}
                              <span class="badge badge-soft">
                                Needs decision
                              </span>
                            {/if}
                          </td>
                          <td class="text-right tabular-nums">
                            {formatCurrency(task.amount)}
                          </td>
                        </tr>
                      {:else}
                        <tr>
                          <td
                            colspan="6"
                            class="py-6 text-center text-base-content/70"
                          >
                            No eligible approved tasks were locked into this
                            run.
                          </td>
                        </tr>
                      {/each}
                    </tbody>
                    <tfoot>
                      <tr>
                        <th colspan="5">Included task total</th>
                        <td class="text-right tabular-nums">
                          {formatCurrency(includedTaskTotal)}
                        </td>
                      </tr>
                    </tfoot>
                  </table>
                </div>

                {#if tasksEditable}
                  <div class="flex flex-wrap items-center justify-end gap-3">
                    {#if tasksApproved && eligibleTasks.length > 0}
                      <span class="badge badge-success badge-soft">
                        Tasks approved
                      </span>
                    {/if}
                    <button
                      class="btn btn-primary btn-sm"
                      type="button"
                      onclick={approveTasks}
                      disabled={saving ||
                        eligibleTasks.length === 0 ||
                        tasksApproved}
                    >
                      Approve tasks
                    </button>
                  </div>
                {/if}

                {#if canManage && detail.run.status === "APPROVED" && tasks.some((task) => !task.included && !task.carried_over)}
                  <div class="space-y-3 rounded-box border border-base-300 p-4">
                    <textarea
                      class="textarea w-full"
                      aria-label="Reason for task carry-over"
                      bind:value={carryOverReason}
                      minlength={3}
                      maxlength={1000}
                      placeholder="Why these tasks are carried over"
                    ></textarea>
                    <div class="flex flex-wrap gap-2">
                      {#each tasks.filter((task) => !task.included && !task.carried_over) as task (task.task_id)}
                        <button
                          class="btn btn-outline btn-sm"
                          type="button"
                          onclick={() => void carryOver(task.task_id)}
                          disabled={saving || carryOverReason.trim().length < 3}
                        >
                          Carry over {task.task_name}
                        </button>
                      {/each}
                    </div>
                  </div>
                {/if}
              </Tabs.Content>

              <Tabs.Content
                id="employee-final-panel"
                aria-labelledby="employee-final-tab"
                tabindex={0}
                value="final"
                class="space-y-4 pt-4"
              >
                {#if isMonthly}
                  <p class="rounded-box bg-base-200 p-3 text-sm">
                    Base pay {formatCurrency(basePay)} minus attendance deductions
                    {formatCurrency(attendanceDeductions)} equals
                    {formatCurrency(Number(basePay) - attendanceDeductions)} before
                    tasks and overrides.
                  </p>
                {/if}

                <div
                  class="overflow-x-auto rounded-box border border-base-content/5 bg-base-100"
                >
                  <table class="table">
                    <caption class="sr-only">
                      Final pay calculation for {detail.employee.full_name}
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">Line</th>
                        <th scope="col">Type</th>
                        <th scope="col" class="text-right">Amount</th>
                        {#if showNewAmount}
                          <th scope="col" class="text-right">New Amount</th>
                        {/if}
                      </tr>
                    </thead>
                    <tbody>
                      {#each adjustableRows as row (row.id)}
                        <tr
                          class={overrideEditing &&
                          changedAdjustments.some(
                            (item) => item.key === row.key,
                          )
                            ? "bg-warning/15"
                            : ""}
                        >
                          <th scope="row">{row.label}</th>
                          <td>
                            {titleCase(row.line_type)} · {titleCase(row.source)}
                          </td>
                          <td class="text-right tabular-nums">
                            {formatCurrency(row.total)}
                          </td>
                          {#if showNewAmount}
                            <td class="text-right tabular-nums">
                              {#if overrideEditing}
                                <input
                                  class="input input-sm validator w-32"
                                  type="number"
                                  required
                                  min="0"
                                  step="0.01"
                                  aria-label="New amount for {row.label}"
                                  bind:value={adjustDrafts[row.key]}
                                />
                                <p class="validator-hint hidden">
                                  Must be 0 or more
                                </p>
                              {:else}
                                {formatCurrency(row.final)}
                              {/if}
                            </td>
                          {/if}
                        </tr>
                      {/each}
                      {#each otherLines as line (line.id)}
                        {@const editable =
                          overrideEditing &&
                          line.source === "override" &&
                          overrideDrafts[line.id] !== undefined}
                        <tr
                          class={editable && isOverrideChanged(line)
                            ? "bg-warning/15"
                            : ""}
                        >
                          <th scope="row">
                            {#if editable}
                              <input
                                class="input input-sm w-full"
                                aria-label="Override description"
                                bind:value={overrideDrafts[line.id].description}
                                maxlength={500}
                              />
                            {:else}
                              {line.description}
                              {#if line.override_reason}
                                <span class="block text-base-content/70">
                                  {line.override_reason}
                                </span>
                              {/if}
                            {/if}
                          </th>
                          <td>
                            {titleCase(line.line_type)} · {titleCase(
                              line.source,
                            )}
                          </td>
                          <td class="text-right tabular-nums">
                            {formatCurrency(line.amount)}
                          </td>
                          {#if showNewAmount}
                            <td class="text-right tabular-nums">
                              {#if editable}
                                <input
                                  class="input input-sm validator w-32 text-right"
                                  type="number"
                                  required
                                  min="0.01"
                                  step="0.01"
                                  aria-label="New amount for {line.description}"
                                  bind:value={overrideDrafts[line.id].amount}
                                />
                                <p class="validator-hint hidden">
                                  Must be greater than 0
                                </p>
                              {:else}
                                {formatCurrency(line.amount)}
                              {/if}
                            </td>
                          {/if}
                        </tr>
                      {:else}
                        <tr>
                          <td
                            colspan={showNewAmount ? 4 : 3}
                            class="py-6 text-center text-base-content/70"
                          >
                            No pay lines are ready yet.
                          </td>
                        </tr>
                      {/each}
                    </tbody>
                    <tfoot>
                      <tr>
                        <th colspan="2" class="pb-1 pt-4">
                          Gross pay after attendance deductions
                        </th>
                        <td class="pt-4 pb-1 text-right tabular-nums">
                          {formatCurrency(calcGrossPay)}
                        </td>
                        {#if showNewAmount}
                          <td class="pt-4 pb-1 text-right tabular-nums">
                            {formatCurrency(newGrossPay)}
                          </td>
                        {/if}
                      </tr>
                      <tr>
                        <th colspan="2" class="pb-3 pt-1">Other deductions</th>
                        <td class="pt-1 pb-3 text-right tabular-nums">
                          {formatCurrency(calcOtherDeductions)}
                        </td>
                        {#if showNewAmount}
                          <td class="pt-1 pb-3 text-right tabular-nums">
                            {formatCurrency(newOtherDeductions)}
                          </td>
                        {/if}
                      </tr>
                      <tr>
                        <th
                          colspan="2"
                          class="pb-4 pt-3 border-t-2 border-base-content/5"
                        >
                          Net pay
                        </th>
                        <td
                          class="pb-4 pt-3 text-right font-semibold tabular-nums border-t-2 border-base-content/5"
                        >
                          {formatCurrency(calcNetPay)}
                        </td>
                        {#if showNewAmount}
                          <td
                            class="pt-3 pb-4 text-right font-semibold tabular-nums border-t-2 border-base-content/5"
                          >
                            {formatCurrency(newNetPay)}
                          </td>
                        {/if}
                      </tr>
                    </tfoot>
                  </table>
                </div>

                {#if reviewOpen}
                  {#if overrideEditing}
                    {#if overridePending}
                      <textarea
                        class="textarea mb-4 w-full"
                        bind:value={overrideReason}
                        minlength={3}
                        maxlength={1000}
                        placeholder="Why these overrides apply"
                      ></textarea>
                    {/if}
                    <div class="flex justify-end gap-2">
                      <button
                        class="btn btn-ghost btn-sm"
                        type="button"
                        onclick={cancelOverrideEdit}
                        disabled={saving}
                      >
                        Cancel
                      </button>
                      <button
                        class="btn btn-primary btn-sm"
                        type="button"
                        onclick={saveOverrides}
                        disabled={!canSaveOverrides}
                      >
                        Save override
                      </button>
                    </div>
                  {:else}
                    <div class="flex flex-wrap items-center justify-end gap-3">
                      {#if payslipBlockers.length > 0}
                        <p class="text-sm text-base-content/70">
                          Before approving: {payslipBlockers.join(", ")}.
                        </p>
                      {/if}
                      <button
                        class="btn btn-soft btn-sm"
                        type="button"
                        onclick={startOverrideEdit}
                      >
                        {overrideLines.length > 0 ? "Edit override" : "Add override"}
                      </button>
                      <button
                        class="btn btn-primary btn-sm"
                        type="button"
                        onclick={approvePayslip}
                        disabled={saving || payslipBlockers.length > 0}
                      >
                        Approve payslip
                      </button>
                    </div>
                  {/if}
                {:else if snapshot}
                  <section
                    class="space-y-5 rounded-box border border-base-300 p-4"
                    aria-labelledby="snapshot-heading"
                  >
                    <div>
                      <h3 id="snapshot-heading" class="text-base font-semibold">
                        Approved payslip
                      </h3>
                      <p class="text-sm text-base-content/70">
                        Figures were fixed at approval and do not change when
                        rates are updated.
                      </p>
                    </div>

                    <dl class="grid gap-4 text-sm sm:grid-cols-3">
                      <div>
                        <dt class="text-base-content/70">Pay period</dt>
                        <dd class="font-medium">
                          {formatDate(snapshot.period_start)} – {formatDate(
                            snapshot.period_end,
                          )}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-base-content/70">Pay date</dt>
                        <dd class="font-medium">
                          {snapshot.pay_date
                            ? formatDate(snapshot.pay_date)
                            : "—"}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-base-content/70">Locked on</dt>
                        <dd class="font-medium">
                          {snapshot.locked_at
                            ? formatDateTime(snapshot.locked_at)
                            : "—"}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-base-content/70">Pay type</dt>
                        <dd class="font-medium">
                          {payTypeLabel(snapshot)}
                        </dd>
                      </div>
                      {#if snapshot.base_rate}
                        <div>
                          <dt class="text-base-content/70">
                            Monthly base rate
                          </dt>
                          <dd class="font-medium tabular-nums">
                            {formatCurrency(snapshot.base_rate)}
                          </dd>
                        </div>
                      {/if}
                      <div>
                        <dt class="text-base-content/70">Daily rate</dt>
                        <dd class="font-medium tabular-nums">
                          {formatCurrency(snapshot.daily_rate)}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-base-content/70">Hourly rate</dt>
                        <dd class="font-medium tabular-nums">
                          {formatCurrency(snapshot.hourly_rate)}
                        </dd>
                      </div>
                    </dl>

                    {#if snapshot.dtr_adjustments.length > 0}
                      <div class="space-y-2">
                        <p class="text-sm font-semibold">HR adjustments</p>
                        <div
                          class="overflow-x-auto rounded-box border border-base-content/5 bg-base-100"
                        >
                          <table class="table">
                            <caption class="sr-only">
                              HR adjustments applied to this payslip
                            </caption>
                            <thead>
                              <tr>
                                <th scope="col">Date</th>
                                <th scope="col">Adjustment</th>
                                <th scope="col" class="text-right">Minutes</th>
                                <th scope="col">Reason</th>
                              </tr>
                            </thead>
                            <tbody>
                              {#each snapshot.dtr_adjustments as adjustment, index (index)}
                                <tr>
                                  <th scope="row">
                                    {formatDate(adjustment.work_date)}
                                  </th>
                                  <td>
                                    {titleCase(adjustment.adjustment_type)}
                                  </td>
                                  <td class="text-right tabular-nums">
                                    {adjustment.minutes ?? "—"}
                                  </td>
                                  <td>{adjustment.reason}</td>
                                </tr>
                              {/each}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    {/if}

                    <p class="text-sm">
                      <span class="font-semibold">Included tasks:</span>
                      {snapshot.included_tasks.length} · {formatCurrency(
                        snapshotTaskTotal,
                      )}
                    </p>
                  </section>
                {/if}
              </Tabs.Content>
            </Tabs.Root>
          {:else}
            <p class="py-10 text-center text-base-content/70">
              Employee payroll detail is unavailable.
            </p>
          {/if}
        </div>
      </Dialog.Content>
    </Dialog.Root>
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
