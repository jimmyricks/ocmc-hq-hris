<script lang="ts">
  import { createQuery } from "@tanstack/svelte-query";
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { attendanceApi } from "$lib/attendance/api";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { queryKeys } from "$lib/api/query-keys";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/attendance-data-table.svelte";
  import { toast } from "$lib/notifications";
  import ClockIcon from "@lucide/svelte/icons/clock";

  let page = $state(1);
  let pageSize = $state(25);
  let correctionRecordId = $state("");
  let correctionStartedAt = $state("");
  let correctionEndedAt = $state("");
  let correctionReason = $state("");
  let savingCorrection = $state(false);
  const appState = useAppState();
  const attendanceQuery = createQuery(() => ({
    queryKey: queryKeys.attendance.mine(
      appState.user?.id ?? "anonymous",
      appState.workspaceContext?.active_workspace_id ?? "global",
      page,
      pageSize,
    ),
    queryFn: () => attendanceApi.getMine(page, pageSize),
    enabled: Boolean(getToken()),
  }));
  const correctionRecords = $derived(
    attendanceQuery.data?.items.filter(
      (record) => record.kind === "regular" && (record.status !== "open" || record.missed_punch),
    ) ?? [],
  );

  function setCorrectionRecord(recordId: string) {
    correctionRecordId = recordId;
    const record = correctionRecords.find((entry) => entry.id === recordId);
    correctionStartedAt = record?.started_at.slice(0, 16) ?? "";
    correctionEndedAt = record?.ended_at?.slice(0, 16) ?? "";
  }

  async function submitCorrection(event: SubmitEvent) {
    event.preventDefault();
    const record = correctionRecords.find((entry) => entry.id === correctionRecordId);
    if (!record) return;
    savingCorrection = true;
    try {
      await attendanceApi.requestCorrection(record.id, {
        started_at: correctionStartedAt,
        ended_at: correctionEndedAt,
        reason: correctionReason.trim(),
      });
      toast.success("Correction request sent to HR.");
      correctionReason = "";
      await attendanceQuery.refetch();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Correction request could not be sent.");
    } finally {
      savingCorrection = false;
    }
  }

  onMount(async () => {
    if (!getToken()) {
      await goto("/login");
    }
  });
</script>

<svelte:head>
  <title>DTR / Logs · OCMC HQ</title>
  <meta name="description" content="View your time-in and time-out log." />
</svelte:head>

<div class="flex flex-col gap-3">
  <header class="mb-4 flex items-center gap-2.5">
    <ClockIcon class="size-5 text-primary" aria-hidden="true" />
    <h1 class="text-2xl font-bold tracking-tight">DTR / Logs</h1>
  </header>

  {#if attendanceQuery.isPending}
    <div class="flex min-h-40 items-center justify-center">
      <span class="loading loading-spinner loading-sm text-primary size-7" role="status" aria-label="Loading"></span>
    </div>
  {:else if attendanceQuery.isError}
    <p role="alert" class="rounded-lg border border-error/20 bg-error/5 p-4 text-error">
      {attendanceQuery.error instanceof Error
        ? attendanceQuery.error.message
        : "DTR logs could not load."}
    </p>
  {:else if attendanceQuery.data}
    <DataTable data={attendanceQuery.data.items} />
    {#if correctionRecords.length > 0}
      <section class="rounded-xl border border-base-300 bg-base-100 p-5" aria-labelledby="attendance-correction-heading">
        <h2 id="attendance-correction-heading" class="text-lg font-semibold">Request an Attendance Correction</h2>
        <p class="mt-1 text-sm text-base-content/70">
          Proposed times are interpreted in the workplace timezone shown for the selected record. HR must approve before the record changes.
        </p>
        <form class="mt-4 grid gap-4 md:grid-cols-2" onsubmit={submitCorrection}>
          <label class="flex flex-col gap-1.5 text-sm font-medium">
            Attendance Record
            <select
              class="select select-sm select-bordered"
              value={correctionRecordId}
              onchange={(event) => setCorrectionRecord(event.currentTarget.value)}
              required
            >
              <option value="" disabled>Select a DTR</option>
              {#each correctionRecords as record (record.id)}
                <option value={record.id}>
                  {record.work_date} · {record.missed_punch ? "Missed punch" : record.status}
                </option>
              {/each}
            </select>
          </label>
          <div class="text-sm text-base-content/70 md:self-end">
            Time zone: {correctionRecords.find((record) => record.id === correctionRecordId)?.timezone ?? "Select a DTR"}
          </div>
          <label class="flex flex-col gap-1.5 text-sm font-medium">
            Proposed Time-in
            <input class="input input-sm input-bordered" type="datetime-local" bind:value={correctionStartedAt} required />
          </label>
          <label class="flex flex-col gap-1.5 text-sm font-medium">
            Proposed Time-out
            <input class="input input-sm input-bordered" type="datetime-local" bind:value={correctionEndedAt} required />
          </label>
          <label class="flex flex-col gap-1.5 text-sm font-medium md:col-span-2">
            Reason
            <textarea class="textarea textarea-sm textarea-bordered min-h-20" bind:value={correctionReason} maxlength="1000" required></textarea>
          </label>
          <div class="md:col-span-2">
            <button type="submit" disabled={savingCorrection || !correctionRecordId} class="btn btn-primary btn-sm">
              {savingCorrection ? "Sending…" : "Send to HR"}
            </button>
          </div>
        </form>
      </section>
    {/if}
    <Pagination
      page={attendanceQuery.data.page}
      {pageSize}
      total={attendanceQuery.data.total}
      loading={attendanceQuery.isFetching}
      pageSizeOptions={[10, 25, 50, 100]}
      onchange={(nextPage) => (page = nextPage)}
      onpagesizechange={(size) => {
        pageSize = size;
        page = 1;
      }}
    />
  {:else}
    <DataTable data={[]} />
  {/if}
</div>
