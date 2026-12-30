<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import FilterPopover from "$lib/components/filter-popover.svelte";
  import { payTypeLabel } from "$lib/payroll/pay-type.js";
  import { payrollPeriodStatusMeta } from "$lib/payroll/status.js";
  import { untrack } from "svelte";
  import { page } from "$app/state";
  import { toast } from "svelte-sonner";
  import { payrollApi } from "$lib/payroll/api.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import { onMount } from "svelte";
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
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import { TOOLBAR_CONTROL_CLASS } from "$lib/components/toolbar-styles.js";
  import PayrollRunsTable from "./payroll-runs-table.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
    import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts } from "$lib/components/responsive-dialog-parts.svelte.js";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import XIcon from "@lucide/svelte/icons/x";
  import ArrowLeftIcon from "@lucide/svelte/icons/arrow-left";
  import CircleCheckIcon from "@lucide/svelte/icons/circle-check";
  import RefreshCwIcon from "@lucide/svelte/icons/refresh-cw";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";
  import { cn } from "$lib/utils.js";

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
  type PayrollTaskParentFields = {
    parent_task_id?: string | null;
    parent_task_name?: string | null;
  };
  type PayrollTaskTableItem =
    | { kind: "group"; key: string; label: string }
    | {
        kind: "task";
        key: string;
        task: PayrollTaskRow;
        grouped: boolean;
      };

  function parentGroupFor(task: PayrollTaskRow) {
    const row = task as PayrollTaskRow & PayrollTaskParentFields;
    const parentId = row.parent_task_id?.trim() || "";
    const parentName = row.parent_task_name?.trim() || "";
    if (!parentId && !parentName) return null;
    return {
      key: parentId ? `parent:${parentId}` : `parent-name:${parentName}`,
      label: parentName || "Song",
    };
  }

  function taskTableItemsFor(rows: PayrollTaskRow[]): PayrollTaskTableItem[] {
    const order: string[] = [];
    const buckets = new Map<
      string,
      { group: { label: string } | null; rows: PayrollTaskRow[] }
    >();
    for (const task of rows) {
      const group = parentGroupFor(task);
      const key = group?.key ?? `task:${task.task_id}`;
      let bucket = buckets.get(key);
      if (!bucket) {
        bucket = { group, rows: [] };
        buckets.set(key, bucket);
        order.push(key);
      }
      bucket.rows.push(task);
    }
    return order.flatMap((key) => {
      const bucket = buckets.get(key)!;
      if (!bucket.group) {
        return bucket.rows.map((task) => ({
          kind: "task" as const,
          key: task.task_id,
          task,
          grouped: false,
        }));
      }
      return [
        { kind: "group" as const, key: `${key}:header`, label: bucket.group.label },
        ...bucket.rows.map((task) => ({
          kind: "task" as const,
          key: task.task_id,
          task,
          grouped: true,
        })),
      ];
    });
  }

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
  let statusFilters = $state<string[]>([]);
  let runSearch = $state("");
  let activeTab = $state("tasks");

  const selectedRun = $derived(
    runs.find((run) => run.id === selectedRunId) ?? null,
  );
  const roles = $derived(
    new Set(
      (appState.user?.roles ?? []).map((role) => String(role).toLowerCase()),
    ),
  );
  const capabilities = $derived(appState.workspaceContext?.capabilities);
  const canManage = $derived(
    Boolean(
      appState.user?.is_superuser || capabilities?.can_manage_payroll,
    ),
  );
  const canMarkPaid = $derived(
    Boolean(
      appState.user?.is_superuser ||
        roles.has("finance") ||
        roles.has("hr") ||
        roles.has("hr_admin") ||
        roles.has("administrator"),
    ),
  );
  const canReviewTasks = $derived(
    Boolean(
      appState.user?.is_superuser || capabilities?.can_review_payroll_tasks,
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
  const tasksReviewOpen = $derived(
    Boolean(
      canReviewTasks &&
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
      .filter(
        (run) =>
          (statusFilters.length === 0 || statusFilters.includes(run.status)) &&
          (runSearch.trim() === "" ||
            run.employee_name.toLowerCase().includes(runSearch.trim().toLowerCase())),
      )
      .sort((a, b) => a.employee_name.localeCompare(b.employee_name)),
  );
  const RUN_STATUS_OPTIONS = [
    { value: "DRAFT", label: "Draft" },
    { value: "APPROVED", label: "Approved" },
  ];

  function setRunStatusFilter(value: string, selected: boolean) {
    const next = new Set(statusFilters);
    if (selected) next.add(value);
    else next.delete(value);
    statusFilters = [...next].sort();
  }

  function clearRunStatusFilters() {
    statusFilters = [];
  }


  const taskTableItems = $derived(taskTableItemsFor(tasks));
  const eligibleTasks = $derived(tasks.filter((task) => !task.carried_over));
  const reviewScopeTasks = $derived(
    canManage ? eligibleTasks : eligibleTasks.filter((task) => task.reviewable),
  );
  const changedTasks = $derived(
    reviewScopeTasks.filter(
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
    reviewScopeTasks.length > 0 &&
      reviewScopeTasks.every((task) => task.included),
  );
  const someTasksIncluded = $derived(
    reviewScopeTasks.some((task) => task.included),
  );
  const tasksIndeterminate = $derived(
    someTasksIncluded && !allTasksIncluded,
  );
  const tasksEditable = $derived(tasksReviewOpen);
  const tasksApproved = $derived(
    reviewScopeTasks.length > 0 &&
      reviewScopeTasks.every((task) => Boolean(task.included_at)) &&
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

  function formatDate(value: string | null | undefined): string {
    if (!value) return "—";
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

  async function rerunPeriod() {
    if (!period) return;
    saving = true;
    try {
      const stats = await payrollApi.rerunPeriod(period.id);
      const parts = [
        stats.new_tasks ? `${stats.new_tasks} new task${stats.new_tasks === 1 ? "" : "s"} swept in` : null,
        stats.new_runs ? `${stats.new_runs} new employee run${stats.new_runs === 1 ? "" : "s"} created` : null,
        `${stats.recomputed_runs} run${stats.recomputed_runs === 1 ? "" : "s"} recalculated`,
      ].filter((part): part is string => part !== null);
      const message = `Payroll rerun complete: ${parts.join(", ")}.`;
      statusMessage = message;
      toast.success(message);
      await reload();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Payroll rerun failed.");
    } finally {
      saving = false;
    }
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

  function toggleAllTasks(included: boolean) {
    for (const task of reviewScopeTasks) task.included = included;
  }

  async function approveTasks() {
    if (!selectedRunId) return;
    saving = true;
    try {
      // Every in-scope row is submitted, not just checkbox changes: rows are
      // generated unreviewed (included_at NULL) and final payslip approval is
      // blocked until each one is affirmed by an authorized reviewer.
      await payrollApi.setRunTasks(
        selectedRunId,
        reviewScopeTasks.map((task) => ({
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

  onMount(() =>
    subscribeEntityInvalidation(
      (entity) => entity.startsWith("payroll") || entity === "payslip",
      () => {
        if (detailOpen && selectedRunId) void refreshRun();
        else void reload();
      },
      500,
    ),
  );
  const Ui = $derived(dialogParts());
</script>

<svelte:head>
  <title>Payroll Review</title>
  <meta
    name="description"
    content="Review attendance, approved tasks, and final pay for a payroll period."
  />
</svelte:head>

<div class="page-canvas page-canvas-flat" data-layout-label="Payroll period canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="space-y-6">
  <p class="sr-only" role="status" aria-live="polite">{statusMessage}</p>
  {#if error && !detailOpen}
    <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
      <span>{error}</span>
      <Button variant="ghost" size="sm"
        type="button"
        onclick={() => void reload()}
      >
        Try again
      </Button>
    </Alert.Root>
  {/if}

  {#if loading}
    <Skeleton class="h-20 w-full rounded-xl" aria-hidden="true"></Skeleton>
    <Skeleton class="h-72 w-full rounded-xl" aria-hidden="true"></Skeleton>
  {:else if period}
    <div class="flex flex-col gap-1">
      <div>
        <Button
          variant="link"
          size="sm"
          href="/payroll"
          class="-ms-2 px-1 text-foreground/70"
        >
          <ArrowLeftIcon aria-hidden="true" />
          Go back to payroll periods
        </Button>
      </div>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex min-w-0 items-center gap-2.5">
          <h1 class="line-clamp-2 min-w-0 break-words text-2xl font-bold tracking-tight">
            {period.label ?? "Payroll period"}
          </h1>
          <Badge variant={payrollPeriodStatusMeta(period.status).badgeVariant} class="shrink-0">
            {payrollPeriodStatusMeta(period.status).label}
          </Badge>
        </div>
        <div class="flex shrink-0 flex-wrap items-center justify-end gap-2">
          {#if canManage && period.status === "OPEN"}
            <Button size="sm"
              type="button"
              onclick={() =>
                runPeriodAction(
                  () => payrollApi.lockPeriod(period!.id),
                  "Payroll period locked for review.",
                )}
              disabled={saving}
            >
              {#if saving}<Spinner class="size-4" />{/if}
              Lock period
            </Button>
          {:else if canManage && period.status === "IN_REVIEW"}
            {@const allRunsApproved = runs.length > 0 && runs.every((run) => run.status === "APPROVED")}
            <Button size="sm"
              variant="outline"
              type="button"
              onclick={() => void rerunPeriod()}
              disabled={saving}
            >
              {#if saving}<Spinner class="size-4" />{:else}<RefreshCwIcon aria-hidden="true" />{/if}
              Rerun period
            </Button>
            <Button size="sm"
              type="button"
              onclick={() =>
                runPeriodAction(
                  () => payrollApi.approvePeriod(period!.id),
                  "Payroll period approved.",
                )}
              disabled={saving || !allRunsApproved}
              title={allRunsApproved ? undefined : "Approve every employee payslip before approving the period"}
            >
              {#if saving}<Spinner class="size-4" />{:else}<CircleCheckIcon aria-hidden="true" />{/if}
              Approve period
            </Button>
          {:else if canMarkPaid && period.status === "APPROVED"}
            <Button size="sm"
              type="button"
              onclick={() =>
                runPeriodAction(
                  () => payrollApi.markPeriodPaid(period!.id),
                  "Payroll period marked paid.",
                )}
              disabled={saving}
            >
              {#if saving}<Spinner class="size-4" />{/if}
              Mark paid
            </Button>
          {/if}
        </div>
      </div>
      <p class="text-sm italic text-foreground/70">
        Select an employee to review DTR, approved tasks, and final pay.
      </p>
    </div>

    <section class="space-y-4">
      <DataTableToolbar
        label="Payroll run filters"
        searchLabel="Search employees"
        placeholder="Search employees..."
        searchClass="{TOOLBAR_CONTROL_CLASS} bg-card"
        value={runSearch}
        onsearch={(value) => (runSearch = value)}
      >
        <FilterPopover
          label="Run status"
          options={RUN_STATUS_OPTIONS}
          selected={statusFilters}
          onchange={setRunStatusFilter}
          onclear={clearRunStatusFilters}
        />
      </DataTableToolbar>
      <PayrollRunsTable
        runs={visibleRuns}
        onOpen={(run) => void openRun(run.id)}
      />
    </section>

    <ResponsiveDialog bind:open={detailOpen} class="max-h-[90dvh] max-w-4xl! overflow-y-auto overscroll-contain">
      {#snippet body()}
        <Ui.Header class="max-[49.999rem]:p-0 max-[49.999rem]:pb-2">
          <div class="flex justify-between">
            <div class="flex flex-col gap-1">
              <Ui.Title class="text-lg font-semibold">
                {detail?.employee.full_name ??
                  selectedRun?.employee_name ??
                  "Employee payroll"}
              </Ui.Title>
              <Ui.Description class="text-sm text-foreground/70">
                {#if detail}
                  {payTypeLabel(detail.employee)} · {titleCase(
                    detail.run.status,
                  )} · {period?.label}
                {:else}
                  Loading employee payroll details
                {/if}
              </Ui.Description>
            </div>
            <Ui.Close>
              {#snippet child({ props })}
                <Button
                  {...props}
                  variant="ghost"
                  size="icon-sm"
                  class="max-[49.999rem]:hidden"
                  aria-label="Close employee payroll"
                >
                  <XIcon aria-hidden="true" />
                </Button>
              {/snippet}
            </Ui.Close>
          </div>
        </Ui.Header>

        <div class="space-y-4" aria-busy={detailLoading}>
          {#if detailLoading}
            <Skeleton class="h-64 w-full" aria-hidden="true"></Skeleton>
          {:else if error}
            <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
              <span>{error}</span>
              <Button variant="outline" size="sm"
                type="button"
                onclick={() => void openRun(selectedRunId)}
              >
                Try again
              </Button>
            </Alert.Root>
          {:else if detail}
            <Tabs.Root bind:value={activeTab}>
              <Tabs.List
                aria-label="Employee payroll details"
                class="w-full"
              >
                {#if isMonthly}
                  <Tabs.Trigger
                    id="employee-dtr-tab"
                    value="dtr"
                  >
                    DTR
                  </Tabs.Trigger>
                {/if}
                <Tabs.Trigger
                  id="employee-tasks-tab"
                  value="tasks"
                >
                  Tasks
                </Tabs.Trigger>
                <Tabs.Trigger
                  id="employee-final-tab"
                  value="final"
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
                    <Alert.Root variant="warning" class="flex items-start gap-3">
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
                    </Alert.Root>
                  {/if}

                  <div
                    class="overflow-x-auto rounded-xl border border-foreground/5 bg-card"
                  >
                    <Table.Root>
                      <Table.Caption class="sr-only">
                        Daily attendance detail for {detail.employee.full_name}
                      </Table.Caption>
                      <Table.Header>
                        <Table.Row>
                          <Table.Head scope="col">Date</Table.Head>
                          <Table.Head scope="col">In</Table.Head>
                          <Table.Head scope="col">Out</Table.Head>
                          <Table.Head scope="col">Worked</Table.Head>
                          <Table.Head scope="col">Late</Table.Head>
                          <Table.Head scope="col">Undertime</Table.Head>
                          <Table.Head scope="col">OT</Table.Head>
                          <Table.Head scope="col">Flags</Table.Head>
                        </Table.Row>
                      </Table.Header>
                      <Table.Body>
                        {#each dtrRows as row (row.work_date)}
                          <Table.Row class={isDtrChanged(row) ? "bg-warning/15" : ""}>
                            <Table.Head scope="row" class="whitespace-nowrap">
                              {row.work_date}
                            </Table.Head>
                            <Table.Cell>
                              {#if dtrEditable && dtrDraft[row.work_date]}
                                <Input
                                  class="w-32 text-sm"
                                  type="time"
                                  step="60"
                                  aria-label="Time in on {row.work_date}"
                                  bind:value={dtrDraft[row.work_date].punch_in}
                                />
                              {:else}
                                {formatPunch(row.punch_in)}
                              {/if}
                            </Table.Cell>
                            <Table.Cell>
                              {#if dtrEditable && dtrDraft[row.work_date]}
                                <Input
                                  class="w-32 text-sm"
                                  type="time"
                                  step="60"
                                  aria-label="Time out on {row.work_date}"
                                  bind:value={dtrDraft[row.work_date].punch_out}
                                />
                              {:else}
                                {formatPunch(row.punch_out)}
                              {/if}
                            </Table.Cell>
                            <Table.Cell class="tabular-nums">
                              {formatMinutes(row.worked_minutes)}
                            </Table.Cell>
                            <Table.Cell class="tabular-nums">
                              {formatMinutes(row.late_minutes)}
                            </Table.Cell>
                            <Table.Cell class="tabular-nums">
                              {formatMinutes(row.undertime_minutes)}
                            </Table.Cell>
                            <Table.Cell class="tabular-nums">
                              {formatMinutes(row.potential_overtime_minutes)}
                            </Table.Cell>
                            <Table.Cell>
                              {[
                                ...(row.absent ? ["Absent"] : []),
                                ...row.anomalies,
                              ].join(", ") || "—"}
                            </Table.Cell>
                          </Table.Row>
                        {:else}
                          <Table.Row>
                            <Table.Cell colspan={8} class="py-6 text-center">
                              <DataTableEmptyState title="No punch records or working days" />
                            </Table.Cell>
                          </Table.Row>
                        {/each}
                      </Table.Body>
                    </Table.Root>
                  </div>

                  {#if dtrEditable}
                    {#if changedDtrRows.length > 0}
                      <p class="text-sm italic text-foreground/70">
                        {changedDtrRows.length} time {changedDtrRows.length ===
                        1
                          ? "change"
                          : "changes"} will be saved when you approve DTR.
                      </p>
                    {/if}
                    {#if dtrNeedsReason}
                      <Field.Field class="mb-4">
                        <Field.Label for="dtr-change-reason">Reason for changes</Field.Label>
                        <Textarea
                          id="dtr-change-reason" class="text-sm"
                          bind:value={reviewReason}
                          placeholder="Explain what was corrected and why"></Textarea>
                      </Field.Field>
                    {/if}
                    <div class="flex items-center justify-between">
                      {#if dtrAnomalies.length > 0}
                        <Field.Field orientation="horizontal">
                          <Checkbox id="ack-anomalies" bind:checked={acknowledgeAnomalies} />
                          <Field.Label for="ack-anomalies" class="font-normal">I reviewed and acknowledge the open punch anomalies.</Field.Label>
                        </Field.Field>
                      {/if}
                      <Button
                        type="button"
                        onclick={approveDtr}
                        disabled={!canApproveDtr}
                      >
                        Approve DTR
                      </Button>
                    </div>
                  {:else if dtrApproved}
                    <p class="text-sm">
                      <Badge variant="muted">
                        DTR approved
                      </Badge>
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
                  class="overflow-x-auto rounded-xl border border-foreground/5 bg-card"
                >
                  <Table.Root class="min-w-[620px]">
                    <Table.Caption class="sr-only">
                      Locked approved tasks for {detail.employee.full_name}
                    </Table.Caption>
                    <Table.Header>
                      <Table.Row>
                        <Table.Head scope="col" class="w-12">
                          <Checkbox
                            aria-label="Include all eligible tasks"
                            checked={allTasksIncluded}
                            indeterminate={tasksIndeterminate}
                            disabled={!tasksEditable ||
                              reviewScopeTasks.length === 0}
                            onCheckedChange={(checked) => toggleAllTasks(checked === true)}
                          />
                        </Table.Head>
                        <Table.Head scope="col">Task</Table.Head>
                        <Table.Head scope="col">Project</Table.Head>
                        <Table.Head scope="col">Approved by / date</Table.Head>
                        <Table.Head scope="col">Status</Table.Head>
                        <Table.Head scope="col" class="text-right">Amount</Table.Head>
                      </Table.Row>
                    </Table.Header>
                    <Table.Body>
                      {#each taskTableItems as item (item.key)}
                        {#if item.kind === "group"}
                          <Table.Row class="bg-muted/40 hover:bg-muted/40">
                            <Table.Head
                              scope="row"
                              colspan={6}
                              class="py-2 font-semibold"
                            >
                              {item.label}
                            </Table.Head>
                          </Table.Row>
                        {:else}
                          {@const task = item.task}
                          <Table.Row
                            class={!task.carried_over &&
                            task.included !== taskBaseline[task.task_id]
                              ? "bg-warning/15"
                              : ""}
                          >
                            <Table.Cell>
                              {#if !task.carried_over}
                                <Checkbox
                                  aria-label={`Include ${task.task_name}`}
                                  bind:checked={task.included}
                                  disabled={!tasksEditable ||
                                    !(canManage || task.reviewable)}
                                />
                              {/if}
                            </Table.Cell>
                            <Table.Head
                              scope="row"
                              class={cn("font-medium", item.grouped && "pl-6")}
                            >
                              {task.task_name}
                            </Table.Head>
                            <Table.Cell>{task.project_name ?? "—"}</Table.Cell>
                            <Table.Cell>
                              {task.approved_by ?? "—"}
                              <span class="block text-foreground/70">
                                {task.approved_at
                                  ? new Date(
                                      task.approved_at,
                                    ).toLocaleDateString()
                                  : "—"}
                              </span>
                            </Table.Cell>
                            <Table.Cell>
                              {#if task.carried_over}
                                <Badge variant="muted">Carried over</Badge>
                              {:else if task.included !== taskBaseline[task.task_id]}
                                <Badge variant="muted">
                                  Unsaved
                                </Badge>
                              {:else if task.included_at}
                                <Badge variant="muted">Reviewed</Badge>
                              {:else}
                                <Badge variant="muted">
                                  Needs decision
                                </Badge>
                              {/if}
                            </Table.Cell>
                            <Table.Cell class="text-right tabular-nums">
                              {formatCurrency(task.amount)}
                            </Table.Cell>
                          </Table.Row>
                        {/if}
                      {:else}
                        <Table.Row>
                          <Table.Cell colspan={6} class="py-6 text-center">
                            <DataTableEmptyState title="No eligible approved tasks were locked into this run" />
                          </Table.Cell>
                        </Table.Row>
                      {/each}
                    </Table.Body>
                    <Table.Footer>
                      <Table.Row>
                        <Table.Head colspan={5}>Included task total</Table.Head>
                        <Table.Cell class="text-right tabular-nums">
                          {formatCurrency(includedTaskTotal)}
                        </Table.Cell>
                      </Table.Row>
                    </Table.Footer>
                  </Table.Root>
                </div>

                {#if tasksEditable}
                  <div class="flex flex-wrap items-center justify-end gap-3">
                    {#if tasksApproved && reviewScopeTasks.length > 0}
                      <Badge variant="muted">
                        Tasks approved
                      </Badge>
                    {/if}
                    <Button
                      type="button"
                      onclick={approveTasks}
                      disabled={saving ||
                        reviewScopeTasks.length === 0 ||
                        tasksApproved}
                    >
                      Approve tasks
                    </Button>
                  </div>
                {/if}

                {#if canManage && detail.run.status === "APPROVED" && tasks.some((task) => !task.included && !task.carried_over)}
                  <div class="space-y-3 rounded-xl border border-border p-4">
                    <Field.Field>
                      <Field.Label for="carry-over-reason">Reason for carry-over</Field.Label>
                      <Textarea
                        id="carry-over-reason" class="text-sm"
                        bind:value={carryOverReason}
                        minlength={3}
                        maxlength={1000}
                        placeholder="Why these tasks are carried over"
                      ></Textarea>
                    </Field.Field>
                    <div class="flex flex-wrap gap-2">
                      {#each tasks.filter((task) => !task.included && !task.carried_over) as task (task.task_id)}
                        <Button variant="outline" 
                          type="button"
                          onclick={() => void carryOver(task.task_id)}
                          disabled={saving || carryOverReason.trim().length < 3}
                        >
                          Carry over {task.task_name}
                        </Button>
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
                  <p class="rounded-xl bg-muted p-3 text-sm">
                    Base pay {formatCurrency(basePay)} minus attendance deductions
                    {formatCurrency(attendanceDeductions)} equals
                    {formatCurrency(Number(basePay) - attendanceDeductions)} before
                    tasks and overrides.
                  </p>
                {/if}

                <div
                  class="overflow-x-auto rounded-xl border border-foreground/5 bg-card"
                >
                  <Table.Root>
                    <Table.Caption class="sr-only">
                      Final pay calculation for {detail.employee.full_name}
                    </Table.Caption>
                    <Table.Header>
                      <Table.Row>
                        <Table.Head scope="col">Line</Table.Head>
                        <Table.Head scope="col">Type</Table.Head>
                        <Table.Head scope="col" class="text-right">Amount</Table.Head>
                        {#if showNewAmount}
                          <Table.Head scope="col" class="text-right">New Amount</Table.Head>
                        {/if}
                      </Table.Row>
                    </Table.Header>
                    <Table.Body>
                      {#each adjustableRows as row (row.id)}
                        <Table.Row
                          class={overrideEditing &&
                          changedAdjustments.some(
                            (item) => item.key === row.key,
                          )
                            ? "bg-warning/15"
                            : ""}
                        >
                          <Table.Head scope="row">{row.label}</Table.Head>
                          <Table.Cell>
                            {titleCase(row.line_type)} · {titleCase(row.source)}
                          </Table.Cell>
                          <Table.Cell class="text-right tabular-nums">
                            {formatCurrency(row.total)}
                          </Table.Cell>
                          {#if showNewAmount}
                            <Table.Cell class="text-right tabular-nums">
                              {#if overrideEditing}
                                <Input
                                  class="w-32 text-sm"
                                  type="number"
                                  required
                                  min="0"
                                  step="0.01"
                                  aria-label="New amount for {row.label}"
                                  bind:value={adjustDrafts[row.key]}
                                />
                                <p class="hidden text-sm text-destructive">
                                  Must be 0 or more
                                </p>
                              {:else}
                                {formatCurrency(row.final)}
                              {/if}
                            </Table.Cell>
                          {/if}
                        </Table.Row>
                      {/each}
                      {#each otherLines as line (line.id)}
                        {@const editable =
                          overrideEditing &&
                          line.source === "override" &&
                          overrideDrafts[line.id] !== undefined}
                        <Table.Row
                          class={editable && isOverrideChanged(line)
                            ? "bg-warning/15"
                            : ""}
                        >
                          <Table.Head scope="row">
                            {#if editable}
                              <Input
                                aria-label="Override description" class="text-sm"
                                bind:value={overrideDrafts[line.id].description}
                                maxlength={500}
                              />
                            {:else}
                              {line.description}
                              {#if line.override_reason}
                                <span class="block text-foreground/70">
                                  {line.override_reason}
                                </span>
                              {/if}
                            {/if}
                          </Table.Head>
                          <Table.Cell>
                            {titleCase(line.line_type)} · {titleCase(
                              line.source,
                            )}
                          </Table.Cell>
                          <Table.Cell class="text-right tabular-nums">
                            {formatCurrency(line.amount)}
                          </Table.Cell>
                          {#if showNewAmount}
                            <Table.Cell class="text-right tabular-nums">
                              {#if editable}
                                <Input
                                  class="w-32 text-right text-sm"
                                  type="number"
                                  required
                                  min="0.01"
                                  step="0.01"
                                  aria-label="New amount for {line.description}"
                                  bind:value={overrideDrafts[line.id].amount}
                                />
                                <p class="hidden text-sm text-destructive">
                                  Must be greater than 0
                                </p>
                              {:else}
                                {formatCurrency(line.amount)}
                              {/if}
                            </Table.Cell>
                          {/if}
                        </Table.Row>
                      {:else}
                        <Table.Row>
                          <Table.Cell
                            colspan={showNewAmount ? 4 : 3}
                            class="py-6 text-center"
                          >
                            <DataTableEmptyState title="No pay lines are ready yet" />
                          </Table.Cell>
                        </Table.Row>
                      {/each}
                    </Table.Body>
                    <Table.Footer>
                      <Table.Row>
                        <Table.Head colspan={2} class="pb-1 pt-4">
                          Gross pay after attendance deductions
                        </Table.Head>
                        <Table.Cell class="pt-4 pb-1 text-right tabular-nums">
                          {formatCurrency(calcGrossPay)}
                        </Table.Cell>
                        {#if showNewAmount}
                          <Table.Cell class="pt-4 pb-1 text-right tabular-nums">
                            {formatCurrency(newGrossPay)}
                          </Table.Cell>
                        {/if}
                      </Table.Row>
                      <Table.Row>
                        <Table.Head colspan={2} class="pb-3 pt-1">Other deductions</Table.Head>
                        <Table.Cell class="pt-1 pb-3 text-right tabular-nums">
                          {formatCurrency(calcOtherDeductions)}
                        </Table.Cell>
                        {#if showNewAmount}
                          <Table.Cell class="pt-1 pb-3 text-right tabular-nums">
                            {formatCurrency(newOtherDeductions)}
                          </Table.Cell>
                        {/if}
                      </Table.Row>
                      <Table.Row>
                        <Table.Head
                          colspan={2}
                          class="pb-4 pt-3 border-t-2 border-foreground/5"
                        >
                          Net pay
                        </Table.Head>
                        <Table.Cell
                          class="pb-4 pt-3 text-right font-semibold tabular-nums border-t-2 border-foreground/5"
                        >
                          {formatCurrency(calcNetPay)}
                        </Table.Cell>
                        {#if showNewAmount}
                          <Table.Cell
                            class="pt-3 pb-4 text-right font-semibold tabular-nums border-t-2 border-foreground/5"
                          >
                            {formatCurrency(newNetPay)}
                          </Table.Cell>
                        {/if}
                      </Table.Row>
                    </Table.Footer>
                  </Table.Root>
                </div>

                {#if reviewOpen}
                  {#if overrideEditing}
                    {#if overridePending}
                      <Field.Field class="mb-4">
                        <Field.Label for="override-reason">Reason for overrides</Field.Label>
                        <Textarea
                          id="override-reason" class="text-sm"
                          bind:value={overrideReason}
                          minlength={3}
                          maxlength={1000}
                          placeholder="Why these overrides apply"
                        ></Textarea>
                      </Field.Field>
                    {/if}
                    <div class="flex justify-end gap-2">
                      <Button variant="ghost"
                        type="button"
                        onclick={cancelOverrideEdit}
                        disabled={saving}
                      >
                        Cancel
                      </Button>
                      <Button
                        type="button"
                        onclick={saveOverrides}
                        disabled={!canSaveOverrides}
                      >
                        Save override
                      </Button>
                    </div>
                  {:else}
                    <div class="flex flex-wrap items-center justify-end gap-3">
                      {#if payslipBlockers.length > 0}
                        <p class="text-sm text-foreground/70">
                          Before approving: {payslipBlockers.join(", ")}.
                        </p>
                      {/if}
                      <Button variant="secondary" 
                        type="button"
                        onclick={startOverrideEdit}
                      >
                        {overrideLines.length > 0 ? "Edit override" : "Add override"}
                      </Button>
                      <Button
                        type="button"
                        onclick={approvePayslip}
                        disabled={saving || payslipBlockers.length > 0}
                      >
                        Approve payslip
                      </Button>
                    </div>
                  {/if}
                {:else if snapshot}
                  <section
                    class="space-y-5 rounded-xl border border-border p-4"
                    aria-labelledby="snapshot-heading"
                  >
                    <div>
                      <h3 id="snapshot-heading" class="text-base font-semibold">
                        Approved payslip
                      </h3>
                      <p class="text-sm text-foreground/70">
                        Figures were fixed at approval and do not change when
                        rates are updated.
                      </p>
                    </div>

                    <dl class="grid gap-4 text-sm sm:grid-cols-3">
                      <div>
                        <dt class="text-foreground/70">Pay period</dt>
                        <dd class="font-medium">
                          {formatDate(snapshot.period_start)} – {formatDate(
                            snapshot.period_end,
                          )}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-foreground/70">Pay date</dt>
                        <dd class="font-medium">
                          {snapshot.pay_date
                            ? formatDate(snapshot.pay_date)
                            : "—"}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-foreground/70">Locked on</dt>
                        <dd class="font-medium">
                          {snapshot.locked_at
                            ? formatDateTime(snapshot.locked_at)
                            : "—"}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-foreground/70">Pay type</dt>
                        <dd class="font-medium">
                          {payTypeLabel(snapshot)}
                        </dd>
                      </div>
                      {#if snapshot.base_rate}
                        <div>
                          <dt class="text-foreground/70">
                            Monthly base rate
                          </dt>
                          <dd class="font-medium tabular-nums">
                            {formatCurrency(snapshot.base_rate)}
                          </dd>
                        </div>
                      {/if}
                      <div>
                        <dt class="text-foreground/70">Daily rate</dt>
                        <dd class="font-medium tabular-nums">
                          {formatCurrency(snapshot.daily_rate)}
                        </dd>
                      </div>
                      <div>
                        <dt class="text-foreground/70">Hourly rate</dt>
                        <dd class="font-medium tabular-nums">
                          {formatCurrency(snapshot.hourly_rate)}
                        </dd>
                      </div>
                    </dl>

                    {#if snapshot.dtr_adjustments.length > 0}
                      <div class="space-y-2">
                        <p class="text-sm font-semibold">HR adjustments</p>
                        <div
                          class="overflow-x-auto rounded-xl border border-foreground/5 bg-card"
                        >
                          <Table.Root>
                            <Table.Caption class="sr-only">
                              HR adjustments applied to this payslip
                            </Table.Caption>
                            <Table.Header>
                              <Table.Row>
                                <Table.Head scope="col">Date</Table.Head>
                                <Table.Head scope="col">Adjustment</Table.Head>
                                <Table.Head scope="col" class="text-right">Minutes</Table.Head>
                                <Table.Head scope="col">Reason</Table.Head>
                              </Table.Row>
                            </Table.Header>
                            <Table.Body>
                              {#each snapshot.dtr_adjustments as adjustment, index (index)}
                                <Table.Row>
                                  <Table.Head scope="row">
                                    {formatDate(adjustment.work_date)}
                                  </Table.Head>
                                  <Table.Cell>
                                    {titleCase(adjustment.adjustment_type)}
                                  </Table.Cell>
                                  <Table.Cell class="text-right tabular-nums">
                                    {adjustment.minutes ?? "—"}
                                  </Table.Cell>
                                  <Table.Cell>{adjustment.reason}</Table.Cell>
                                </Table.Row>
                              {/each}
                            </Table.Body>
                          </Table.Root>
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
            <p class="py-10 text-center text-foreground/70">
              Employee payroll detail is unavailable.
            </p>
          {/if}
        </div>
      {/snippet}
    </ResponsiveDialog>
  {/if}
</div>
  </div>
</div>
