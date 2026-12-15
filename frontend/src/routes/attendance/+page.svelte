<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { createQuery } from "@tanstack/svelte-query";
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { attendanceApi } from "$lib/attendance/api";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { queryKeys } from "$lib/api/query-keys";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/attendance-data-table.svelte";
  import DateTimePicker from "$lib/components/ui/date-time-picker.svelte";
  import { toast } from "svelte-sonner";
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

  const correctionErrors = createFormErrors();

  async function submitCorrection(event: SubmitEvent) {
    event.preventDefault();
    const record = correctionRecords.find((entry) => entry.id === correctionRecordId);
    if (!record) return;
    correctionErrors.clearAll();
    let valid = true;
    if (!correctionStartedAt || !correctionEndedAt) {
      correctionErrors.setError("times", "Choose both proposed times.");
      valid = false;
    }
    if (!correctionErrors.requireText("reason", correctionReason, "Reason")) {
      valid = false;
    }
    if (!valid) return;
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
  <PageHeader title="DTR / Logs">
    {#snippet icon()}
      <ClockIcon class="size-5 text-primary" aria-hidden="true" />
    {/snippet}
  </PageHeader>

  {#if attendanceQuery.isPending}
    <div class="flex min-h-40 items-center justify-center">
      <Spinner class="size-7" />
    </div>
  {:else if attendanceQuery.isError}
    <Alert.Root variant="destructive">
      {attendanceQuery.error instanceof Error
        ? attendanceQuery.error.message
        : "DTR logs could not load."}
    </Alert.Root>
  {:else if attendanceQuery.data}
    <DataTable data={attendanceQuery.data.items} />
    {#if correctionRecords.length > 0}
      <Card.Root role="region" class="p-5" aria-labelledby="attendance-correction-heading">
        <h2 id="attendance-correction-heading" class="text-lg font-semibold">Request an Attendance Correction</h2>
        <p class="mt-1 text-sm text-foreground/70">
          Proposed times are interpreted in the workplace timezone shown for the selected record. HR must approve before the record changes.
        </p>
        <form class="mt-4 grid gap-4 md:grid-cols-2" onsubmit={submitCorrection} novalidate>
          <Field.Field>
            <Field.Label for="correction-record">Attendance Record</Field.Label>
            <Select.Root
              type="single"
              value={correctionRecordId}
              onValueChange={(v) => setCorrectionRecord(v)}
              items={correctionRecords.map((record) => ({
                value: record.id,
                label: `${record.work_date} · ${record.missed_punch ? "Missed punch" : record.status}`,
              }))}
            >
              <Select.Trigger id="correction-record" size="sm" class="w-full min-w-0">
                <Select.Value placeholder="Select a DTR" />
              </Select.Trigger>
              <Select.Content>
                {#each correctionRecords as record (record.id)}
                  <Select.Item value={record.id} label={`${record.work_date} · ${record.missed_punch ? "Missed punch" : record.status}`}>
                    {record.work_date} · {record.missed_punch ? "Missed punch" : record.status}
                  </Select.Item>
                {/each}
              </Select.Content>
            </Select.Root>
          </Field.Field>
          <div class="text-sm text-foreground/70 md:self-end">
            Time zone: {correctionRecords.find((record) => record.id === correctionRecordId)?.timezone ?? "Select a DTR"}
          </div>
          <Field.Field>
            <Field.Label for="correction-started-at">Proposed Time-in</Field.Label>
            <DateTimePicker id="correction-started-at" label="Proposed Time-in" bind:value={correctionStartedAt} />
          </Field.Field>
          <Field.Field>
            <Field.Label for="correction-ended-at">Proposed Time-out</Field.Label>
            <DateTimePicker id="correction-ended-at" label="Proposed Time-out" bind:value={correctionEndedAt} />
          </Field.Field>
          <div class="md:col-span-2">
            <FormError errors={correctionErrors.errors} field="times" />
          </div>
          <Field.Field class="md:col-span-2" data-invalid={!!correctionErrors.errors.reason || undefined}>
            <Field.Label for="correction-reason">Reason</Field.Label>
            <Textarea id="correction-reason" class="min-h-20" bind:value={correctionReason} maxlength={1000} required aria-invalid={!!correctionErrors.errors.reason || undefined} oninput={() => correctionErrors.clearError("reason")}></Textarea>
            <FormError errors={correctionErrors.errors} field="reason" />
          </Field.Field>
          <div class="md:col-span-2">
            <Button size="sm" type="submit" disabled={savingCorrection || !correctionRecordId}>
              {savingCorrection ? "Sending…" : "Send to HR"}
            </Button>
          </div>
        </form>
      </Card.Root>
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
