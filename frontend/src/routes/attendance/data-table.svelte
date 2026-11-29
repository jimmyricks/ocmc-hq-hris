<script lang="ts">
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import {
    formatAttendanceDate,
    formatAttendanceHours,
    formatAttendanceTime,
  } from "$lib/attendance/format";
  import type { AttendanceRecord } from "$lib/attendance/types";

  let { data }: { data: AttendanceRecord[] } = $props();

  const STATUS_LABELS: Record<AttendanceRecord["status"], string> = {
    open: "In progress",
    pending: "Pending",
    approved: "Approved",
    rejected: "Rejected",
  };
</script>

<DataTableFrame caption="Attendance Records">
  <table class="table table-zebra">
    <caption class="sr-only">Attendance Records</caption>
    <thead>
      <tr>
        <th>Date</th>
        <th>Time-in</th>
        <th>Time-out</th>
        <th class="text-right">Total Hours</th>
        <th>Status</th>
      </tr>
    </thead>
    <tbody>
      {#each data as record (record.id)}
        <tr>
          <td class="whitespace-nowrap">
            {formatAttendanceDate(record.work_date, record.timezone)}
          </td>
          <td class="whitespace-nowrap">
            {formatAttendanceTime(record.started_at, record.timezone)}
          </td>
          <td class="whitespace-nowrap">
            {formatAttendanceTime(record.ended_at, record.timezone)}
          </td>
          <td class="text-right font-medium tabular-nums">
            {formatAttendanceHours(record.hours)}
          </td>
          <td>{STATUS_LABELS[record.status]}</td>
        </tr>
      {:else}
        <tr>
          <td colspan={5} class="text-center">
            <DataTableEmptyState
              title="No DTR logs"
              description="Your attendance records will appear here after a completed session."
            />
          </td>
        </tr>
      {/each}
    </tbody>
  </table>
</DataTableFrame>
