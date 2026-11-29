<script lang="ts">
  import DataTable from "$lib/components/data-table.svelte";
  import {
    formatAttendanceDate,
    formatAttendanceHours,
    formatAttendanceTime,
  } from "$lib/attendance/format";
  import type { AttendanceRecord } from "$lib/attendance/types";

  let {
    data,
    caption = "Attendance Records",
    emptyText = "No DTR logs",
    emptyDescription = "Your attendance records will appear here after a completed session.",
  }: {
    data: AttendanceRecord[];
    caption?: string;
    emptyText?: string;
    emptyDescription?: string;
  } = $props();

  const STATUS_LABELS: Record<AttendanceRecord["status"], string> = {
    open: "In progress",
    pending: "Pending",
    approved: "Approved",
    rejected: "Rejected",
  };

  const columns = [
    {
      id: "date",
      label: "Date",
      value: (record: AttendanceRecord) =>
        formatAttendanceDate(record.work_date, record.timezone),
    },
    {
      id: "time-in",
      label: "Time-in",
      value: (record: AttendanceRecord) =>
        formatAttendanceTime(record.started_at, record.timezone),
    },
    {
      id: "time-out",
      label: "Time-out",
      value: (record: AttendanceRecord) =>
        formatAttendanceTime(record.ended_at, record.timezone),
    },
    {
      id: "hours",
      label: "Total Hours",
      value: (record: AttendanceRecord) => formatAttendanceHours(record.hours),
    },
    {
      id: "status",
      label: "Status",
      value: (record: AttendanceRecord) =>
        record.missed_punch ? "Missed punch · correction required" : STATUS_LABELS[record.status],
    },
  ];
</script>

<div class="w-full">
  <DataTable
    {data}
    {columns}
    {caption}
    {emptyText}
    {emptyDescription}
  />
</div>
