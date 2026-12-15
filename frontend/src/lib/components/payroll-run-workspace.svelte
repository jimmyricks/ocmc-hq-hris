<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { payTypeLabel } from "$lib/payroll/pay-type.js";
  import { goto } from "$app/navigation";
  import { toast } from "svelte-sonner";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import { payrollApi } from "$lib/payroll/api.js";
  import type {
    PayrollDtrRow,
    PayrollPeriod,
    PayrollRunDetail,
    PayrollRunFinal,
    PayrollRunSummary,
    PayrollTaskRow,
    PayrollAdjustmentType,
  } from "$lib/payroll/types.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { OFFICIAL_CURRENCY } from "$lib/constants.js";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";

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
        roles.has("administrator"),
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
  const isSupervisor = $derived(roles.has("project_manager"));
  const canEditTasks = $derived(
    (canManage || isSupervisor) &&
      tasks.some(
        (task) =>
          (canManage || task.reviewable) &&
          !task.carried_over,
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
    if (!adjustmentDate) {
      toast.error("Choose a work date for the adjustment.");
      return;
    }
    saving = true;
    try {
      await payrollApi.addDtrAdjustment(selectedRunId, {
        work_date: adjustmentDate,
        adjustment_type: adjustmentType as PayrollAdjustmentType,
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
      const editableTasks = canManage
        ? tasks
        : tasks.filter((task) => task.reviewable && !task.carried_over);
      await payrollApi.setRunTasks(
        selectedRunId,
        editableTasks.map((task) => ({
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
    <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
      <span>{error}</span>
      <Button variant="ghost" size="sm" type="button" onclick={() => void reload()}>Try again</Button>
    </Alert.Root>
  {/if}

  {#if loading}
    <Skeleton class="h-20 w-full rounded-xl" aria-hidden="true"></Skeleton>
    <Skeleton class="h-72 w-full rounded-xl" aria-hidden="true"></Skeleton>
  {:else if period}
    <header class="flex flex-wrap items-center justify-between gap-4">
      <div class="space-y-2">
        <a class="link link-hover text-sm" href="/payroll">Payroll periods</a>
        <div class="flex flex-wrap items-center gap-3">
          <h1 class="text-2xl font-bold tracking-tight">{period.label}</h1>
          <Badge variant="soft">{period.status.replaceAll("_", " ")}</Badge>
        </div>
        <label class="flex items-center gap-2 text-sm">
          <span>Period</span>
          <Select.Root
            type="single"
            value={periodId}
            onValueChange={(v) => void goto(`/payroll/${v}`)}
            items={periods.map((item) => ({
              value: item.id,
              label: `${item.label} · ${item.status.replaceAll("_", " ")}`,
            }))}
          >
            <Select.Trigger size="sm" class="w-full min-w-0" aria-label="Period">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              {#each periods as item (item.id)}
                <Select.Item value={item.id} label={`${item.label} · ${item.status.replaceAll("_", " ")}`}>{item.label} · {item.status.replaceAll("_", " ")}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
        </label>
      </div>
      {#if canManage && period.status === "OPEN"}
        <Button class="min-h-11" type="button" onclick={lockPeriod} disabled={saving}>
          Lock period
        </Button>
      {:else if canManage && period.status === "IN_REVIEW" && runs.every((run) => run.status === "APPROVED")}
        <Button class="min-h-11" type="button" onclick={approvePeriod} disabled={saving}>
          Approve period
        </Button>
      {:else if canMarkPaid && period.status === "APPROVED"}
        <Button class="min-h-11" type="button" onclick={markPaid} disabled={saving}>
          Mark paid
        </Button>
      {/if}
    </header>

    <section class="space-y-4">
      <div class="space-y-3">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 class="text-lg font-semibold">Employee pay runs</h2>
            <p class="text-sm text-foreground/70">Review DTR, approved tasks, and final pay for each employee.</p>
          </div>
          <div class="flex flex-wrap items-end gap-2">
            <Field.Field>
              <Field.Label for="find-employee">Find employee</Field.Label>
              
              <Input id="find-employee" class="w-48" bind:value={search} type="search" />
            </Field.Field>
            <Field.Field>
              <Field.Label for="run-status">Run status</Field.Label>
              
              <Select.Root
                type="single"
                value={statusFilter || "all"}
                onValueChange={(v) => (statusFilter = v === "all" ? "" : v)}
                items={[
                  { value: "all", label: "All statuses" },
                  { value: "DRAFT", label: "Draft" },
                  { value: "APPROVED", label: "Approved" },
                ]}
              >
                <Select.Trigger size="sm" id="run-status" class="w-full min-w-0">
                  <Select.Value />
                </Select.Trigger>
                <Select.Content>
                  <Select.Item value="all" label="All statuses">All statuses</Select.Item>
                  <Select.Item value="DRAFT" label="Draft">Draft</Select.Item>
                  <Select.Item value="APPROVED" label="Approved">Approved</Select.Item>
                </Select.Content>
              </Select.Root>
            </Field.Field>
            <Button variant="outline"
              class="min-h-11"
              type="button"
              aria-label={`Sort by status ${statusAscending ? "ascending" : "descending"}`}
              onclick={() => (statusAscending = !statusAscending)}
            >
              Status: {statusAscending ? "Asc" : "Desc"}
            </Button>
          </div>
        </div>

        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div class="overflow-x-auto rounded-xl border border-border" role="region" aria-label="Employee payroll runs" tabindex="0">
          <Table.Root class="min-w-[760px]">
            <Table.Caption class="sr-only">Employee payroll runs for {period.label}</Table.Caption>
            <Table.Header>
              <Table.Row>
                <Table.Head scope="col">Employee</Table.Head>
                <Table.Head scope="col">Type</Table.Head>
                <Table.Head scope="col">DTR</Table.Head>
                <Table.Head scope="col">Tasks</Table.Head>
                <Table.Head scope="col">Run status</Table.Head>
                <Table.Head scope="col" class="text-right">Draft net</Table.Head>
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {#each visibleRuns as run (run.id)}
                <Table.Row class={selectedRunId === run.id ? "active" : undefined}>
                  <Table.Head scope="row">
                    <Button
                      variant="link"
                      size="sm"
                      class="h-auto p-0 font-semibold"
                      type="button"
                      aria-haspopup="dialog"
                      aria-controls="employee-payroll-dialog"
                      onclick={() => void openRun(run.id)}
                    >
                      {run.employee_name}
                    </Button>
                  </Table.Head>
                  <Table.Cell>{payTypeLabel(run)}</Table.Cell>
                  <Table.Cell>{run.dtr_status}</Table.Cell>
                  <Table.Cell>{run.tasks_pending_count} pending</Table.Cell>
                  <Table.Cell><Badge variant="muted">{run.status}</Badge></Table.Cell>
                  <Table.Cell class="text-right tabular-nums">{formatCurrency(run.draft_net)}</Table.Cell>
                </Table.Row>
              {:else}
                <Table.Row><Table.Cell colspan={6} class="py-10 text-center"><DataTableEmptyState title="No employee runs yet" description="Lock this period to prepare eligible payroll." /></Table.Cell></Table.Row>
              {/each}
            </Table.Body>
          </Table.Root>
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
            <header class="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-border bg-card p-4 sm:p-6">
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
                <Badge variant="muted" class="mt-1">Net {formatCurrency(finalPay.net_pay)}</Badge>
              {/if}
              <Button variant="ghost" size="sm"
                class="min-h-11"
                type="button"
                aria-label="Close employee payroll detail"
                onclick={() => (detailOpen = false)}
              >
                Close
              </Button>
            </header>

            <div class="space-y-4 p-4 sm:p-6">
              {#if detailLoading}
                <Skeleton class="h-64 w-full" aria-hidden="true"></Skeleton>
              {:else if error}
                <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
                  <span>{error}</span>
                  <Button variant="outline" class="min-h-11" type="button" onclick={() => void openRun(selectedRunId)}>
                    Try again
                  </Button>
                </Alert.Root>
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
                <div class="grid gap-3 rounded-xl border border-border bg-muted p-4 sm:grid-cols-3">
                  <div>
                    <span class="block text-sm text-foreground/70">Semi-monthly base pay</span>
                    <strong class="text-lg tabular-nums">{formatCurrency(basePay)}</strong>
                  </div>
                  <div>
                    <span class="block text-sm text-foreground/70">Attendance deductions</span>
                    <strong class="text-lg tabular-nums">−{formatCurrency(attendanceDeductions)}</strong>
                  </div>
                  <div>
                    <span class="block text-sm text-foreground/70">Base pay after DTR</span>
                    <strong class="text-lg tabular-nums">{formatCurrency(Number(basePay) - attendanceDeductions)}</strong>
                  </div>
                </div>
                <p class="text-sm text-foreground/70">Potential overtime is unpaid unless HR explicitly approves it.</p>
                <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                <div class="overflow-x-auto rounded-xl border border-border" role="region" aria-label="Daily attendance detail" tabindex="0">
                  <Table.Root class="[&_th]:px-2 [&_th]:py-1.5 [&_td]:px-2 [&_td]:py-1.5 min-w-[980px]">
                    <Table.Caption class="sr-only">Daily attendance detail for {detail.employee.full_name}</Table.Caption>
                    <Table.Header><Table.Row><Table.Head scope="col">Date</Table.Head><Table.Head scope="col">In</Table.Head><Table.Head scope="col">Out</Table.Head><Table.Head scope="col">Worked</Table.Head><Table.Head scope="col">Late</Table.Head><Table.Head scope="col">Undertime</Table.Head><Table.Head scope="col">Potential OT</Table.Head><Table.Head scope="col">Flags</Table.Head><Table.Head scope="col">Action</Table.Head></Table.Row></Table.Header>
                    <Table.Body>
                      {#each dtrRows as row (row.work_date)}
                        <Table.Row>
                          <Table.Head scope="row">{row.work_date}</Table.Head>
                          <Table.Cell>{formatPunch(row.punch_in)}</Table.Cell>
                          <Table.Cell>{formatPunch(row.punch_out)}</Table.Cell>
                          <Table.Cell>{formatMinutes(row.worked_minutes)}</Table.Cell>
                          <Table.Cell>{formatMinutes(row.late_minutes)}</Table.Cell>
                          <Table.Cell>{formatMinutes(row.undertime_minutes)}</Table.Cell>
                          <Table.Cell>{formatMinutes(row.potential_overtime_minutes)}</Table.Cell>
                          <Table.Cell>{[...(row.absent ? ["Absent"] : []), ...row.anomalies].join(", ") || "—"}</Table.Cell>
                          <Table.Cell>
                            {#if canManage && period.status === "IN_REVIEW" && detail.run.dtr_status !== "APPROVED"}
                              <Button variant="ghost" size="sm" class="min-h-11" type="button" onclick={() => {
                                adjustmentDate = row.work_date;
                                document.querySelector<HTMLInputElement>("#dtr-adjustment-form input[type='date']")?.focus();
                              }}>Adjust</Button>
                            {:else}
                              —
                            {/if}
                          </Table.Cell>
                        </Table.Row>
                      {:else}
                        <Table.Row><Table.Cell colspan={9} class="py-6 text-center"><DataTableEmptyState title="No punch records or working days" /></Table.Cell></Table.Row>
                      {/each}
                    </Table.Body>
                  </Table.Root>
                </div>
                {#if dtrAnomalies.length > 0}
                  <Alert.Root variant="warning" role="status">
                    <span>{dtrAnomalies.length} open punch anomaly{dtrAnomalies.length === 1 ? "" : "ies"} need acknowledgement.</span>
                  </Alert.Root>
                {/if}
                {#if canManage && period.status === "IN_REVIEW" && detail.run.dtr_status !== "APPROVED"}
                  <form id="dtr-adjustment-form" class="space-y-3 rounded-xl border border-border p-4" aria-labelledby="dtr-adjustment-heading" onsubmit={submitAdjustment}>
                    <h3 id="dtr-adjustment-heading" class="font-semibold">Add DTR adjustment</h3>
                    <div class="grid gap-3 sm:grid-cols-2">
                      <Field.Field><Field.Label for="work-date">Work date</Field.Label><DatePicker id="work-date" label="Work date" bind:value={adjustmentDate} /></Field.Field>
                      <Field.Field><Field.Label for="adjustment">Adjustment</Field.Label><Select.Root type="single" bind:value={adjustmentType} items={[{ value: "add_minutes", label: "Add minutes" }, { value: "deduct_minutes", label: "Deduct minutes" }, { value: "mark_present", label: "Mark present" }, { value: "mark_absent", label: "Mark absent" }, { value: "approve_overtime", label: "Approve overtime" }]}><Select.Trigger size="sm" id="adjustment" class="w-full min-w-0"><Select.Value /></Select.Trigger><Select.Content><Select.Item value="add_minutes" label="Add minutes">Add minutes</Select.Item><Select.Item value="deduct_minutes" label="Deduct minutes">Deduct minutes</Select.Item><Select.Item value="mark_present" label="Mark present">Mark present</Select.Item><Select.Item value="mark_absent" label="Mark absent">Mark absent</Select.Item><Select.Item value="approve_overtime" label="Approve overtime">Approve overtime</Select.Item></Select.Content></Select.Root></Field.Field>
                      {#if !["mark_present", "mark_absent"].includes(adjustmentType)}
                        <Field.Field><Field.Label for="minutes">Minutes</Field.Label><Input id="minutes" type="number" min="1" max="1440" bind:value={adjustmentMinutes} required /></Field.Field>
                      {/if}
                      <Field.Field class="sm:col-span-2"><Field.Label for="reason">Reason</Field.Label><Textarea id="reason" class="min-h-20" bind:value={adjustmentReason} minlength={3} maxlength={1000} required></Textarea></Field.Field>
                    </div>
                    <Button variant="outline" class="min-h-11" type="submit" disabled={saving}>Save adjustment</Button>
                  </form>
                  <label class="flex items-start gap-3 text-sm">
                    <Checkbox class="mt-0.5" bind:checked={acknowledgeAnomalies} aria-label="Acknowledge open punch anomalies" />
                    <span>I reviewed and acknowledge the listed open-punch anomalies.</span>
                  </label>
                  {#if dtrAnomalies.length > 0}
                    <Field.Field>
                      <Field.Label for="acknowledgement-reason">Acknowledgement reason</Field.Label>
                      
                      <Textarea id="acknowledgement-reason" bind:value={acknowledgementReason} minlength={3} maxlength={1000} required></Textarea>
                    </Field.Field>
                  {/if}
                  <Button class="min-h-11" type="button" onclick={approveDtr} disabled={saving || (dtrAnomalies.length > 0 && (!acknowledgeAnomalies || acknowledgementReason.trim().length < 3))}>
                    Approve DTR
                  </Button>
                {/if}
              </Tabs.Content>
            {/if}

            <Tabs.Content id="employee-tasks-panel" aria-labelledby="employee-tasks-tab" tabindex={0} value="tasks" class="space-y-4 pt-4">
              <form class="space-y-4" aria-label="Save task inclusion choices" onsubmit={saveTaskSelection}>
                <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
                <div class="overflow-x-auto rounded-xl border border-border" role="region" aria-label="Eligible approved tasks" tabindex="0">
                  <Table.Root class="min-w-[620px]">
                    <Table.Caption class="sr-only">Locked approved tasks for {detail.employee.full_name}</Table.Caption>
                    <Table.Header><Table.Row><Table.Head scope="col">Include</Table.Head><Table.Head scope="col">Task</Table.Head><Table.Head scope="col">Project</Table.Head><Table.Head scope="col">Approved by / date</Table.Head><Table.Head scope="col" class="text-right">Amount</Table.Head></Table.Row></Table.Header>
                    <Table.Body>
                    {#each tasks as task (task.task_id)}
                      <Table.Row>
                        <Table.Cell>
                          {#if task.carried_over}
                            <Badge variant="muted">Carried over</Badge>
                          {:else}
                            <div class="flex flex-col gap-1">
                              <label class="inline-flex min-h-11 min-w-11 items-center gap-2">
                                <Checkbox bind:checked={task.included} disabled={!(canManage || task.reviewable) || period.status !== "IN_REVIEW" || detail.run.status === "APPROVED"} aria-label={`${task.included ? "Exclude" : "Include"} ${task.task_name ?? "task"}`} />
                                <span>{task.included ? "Include" : "Exclude"}</span>
                              </label>
                              <Badge variant="muted">{task.included_at ? "Reviewed" : "Needs decision"}</Badge>
                            </div>
                          {/if}
                        </Table.Cell>
                          <Table.Head scope="row">{task.task_name}</Table.Head>
                          <Table.Cell>{task.project_name ?? "—"}</Table.Cell>
                          <Table.Cell>{task.approved_by ?? "—"}<br /><span class="text-sm text-foreground/70">{task.approved_at ? new Date(task.approved_at).toLocaleDateString() : "—"}</span></Table.Cell>
                          <Table.Cell class="text-right tabular-nums">{formatCurrency(task.amount)}</Table.Cell>
                        </Table.Row>
                      {:else}
                        <Table.Row><Table.Cell colspan={5} class="py-6 text-center"><DataTableEmptyState title="No eligible approved tasks were locked into this run" /></Table.Cell></Table.Row>
                      {/each}
                    </Table.Body>
                    <Table.Footer><Table.Row><Table.Head colspan={4}>Included task total</Table.Head><Table.Cell class="text-right tabular-nums">{formatCurrency(includedTaskTotal)}</Table.Cell></Table.Row></Table.Footer>
                  </Table.Root>
                </div>
                {#if (canManage || isSupervisor) && canEditTasks && period.status === "IN_REVIEW" && detail.run.status !== "APPROVED"}
                  <Field.Field><Field.Label for="reason-for-these-inclusion-and-exclusion-decisions">Reason for these inclusion and exclusion decisions</Field.Label><Textarea id="reason-for-these-inclusion-and-exclusion-decisions" bind:value={taskReason} minlength={3} maxlength={1000} required></Textarea></Field.Field>
                  <Button variant="outline" class="min-h-11" type="submit" disabled={saving || taskReason.trim().length < 3}>Save task choices</Button>
                {/if}
              </form>
              {#if canManage && detail.run.status === "APPROVED" && tasks.some((task) => !task.included && !task.carried_over)}
                <form class="space-y-3 rounded-xl border border-border p-4">
                  <Field.Field>
                    <Field.Label for="reason-for-task-carry-over">Reason for task carry-over</Field.Label>
                    
                    <Textarea id="reason-for-task-carry-over" bind:value={carryOverReason} minlength={3} maxlength={1000} required></Textarea>
                  </Field.Field>
                  {#each tasks.filter((task) => !task.included && !task.carried_over) as task (task.task_id)}
                    <Button variant="outline" size="sm" class="min-h-11" type="button" onclick={() => void carryOver(task.task_id)} disabled={saving || carryOverReason.trim().length < 3}>
                      Carry over {task.task_name}
                    </Button>
                  {/each}
                </form>
              {/if}
            </Tabs.Content>

            <Tabs.Content id="employee-final-panel" aria-labelledby="employee-final-tab" tabindex={0} value="final" class="space-y-4 pt-4">
              {#if detail.employee.is_monthly}
                <p class="rounded-xl bg-muted p-3 text-sm">
                  Base pay {formatCurrency(basePay)} minus attendance deductions
                  {formatCurrency(attendanceDeductions)} equals
                  {formatCurrency(Number(basePay) - attendanceDeductions)} before tasks and overrides.
                </p>
              {/if}
              <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
              <div class="overflow-x-auto rounded-xl border border-border" role="region" aria-label="Final pay lines" tabindex="0">
                <Table.Root>
                  <Table.Caption class="sr-only">Final pay calculation for {detail.employee.full_name}</Table.Caption>
                  <Table.Header><Table.Row><Table.Head scope="col">Line</Table.Head><Table.Head scope="col">Type</Table.Head><Table.Head scope="col" class="text-right">Amount</Table.Head></Table.Row></Table.Header>
                  <Table.Body>
                    {#each finalPay?.lines ?? [] as line (line.id)}
                      <Table.Row><Table.Head scope="row">{line.description}{#if line.override_reason}<span class="block text-sm font-normal text-foreground/70">{line.override_reason}</span>{/if}</Table.Head><Table.Cell>{line.line_type} · {line.source}</Table.Cell><Table.Cell class="text-right tabular-nums">{formatCurrency(line.amount)}</Table.Cell></Table.Row>
                    {:else}
                      <Table.Row><Table.Cell colspan={3} class="py-6 text-center"><DataTableEmptyState title="No pay lines are ready yet" /></Table.Cell></Table.Row>
                    {/each}
                  </Table.Body>
                  <Table.Footer>
                    <Table.Row><Table.Head colspan={2}>Gross pay after attendance deductions</Table.Head><Table.Cell class="text-right tabular-nums">{formatCurrency(finalPay?.gross_pay)}</Table.Cell></Table.Row>
                    <Table.Row><Table.Head colspan={2}>Other deductions</Table.Head><Table.Cell class="text-right tabular-nums">{formatCurrency(Number(finalPay?.gross_pay ?? 0) - Number(finalPay?.net_pay ?? 0))}</Table.Cell></Table.Row>
                    <Table.Row><Table.Head colspan={2}>Net pay</Table.Head><Table.Cell class="text-right font-bold tabular-nums">{formatCurrency(finalPay?.net_pay)}</Table.Cell></Table.Row>
                  </Table.Footer>
                </Table.Root>
              </div>
              {#if canManage && period.status === "IN_REVIEW" && detail.run.status !== "APPROVED"}
                {#if tasks.some((task) => !task.included_at && !task.carried_over)}
                  <p class="rounded-xl bg-warning/10 p-3 text-sm">Review every eligible task and save an inclusion or exclusion reason before approving this payslip.</p>
                {/if}
                <form class="space-y-3 rounded-xl border border-border p-4" aria-labelledby="override-heading" onsubmit={addOverride}>
                  <h3 id="override-heading" class="font-semibold">Add pay override</h3>
                  <div class="grid gap-3 sm:grid-cols-2">
                    <Field.Field><Field.Label for="line-type">Line type</Field.Label><Select.Root type="single" value={overrideType} onValueChange={(v) => (overrideType = v as "earning" | "deduction")} items={[{ value: "earning", label: "Earning" }, { value: "deduction", label: "Deduction" }]}><Select.Trigger size="sm" id="line-type" class="w-full min-w-0"><Select.Value /></Select.Trigger><Select.Content><Select.Item value="earning" label="Earning">Earning</Select.Item><Select.Item value="deduction" label="Deduction">Deduction</Select.Item></Select.Content></Select.Root></Field.Field>
                    <Field.Field><Field.Label for="amount">Amount</Field.Label><Input id="amount" type="number" min="0.01" step="0.01" bind:value={overrideAmount} required /></Field.Field>
                    <Field.Field class="sm:col-span-2"><Field.Label for="description">Description</Field.Label><Input id="description" bind:value={overrideDescription} required maxlength={500} /></Field.Field>
                    <Field.Field class="sm:col-span-2"><Field.Label for="reason-2">Reason</Field.Label><Textarea id="reason-2" class="min-h-20" bind:value={overrideReason} minlength={3} maxlength={1000} required></Textarea></Field.Field>
                  </div>
                  <Button variant="outline" class="min-h-11" type="submit" disabled={saving}>Add override</Button>
                </form>
                <Button
                  class="min-h-11"
                  type="button"
                  onclick={approvePayslip}
                  disabled={saving || (detail.employee.is_monthly && detail.run.dtr_status !== "APPROVED") || tasks.some((task) => !task.included_at && !task.carried_over)}
                >
                  Approve payslip
                </Button>
              {:else if finalPay?.payslip}
                <section class="rounded-xl border border-border p-4" aria-labelledby="snapshot-heading">
                  <h3 id="snapshot-heading" class="font-semibold">Approved payslip snapshot</h3>
                  <p class="mt-1 text-sm text-foreground/70">Snapshot {finalPay.payslip.id} is read-only and does not change when employee rates are updated.</p>
                  <details class="mt-3">
                    <summary class="cursor-pointer font-medium">View calculation snapshot</summary>
                    <pre class="mt-3 max-h-80 overflow-auto rounded-xl bg-muted p-3 text-sm">{JSON.stringify(finalPay.payslip.snapshot, null, 2)}</pre>
                  </details>
                </section>
              {/if}
            </Tabs.Content>
          </Tabs.Root>
              {:else}
                <p class="py-10 text-center text-foreground/70">Employee payroll detail is unavailable.</p>
              {/if}
            </div>
          </section>
        </Dialog.Content>
      </Dialog.Root>
    </section>
  {/if}
</div>

