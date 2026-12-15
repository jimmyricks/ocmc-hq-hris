<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Input } from "$lib/components/ui/input/index.js";
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import { getToken } from "$lib/auth";
  import { auditApi, type AuditLogFilters, type ErrorLogFilters, type WorkflowLedgerFilters } from "$lib/audit/api.js";
  import type { AuditLog, ErrorLogDetail, ErrorLogEntry, WorkflowLedgerEntry } from "$lib/audit/types.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";

  const appState = useAppState();
  let tab = $state("audit");
  let loading = $state(false);
  let error = $state("");

  let auditFilters = $state<AuditLogFilters>({
    reference_entity: "",
    reference_id: "",
    action: "",
    actor_id: "",
    date_from: "",
    date_to: "",
  });
  let auditResult = $state({
    total: 0,
    page: 1,
    page_size: 50,
    items: [] as AuditLog[],
  });
  let auditPage = $state(appState.tablePage("audit-logs"));
  let auditLoaded = $state(false);

  let ledgerFilters = $state<WorkflowLedgerFilters>({
    entity_type: "",
    record_id: "",
    action: "",
    changed_by: "",
    date_from: "",
    date_to: "",
  });
  let ledgerResult = $state({
    total: 0,
    page: 1,
    page_size: 50,
    items: [] as WorkflowLedgerEntry[],
  });
  let ledgerPage = $state(appState.tablePage("audit-ledger"));
  let ledgerLoaded = $state(false);

  let errorFilters = $state<ErrorLogFilters>({
    date_from: "",
    date_to: "",
  });
  let errorResult = $state({
    total: 0,
    page: 1,
    page_size: 50,
    items: [] as ErrorLogEntry[],
  });
  let errorPage = $state(appState.tablePage("audit-errors"));
  let errorLoaded = $state(false);

  let auditDetailOpen = $state(false);
  let auditDetail = $state<AuditLog | null>(null);
  let auditDetailLoading = $state(false);

  let errorDetailOpen = $state(false);
  let errorDetail = $state<ErrorLogDetail | null>(null);
  let errorDetailLoading = $state(false);

  let ledgerDetailOpen = $state(false);
  let ledgerDetail = $state<WorkflowLedgerEntry | null>(null);

  function formatDateTime(value: string | null | undefined) {
    if (!value) return "—";
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? value
      : date.toLocaleString(undefined, {
          month: "short",
          day: "numeric",
          year: "numeric",
          hour: "numeric",
          minute: "2-digit",
        });
  }

  const auditColumns = [
    {
      id: "time",
      label: "Timestamp",
      value: (record: AuditLog) => formatDateTime(record.timestamp),
    },
    { id: "action", label: "Action", value: (record: AuditLog) => record.action ?? "" },
    { id: "entity", label: "Entity", value: (record: AuditLog) => record.reference_entity ?? "" },
    { id: "reference", label: "Reference ID", value: (record: AuditLog) => record.reference_id ?? "" },
    { id: "actor", label: "Actor", value: (record: AuditLog) => record.actor_id ?? "" },
  ];

  const ledgerColumns = [
    {
      id: "time",
      label: "Time",
      value: (entry: WorkflowLedgerEntry) => formatDateTime(entry.changed_at),
    },
    { id: "entity", label: "Entity", value: (entry: WorkflowLedgerEntry) => entry.entity_type ?? "" },
    { id: "record", label: "Record", value: (entry: WorkflowLedgerEntry) => entry.record_id ?? "" },
    {
      id: "transition",
      label: "Transition",
      value: (entry: WorkflowLedgerEntry) =>
        `${entry.previous_state ?? "—"} → ${entry.next_state ?? ""}`,
    },
    { id: "action", label: "Action", value: (entry: WorkflowLedgerEntry) => entry.action ?? "" },
    {
      id: "actor",
      label: "Changed By",
      value: (entry: WorkflowLedgerEntry) =>
        entry.changed_by_name ?? entry.changed_by ?? "System",
    },
  ];

  const errorColumns = [
    {
      id: "time",
      label: "Timestamp",
      value: (entry: ErrorLogEntry) => formatDateTime(entry.created_at),
    },
    {
      id: "status",
      label: "Status",
      value: (entry: ErrorLogEntry) => (entry.status == null ? "—" : String(entry.status)),
      badgeVariant: (entry: ErrorLogEntry) =>
        (entry.status ?? 0) >= 500
          ? "destructive"
          : (entry.status ?? 0) >= 400
            ? "warning"
            : "secondary",
    },
    { id: "title", label: "Title", value: (entry: ErrorLogEntry) => entry.title ?? entry.id },
    { id: "message", label: "Message", value: (entry: ErrorLogEntry) => entry.message ?? "" },
  ];

  async function loadAudit(page = auditPage) {
    loading = true;
    error = "";
    try {
      const result = await auditApi.getAuditLogs(auditFilters, page, auditResult.page_size);
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadAudit(Math.ceil(result.total / result.page_size));
      }
      auditResult = result;
      auditPage = result.page;
      appState.rememberTablePage("audit-logs", auditPage);
    } catch (err: any) {
      error = err.message || "Failed to load audit logs";
    } finally {
      loading = false;
      auditLoaded = true;
    }
  }

  async function loadLedger(page = ledgerPage) {
    loading = true;
    error = "";
    try {
      const result = await auditApi.getWorkflowLedger(ledgerFilters, page, ledgerResult.page_size);
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadLedger(Math.ceil(result.total / result.page_size));
      }
      ledgerResult = result;
      ledgerPage = result.page;
      appState.rememberTablePage("audit-ledger", ledgerPage);
    } catch (err: any) {
      error = err.message || "Failed to load workflow ledger";
    } finally {
      loading = false;
      ledgerLoaded = true;
    }
  }

  async function loadErrors(page = errorPage) {
    loading = true;
    error = "";
    try {
      const result = await auditApi.getErrorLogs(errorFilters, page, errorResult.page_size);
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadErrors(Math.ceil(result.total / result.page_size));
      }
      errorResult = result;
      errorPage = result.page;
      appState.rememberTablePage("audit-errors", errorPage);
    } catch (err: any) {
      error = err.message || "Failed to load error logs";
    } finally {
      loading = false;
      errorLoaded = true;
    }
  }

  function setAuditPage(page: number) {
    auditPage = page;
    appState.rememberTablePage("audit-logs", page);
    void loadAudit(page);
  }

  function setLedgerPage(page: number) {
    ledgerPage = page;
    appState.rememberTablePage("audit-ledger", page);
    void loadLedger(page);
  }

  function setErrorPage(page: number) {
    errorPage = page;
    appState.rememberTablePage("audit-errors", page);
    void loadErrors(page);
  }

  async function openAuditDetail(record: AuditLog) {
    auditDetail = record;
    auditDetailLoading = true;
    auditDetailOpen = true;
    try {
      auditDetail = await auditApi.getAuditLog(record.id);
    } catch (err: any) {
      error = err.message || "Failed to load audit log details";
    } finally {
      auditDetailLoading = false;
    }
  }

  function openLedgerDetail(entry: WorkflowLedgerEntry) {
    ledgerDetail = entry;
    ledgerDetailOpen = true;
  }

  async function openErrorDetail(entry: ErrorLogEntry) {
    errorDetail = entry as unknown as ErrorLogDetail;
    errorDetailLoading = true;
    errorDetailOpen = true;
    try {
      errorDetail = await auditApi.getErrorLog(entry.id);
    } catch (err: any) {
      error = err.message || "Failed to load error details";
    } finally {
      errorDetailLoading = false;
    }
  }

  function prettyJson(value: unknown) {
    if (value === null || value === undefined) return "—";
    if (typeof value === "string") {
      try {
        return JSON.stringify(JSON.parse(value), null, 2);
      } catch {
        return value;
      }
    }
    return JSON.stringify(value, null, 2);
  }

  $effect(() => {
    if (tab === "audit" && !auditLoaded) void loadAudit(auditPage);
    if (tab === "ledger" && !ledgerLoaded) void loadLedger(ledgerPage);
    if (tab === "errors" && !errorLoaded) void loadErrors(errorPage);
  });

  onMount(() => {
    if (!getToken()) void goto("/login");
  });
</script>

<div class="flex flex-col gap-6">
  <PageHeader title="Audit & Ledger" />

  {#if error}
    <p class="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
      {error}
    </p>
  {/if}

  <Tabs.Root bind:value={tab}>
    <Tabs.List class="grid w-full max-w-lg grid-cols-3">
      <Tabs.Trigger value="audit">Audit Logs</Tabs.Trigger>
      <Tabs.Trigger value="ledger">Ledger</Tabs.Trigger>
      <Tabs.Trigger value="errors">Errors</Tabs.Trigger>
    </Tabs.List>

    <Tabs.Content value="audit" class="flex flex-col gap-4 pt-4">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Field.Field>
          <Field.Label for="audit-entity">Entity</Field.Label>
          <Input id="audit-entity" bind:value={auditFilters.reference_entity} placeholder="e.g. task" />
        </Field.Field>
        <Field.Field>
          <Field.Label for="audit-ref">Reference ID</Field.Label>
          <Input id="audit-ref" bind:value={auditFilters.reference_id} />
        </Field.Field>
        <Field.Field>
          <Field.Label for="audit-action">Action</Field.Label>
          <Input id="audit-action" bind:value={auditFilters.action} placeholder="e.g. create" />
        </Field.Field>
        <Field.Field>
          <Field.Label for="audit-actor">Actor ID</Field.Label>
          <Input id="audit-actor" bind:value={auditFilters.actor_id} />
        </Field.Field>
        <div class="flex items-end">
          <Button size="sm" type="button" onclick={() => setAuditPage(1)} disabled={loading}>Search</Button>
        </div>
      </div>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="audit-from">From</Field.Label>
          <DatePicker id="audit-from" label="From Date" value={auditFilters.date_from} onValueChange={(value) => (auditFilters.date_from = value)} />
        </Field.Field>
        <Field.Field>
          <Field.Label for="audit-to">To</Field.Label>
          <DatePicker id="audit-to" label="To Date" value={auditFilters.date_to} onValueChange={(value) => (auditFilters.date_to = value)} />
        </Field.Field>
      </div>

      <p class="text-sm text-foreground/60">Total: {auditResult.total}</p>

      {#if !auditLoaded && auditResult.items.length === 0}
        <Card.Root class="flex min-h-48 items-center justify-center py-0">
          <span class="inline-block animate-spin rounded-full border-2 border-current border-t-transparent text-primary size-8" role="status" aria-label="Loading"></span>
        </Card.Root>
      {:else}
        <DataTable
          data={auditResult.items}
          columns={auditColumns}
          caption="Audit Logs"
          onRowClick={openAuditDetail}
          emptyText="No audit logs found"
          emptyDescription="Audit activity matching these filters will appear here."
        />
        <Pagination
          page={auditPage}
          pageSize={auditResult.page_size}
          total={auditResult.total}
          {loading}
          pageSizeOptions={[25, 50, 100]}
          onchange={setAuditPage}
          onpagesizechange={(size) => {
            auditResult.page_size = size;
            setAuditPage(1);
          }}
        />
      {/if}
    </Tabs.Content>

    <Tabs.Content value="ledger" class="flex flex-col gap-4 pt-4">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Field.Field>
          <Field.Label for="ledger-entity">Entity</Field.Label>
          <Input id="ledger-entity" bind:value={ledgerFilters.entity_type} placeholder="e.g. task" />
        </Field.Field>
        <Field.Field>
          <Field.Label for="ledger-record">Record ID</Field.Label>
          <Input id="ledger-record" bind:value={ledgerFilters.record_id} />
        </Field.Field>
        <Field.Field>
          <Field.Label for="ledger-action">Action</Field.Label>
          <Input id="ledger-action" bind:value={ledgerFilters.action} placeholder="e.g. approve" />
        </Field.Field>
        <Field.Field>
          <Field.Label for="ledger-actor">Changed By</Field.Label>
          <Input id="ledger-actor" bind:value={ledgerFilters.changed_by} />
        </Field.Field>
        <div class="flex items-end">
          <Button size="sm" type="button" onclick={() => setLedgerPage(1)} disabled={loading}>Search</Button>
        </div>
      </div>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="ledger-from">From</Field.Label>
          <DatePicker id="ledger-from" label="From Date" value={ledgerFilters.date_from} onValueChange={(value) => (ledgerFilters.date_from = value)} />
        </Field.Field>
        <Field.Field>
          <Field.Label for="ledger-to">To</Field.Label>
          <DatePicker id="ledger-to" label="To Date" value={ledgerFilters.date_to} onValueChange={(value) => (ledgerFilters.date_to = value)} />
        </Field.Field>
      </div>

      <p class="text-sm text-foreground/60">Total: {ledgerResult.total}</p>

      {#if !ledgerLoaded && ledgerResult.items.length === 0}
        <Card.Root class="flex min-h-48 items-center justify-center py-0">
          <span class="inline-block animate-spin rounded-full border-2 border-current border-t-transparent text-primary size-8" role="status" aria-label="Loading"></span>
        </Card.Root>
      {:else}
        <DataTable
          data={ledgerResult.items}
          columns={ledgerColumns}
          caption="Workflow Ledger"
          mobileColumns={["entity", "transition", "actor"]}
          onRowClick={openLedgerDetail}
          emptyText="No workflow transitions found"
          emptyDescription="State changes matching these filters will appear here."
        />
        <Pagination
          page={ledgerPage}
          pageSize={ledgerResult.page_size}
          total={ledgerResult.total}
          {loading}
          pageSizeOptions={[25, 50, 100]}
          onchange={setLedgerPage}
          onpagesizechange={(size) => {
            ledgerResult.page_size = size;
            setLedgerPage(1);
          }}
        />
      {/if}
    </Tabs.Content>

    <Tabs.Content value="errors" class="flex flex-col gap-4 pt-4">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="error-from">From</Field.Label>
          <DatePicker id="error-from" label="From Date" value={errorFilters.date_from} onValueChange={(value) => (errorFilters.date_from = value)} />
        </Field.Field>
        <Field.Field>
          <Field.Label for="error-to">To</Field.Label>
          <DatePicker id="error-to" label="To Date" value={errorFilters.date_to} onValueChange={(value) => (errorFilters.date_to = value)} />
        </Field.Field>
      </div>
      <div class="flex items-end">
        <Button size="sm" type="button" onclick={() => setErrorPage(1)} disabled={loading}>Search</Button>
      </div>

      <p class="text-sm text-foreground/60">Total: {errorResult.total}</p>

      {#if !errorLoaded && errorResult.items.length === 0}
        <Card.Root class="flex min-h-48 items-center justify-center py-0">
          <span class="inline-block animate-spin rounded-full border-2 border-current border-t-transparent text-primary size-8" role="status" aria-label="Loading"></span>
        </Card.Root>
      {:else}
        <DataTable
          data={errorResult.items}
          columns={errorColumns}
          caption="Error Logs"
          onRowClick={openErrorDetail}
          emptyText="No errors recorded"
          emptyDescription="Server errors matching these filters will appear here."
        />
        <Pagination
          page={errorPage}
          pageSize={errorResult.page_size}
          total={errorResult.total}
          {loading}
          pageSizeOptions={[25, 50, 100]}
          onchange={setErrorPage}
          onpagesizechange={(size) => {
            errorResult.page_size = size;
            setErrorPage(1);
          }}
        />
      {/if}
    </Tabs.Content>
  </Tabs.Root>
</div>

<Dialog.Root bind:open={auditDetailOpen}>
  <Dialog.Content class="max-h-[85dvh] overflow-y-auto sm:max-w-2xl">
    <Dialog.Header>
      <Dialog.Title>Audit Log Detail</Dialog.Title>
      <Dialog.Description>
        {auditDetail ? `${auditDetail.action ?? "Event"} on ${auditDetail.reference_entity ?? "record"} ${auditDetail.reference_id ?? ""}` : "Loading..."}
      </Dialog.Description>
    </Dialog.Header>
    {#if auditDetail}
      {#if auditDetailLoading}
        <p class="py-2 text-sm text-foreground/60">Loading details...</p>
      {/if}
      <div class="flex flex-col gap-4 py-2 text-sm">
        <dl class="grid grid-cols-[7rem_1fr] gap-x-4 gap-y-1">
          <dt class="text-foreground/60">ID</dt><dd class="font-mono text-xs">{auditDetail.id}</dd>
          <dt class="text-foreground/60">Timestamp</dt><dd>{formatDateTime(auditDetail.timestamp)}</dd>
          <dt class="text-foreground/60">Action</dt><dd>{auditDetail.action ?? "—"}</dd>
          <dt class="text-foreground/60">Entity</dt><dd>{auditDetail.reference_entity ?? "—"}</dd>
          <dt class="text-foreground/60">Reference</dt><dd class="font-mono text-xs break-all">{auditDetail.reference_id ?? "—"}</dd>
          <dt class="text-foreground/60">Actor</dt><dd class="font-mono text-xs break-all">{auditDetail.actor_id ?? "—"}</dd>
          <dt class="text-foreground/60">IP Address</dt><dd>{auditDetail.ip_address ?? "—"}</dd>
          <dt class="text-foreground/60">Created</dt><dd>{formatDateTime(auditDetail.created_at)}</dd>
        </dl>
        <div>
          <div class="mb-1 text-foreground/60">Old values</div>
          <pre class="max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs">{prettyJson(auditDetail.old_values)}</pre>
        </div>
        <div>
          <div class="mb-1 text-foreground/60">New values</div>
          <pre class="max-h-64 overflow-auto rounded-md bg-muted p-3 text-xs">{prettyJson(auditDetail.new_values)}</pre>
        </div>
      </div>
    {/if}
    <Dialog.Footer>
      <Button variant="outline" size="sm" type="button" onclick={() => (auditDetailOpen = false)}>Close</Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<Dialog.Root bind:open={ledgerDetailOpen}>
  <Dialog.Content class="max-h-[85dvh] overflow-y-auto sm:max-w-2xl">
    <Dialog.Header>
      <Dialog.Title>Workflow Transition</Dialog.Title>
      <Dialog.Description>
        {ledgerDetail ? `${ledgerDetail.entity_type ?? "Record"} ${ledgerDetail.record_id ?? ""}` : ""}
      </Dialog.Description>
    </Dialog.Header>
    {#if ledgerDetail}
      <div class="flex flex-col gap-4 py-2 text-sm">
        <dl class="grid grid-cols-[7rem_1fr] gap-x-4 gap-y-1">
          <dt class="text-foreground/60">ID</dt><dd class="font-mono text-xs">{ledgerDetail.id}</dd>
          <dt class="text-foreground/60">Time</dt><dd>{formatDateTime(ledgerDetail.changed_at)}</dd>
          <dt class="text-foreground/60">Entity</dt><dd>{ledgerDetail.entity_type ?? "—"}</dd>
          <dt class="text-foreground/60">Record</dt><dd class="font-mono text-xs break-all">{ledgerDetail.record_id ?? "—"}</dd>
          <dt class="text-foreground/60">From</dt><dd>{ledgerDetail.previous_state ?? "—"}</dd>
          <dt class="text-foreground/60">To</dt><dd>{ledgerDetail.next_state ?? "—"}</dd>
          <dt class="text-foreground/60">Action</dt><dd>{ledgerDetail.action ?? "—"}</dd>
          <dt class="text-foreground/60">Changed By</dt><dd class="font-mono text-xs break-all">{ledgerDetail.changed_by ?? "—"}{ledgerDetail.changed_by_name ? ` (${ledgerDetail.changed_by_name})` : ""}</dd>
          <dt class="text-foreground/60">Triggered By</dt><dd class="font-mono text-xs break-all">{ledgerDetail.triggered_by_entity_type || ledgerDetail.triggered_by_record_id ? `${ledgerDetail.triggered_by_entity_type ?? ""} ${ledgerDetail.triggered_by_record_id ?? ""}` : "—"}</dd>
        </dl>
        {#if ledgerDetail.notes}
          <div>
            <div class="mb-1 text-foreground/60">Notes</div>
            <p class="rounded-md bg-muted p-3 text-sm whitespace-pre-wrap">{ledgerDetail.notes}</p>
          </div>
        {/if}
      </div>
    {/if}
    <Dialog.Footer>
      <Button variant="outline" size="sm" type="button" onclick={() => (ledgerDetailOpen = false)}>Close</Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>

<Dialog.Root bind:open={errorDetailOpen}>
  <Dialog.Content class="max-h-[85dvh] overflow-y-auto sm:max-w-2xl">
    <Dialog.Header>
      <Dialog.Title>Error Detail</Dialog.Title>
      <Dialog.Description>
        {errorDetail ? `${errorDetail.status ?? ""} ${errorDetail.title ?? ""}`.trim() : "Loading..."}
      </Dialog.Description>
    </Dialog.Header>
    {#if errorDetail}
      {#if errorDetailLoading}
        <p class="py-2 text-sm text-foreground/60">Loading details...</p>
      {/if}
      <div class="flex flex-col gap-4 py-2 text-sm">
        <dl class="grid grid-cols-[7rem_1fr] gap-x-4 gap-y-1">
          <dt class="text-foreground/60">ID</dt><dd class="font-mono text-xs">{errorDetail.id}</dd>
          <dt class="text-foreground/60">Timestamp</dt><dd>{formatDateTime(errorDetail.created_at)}</dd>
          <dt class="text-foreground/60">Status</dt><dd>{errorDetail.status ?? "—"}</dd>
          <dt class="text-foreground/60">Title</dt><dd>{errorDetail.title ?? "—"}</dd>
        </dl>
        <div>
          <div class="mb-1 text-foreground/60">Message</div>
          <pre class="max-h-96 overflow-auto rounded-md bg-muted p-3 text-xs whitespace-pre-wrap break-all">{errorDetail.message ?? "—"}</pre>
        </div>
      </div>
    {/if}
    <Dialog.Footer>
      <Button variant="outline" size="sm" type="button" onclick={() => (errorDetailOpen = false)}>Close</Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>
