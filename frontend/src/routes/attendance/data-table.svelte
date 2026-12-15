<script lang="ts">
  import * as Table from "$lib/components/ui/table/index.js";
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
  <Table.Root>
    <Table.Caption class="sr-only">Attendance Records</Table.Caption>
    <Table.Header>
      <Table.Row>
        <Table.Head>Date</Table.Head>
        <Table.Head>Time-in</Table.Head>
        <Table.Head>Time-out</Table.Head>
        <Table.Head class="text-right">Total Hours</Table.Head>
        <Table.Head>Status</Table.Head>
      </Table.Row>
    </Table.Header>
    <Table.Body>
      {#each data as record (record.id)}
        <Table.Row>
          <Table.Cell class="whitespace-nowrap">
            {formatAttendanceDate(record.work_date, record.timezone)}
          </Table.Cell>
          <Table.Cell class="whitespace-nowrap">
            {formatAttendanceTime(record.started_at, record.timezone)}
          </Table.Cell>
          <Table.Cell class="whitespace-nowrap">
            {formatAttendanceTime(record.ended_at, record.timezone)}
          </Table.Cell>
          <Table.Cell class="text-right font-medium tabular-nums">
            {formatAttendanceHours(record.hours)}
          </Table.Cell>
          <Table.Cell>{STATUS_LABELS[record.status]}</Table.Cell>
        </Table.Row>
      {:else}
        <Table.Row>
          <Table.Cell colspan={5} class="text-center">
            <DataTableEmptyState
              title="No DTR logs"
              description="Your attendance records will appear here after a completed session."
            />
          </Table.Cell>
        </Table.Row>
      {/each}
    </Table.Body>
  </Table.Root>
</DataTableFrame>
