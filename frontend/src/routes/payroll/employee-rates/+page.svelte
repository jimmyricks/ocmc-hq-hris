<script lang="ts">
  import { defaults, superForm } from "sveltekit-superforms/client";
  import { zod4Client } from "sveltekit-superforms/adapters";
  import { onMount } from "svelte";
  import { payrollApi } from "$lib/payroll/api.js";
  import { employeeRateSchema } from "$lib/schemas/payroll.js";
  import type {
    EmployeeRateOptions,
    UserTaskRate,
  } from "$lib/payroll/types.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import PencilIcon from "@lucide/svelte/icons/pencil";

  const appState = useAppState();
  const rateAdapter = zod4Client(employeeRateSchema);
  const rateSuperform = superForm(
    defaults(
      { workspace_id: "", user_id: "", task_type_id: "", rate: 0 },
      rateAdapter,
    ),
    {
      SPA: true,
      id: "employee-rate-form",
      validators: rateAdapter,
      validationMethod: "onsubmit",
    },
  );
  let rates = $state<UserTaskRate[]>([]);
  let ratesPage = $state(appState.tablePage("employee-rates"));
  let ratesPageSize = $state(25);
  let ratesTotal = $state(0);
  let options = $state<EmployeeRateOptions>({
    workspaces: [],
    users: [],
    task_types: [],
  });
  let summary = $state<{
    period_count: number;
    entry_count: number;
    approved_submission_count: number;
    payroll_total: number;
    invoice_total: number;
  } | null>(null);
  let loading = $state(true);
  let saving = $state(false);
  let error = $state("");
  let filter = $state("");
  let workspaceFilters = $state<string[]>([]);
  let appliedFilter = $state("");
  let filterTimer: ReturnType<typeof setTimeout> | undefined;
  let editorOpen = $state(false);
  let editingId = $state<string | null>(null);
  let workspaceId = $state("");
  let userId = $state("");
  let taskTypeId = $state("");
  let rateValue = $state("");

  const availableUsers = $derived(
    options.users.filter((user) => user.workspace_ids.includes(workspaceId)),
  );
  const availableTaskTypes = $derived(
    options.task_types.filter(
      (taskType) => taskType.workspace_id === workspaceId,
    ),
  );
  const workspaceFilterOptions = $derived(
    options.workspaces.map((workspace) => ({
      value: workspace.id,
      label: workspace.name,
    })),
  );
  const visibleRates = $derived(
    rates.filter(
      (record) =>
        !workspaceFilters.length ||
        workspaceFilters.includes(record.workspace_id),
    ),
  );

  onMount(() => {
    void loadRates(ratesPage);
    void loadReferenceData();
    return () => clearTimeout(filterTimer);
  });

  async function loadReferenceData() {
    try {
      const [choices, payrollSummary] = await Promise.all([
        payrollApi.getEmployeeRateOptions(),
        payrollApi.getHrSummary(),
      ]);
      options = choices;
      summary = payrollSummary;
    } catch (err) {
      error =
        err instanceof Error ? err.message : "Could not load rate options";
    }
  }

  async function loadRates(page = ratesPage) {
    loading = true;
    error = "";
    try {
      const result = await payrollApi.getEmployeeRatesPage(
        page,
        ratesPageSize,
        appliedFilter,
        workspaceFilters,
      );
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadRates(Math.ceil(result.total / ratesPageSize));
      }
      rates = result.items;
      ratesTotal = result.total;
      ratesPage = result.page;
      appState.rememberTablePage("employee-rates", ratesPage);
    } catch (err) {
      error =
        err instanceof Error ? err.message : "Could not load employee rates";
    } finally {
      loading = false;
    }
  }

  function setRatesPage(page: number) {
    ratesPage = page;
    appState.rememberTablePage("employee-rates", page);
    void loadRates(page);
  }

  function queueSearch() {
    clearTimeout(filterTimer);
    filterTimer = setTimeout(() => {
      appliedFilter = filter.trim();
      setRatesPage(1);
    }, 300);
  }

  function workspaceName(id: string) {
    return (
      options.workspaces.find((workspace) => workspace.id === id)?.name ?? id
    );
  }

  function userName(id: string) {
    const user = options.users.find((item) => item.id === id);
    return user ? `${user.full_name} (${user.email})` : id;
  }

  function taskTypeName(id: string) {
    return options.task_types.find((item) => item.id === id)?.name ?? id;
  }

  function openCreate() {
    editingId = null;
    workspaceId = options.workspaces[0]?.id ?? "";
    userId = "";
    taskTypeId = "";
    rateValue = "";
    editorOpen = true;
  }

  function openEdit(record: UserTaskRate) {
    editingId = record.id;
    workspaceId = record.workspace_id;
    userId = record.user_id;
    taskTypeId = record.task_type_id;
    rateValue = String(record.rate);
    editorOpen = true;
  }

  async function save() {
    const amount = Number(rateValue);
    rateSuperform.form.set({
      workspace_id: workspaceId,
      user_id: userId,
      task_type_id: taskTypeId,
      rate: amount,
    });
    const validation = await rateSuperform.validateForm({ update: true });
    if (!validation.valid) {
      error = "Check the workspace, employee, task type, and rate.";
      return;
    }
    saving = true;
    error = "";
    try {
      await payrollApi.saveEmployeeRate(
        {
          workspace_id: workspaceId,
          user_id: userId,
          task_type_id: taskTypeId,
          rate: amount,
        },
        editingId ?? undefined,
      );
      editorOpen = false;
      await loadRates(ratesPage);
    } catch (err) {
      error =
        err instanceof Error ? err.message : "Could not save employee rate";
    } finally {
      saving = false;
    }
  }

  async function remove(record: UserTaskRate) {
    if (
      !confirm(
        `Remove ${taskTypeName(record.task_type_id)} override for ${userName(record.user_id)}?`,
      )
    ) {
      return;
    }
    try {
      await payrollApi.deleteEmployeeRate(record.id);
      await loadRates(ratesPage);
    } catch (err) {
      error =
        err instanceof Error ? err.message : "Could not delete employee rate";
    }
  }
</script>

<svelte:head>
  <title>Employee Rates · OCMC HQ</title>
  <meta
    name="description"
    content="Manage workspace-specific employee pay overrides and review global payroll totals."
  />
</svelte:head>

<div class="flex w-full min-w-0 flex-col gap-6">
  <header class="flex flex-wrap items-end justify-between gap-4">
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Employee Rate Overrides</h1>
      <p class="mt-1 max-w-2xl text-sm text-base-content/60">
        Set an employee-specific rate. Approved work keeps its saved rate.
      </p>
    </div>
    <div class="flex gap-2">
      <a class="btn btn-outline btn-sm" href="/payroll/tasks-rates"
        >Task Type Defaults</a
      >
      <button type="button" onclick={openCreate} class="btn btn-primary btn-sm">
        <PlusIcon size={16} />
        Add Override
      </button>
    </div>
  </header>

  {#if error}
    <div class="alert alert-error" role="alert">
      <span>{error}</span>
      <button
        class="btn btn-ghost btn-sm"
        type="button"
        onclick={() => (error = "")}>Dismiss</button
      >
    </div>
  {/if}

  {#if summary}
    <section
      class="stats stats-vertical w-full border border-base-300 bg-base-100 shadow-sm sm:stats-horizontal"
      aria-label="Global Payroll Summary"
    >
      <div class="stat">
        <div class="stat-title">Payroll Periods</div>
        <div class="stat-value text-2xl">{summary.period_count}</div>
      </div>
      <div class="stat">
        <div class="stat-title">Payroll Entries</div>
        <div class="stat-value text-2xl">{summary.entry_count}</div>
      </div>
      <div class="stat">
        <div class="stat-title">Approved Submissions</div>
        <div class="stat-value text-2xl">
          {summary.approved_submission_count}
        </div>
      </div>
      <div class="stat">
        <div class="stat-title">Payroll / Invoices</div>
        <div class="stat-value text-xl">
          ₱{Number(summary.payroll_total).toLocaleString(undefined, {
            minimumFractionDigits: 2,
          })}
        </div>
        <div class="stat-desc">
          Invoice total ₱{Number(summary.invoice_total).toLocaleString(
            undefined,
            { minimumFractionDigits: 2 },
          )}
        </div>
      </div>
    </section>
  {/if}

  <section
    class="overflow-hidden rounded-box border border-base-300 bg-base-100"
  >
    <div class="border-b border-base-300 p-4">
      <h2 class="mb-3 font-semibold">Rate Breakdown</h2>
      <DataTableToolbar
        label="Filter Employee Rate Overrides"
        searchLabel="Search Employee Rates"
        placeholder="Search employees, tasks, workspaces..."
        value={filter}
        onsearch={(value) => {
          filter = value;
          queueSearch();
        }}
      >
        <DataTableFilter
          label="Workspace"
          options={workspaceFilterOptions}
          selected={workspaceFilters}
          onclear={() => {
            workspaceFilters = [];
            setRatesPage(1);
          }}
          onchange={(value, checked) => {
            workspaceFilters = checked
              ? [...workspaceFilters, value]
              : workspaceFilters.filter((workspace) => workspace !== value);
            setRatesPage(1);
          }}
        />
      </DataTableToolbar>
    </div>

    {#if loading}
      <div
        class="p-8 text-center text-sm text-base-content/60"
        aria-live="polite"
      >
        Loading payroll rates…
      </div>
    {:else}
      <DataTableFrame
        caption="Employee Rate Overrides"
        class="rounded-none border-0"
      >
        <table class="table table-zebra data-table-responsive">
          <caption class="sr-only">Employee Rate Overrides</caption>
          <thead>
            <tr>
              <th>Employee</th>
              <th>Workspace</th>
              <th>Task Type</th>
              <th class="text-right">Override</th>
              <th><span class="sr-only">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            {#each visibleRates as record (record.id)}
              <tr>
                <td>
                  <div class="data-table-desktop-value font-medium">{userName(record.user_id)}</div>
                  <div class="data-table-mobile-summary">
                    <span class="font-medium">{userName(record.user_id)}</span>
                    <div class="flex flex-wrap gap-x-3 gap-y-1 text-sm text-base-content/65">
                      <span>{workspaceName(record.workspace_id)}</span>
                      <span>{taskTypeName(record.task_type_id)}</span>
                      <span>₱{Number(record.rate).toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>
                    </div>
                    <div class="join">
                      <button class="btn btn-ghost btn-sm join-item" type="button" aria-label="Edit Rate" onclick={() => openEdit(record)}><PencilIcon size={15} /></button>
                      <button class="btn btn-ghost btn-sm text-error join-item" type="button" aria-label="Delete Rate" onclick={() => remove(record)}><Trash2Icon size={15} /></button>
                    </div>
                  </div>
                </td>
                <td>{workspaceName(record.workspace_id)}</td>
                <td>{taskTypeName(record.task_type_id)}</td>
                <td class="text-right font-semibold tabular-nums">
                  ₱{Number(record.rate).toLocaleString(undefined, {
                    minimumFractionDigits: 2,
                  })}
                </td>
                <td class="text-right">
                  <div class="join">
                    <button
                      class="btn btn-ghost btn-sm join-item"
                      type="button"
                      aria-label="Edit Rate"
                      onclick={() => openEdit(record)}
                    >
                      <PencilIcon size={15} />
                    </button>
                    <button
                      class="btn btn-ghost btn-sm text-error join-item"
                      type="button"
                      aria-label="Delete Rate"
                      onclick={() => remove(record)}
                    >
                      <Trash2Icon size={15} />
                    </button>
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan={5} class="text-center">
                  <DataTableEmptyState
                    title={workspaceFilters.length
                      ? "No matching employee overrides"
                      : "No employee overrides found"}
                    description={workspaceFilters.length
                      ? "Try another workspace filter."
                      : "Workspace defaults apply until you add an override."}
                  />
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </DataTableFrame>
      <Pagination
        page={ratesPage}
        pageSize={ratesPageSize}
        total={ratesTotal}
        {loading}
        pageSizeOptions={[10, 25, 50, 100]}
        onchange={setRatesPage}
        onpagesizechange={(size) => {
          ratesPageSize = size;
          setRatesPage(1);
        }}
      />
    {/if}
  </section>
</div>

{#if editorOpen}
  <div class="modal modal-open" role="presentation">
    <button
      class="modal-backdrop"
      aria-label="Close Rate Editor"
      onclick={() => (editorOpen = false)}
    ></button>
    <dialog
      open
      class="modal-box max-w-xl"
      aria-labelledby="employee-rate-title"
    >
      <h2 id="employee-rate-title" class="text-xl font-bold">
        {editingId ? "Edit employee override" : "Add employee override"}
      </h2>
      <p class="mb-5 mt-1 text-sm text-base-content/60">
        Changing this rate affects future approvals only.
      </p>
      <form
        class="flex flex-col gap-4"
        onsubmit={(event) => {
          event.preventDefault();
          save();
        }}
      >
        <label class="form-control gap-1">
          <span class="label-text font-medium">Workspace</span>
          <select
            class="select select-sm select-bordered"
            bind:value={workspaceId}
            onchange={() => {
              userId = "";
              taskTypeId = "";
            }}
            required
          >
            <option value="" disabled>Select Workspace</option>
            {#each options.workspaces as workspace (workspace.id)}
              <option value={workspace.id}>{workspace.name}</option>
            {/each}
          </select>
        </label>
        <label class="form-control gap-1">
          <span class="label-text font-medium">Employee</span>
          <select class="select select-sm select-bordered" bind:value={userId} required>
            <option value="" disabled>Select Employee</option>
            {#each availableUsers as employee (employee.id)}
              <option value={employee.id}
                >{employee.full_name} - {employee.email}</option
              >
            {/each}
          </select>
        </label>
        <label class="form-control gap-1">
          <span class="label-text font-medium">Task Type</span>
          <select
            class="select select-sm select-bordered"
            bind:value={taskTypeId}
            required
          >
            <option value="" disabled>Select Task Type</option>
            {#each availableTaskTypes as taskType (taskType.id)}
              <option value={taskType.id}>{taskType.name}</option>
            {/each}
          </select>
        </label>
        <label class="form-control gap-1">
          <span class="label-text font-medium">Override Rate (PHP)</span>
          <Input
            type="number"
            min="0.01"
            step="0.01"
            bind:value={rateValue}
            placeholder="0.00"
            required
          />
        </label>
        <div class="modal-action">
          <button
            class="btn btn-sm btn-ghost"
            type="button"
            onclick={() => (editorOpen = false)}>Cancel</button
          >
          <button
            type="button"
            disabled={saving}
            class="btn btn-primary btn-sm"
          >
            {saving ? "Saving…" : editingId ? "Save changes" : "Add override"}
          </button>
        </div>
      </form>
    </dialog>
  </div>
{/if}
