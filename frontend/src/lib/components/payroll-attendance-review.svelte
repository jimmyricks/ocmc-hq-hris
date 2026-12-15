<script lang="ts">
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { toast } from "svelte-sonner";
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
  import DateTimePicker from "$lib/components/ui/date-time-picker.svelte";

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
    if (adjustments.some((adjustment) => !adjustment.started_at || !adjustment.ended_at)) {
      toast.error("Choose a time in and time out for every correction.");
      return;
    }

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
      <p class="mt-1 text-foreground/70">
        Review attendance for this pay period alongside employee task pay.
      </p>
    </div>
    <Badge variant="secondary" class="tabular-nums">
      {total} employee{total === 1 ? "" : "s"} with pending review
    </Badge>
  </div>

  {#if error}
    <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
      <p>{error}</p>
      <Button variant="ghost" size="sm" type="button" onclick={() => void loadEmployees(page)}>
        Try Again
      </Button>
    </Alert.Root>
  {:else if loading}
    <ul class="grid gap-3 md:grid-cols-2" aria-label="Loading DTR review">
      {#each Array.from({ length: 2 }) as _, index (index)}
        <li><Skeleton class="h-28 w-full" aria-hidden="true"></Skeleton></li>
      {/each}
    </ul>
  {:else if employees.length === 0}
    <p class="rounded-xl border border-border bg-card p-4 text-foreground/70" role="status">
      No pending DTRs or attendance corrections in this period.
    </p>
  {:else}
    <ul class="grid gap-3 md:grid-cols-2">
      {#each employees as employee (employee.user_id)}
        <li>
          <article
            class="flex h-full flex-wrap items-center justify-between gap-4 rounded-xl border border-border bg-card p-4"
          >
            <div class="min-w-0">
              <h4 class="truncate font-semibold">{employee.employee_name}</h4>
              <p class="mt-1 text-foreground/70">
                {employee.record_count} DTR{employee.record_count === 1 ? "" : "s"}
                <span aria-hidden="true"> · </span>
                {employee.pending_count} pending
                {#if employee.correction_count}
                  <span aria-hidden="true"> · </span>
                  {employee.correction_count} correction{employee.correction_count === 1 ? "" : "s"}
                {/if}
              </p>
            </div>
            <Button variant="outline" size="sm"
              type="button"
              class="min-h-11"
              aria-label={`Review DTRs for ${employee.employee_name}`}
              onclick={() => void openReview(employee)}
            >
              Review DTRs
            </Button>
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
        <p class="text-foreground/70" role="status">
          This payroll period is {periodStatus}; DTR records are read-only.
        </p>
      {/if}
    </Dialog.Header>

    {#if recordsError}
      <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
        <p>{recordsError}</p>
        {#if selectedEmployee}
          <Button variant="ghost" size="sm" type="button" class="mt-2" onclick={retryOpenReview}>
            Try Again
          </Button>
        {/if}
      </Alert.Root>
    {:else if recordsLoading}
      <div class="grid gap-3" aria-label="Loading employee DTRs">
        {#each Array.from({ length: 3 }) as _, index (index)}
          <Skeleton class="h-12 w-full" aria-hidden="true"></Skeleton>
        {/each}
      </div>
    {:else}
      <form class="flex min-h-0 flex-1 flex-col gap-4" onsubmit={approveDtr}>
        <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
        <div
          class="min-h-0 max-h-[58dvh] overflow-auto rounded-xl border border-border"
          role="region"
          aria-label="Employee DTR table"
          tabindex="0"
        >
          <Table.Root class="min-w-[900px]">
            <Table.Caption class="sr-only">
              Attendance records for {selectedEmployee?.employee_name ?? "this employee"}
            </Table.Caption>
            <Table.Header>
              <Table.Row>
                <Table.Head scope="col">Work date</Table.Head>
                <Table.Head scope="col">Status</Table.Head>
                <Table.Head scope="col">Time in</Table.Head>
                <Table.Head scope="col">Time out</Table.Head>
                <Table.Head scope="col">Credited</Table.Head>
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {#each records as record (record.id)}
                {@const draft = drafts[record.id]}
                {@const canEdit = canReview && record.kind === "regular" && Boolean(draft)}
                <Table.Row>
                  <Table.Head scope="row" class="whitespace-nowrap">{formatAttendanceDate(record.work_date)}</Table.Head>
                  <Table.Cell>
                    {#if record.pending_correction}
                      <Badge variant="warning">Correction requested</Badge>
                    {:else}
                      <Badge variant={record.status === "approved"
                          ? "success"
                          : record.status === "pending"
                            ? "warning"
                            : "secondary"}
                      >
                        {record.status}
                      </Badge>
                    {/if}
                  </Table.Cell>
                  <Table.Cell>
                    {#if canEdit && draft}
                      <label class="sr-only" for={`dtr-in-${record.id}`}>
                        Time in for {formatAttendanceDate(record.work_date)}
                      </label>
                      <DateTimePicker
                        id={`dtr-in-${record.id}`}
                        label={`Time in for ${formatAttendanceDate(record.work_date)}`}
                        step="1"
                        value={draft.started_at}
                        onValueChange={(value) => (drafts[record.id].started_at = value)}
                      />
                    {:else}
                      <span class="whitespace-nowrap">{formatAttendanceDateTime(record.started_at)}</span>
                    {/if}
                  </Table.Cell>
                  <Table.Cell>
                    {#if canEdit && draft}
                      <label class="sr-only" for={`dtr-out-${record.id}`}>
                        Time out for {formatAttendanceDate(record.work_date)}
                      </label>
                      <DateTimePicker
                        id={`dtr-out-${record.id}`}
                        label={`Time out for ${formatAttendanceDate(record.work_date)}`}
                        step="1"
                        value={draft.ended_at}
                        onValueChange={(value) => (drafts[record.id].ended_at = value)}
                      />
                    {:else}
                      <span class="whitespace-nowrap">{formatAttendanceDateTime(record.ended_at)}</span>
                    {/if}
                  </Table.Cell>
                  <Table.Cell class="whitespace-nowrap tabular-nums">{formatAttendanceHours(record.hours)}</Table.Cell>
                </Table.Row>
                {#if record.pending_correction}
                  <Table.Row>
                    <Table.Cell colspan={5} class="whitespace-normal text-sm text-foreground/70">
                      <div class="flex flex-wrap items-center justify-between gap-3">
                        <p>Correction reason: {record.pending_correction.reason}</p>
                        {#if canReview}
                          <div class="flex flex-wrap gap-2">
                            <Button variant="success" size="sm"
                              type="button"
                              class="min-h-11"
                              disabled={Boolean(savingCorrectionId)}
                              onclick={() => void decideCorrection(record, "approved")}
                            >
                              Approve correction
                            </Button>
                            <Button variant="destructive" size="sm"
                              type="button"
                              class="min-h-11"
                              disabled={Boolean(savingCorrectionId)}
                              onclick={() => void decideCorrection(record, "rejected")}
                            >
                              Reject correction
                            </Button>
                          </div>
                        {/if}
                      </div>
                    </Table.Cell>
                  </Table.Row>
                {/if}
              {/each}
              {#if records.length === 0}
                <Table.Row>
                  <Table.Cell colspan={5} class="py-8 text-center text-foreground/70">
                    No DTRs were recorded in this period.
                  </Table.Cell>
                </Table.Row>
              {/if}
            </Table.Body>
          </Table.Root>
        </div>

        {#if canReview && actionableCount > 0}
          <div class="grid gap-2">
            <label for="payroll-dtr-reason" class="font-medium">Review reason</label>
            <Textarea
              id="payroll-dtr-reason"
              rows={2}
              minlength={3}
              maxlength={1000}
              required
              bind:value={reason}
              aria-describedby="payroll-dtr-reason-help"
            ></Textarea>
            <p id="payroll-dtr-reason-help" class="text-foreground/70">
              Required for the attendance review audit trail.
            </p>
          </div>
        {/if}

        <footer class="flex flex-wrap justify-end gap-2">
          <Dialog.Close>
            {#snippet child({ props })}
              <Button {...props} variant="ghost" class="min-h-11">Close</Button>
            {/snippet}
          </Dialog.Close>
          {#if canReview && actionableCount > 0}
            <Button type="submit" class="min-h-11" disabled={saving}>
              <CheckIcon class="size-4" aria-hidden="true" />
              {saving ? "Saving review..." : `Approve ${actionableCount} DTRs`}
            </Button>
          {/if}
        </footer>
      </form>
    {/if}
  </Dialog.Content>
</Dialog.Root>
