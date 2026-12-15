<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { onMount } from "svelte";
  import { attendanceApi } from "$lib/attendance/api";
  import {
    formatAttendanceDateTime,
    formatAttendanceHours,
  } from "$lib/attendance/format";
  import type { AttendanceRecord } from "$lib/attendance/types";
  import { toast } from "svelte-sonner";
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

<Card.Root role="region" class="py-0">
  <Card.Header class="flex gap-2 p-5 pb-4 flex-row items-center justify-between">
    <Card.Title>DTR / Logs</Card.Title>
    <ClockIcon class="size-4" />
  </Card.Header>

  <Card.Content class="px-5 pb-5">
  {#if loading}
    <div class="flex min-h-28 items-center justify-center">
      <span class="inline-block animate-spin rounded-full border-2 border-current border-t-transparent text-primary size-6" role="status" aria-label="Loading"></span>
    </div>
  {:else}
    <div class="space-y-4">
      {#if regular}
        <dl class="grid gap-2 text-sm">
          <div class="flex flex-col gap-0.5">
            <dt class="text-foreground/60">Time-in</dt>
            <dd>
              {formatAttendanceDateTime(regular.started_at, regular.timezone)}
            </dd>
          </div>
          {#if regular.ended_at}
            <div class="flex flex-col gap-0.5">
              <dt class="text-foreground/60">Time-out</dt>
              <dd>
                {formatAttendanceDateTime(regular.ended_at, regular.timezone)}
              </dd>
            </div>
            <div
              class="flex items-center justify-between gap-3 border-t border-border pt-2"
            >
              <span class="text-foreground/60">Hours</span>
              <strong>{formatAttendanceHours(regular.hours)}</strong>
            </div>
          {/if}
        </dl>
      {/if}

      {#if openRecord?.kind === "regular"}
        <Button size="sm"
          type="button"
          class="w-full"
          disabled={saving}
          onclick={() => punch("time-out")}
        >
          Time Out
        </Button>
      {:else if !regular}
        <Button size="sm"
          type="button"
          class="w-full"
          disabled={saving || Boolean(openRecord)}
          onclick={() => punch("time-in")}
        >
          Time In
        </Button>
      {/if}
    </div>
  {/if}
  </Card.Content>
</Card.Root>
