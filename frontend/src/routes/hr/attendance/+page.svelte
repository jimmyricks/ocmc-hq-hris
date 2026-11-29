<script lang="ts">
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { attendanceApi } from "$lib/attendance/api";
  import {
    formatAttendanceDateTime,
    formatAttendanceHours,
  } from "$lib/attendance/format";
  import type {
    AttendanceCorrectionRequest,
    AttendanceRecord,
  } from "$lib/attendance/types";
  import { toast } from "$lib/notifications";
  import { Spinner } from "$lib/components/ui/spinner/index.js";

  const appState = useAppState();
  let records = $state<AttendanceRecord[]>([]);
  let corrections = $state<AttendanceCorrectionRequest[]>([]);
  let loading = $state(true);
  let savingId = $state("");
  let savingCorrectionId = $state("");
  let note = $state("");

  function formatTime(value: string | null | undefined, timezone: string) {
    return formatAttendanceDateTime(value, timezone);
  }

  async function load() {
    loading = true;
    try {
      const [attendance, pendingCorrections] = await Promise.all([
        attendanceApi.getPending(),
        attendanceApi.getPendingCorrections(),
      ]);
      records = attendance.items;
      corrections = pendingCorrections;
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Pending attendance could not load.");
    } finally {
      loading = false;
    }
  }

  async function decide(record: AttendanceRecord, decision: "approved" | "rejected") {
    savingId = record.id;
    try {
      await attendanceApi.review(record.id, decision, note.trim() || undefined);
      toast.success(`Attendance ${decision}.`);
      note = "";
      await load();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "The decision could not be saved.");
    } finally {
      savingId = "";
    }
  }

  async function decideCorrection(
    correction: AttendanceCorrectionRequest,
    decision: "approved" | "rejected",
  ) {
    savingCorrectionId = correction.id;
    try {
      await attendanceApi.reviewCorrection(
        correction.id,
        decision,
        note.trim() || undefined,
      );
      toast.success(`Correction ${decision}.`);
      note = "";
      await load();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Correction decision could not be saved.");
    } finally {
      savingCorrectionId = "";
    }
  }

  onMount(async () => {
    if (!getToken()) {
      await goto("/login");
      return;
    }
    try {
      const boot = await appState.ensureBoot();
      const allowed = Boolean(
        boot?.workspace_context?.capabilities?.can_view_hr_directory,
      );
      if (!allowed) {
        await goto("/dashboard");
        return;
      }
      await load();
    } catch {
      await goto("/dashboard");
    }
  });
</script>

<svelte:head>
  <title>Attendance Review · OCMC HQ</title>
  <meta name="description" content="Review completed employee attendance sessions." />
</svelte:head>

<div class="flex flex-col gap-6">
  <header>
    <h1 class="text-2xl font-bold tracking-tight">Attendance Review</h1>
    <p class="mt-1 max-w-2xl text-sm text-base-content/70">
      Review completed attendance sessions.
    </p>
  </header>

  <label class="flex max-w-2xl flex-col gap-2 text-sm font-medium">
    Review note (optional)
    <textarea
      class="textarea textarea-sm textarea-bordered min-h-20"
      bind:value={note}
      maxlength="1000"
      placeholder="Add a note for the employee"
    ></textarea>
  </label>

  <section
    aria-label="Attendance Review Queue"
    aria-busy={loading}
  >
    {#if loading}
      <div class="flex min-h-40 items-center justify-center"><Spinner class="size-7" /></div>
    {:else if records.length === 0}
      <p class="rounded-xl border border-base-300 bg-base-100 px-5 py-10 text-center text-base-content/70">
        No attendance sessions are waiting for review.
      </p>
    {:else}
      <div class="flex flex-col gap-4">
        {#each records as record (record.id)}
          <article class="rounded-xl border border-base-300 bg-base-100 p-5">
            <div class="flex flex-col justify-between gap-4 md:flex-row md:items-start">
              <div>
                <div class="flex flex-wrap items-center gap-2">
                  <h2 class="text-lg font-semibold">{record.employee_name ?? "Employee"}</h2>
                  <span class="rounded-full bg-base-200 px-3 py-1 text-sm font-medium">
                    {record.kind === "regular" ? `DTR · ${formatAttendanceHours(record.hours)}` : `Overtime · ${formatAttendanceHours(record.hours)}`}
                  </span>
                </div>
                <div class="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                  <p><span class="text-base-content/60">Time-in: </span><strong>{formatTime(record.started_at, record.timezone)}</strong></p>
                  <p><span class="text-base-content/60">Time-out: </span><strong>{formatTime(record.ended_at, record.timezone)}</strong></p>
                </div>
                {#if record.elapsed_hours !== null}
                  <p class="mt-3 text-sm">
                    Elapsed: {formatAttendanceHours(record.elapsed_hours)}
                  </p>
                {/if}
              </div>
              <div class="flex shrink-0 gap-2">
                <button type="button" disabled={Boolean(savingId)} onclick={() => decide(record, "approved")} class="btn btn-primary btn-sm">
                  {savingId === record.id ? "Saving…" : "Approve"}
                </button>
                <button type="button" disabled={Boolean(savingId)} onclick={() => decide(record, "rejected")} class="btn btn-outline border-base-300 btn-sm">Reject</button>
              </div>
            </div>
          </article>
        {/each}
      </div>
    {/if}
  </section>

  <section
    aria-label="Attendance Correction Requests"
    aria-busy={loading}
    class="space-y-4"
  >
    <h2 class="text-xl font-semibold">Correction Requests</h2>
    {#if loading}
      <div class="flex min-h-24 items-center justify-center"><Spinner class="size-6" /></div>
    {:else if corrections.length === 0}
      <p class="rounded-xl border border-base-300 bg-base-100 px-5 py-8 text-center text-sm text-base-content/70">
        No attendance corrections are waiting for review.
      </p>
    {:else}
      {#each corrections as correction (correction.id)}
        <article class="rounded-xl border border-base-300 bg-base-100 p-5">
          <div class="flex flex-col justify-between gap-4 md:flex-row md:items-start">
            <div class="space-y-2">
              <h3 class="font-semibold">{correction.employee_name ?? "Employee"} · {correction.work_date}</h3>
              <p class="text-sm">
                Proposed: {formatTime(correction.started_at, correction.timezone)}
                to {formatTime(correction.ended_at, correction.timezone)}
              </p>
              <p class="text-sm text-base-content/70">Reason: {correction.reason}</p>
            </div>
            <div class="flex shrink-0 gap-2">
              <button type="button"
                disabled={Boolean(savingCorrectionId)}
                onclick={() => decideCorrection(correction, "approved")}
              class="btn btn-primary btn-sm">
                {savingCorrectionId === correction.id ? "Saving…" : "Approve correction"}
              </button>
              <button type="button"
                disabled={Boolean(savingCorrectionId)}
                onclick={() => decideCorrection(correction, "rejected")}
              class="btn btn-outline border-base-300 btn-sm">Reject</button>
            </div>
          </div>
        </article>
      {/each}
    {/if}
  </section>
</div>
