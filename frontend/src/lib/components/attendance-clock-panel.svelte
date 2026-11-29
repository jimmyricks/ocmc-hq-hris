<script lang="ts">
  import { onMount } from "svelte";
  import { attendanceApi } from "$lib/attendance/api";
  import {
    formatAttendanceDateTime,
    formatAttendanceHours,
  } from "$lib/attendance/format";
  import type { AttendanceRecord } from "$lib/attendance/types";
  import { toast } from "$lib/notifications";
  import * as Card from "$lib/components/ui/card/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import ClockIcon from "@lucide/svelte/icons/clock";

  let records = $state<AttendanceRecord[]>([]);
  let loading = $state(true);
  let saving = $state(false);

  const regular = $derived(records.find((record) => record.kind === "regular"));
  const openRecord = $derived(records.find((record) => record.status === "open"));

  async function load() {
    loading = true;
    try {
      records = (await attendanceApi.getToday()).records;
    } catch (error) {
      toast.error(
        error instanceof Error
          ? error.message
          : "DTR could not load.",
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

<Card.Root class="overflow-hidden">
  <Card.Header class="flex-row items-center justify-between px-5 py-5">
    <Card.Title>DTR / Logs</Card.Title>
    <span
      class="flex size-9 shrink-0 items-center justify-center rounded-xl bg-base-200 text-primary"
      aria-hidden="true"
    >
      <ClockIcon class="size-4" />
    </span>
  </Card.Header>

  {#if loading}
    <Card.Content class="flex min-h-28 items-center justify-center">
      <Spinner class="size-6" />
    </Card.Content>
  {:else}
    <Card.Content class="space-y-4">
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
        <button type="button"
          class="btn btn-primary btn-sm w-full"
          disabled={saving}
          onclick={() => punch("time-out")}
        >
          Time Out
        </button>
      {:else if !regular}
        <button type="button"
          class="btn btn-primary btn-sm w-full"
          disabled={saving || Boolean(openRecord)}
          onclick={() => punch("time-in")}
        >
          Time In
        </button>
      {/if}
    </Card.Content>
  {/if}
</Card.Root>
