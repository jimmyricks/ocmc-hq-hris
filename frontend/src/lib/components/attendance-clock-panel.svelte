<script lang="ts">
  import { onMount } from "svelte";
  import { attendanceApi } from "$lib/attendance/api";
  import {
    formatAttendanceDateTime,
    formatAttendanceHours,
  } from "$lib/attendance/format";
  import type { AttendanceRecord } from "$lib/attendance/types";
  import { toast } from "$lib/notifications";
  import ClockIcon from "@lucide/svelte/icons/clock";

  let records = $state<AttendanceRecord[]>([]);
  let loading = $state(true);
  let saving = $state(false);

  const regular = $derived(records.find((record) => record.kind === "regular"));
  const openRecord = $derived(
    records.find((record) => record.status === "open"),
  );

  async function load() {
    loading = true;
    try {
      records = (await attendanceApi.getToday()).records;
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "DTR could not load.",
      );
    } finally {
      loading = false;
    }
  }

  async function punch(direction: "time-in" | "time-out") {
    if (saving) return;
    saving = true;
    try {
      await attendanceApi.punch(direction);
      toast.success(
        direction === "time-in"
          ? "Time-in recorded."
          : "Time-out recorded and sent to HR.",
      );
      await load();
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "DTR could not be saved.",
      );
    } finally {
      saving = false;
    }
  }

  onMount(load);
</script>

<section class="card bg-base-100 shadow-sm overflow-hidden">
  <header class="flex flex-col gap-2 p-5 pb-4 flex-row items-center justify-between">
    <h3 class="card-title text-base font-semibold">DTR / Logs</h3>
    <ClockIcon class="size-4" />
  </header>

  {#if loading}
    <div class="px-5 pb-5 flex min-h-28 items-center justify-center">
      <span class="loading loading-spinner loading-sm text-primary size-6" role="status" aria-label="Loading"></span>
    </div>
  {:else}
    <div class="px-5 pb-5 space-y-4">
      {#if regular}
        <dl class="grid gap-2 text-sm">
          <div class="flex flex-col gap-0.5">
            <dt class="text-base-content/60">Time-in</dt>
            <dd>
              {formatAttendanceDateTime(regular.started_at, regular.timezone)}
            </dd>
          </div>
          {#if regular.ended_at}
            <div class="flex flex-col gap-0.5">
              <dt class="text-base-content/60">Time-out</dt>
              <dd>
                {formatAttendanceDateTime(regular.ended_at, regular.timezone)}
              </dd>
            </div>
            <div
              class="flex items-center justify-between gap-3 border-t border-base-300 pt-2"
            >
              <span class="text-base-content/60">Hours</span>
              <strong>{formatAttendanceHours(regular.hours)}</strong>
            </div>
          {/if}
        </dl>
      {/if}

      {#if openRecord?.kind === "regular"}
        <button
          type="button"
          class="btn btn-primary btn-sm w-full"
          disabled={saving}
          onclick={() => punch("time-out")}
        >
          Time Out
        </button>
      {:else if !regular}
        <button
          type="button"
          class="btn btn-primary btn-sm w-full"
          disabled={saving || Boolean(openRecord)}
          onclick={() => punch("time-in")}
        >
          Time In
        </button>
      {/if}
    </div>
  {/if}
</section>
