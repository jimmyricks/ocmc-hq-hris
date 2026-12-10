<script lang="ts">
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import { getToken } from "$lib/auth";
  import { auditApi } from "$lib/audit/api.js";
  import type { AuditLog, Ledger } from "$lib/audit/types.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";

  const appState = useAppState();
  let tab = $state("audit");
  let loading = $state(false);
  let error = $state("");

  let auditFilters = $state({
    reference_entity: "",
    reference_id: "",
    action: "",
    actor_id: "",
    date_from: "",
    date_to: "",
  });
  let auditResult = $state<{
    total: number;
    page: number;
    page_size: number;
    items: AuditLog[];
  }>({ total: 0, page: 1, page_size: 50, items: [] });
  let auditPage = $state(appState.tablePage("audit-logs"));

  let ledgerFilters = $state({
    user_id: "",
    entry_type: "",
    reference_entity: "",
    period_from: "",
    period_to: "",
  });
  let ledgerResult = $state<{
    total: number;
    page: number;
    page_size: number;
    items: Ledger[];
  }>({ total: 0, page: 1, page_size: 50, items: [] });
  let ledgerPage = $state(appState.tablePage("audit-ledger"));

  const ledgerSummary = $derived(() => {
    const items = ledgerResult.items;
    let credits = 0;
    let debits = 0;
    for (const item of items) {
      const amount = Number(item.amount) || 0;
      if (item.entry_type === "credit") credits += amount;
      else if (item.entry_type === "debit") debits += amount;
    }
    return {
      count: items.length,
      credits: Math.round(credits * 100) / 100,
      debits: Math.round(debits * 100) / 100,
      balance: Math.round((credits - debits) * 100) / 100,
    };
  });

  async function loadAudit(page = auditPage) {
    loading = true;
    error = "";
    try {
      const result = await auditApi.getAuditLogs(
        auditFilters,
        page,
        auditResult.page_size,
      );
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
    }
  }

  async function loadLedger(page = ledgerPage) {
    loading = true;
    error = "";
    try {
      const result = await auditApi.getLedger(
        ledgerFilters,
        page,
        ledgerResult.page_size,
      );
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadLedger(Math.ceil(result.total / result.page_size));
      }
      ledgerResult = result;
      ledgerPage = result.page;
      appState.rememberTablePage("audit-ledger", ledgerPage);
    } catch (err: any) {
      error = err.message || "Failed to load ledger";
    } finally {
      loading = false;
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

  onMount(() => {
    if (!getToken()) {
      void goto("/login");
      return;
    }
    void loadAudit(auditPage);
    void loadLedger(ledgerPage);
  });
</script>

<div class="flex flex-col gap-6">
  <div class="flex flex-wrap items-end justify-between gap-4">
    <h1 class="text-2xl font-bold tracking-tight">Audit & Ledger</h1>
  </div>

  {#if error}
    <p class="rounded-md bg-error/10 p-3 text-sm text-error">
      {error}
    </p>
  {/if}

  <Tabs.Root bind:value={tab}>
    <Tabs.List class="grid w-full max-w-md grid-cols-2">
      <Tabs.Trigger value="audit">Audit Logs</Tabs.Trigger>
      <Tabs.Trigger value="ledger">Ledger</Tabs.Trigger>
    </Tabs.List>

    <Tabs.Content value="audit" class="flex flex-col gap-4 pt-4">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="audit-entity"
            >Entity</label
          >
          <input
            id="audit-entity"
            class="input border-base-300 w-full input-sm"
            bind:value={auditFilters.reference_entity}
            placeholder="e.g. task"
          />
        </div>
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="audit-ref"
            >Reference ID</label
          >
          <input
            id="audit-ref"
            class="input border-base-300 w-full input-sm"
            bind:value={auditFilters.reference_id}
          />
        </div>
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="audit-action"
            >Action</label
          >
          <input
            id="audit-action"
            class="input border-base-300 w-full input-sm"
            bind:value={auditFilters.action}
            placeholder="e.g. create"
          />
        </div>
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="audit-actor"
            >Actor ID</label
          >
          <input
            id="audit-actor"
            class="input border-base-300 w-full input-sm"
            bind:value={auditFilters.actor_id}
          />
        </div>
        <div class="flex items-end">
          <button type="button" onclick={() => setAuditPage(1)} disabled={loading}
            class="btn btn-primary btn-sm">Search</button>
        </div>
      </div>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="audit-from"
            >From</label
          >
          <DatePicker
            id="audit-from"
            label="From Date"
            value={auditFilters.date_from}
            onValueChange={(value) => (auditFilters.date_from = value)}
          />
        </div>
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="audit-to"
            >To</label
          >
          <DatePicker
            id="audit-to"
            label="To Date"
            value={auditFilters.date_to}
            onValueChange={(value) => (auditFilters.date_to = value)}
          />
        </div>
      </div>

      <p class="text-sm text-base-content/60">Total: {auditResult.total}</p>

      <section class="flex flex-col gap-3">
        <DataTableFrame caption="Audit Logs">
        <table class="table table-zebra data-table-responsive">
          <thead>
            <tr>
              <th class="w-[180px]">Timestamp</th>
              <th>Action</th>
              <th>Entity</th>
              <th>Reference ID</th>
              <th>Actor</th>
              <th class="w-[200px]">Old Values</th>
              <th class="w-[200px]">New Values</th>
            </tr>
          </thead>
          <tbody>
            {#each auditResult.items as record (record.id)}
              <tr>
                <td>
                  <span class="data-table-desktop-value text-xs">{record.timestamp}</span>
                  <span class="data-table-mobile-summary text-sm font-medium">{record.timestamp}</span>
                  <div class="data-table-mobile-summary flex-wrap gap-x-3 gap-y-1 text-sm text-base-content/65">
                    <span>{record.action}</span>
                    <span>{record.reference_entity}</span>
                    <span>{record.reference_id}</span>
                    <span>{record.actor_id}</span>
                  </div>
                </td>
                <td>{record.action}</td>
                <td>{record.reference_entity}</td>
                <td class="truncate max-w-[120px]"
                  >{record.reference_id}</td
                >
                <td class="truncate max-w-[120px]"
                  >{record.actor_id}</td
                >
                <td>
                  {#if record.old_values}
                    <pre
                      class="text-xs max-w-[200px] overflow-x-auto">{JSON.stringify(
                        record.old_values,
                        null,
                        2,
                      )}</pre>
                  {/if}
                </td>
                <td>
                  {#if record.new_values}
                    <pre
                      class="text-xs max-w-[200px] overflow-x-auto">{JSON.stringify(
                        record.new_values,
                        null,
                        2,
                      )}</pre>
                  {/if}
                </td>
              </tr>
            {:else}
              <tr>
                <td
                  colspan={7}
                  class="text-center"
                >
                  <DataTableEmptyState
                    title="No audit logs found"
                    description="Audit activity matching these filters will appear here."
                  />
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
        </DataTableFrame>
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
      </section>
    </Tabs.Content>

    <Tabs.Content value="ledger" class="flex flex-col gap-4 pt-4">
      <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="ledger-user"
            >User ID</label
          >
          <input
            id="ledger-user"
            class="input border-base-300 w-full input-sm"
            bind:value={ledgerFilters.user_id}
          />
        </div>
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="ledger-type"
            >Type</label
          >
          <input
            id="ledger-type"
            class="input border-base-300 w-full input-sm"
            bind:value={ledgerFilters.entry_type}
            placeholder="credit or debit"
          />
        </div>
        <div class="fieldset min-w-0 gap-1">
          <label class="label font-semibold text-base-content" for="ledger-entity"
            >Entity</label
          >
          <input
            id="ledger-entity"
            class="input border-base-300 w-full input-sm"
            bind:value={ledgerFilters.reference_entity}
            placeholder="e.g. payroll_entry"
          />
        </div>
        <div class="flex items-end">
          <button type="button" onclick={() => setLedgerPage(1)} disabled={loading}
            class="btn btn-primary btn-sm">Search</button>
        </div>
      </div>

      <div class="grid grid-cols-2 gap-4">
        <div class="fieldset min-w-0 gap-1">
          <label
            class="label font-semibold text-base-content"
            for="ledger-from">Period From</label
          >
          <DatePicker
            id="ledger-from"
            label="Period From"
            value={ledgerFilters.period_from}
            onValueChange={(value) => (ledgerFilters.period_from = value)}
          />
        </div>
        <div class="fieldset min-w-0 gap-1">
          <label
            class="label font-semibold text-base-content"
            for="ledger-to">Period To</label
          >
          <DatePicker
            id="ledger-to"
            label="Period To"
            value={ledgerFilters.period_to}
            onValueChange={(value) => (ledgerFilters.period_to = value)}
          />
        </div>
      </div>

      <div
        class="stats w-full stats-vertical border border-base-300 bg-base-100 lg:stats-horizontal"
      >
        <div class="stat">
          <div class="stat-title">Count</div>
          <div class="stat-value tabular-nums">{ledgerSummary().count}</div>
        </div>
        <div class="stat">
          <div class="stat-title">Credits</div>
          <div class="stat-value tabular-nums text-success">
            {ledgerSummary().credits}
          </div>
        </div>
        <div class="stat">
          <div class="stat-title">Debits</div>
          <div class="stat-value tabular-nums text-error">
            {ledgerSummary().debits}
          </div>
        </div>
        <div class="stat">
          <div class="stat-title">Balance</div>
          <div class="stat-value tabular-nums"
            >{ledgerSummary().balance}</div
          >
        </div>
      </div>

      <p class="text-sm text-base-content/60">Total: {ledgerResult.total}</p>

      <section class="flex flex-col gap-3">
        <DataTableFrame caption="Ledger Entries">
        <table class="table table-zebra data-table-responsive">
          <thead>
            <tr>
              <th class="w-[120px]">Period</th>
              <th>Reference</th>
              <th>User</th>
              <th>Type</th>
              <th class="text-right">Amount</th>
              <th>Description</th>
            </tr>
          </thead>
          <tbody>
            {#each ledgerResult.items as record (record.id)}
              <tr>
                <td>
                  <span class="data-table-desktop-value text-xs">{record.period}</span>
                  <span class="data-table-mobile-summary text-sm font-medium">{record.period}</span>
                  <div class="data-table-mobile-summary flex-wrap gap-x-3 gap-y-1 text-sm text-base-content/65">
                    <span>{record.reference_entity}:{record.reference_id}</span>
                    <span>{record.user_id}</span>
                    <span>{record.entry_type}</span>
                    <span>{Number(record.amount ?? 0).toFixed(2)}</span>
                    <span>{record.description}</span>
                  </div>
                </td>
                <td class="truncate max-w-[140px]">
                  {record.reference_entity}:{record.reference_id}
                </td>
                <td class="truncate max-w-[120px]"
                  >{record.user_id}</td
                >
                <td>{record.entry_type}</td>
                <td class="text-right font-mono">
                  {Number(record.amount ?? 0).toFixed(2)}
                </td>
                <td class="truncate max-w-[240px]"
                  >{record.description}</td
                >
              </tr>
            {:else}
              <tr>
                <td
                  colspan={6}
                  class="text-center"
                >
                  <DataTableEmptyState
                    title="No ledger entries found"
                    description="Ledger entries matching these filters will appear here."
                  />
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
        </DataTableFrame>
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
      </section>
    </Tabs.Content>
  </Tabs.Root>
</div>
