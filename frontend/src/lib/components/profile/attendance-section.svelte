<script lang="ts">
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { attendanceApi } from "$lib/attendance/api";
  import type { AttendanceRecord } from "$lib/attendance/types";
  import { toast } from "$lib/notifications";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/attendance-data-table.svelte";
  import ClockIcon from "@lucide/svelte/icons/clock";

  let records = $state<AttendanceRecord[]>([]);
  let loading = $state(true);
  let page = $state(1);
  let pageSize = $state(25);
  let total = $state(0);

  async function load() {
    loading = true;
    try {
      const result = await attendanceApi.getMine(page, pageSize);
      records = result.items;
      total = result.total;
      page = result.page;
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "DTR logs could not load.",
      );
    } finally {
      loading = false;
    }
  }

  onMount(async () => {
    if (!getToken()) {
      await goto("/login");
      return;
    }
    await load();
  });
</script>

<section class="flex flex-col gap-4" aria-labelledby="attendance-heading">
  <header class="flex items-center gap-2.5">
    <ClockIcon class="size-5 text-primary" aria-hidden="true" />
    <div>
      <h2 id="attendance-heading" class="text-xl font-semibold tracking-tight">
        Attendance
      </h2>
      <p class="mt-1 text-sm text-base-content/60">
        Your attendance records.
      </p>
    </div>
  </header>

  {#if loading}
    <div class="flex min-h-40 items-center justify-center">
      <span class="loading loading-spinner loading-sm text-primary size-7" role="status" aria-label="Loading"></span>
    </div>
  {:else}
    <DataTable
      data={records}
      emptyText="No attendance records"
      emptyDescription="Your attendance records will appear here after a completed session."
    />
    <Pagination
      {page}
      {pageSize}
      {total}
      {loading}
      pageSizeOptions={[10, 25, 50, 100]}
      onchange={(nextPage) => {
        page = nextPage;
        void load();
      }}
      onpagesizechange={(size) => {
        pageSize = size;
        page = 1;
        void load();
      }}
    />
  {/if}
</section>
