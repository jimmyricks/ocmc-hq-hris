<script lang="ts">
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { toast } from "$lib/notifications";
  import { attendanceApi } from "$lib/attendance/api";
  import {
    formatAttendanceDate,
    formatAttendanceDateTime,
    formatAttendanceHours,
  } from "$lib/attendance/format";
  import type {
    AttendanceCorrectionRequest,
    AttendanceEmployeeGroup,
    AttendancePeriodApprovalRow,
    AttendanceRecord,
  } from "$lib/attendance/types";
  import { getToken } from "$lib/auth";
  import Pagination from "$lib/components/pagination.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { payrollApi } from "$lib/payroll/api.js";
import type { PayrollPeriod } from "$lib/payroll/types.js";
import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
import CheckIcon from "@lucide/svelte/icons/check";

  const pageSizeOptions = [25, 50, 100];
  let periods = $state<PayrollPeriod[]>([]);
  let selectedPeriodId = $state("");
  let periodsLoading = $state(true);
  let periodsError = $state("");
  let employees = $state<AttendanceEmployeeGroup[]>([]);
  let employeePage = $state(1);
  let employeePageSize = $state(25);
  let employeeTotal = $state(0);
  let employeesLoading = $state(false);
  let employeesError = $state("");
  let corrections = $state<AttendanceCorrectionRequest[]>([]);
  let correctionsLoading = $state(true);
  let correctionsError = $state("");
  let correctionReviewError = $state("");
  let savingCorrectionId = $state("");
  let groupRequestId = 0;
  let reviewOpen = $state(false);
  let selectedEmployee = $state<AttendanceEmployeeGroup | null>(null);
  let reviewRecords = $state<AttendanceRecord[]>([]);
  let adjustments = $state<Record<string, AttendancePeriodApprovalRow>>({});
  let recordsLoading = $state(false);
  let recordsError = $state("");
  let approvalError = $state("");
  let approving = $state(false);
  let modalRequestId = 0;

  const selectedPeriod = $derived(
    periods.find((period) => period.id === selectedPeriodId) ?? null,
  );
  const pendingDtrCount = $derived(
    reviewRecords.filter(
      (record) => record.kind === "regular" && record.status === "pending",
    ).length,
  );
  const pendingCorrectionCount = $derived(
    reviewRecords.filter(
      (record) => record.kind === "regular" && Boolean(record.pending_correction),
    ).length,
  );
  const actionableCount = $derived(
    reviewRecords.filter((record) =>
      record.kind === "regular" &&
        (record.status === "pending" || Boolean(record.pending_correction)),
    ).length,
  );

  function formatPeriodDate(value: string) {
    const [year, month, day] = value.slice(0, 10).split("-").map(Number);
    if (!year || !month || !day) return value.slice(0, 10);
    return new Intl.DateTimeFormat("en-PH", {
      dateStyle: "medium",
      timeZone: "UTC",
    }).format(new Date(Date.UTC(year, month - 1, day, 12)));
  }

  function periodOptionLabel(period: PayrollPeriod) {
    const label = period.label || `${formatPeriodDate(period.start_date)} – ${formatPeriodDate(period.end_date)}`;
    return `${label} · ${period.status}`;
  }

  function toDateTimeLocal(value: string) {
    return value.slice(0, 19);
  }

  async function setPeriodInUrl(periodId: string) {
    const query = new URLSearchParams({ payroll_period_id: periodId });
    await goto(`/hr/attendance?${query}`, {
      replaceState: true,
      keepFocus: true,
      noScroll: true,
    });
  }

  async function loadEmployees(targetPage = 1, periodId = selectedPeriodId) {
    const requestId = ++groupRequestId;
    if (!periodId) {
      employees = [];
      employeeTotal = 0;
      return;
    }
    employeesLoading = true;
    employeesError = "";
    try {
      let result = await attendanceApi.getPeriodEmployees(
        periodId,
        targetPage,
        employeePageSize,
      );
      const lastPage = Math.max(1, Math.ceil(result.total / employeePageSize));
      if (targetPage > lastPage) {
        result = await attendanceApi.getPeriodEmployees(
          periodId,
          lastPage,
          employeePageSize,
        );
      }
      if (requestId !== groupRequestId) return;
      employees = result.items;
      employeeTotal = result.total;
      employeePage = result.page;
    } catch (error) {
      if (requestId !== groupRequestId) return;
      employeesError =
        error instanceof Error ? error.message : "Attendance review could not load.";
    } finally {
      if (requestId === groupRequestId) employeesLoading = false;
    }
  }

  async function loadPeriods() {
    periodsLoading = true;
    periodsError = "";
    try {
      const result = await payrollApi.getPeriods();
      periods = result;
      const requestedId = new URLSearchParams(window.location.search).get(
        "payroll_period_id",
      );
      selectedPeriodId = result.some((period) => period.id === requestedId)
        ? requestedId ?? ""
        : result.find((period) => period.status === "open")?.id ?? result[0]?.id ?? "";
      if (!selectedPeriodId) return;
      if (requestedId !== selectedPeriodId) await setPeriodInUrl(selectedPeriodId);
      await loadEmployees(1, selectedPeriodId);
    } catch (error) {
      periodsError =
        error instanceof Error ? error.message : "Payroll periods could not load.";
    } finally {
      periodsLoading = false;
    }
  }

  async function loadCorrections() {
    correctionsLoading = true;
    correctionsError = "";
    try {
      corrections = await attendanceApi.getPendingCorrections();
    } catch (error) {
      correctionsError =
        error instanceof Error
          ? error.message
          : "Pending correction requests could not load.";
    } finally {
      correctionsLoading = false;
    }
  }

  async function decideCorrection(
    correction: AttendanceCorrectionRequest,
    decision: "approved" | "rejected",
  ) {
    savingCorrectionId = correction.id;
    correctionReviewError = "";
    try {
      await attendanceApi.reviewCorrection(correction.id, decision);
      toast.success(`Correction ${decision}.`);
      await Promise.all([
        loadCorrections(),
        selectedPeriodId
          ? loadEmployees(employeePage, selectedPeriodId)
          : Promise.resolve(),
      ]);
    } catch (error) {
      correctionReviewError =
        error instanceof Error
          ? error.message
          : "The correction decision could not be saved.";
      await loadCorrections();
    } finally {
      savingCorrectionId = "";
    }
  }

  async function handlePeriodChange(periodId: string) {
    selectedPeriodId = periodId;
    employeePage = 1;
    await setPeriodInUrl(periodId);
    await loadEmployees(1, periodId);
  }

  async function openEmployeeReview(employee: AttendanceEmployeeGroup) {
    selectedEmployee = employee;
    reviewOpen = true;
    recordsLoading = true;
    recordsError = "";
    approvalError = "";
    reviewRecords = [];
    adjustments = {};
    const requestId = ++modalRequestId;
    try {
      const rows = await attendanceApi.getEmployeePeriodRecords(
        selectedPeriodId,
        employee.user_id,
      );
      if (requestId !== modalRequestId) return;
      reviewRecords = rows;
      const nextAdjustments: Record<string, AttendancePeriodApprovalRow> = {};
      for (const row of rows) {
        const correction = row.pending_correction;
        if (row.kind !== "regular") continue;
        if (row.status !== "pending" && !correction) continue;
        nextAdjustments[row.id] = {
          record_id: row.id,
          started_at: toDateTimeLocal(correction?.started_at ?? row.started_at),
          ended_at: toDateTimeLocal(correction?.ended_at ?? row.ended_at ?? ""),
        };
      }
      adjustments = nextAdjustments;
    } catch (error) {
      if (requestId !== modalRequestId) return;
      recordsError =
        error instanceof Error ? error.message : "This employee's DTRs could not load.";
    } finally {
      if (requestId === modalRequestId) recordsLoading = false;
    }
  }

  async function approveReview(event: SubmitEvent) {
    event.preventDefault();
    if (!selectedEmployee || !selectedPeriodId || approving) return;
    const rows = reviewRecords
      .filter(
        (record) =>
          record.kind === "regular" &&
          (record.status === "pending" || Boolean(record.pending_correction)),
      )
      .map((record) => adjustments[record.id]);
    if (rows.some((row) => !row?.started_at || !row?.ended_at)) {
      approvalError = "Enter both time-in and time-out for every row being reviewed.";
      return;
    }
    approving = true;
    approvalError = "";
    try {
      const result = await attendanceApi.approveEmployeePeriod(
        selectedPeriodId,
        selectedEmployee.user_id,
        rows,
      );
      const acceptedCorrections = result.approved_correction_count;
      toast.success(
        acceptedCorrections
          ? `${result.approved_dtr_count} DTRs approved; ${acceptedCorrections} correction requests accepted.`
          : `${result.approved_dtr_count} DTRs approved.`,
      );
      reviewOpen = false;
      selectedEmployee = null;
      await Promise.all([
        loadEmployees(employeePage, selectedPeriodId),
        loadCorrections(),
      ]);
    } catch (error) {
      approvalError =
        error instanceof Error ? error.message : "The employee-period review could not be saved.";
    } finally {
      approving = false;
    }
  }

  onMount(() => {
    if (!getToken()) {
      void goto("/login");
      return;
    }
    void loadPeriods();
    void loadCorrections();
  });
</script>

<svelte:head>
  <title>Attendance Review | OC HQ</title>
</svelte:head>

<div class="space-y-6">
  <header class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
    <div>
      <h1 class="text-2xl font-semibold tracking-tight">Attendance Review</h1>
      <p class="mt-1 max-w-2xl text-base-content/70">
        Review each employee’s DTRs together for a payroll period.
      </p>
    </div>
    {#if periods.length > 0}
      <label class="form-control w-full sm:max-w-sm">
        <span class="label-text mb-1 font-medium">Payroll period</span>
        <select
          class="select select-bordered w-full"
          value={selectedPeriodId}
          onchange={(event) => void handlePeriodChange(event.currentTarget.value)}
          disabled={periodsLoading}
        >
          {#each periods as period (period.id)}
            <option value={period.id}>{periodOptionLabel(period)}</option>
          {/each}
        </select>
      </label>
    {/if}
  </header>

  {#if periodsError}
    <div class="flex flex-wrap items-center justify-between gap-3 rounded-box border border-error/20 bg-error/5 px-4 py-3 text-error" role="alert">
      <p>{periodsError}</p>
      <button type="button" class="btn btn-ghost btn-sm" onclick={() => void loadPeriods()}>Try Again</button>
    </div>
  {:else if periodsLoading}
    <div class="grid gap-3" aria-label="Loading payroll periods">
      <Skeleton class="h-12 w-full" />
      <Skeleton class="h-28 w-full" />
    </div>
  {:else if periods.length === 0}
    <section class="rounded-box border border-base-300 bg-base-100 p-5">
      <h2 class="text-lg font-semibold">No payroll periods yet</h2>
      <p class="mt-1 text-base-content/70">Create a payroll period first, then review its attendance from Payroll.</p>
      <a class="btn btn-primary btn-sm mt-4" href="/payroll">Open Payroll</a>
    </section>
  {:else}
    {#if selectedPeriod}
      <section class="flex flex-wrap items-center gap-3 rounded-box border border-base-300 bg-base-100 px-4 py-3" aria-label="Selected payroll period">
        <CalendarDaysIcon class="size-5 text-primary" aria-hidden="true" />
        <div>
          <p class="font-semibold">{selectedPeriod.label || "Payroll period"}</p>
          <p class="text-sm text-base-content/70">
            {formatPeriodDate(selectedPeriod.start_date)} – {formatPeriodDate(selectedPeriod.end_date)}
            <span class="mx-1" aria-hidden="true">·</span>{selectedPeriod.status}
          </p>
        </div>
      </section>
    {/if}

    <section class="space-y-4" aria-label="Attendance review queue" aria-busy={employeesLoading}>
      <div class="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 class="text-xl font-semibold">Employees to review</h2>
          <p class="mt-1 text-base-content/70">
            {employeeTotal} employee{employeeTotal === 1 ? "" : "s"} have pending DTRs or correction requests.
          </p>
        </div>
      </div>

      {#if employeesError}
        <div class="flex flex-wrap items-center justify-between gap-3 rounded-box border border-error/20 bg-error/5 px-4 py-3 text-error" role="alert">
          <p>{employeesError}</p>
          <button type="button" class="btn btn-ghost btn-sm" onclick={() => void loadEmployees(employeePage)}>Try Again</button>
        </div>
      {:else if employeesLoading}
        <ul class="grid gap-3 md:grid-cols-2" aria-label="Loading attendance review groups">
          {#each Array.from({ length: 4 }) as _, index (index)}
            <li><Skeleton class="h-28 w-full" /></li>
          {/each}
        </ul>
      {:else if employees.length === 0}
        <div class="rounded-box border border-base-300 bg-base-100 px-5 py-8 text-center">
          <CheckIcon class="mx-auto size-8 text-success" aria-hidden="true" />
          <h3 class="mt-3 text-lg font-semibold">All caught up</h3>
          <p class="mt-1 text-base-content/70">No pending DTRs or correction requests in this payroll period.</p>
        </div>
      {:else}
        <ul class="grid gap-3 md:grid-cols-2">
          {#each employees as employee (employee.user_id)}
            <li>
              <article
                data-user-id={employee.user_id}
                class="flex h-full flex-col justify-between gap-4 rounded-box border border-base-300 bg-base-100 p-4 sm:flex-row sm:items-center"
              >
                <div class="min-w-0">
                  <h3 class="truncate text-lg font-semibold">{employee.employee_name}</h3>
                  <p class="mt-1 text-sm text-base-content/70">
                    {employee.record_count} DTR{employee.record_count === 1 ? "" : "s"} in period
                    <span class="mx-1" aria-hidden="true">·</span>
                    {employee.pending_count} pending
                    {#if employee.correction_count > 0}
                      <span class="mx-1" aria-hidden="true">·</span>
                      {employee.correction_count} correction{employee.correction_count === 1 ? "" : "s"}
                    {/if}
                  </p>
                </div>
                <button
                  type="button"
                  class="btn btn-primary min-h-11 shrink-0"
                  aria-label={`Review DTRs for ${employee.employee_name}`}
                  onclick={() => void openEmployeeReview(employee)}
                >
                  Review DTRs
                </button>
              </article>
            </li>
          {/each}
        </ul>
        {#if employeeTotal > employeePageSize}
          <Pagination
            page={employeePage}
            pageSize={employeePageSize}
            total={employeeTotal}
            loading={employeesLoading}
            {pageSizeOptions}
            onchange={(nextPage) => void loadEmployees(nextPage)}
            onpagesizechange={(size) => {
              employeePageSize = size;
              void loadEmployees(1);
            }}
          />
        {/if}
      {/if}
    </section>
  {/if}

  <section
    class="space-y-4"
    aria-label="Standalone correction queue"
    aria-busy={correctionsLoading}
  >
    <header>
      <h2 class="text-xl font-semibold">Individual correction requests</h2>
      <p class="mt-1 max-w-3xl text-base-content/70">
        This separate queue supports per-request decisions. When the selected
        period covers a request, it also appears in that employee-period review
        and is accepted there as part of the batch.
      </p>
    </header>

    {#if correctionReviewError}
      <p
        class="rounded-box border border-error/20 bg-error/5 p-3 text-error"
        role="alert"
      >
        {correctionReviewError}
      </p>
    {/if}

    {#if correctionsError}
      <div
        class="flex flex-wrap items-center justify-between gap-3 rounded-box border border-error/20 bg-error/5 px-4 py-3 text-error"
        role="alert"
      >
        <p>{correctionsError}</p>
        <button
          type="button"
          class="btn btn-ghost btn-sm"
          onclick={() => void loadCorrections()}
        >
          Try Again
        </button>
      </div>
    {:else if correctionsLoading}
      <div class="grid gap-3 md:grid-cols-2" aria-label="Loading correction requests">
        {#each Array.from({ length: 2 }) as _, index (index)}
          <Skeleton class="h-36 w-full" />
        {/each}
      </div>
    {:else if corrections.length === 0}
      <p class="rounded-box border border-base-300 bg-base-100 p-4 text-base-content/70">
        No individual correction requests are waiting for review.
      </p>
    {:else}
      <ul class="grid gap-3 md:grid-cols-2">
        {#each corrections as correction (correction.id)}
          <li>
            <article
              class="flex h-full flex-col justify-between gap-4 rounded-box border border-base-300 bg-base-100 p-4"
            >
              <div>
                <h3 class="text-lg font-semibold">
                  {correction.employee_name ?? "Employee"}
                </h3>
                <p class="mt-1 text-sm text-base-content/70">
                  {formatAttendanceDate(correction.work_date)}
                  <span class="mx-1" aria-hidden="true">·</span>
                  {correction.timezone}
                </p>
                <p class="mt-3">{correction.reason}</p>
                <p class="mt-1 text-sm text-base-content/70">
                  Proposed {formatAttendanceDateTime(correction.started_at)} –
                  {formatAttendanceDateTime(correction.ended_at)}
                </p>
              </div>
              <div class="flex flex-wrap gap-2">
                <button
                  type="button"
                  class="btn btn-success min-h-11"
                  disabled={Boolean(savingCorrectionId)}
                  onclick={() => void decideCorrection(correction, "approved")}
                >
                  {savingCorrectionId === correction.id
                    ? "Saving…"
                    : "Approve correction"}
                </button>
                <button
                  type="button"
                  class="btn btn-outline btn-error min-h-11"
                  disabled={Boolean(savingCorrectionId)}
                  onclick={() => void decideCorrection(correction, "rejected")}
                >
                  Reject correction
                </button>
              </div>
            </article>
          </li>
        {/each}
      </ul>
    {/if}
  </section>
</div>

<Dialog.Root bind:open={reviewOpen}>
  <Dialog.Content
    class="flex max-h-[92dvh] max-w-6xl flex-col overflow-hidden"
    aria-labelledby="employee-dtr-title"
    aria-describedby="employee-dtr-description"
  >
    <Dialog.Header class="shrink-0">
      <h1 id="employee-dtr-title" class="text-xl font-semibold">
        {selectedEmployee?.employee_name ?? "Employee DTRs"}
      </h1>
      <Dialog.Description id="employee-dtr-description">
        {selectedPeriod
          ? `${selectedPeriod.label || "Payroll period"} · ${formatPeriodDate(selectedPeriod.start_date)} – ${formatPeriodDate(selectedPeriod.end_date)}`
          : "Payroll period attendance records"}
      </Dialog.Description>
      <p class="text-sm text-base-content/70">
        Pending DTRs will be approved together. Pending correction requests shown here will be accepted with the final times below.
      </p>
      {#if reviewRecords.length > 0}
        <p class="text-sm text-base-content/70">
          Times use {reviewRecords[0].timezone}.
        </p>
      {/if}
    </Dialog.Header>

    <form class="flex min-h-0 flex-1 flex-col gap-4" onsubmit={approveReview}>
      {#if recordsError}
        <div class="rounded-box border border-error/20 bg-error/5 p-3 text-error" role="alert">
          <p>{recordsError}</p>
          <button type="button" class="btn btn-ghost btn-sm mt-2" onclick={() => selectedEmployee && void openEmployeeReview(selectedEmployee)}>Try Again</button>
        </div>
      {:else if recordsLoading}
        <div class="grid gap-3" aria-label="Loading employee DTRs">
          {#each Array.from({ length: 4 }) as _, index (index)}
            <Skeleton class="h-12 w-full" />
          {/each}
        </div>
      {:else if approvalError}
        <p class="rounded-box border border-error/20 bg-error/5 p-3 text-error" role="alert">{approvalError}</p>
      {/if}

      {#if !recordsLoading && !recordsError}
        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div class="min-h-0 max-h-[58dvh] overflow-auto rounded-box border border-base-300" role="region" aria-label="Employee DTR table" tabindex="0">
          <table class="table attendance-review-table min-w-[980px]">
            <caption class="sr-only">All DTRs for {selectedEmployee?.employee_name ?? "this employee"} in the selected payroll period</caption>
            <thead class="bg-base-200">
              <tr>
                <th scope="col">Work date</th>
                <th scope="col">Type</th>
                <th scope="col">Status</th>
                <th scope="col">Correction request</th>
                <th scope="col">Time in</th>
                <th scope="col">Time out</th>
                <th scope="col">Credited</th>
              </tr>
            </thead>
            <tbody>
              {#each reviewRecords as record (record.id)}
                {@const correction = record.pending_correction}
                {@const canEdit = record.kind === "regular" && (record.status === "pending" || Boolean(correction))}
                {@const draft = adjustments[record.id]}
                <tr>
                  <th scope="row" class="whitespace-nowrap">{formatAttendanceDate(record.work_date)}</th>
                  <td class="capitalize">{record.kind}</td>
                  <td>
                    {#if correction}
                      <span class="badge badge-soft badge-warning">Correction requested</span>
                    {:else if record.status === "pending"}
                      <span class="badge badge-soft badge-warning">Pending</span>
                    {:else if record.status === "approved"}
                      <span class="badge badge-soft badge-success">Approved</span>
                    {:else if record.status === "rejected"}
                      <span class="badge badge-soft badge-error">Rejected</span>
                    {:else}
                      <span class="badge badge-soft badge-secondary">Open</span>
                    {/if}
                  </td>
                  <td class="max-w-64 whitespace-normal text-sm">
                    {#if correction}
                      <span>{correction.reason}</span>
                      <span class="mt-1 block text-base-content/60">
                        Proposed {formatAttendanceDateTime(correction.started_at)} – {formatAttendanceDateTime(correction.ended_at)}
                      </span>
                    {:else}
                      <span class="text-base-content/50">—</span>
                    {/if}
                  </td>
                  <td>
                    {#if canEdit && draft}
                      <input
                        class="input input-bordered min-h-11 w-56"
                        type="datetime-local"
                        step="1"
                        required
                        aria-label={`Time in for ${formatAttendanceDate(record.work_date)}`}
                        value={draft.started_at}
                        oninput={(event) => (adjustments[record.id].started_at = event.currentTarget.value)}
                      />
                    {:else}
                      <span class="whitespace-nowrap">{formatAttendanceDateTime(record.started_at)}</span>
                    {/if}
                  </td>
                  <td>
                    {#if canEdit && draft}
                      <input
                        class="input input-bordered min-h-11 w-56"
                        type="datetime-local"
                        step="1"
                        required
                        aria-label={`Time out for ${formatAttendanceDate(record.work_date)}`}
                        value={draft.ended_at}
                        oninput={(event) => (adjustments[record.id].ended_at = event.currentTarget.value)}
                      />
                    {:else}
                      <span class="whitespace-nowrap">{formatAttendanceDateTime(record.ended_at)}</span>
                    {/if}
                  </td>
                  <td class="whitespace-nowrap tabular-nums">
                    {formatAttendanceHours(record.hours)}
                  </td>
                </tr>
              {:else}
                <tr><td colspan="7" class="py-8 text-center text-base-content/70">No DTRs were found for this employee and period.</td></tr>
              {/each}
            </tbody>
          </table>
        </div>
      {/if}

      <Dialog.Footer class="shrink-0 border-t border-base-300 pt-4">
        <Dialog.Close class="btn btn-ghost min-h-11" disabled={approving}>Close</Dialog.Close>
        <button
          type="submit"
          class="btn btn-primary min-h-11"
          disabled={recordsLoading || Boolean(recordsError) || approving || actionableCount === 0}
        >
          {#if approving}
            Approving…
          {:else if pendingDtrCount && pendingCorrectionCount}
            Approve {pendingDtrCount} DTRs and accept {pendingCorrectionCount} corrections
          {:else if pendingDtrCount}
            Approve {pendingDtrCount} pending DTRs
          {:else if pendingCorrectionCount}
            Approve {pendingCorrectionCount} correction requests
          {:else}
            Nothing to approve
          {/if}
        </button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>

<style>
  :global(dialog.modal:modal) {
    overscroll-behavior: contain;
  }

  :global(dialog.modal::backdrop) {
    overflow: hidden;
    overscroll-behavior: contain;
  }

  .attendance-review-table thead {
    position: sticky;
    inset-block-start: 0;
    z-index: 1;
  }
</style>
