<script lang="ts">
  import { toast } from "$lib/notifications";
  import { payrollApi } from "$lib/payroll/api.js";
  import {
    formatAttendanceDate,
    formatAttendanceDateTime,
    formatAttendanceHours,
  } from "$lib/attendance/format";
  import type {
    PayrollAttendanceAdjustment,
    PayrollAttendanceEmployee,
    PayrollAttendanceRecord,
  } from "$lib/payroll/types.js";
  import Pagination from "$lib/components/pagination.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";

  import CheckIcon from "@lucide/svelte/icons/check";

  let {
    periodId,
    periodStatus,
    onPendingChange,
    onupdated,
  }: {
    periodId: string;
    periodStatus: string;
    onPendingChange?: (count: number | null) => void;
    onupdated?: () => void | Promise<void>;
  } = $props();

  const pageSize = 25;
  let employees = $state<PayrollAttendanceEmployee[]>([]);
  let total = $state(0);
  let page = $state(1);
  let loading = $state(true);
  let error = $state("");
  let selectedEmployee = $state<PayrollAttendanceEmployee | null>(null);
  let reviewOpen = $state(false);
  let records = $state<PayrollAttendanceRecord[]>([]);
  let drafts = $state<Record<string, PayrollAttendanceAdjustment>>({});
  let reason = $state("");
  let recordsLoading = $state(false);
  let recordsError = $state("");
  let saving = $state(false);
  let savingCorrectionId = $state("");
  let requestId = 0;
  let detailRequestId = 0;

  const canReview = $derived(periodStatus === "open");
  const actionableCount = $derived(
    records.filter(
      (record) =>
        record.kind === "regular" &&
        (record.status === "pending" || Boolean(record.pending_correction)),
    ).length,
  );

  $effect(() => {
    if (periodId) {
      onPendingChange?.(null);
      void loadEmployees(1, periodId);
    }
  });

  function toDateTimeLocal(value: string) {
    return value.slice(0, 19);
  }

  async function loadEmployees(targetPage = page, targetPeriodId = periodId) {
    const currentRequestId = ++requestId;
    loading = true;
    error = "";
    try {
      const result = await payrollApi.getPeriodAttendanceEmployees(
        targetPeriodId,
        targetPage,
        pageSize,
      );
      if (currentRequestId !== requestId) return;
      employees = result.items;
      total = result.total;
      page = result.page;
      onPendingChange?.(result.total);
    } catch (err) {
      if (currentRequestId !== requestId) return;
      error =
        err instanceof Error ? err.message : "DTR review could not load.";
    } finally {
      if (currentRequestId === requestId) loading = false;
    }
  }

  async function openReview(employee: PayrollAttendanceEmployee) {
    selectedEmployee = employee;
    reviewOpen = true;
    records = [];
    drafts = {};
    reason = "";
    recordsError = "";
    recordsLoading = true;
    const currentRequestId = ++detailRequestId;
    try {
      const result = await payrollApi.getEmployeePeriodAttendance(
        periodId,
        employee.user_id,
      );
      if (currentRequestId !== detailRequestId) return;
      records = result;
      drafts = Object.fromEntries(
        result
          .filter(
            (record) =>
              record.kind === "regular" &&
              (record.status === "pending" || record.pending_correction),
          )
          .map((record) => [
            record.id,
            {
              record_id: record.id,
              started_at: toDateTimeLocal(
                record.pending_correction?.started_at ?? record.started_at,
              ),
              ended_at: toDateTimeLocal(
                record.pending_correction?.ended_at ?? record.ended_at ?? "",
              ),
            },
          ]),
      );
    } catch (err) {
      if (currentRequestId !== detailRequestId) return;
      recordsError =
        err instanceof Error ? err.message : "This employee's DTRs could not load.";
    } finally {
      if (currentRequestId === detailRequestId) recordsLoading = false;
    }
  }

  function retryOpenReview() {
    const employee = selectedEmployee;
    if (employee) void openReview(employee);
  }

  async function approveDtr(event: SubmitEvent) {
    event.preventDefault();
    if (!selectedEmployee || !canReview || saving || !actionableCount) return;
    if (!reason.trim()) {
      toast.error("Add a reason for the DTR review.");
      return;
    }

    const adjustments: PayrollAttendanceAdjustment[] = records
      .filter(
        (record) =>
          record.kind === "regular" &&
          (record.status === "pending" || record.pending_correction),
      )
      .map((record) => drafts[record.id])
      .filter((adjustment): adjustment is PayrollAttendanceAdjustment =>
        Boolean(adjustment),
      );

    saving = true;
    try {
      const result = await payrollApi.approveEmployeePeriodAttendance(
        periodId,
        selectedEmployee.user_id,
        adjustments,
        reason.trim(),
      );
      toast.success(
        `${result.approved_dtr_count} DTRs approved${
          result.approved_correction_count
            ? `; ${result.approved_correction_count} corrections applied`
            : ""
        }.`,
      );
      reviewOpen = false;
      await Promise.all([loadEmployees(page), onupdated?.()]);
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "The DTR review could not be saved.",
      );
      await openReview(selectedEmployee);
    } finally {
      saving = false;
    }
  }

  async function decideCorrection(
    record: PayrollAttendanceRecord,
    decision: "approved" | "rejected",
  ) {
    const correction = record.pending_correction;
    if (!correction || !selectedEmployee || !canReview || savingCorrectionId)
      return;
    savingCorrectionId = correction.id;
    try {
      await payrollApi.reviewAttendanceCorrection(
        correction.id,
        decision,
        reason.trim() || undefined,
      );
      toast.success(`Attendance correction ${decision}.`);
      await Promise.all([
        openReview(selectedEmployee),
        loadEmployees(page),
        onupdated?.(),
      ]);
    } catch (err) {
      toast.error(
        err instanceof Error
          ? err.message
          : "The attendance correction could not be saved.",
      );
    } finally {
      savingCorrectionId = "";
    }
  }
</script>

<section class="space-y-4" aria-labelledby="payroll-dtr-heading" aria-busy={loading}>
  <div class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <h3 id="payroll-dtr-heading" class="text-lg font-semibold">DTR review</h3>
      <p class="mt-1 text-base-content/70">
        Review attendance for this pay period alongside employee task pay.
      </p>
    </div>
    <span class="badge badge-soft badge-secondary tabular-nums">
      {total} employee{total === 1 ? "" : "s"} with pending review
    </span>
  </div>

  {#if error}
    <div
      class="flex flex-wrap items-center justify-between gap-3 rounded-box border border-error/20 bg-error/5 px-4 py-3 text-error"
      role="alert"
    >
      <p>{error}</p>
      <button type="button" class="btn btn-ghost btn-sm" onclick={() => void loadEmployees(page)}>
        Try Again
      </button>
    </div>
  {:else if loading}
    <ul class="grid gap-3 md:grid-cols-2" aria-label="Loading DTR review">
      {#each Array.from({ length: 2 }) as _, index (index)}
        <li><Skeleton class="h-28 w-full" /></li>
      {/each}
    </ul>
  {:else if employees.length === 0}
    <p class="rounded-box border border-base-300 bg-base-100 p-4 text-base-content/70" role="status">
      No pending DTRs or attendance corrections in this period.
    </p>
  {:else}
    <ul class="grid gap-3 md:grid-cols-2">
      {#each employees as employee (employee.user_id)}
        <li>
          <article
            class="flex h-full flex-wrap items-center justify-between gap-4 rounded-box border border-base-300 bg-base-100 p-4"
          >
            <div class="min-w-0">
              <h4 class="truncate font-semibold">{employee.employee_name}</h4>
              <p class="mt-1 text-base-content/70">
                {employee.record_count} DTR{employee.record_count === 1 ? "" : "s"}
                <span aria-hidden="true"> · </span>
                {employee.pending_count} pending
                {#if employee.correction_count}
                  <span aria-hidden="true"> · </span>
                  {employee.correction_count} correction{employee.correction_count === 1 ? "" : "s"}
                {/if}
              </p>
            </div>
            <button
              type="button"
              class="btn btn-outline btn-sm min-h-11"
              aria-label={`Review DTRs for ${employee.employee_name}`}
              onclick={() => void openReview(employee)}
            >
              Review DTRs
            </button>
          </article>
        </li>
      {/each}
    </ul>
    {#if total > pageSize}
      <Pagination
        {page}
        {pageSize}
        {total}
        {loading}
        onchange={(nextPage) => void loadEmployees(nextPage)}
      />
    {/if}
  {/if}
</section>

<Dialog.Root bind:open={reviewOpen}>
  <Dialog.Content class="flex max-h-[92dvh] max-w-6xl flex-col overflow-hidden">
    <Dialog.Header class="shrink-0">
      <Dialog.Title>{selectedEmployee?.employee_name ?? "Employee DTRs"}</Dialog.Title>
      <Dialog.Description>
        Review the employee's attendance and any pending correction requests for this payroll period.
      </Dialog.Description>
      {#if !canReview}
        <p class="text-base-content/70" role="status">
          This payroll period is {periodStatus}; DTR records are read-only.
        </p>
      {/if}
    </Dialog.Header>

    {#if recordsError}
      <div class="rounded-box border border-error/20 bg-error/5 p-3 text-error" role="alert">
        <p>{recordsError}</p>
        {#if selectedEmployee}
          <button type="button" class="btn btn-ghost btn-sm mt-2" onclick={retryOpenReview}>
            Try Again
          </button>
        {/if}
      </div>
    {:else if recordsLoading}
      <div class="grid gap-3" aria-label="Loading employee DTRs">
        {#each Array.from({ length: 3 }) as _, index (index)}
          <Skeleton class="h-12 w-full" />
        {/each}
      </div>
    {:else}
      <form class="flex min-h-0 flex-1 flex-col gap-4" onsubmit={approveDtr}>
        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div
          class="min-h-0 max-h-[58dvh] overflow-auto rounded-box border border-base-300"
          role="region"
          aria-label="Employee DTR table"
          tabindex="0"
        >
          <table class="table min-w-[900px]">
            <caption class="sr-only">
              Attendance records for {selectedEmployee?.employee_name ?? "this employee"}
            </caption>
            <thead class="bg-base-200">
              <tr>
                <th scope="col">Work date</th>
                <th scope="col">Status</th>
                <th scope="col">Time in</th>
                <th scope="col">Time out</th>
                <th scope="col">Credited</th>
              </tr>
            </thead>
            <tbody>
              {#each records as record (record.id)}
                {@const draft = drafts[record.id]}
                {@const canEdit = canReview && record.kind === "regular" && Boolean(draft)}
                <tr>
                  <th scope="row" class="whitespace-nowrap">{formatAttendanceDate(record.work_date)}</th>
                  <td>
                    {#if record.pending_correction}
                      <span class="badge badge-soft badge-warning">Correction requested</span>
                    {:else}
                      <span
                        class={`badge badge-soft ${
                          record.status === "approved"
                            ? "badge-success"
                            : record.status === "pending"
                              ? "badge-warning"
                              : "badge-secondary"
                        }`}
                      >
                        {record.status}
                      </span>
                    {/if}
                  </td>
                  <td>
                    {#if canEdit && draft}
                      <label class="sr-only" for={`dtr-in-${record.id}`}>
                        Time in for {formatAttendanceDate(record.work_date)}
                      </label>
                      <input
                        id={`dtr-in-${record.id}`}
                        class="input input-bordered min-h-11 w-52"
                        type="datetime-local"
                        step="1"
                        required
                        value={draft.started_at}
                        oninput={(event) => (drafts[record.id].started_at = event.currentTarget.value)}
                      />
                    {:else}
                      <span class="whitespace-nowrap">{formatAttendanceDateTime(record.started_at)}</span>
                    {/if}
                  </td>
                  <td>
                    {#if canEdit && draft}
                      <label class="sr-only" for={`dtr-out-${record.id}`}>
                        Time out for {formatAttendanceDate(record.work_date)}
                      </label>
                      <input
                        id={`dtr-out-${record.id}`}
                        class="input input-bordered min-h-11 w-52"
                        type="datetime-local"
                        step="1"
                        required
                        value={draft.ended_at}
                        oninput={(event) => (drafts[record.id].ended_at = event.currentTarget.value)}
                      />
                    {:else}
                      <span class="whitespace-nowrap">{formatAttendanceDateTime(record.ended_at)}</span>
                    {/if}
                  </td>
                  <td class="whitespace-nowrap tabular-nums">{formatAttendanceHours(record.hours)}</td>
                </tr>
                {#if record.pending_correction}
                  <tr>
                    <td colspan="5" class="whitespace-normal text-sm text-base-content/70">
                      <div class="flex flex-wrap items-center justify-between gap-3">
                        <p>Correction reason: {record.pending_correction.reason}</p>
                        {#if canReview}
                          <div class="flex flex-wrap gap-2">
                            <button
                              type="button"
                              class="btn btn-success btn-sm min-h-11"
                              disabled={Boolean(savingCorrectionId)}
                              onclick={() => void decideCorrection(record, "approved")}
                            >
                              Approve correction
                            </button>
                            <button
                              type="button"
                              class="btn btn-outline btn-error btn-sm min-h-11"
                              disabled={Boolean(savingCorrectionId)}
                              onclick={() => void decideCorrection(record, "rejected")}
                            >
                              Reject correction
                            </button>
                          </div>
                        {/if}
                      </div>
                    </td>
                  </tr>
                {/if}
              {/each}
              {#if records.length === 0}
                <tr>
                  <td colspan="5" class="py-8 text-center text-base-content/70">
                    No DTRs were recorded in this period.
                  </td>
                </tr>
              {/if}
            </tbody>
          </table>
        </div>

        {#if canReview && actionableCount > 0}
          <div class="grid gap-2">
            <label for="payroll-dtr-reason" class="font-medium">Review reason</label>
            <textarea
              id="payroll-dtr-reason"
              class="textarea textarea-bordered w-full"
              rows="2"
              minlength="3"
              maxlength="1000"
              required
              bind:value={reason}
              aria-describedby="payroll-dtr-reason-help"
            ></textarea>
            <p id="payroll-dtr-reason-help" class="text-base-content/70">
              Required for the attendance review audit trail.
            </p>
          </div>
        {/if}

        <footer class="flex flex-wrap justify-end gap-2">
          <Dialog.Close class="btn btn-ghost min-h-11">Close</Dialog.Close>
          {#if canReview && actionableCount > 0}
            <button type="submit" class="btn btn-primary min-h-11" disabled={saving}>
              <CheckIcon class="size-4" aria-hidden="true" />
              {saving ? "Saving review..." : `Approve ${actionableCount} DTRs`}
            </button>
          {/if}
        </footer>
      </form>
    {/if}
  </Dialog.Content>
</Dialog.Root>
