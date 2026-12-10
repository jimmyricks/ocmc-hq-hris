<script lang="ts">
  import { onDestroy, onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { toast } from "$lib/notifications";
  import { payrollApi } from "$lib/payroll/api.js";
  import { payTypeLabel } from "$lib/payroll/pay-type.js";
  import type {
    EmployeeRateOptions,
    PayrollEmployeeProfile,
    UserTaskRate,
  } from "$lib/payroll/types.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import XIcon from "@lucide/svelte/icons/x";

  const appState = useAppState();
  let allowed = $state(false);
  let employees = $state<PayrollEmployeeProfile[]>([]);
  let page = $state(appState.tablePage("employees"));
  let pageSize = $state(25);
  let total = $state(0);
  let loading = $state(true);
  let error = $state("");
  let search = $state("");
  let appliedSearch = $state("");
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let options = $state<EmployeeRateOptions>({
    workspaces: [],
    users: [],
    task_types: [],
  });

  let editorOpen = $state(false);
  let saving = $state(false);
  let editing = $state<PayrollEmployeeProfile | null>(null);
  let savedRates = $state<Record<string, UserTaskRate>>({});
  let isMonthly = $state(false);
  let isTaskBased = $state(false);
  let baseRate = $state("");
  let rateDivisor = $state("313");
  let hoursPerDay = $state("8");
  let assignedRows = $state<Array<{ taskTypeId: string; rate: string }>>([]);
  let addTaskTypeId = $state("");

  const columns = [
    {
      id: "name",
      label: "Employee",
      value: (employee: PayrollEmployeeProfile) => employee.full_name,
      description: (employee: PayrollEmployeeProfile) => employee.email,
      sortable: false,
    },
    {
      id: "pay-type",
      label: "Pay Type",
      value: (employee: PayrollEmployeeProfile) => payTypeLabel(employee),
      sortable: false,
    },
    {
      id: "base-rate",
      label: "Monthly Base",
      value: (employee: PayrollEmployeeProfile) =>
        employee.is_monthly ? formatPeso(employee.base_rate) : "—",
      sortable: false,
    },
    {
      id: "task-rates",
      label: "Task Rates",
      value: (employee: PayrollEmployeeProfile) =>
        `${employee.task_rate_count} of ${options.task_types.length}`,
      sortable: false,
    },
  ];

  onMount(async () => {
    try {
      const boot = await appState.ensureBoot();
      allowed = Boolean(
        boot?.workspace_context?.capabilities?.can_view_hr_directory,
      );
      if (!allowed) {
        await goto("/dashboard");
        return;
      }
      options = await payrollApi.getEmployeeRateOptions();
      await load(page);
    } catch {
      await goto("/dashboard");
    }
  });

  onDestroy(() => clearTimeout(searchTimer));

  async function load(targetPage = page) {
    loading = true;
    error = "";
    try {
      const result = await payrollApi.getEmployeePayProfilesPage(
        targetPage,
        pageSize,
        appliedSearch,
      );
      if (!result.items.length && result.total > 0 && targetPage > 1) {
        return load(Math.ceil(result.total / pageSize));
      }
      employees = result.items;
      total = result.total;
      page = result.page;
      appState.rememberTablePage("employees", page);
    } catch (err: any) {
      error = err.message || "Could not load employees";
    } finally {
      loading = false;
    }
  }

  function setPage(next: number) {
    page = next;
    appState.rememberTablePage("employees", next);
    void load(next);
  }

  function queueSearch() {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      appliedSearch = search.trim();
      setPage(1);
    }, 300);
  }

  function text(value: unknown) {
    return value === null || value === undefined ? "" : String(value).trim();
  }

  function formatPeso(value: number | string | null | undefined) {
    if (value === null || value === undefined || value === "") return "—";
    return `₱${Number(value).toLocaleString(undefined, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  }

  async function openEdit(employee: PayrollEmployeeProfile) {
    try {
      const rates = await payrollApi.getEmployeeTaskRates(employee.id);
      editing = employee;
      savedRates = Object.fromEntries(
        rates.map((rate) => [rate.task_type_id, rate]),
      );
      assignedRows = rates
        .filter((rate) => rate.is_assigned)
        .map((rate) => ({
          taskTypeId: rate.task_type_id,
          rate: String(rate.rate),
        }));
      isMonthly = employee.is_monthly;
      isTaskBased = employee.is_task_based;
      baseRate = employee.base_rate != null ? String(employee.base_rate) : "";
      rateDivisor = String(employee.rate_divisor);
      hoursPerDay = String(employee.hours_per_day);
      editorOpen = true;
    } catch (err: any) {
      toast.error(err.message || "Could not load this employee's task rates");
    }
  }

  function profileChanged() {
    if (!editing) return false;
    return (
      isMonthly !== editing.is_monthly ||
      isTaskBased !== editing.is_task_based ||
      text(baseRate) !==
        (editing.base_rate != null ? String(editing.base_rate) : "") ||
      text(rateDivisor) !== String(editing.rate_divisor) ||
      text(hoursPerDay) !== String(editing.hours_per_day)
    );
  }

  async function save() {
    if (!editing) return;
    const employee = editing;
    if (assignedRows.some(({ rate }) => !(Number(text(rate)) > 0))) {
      toast.error("Set a rate above zero for every assigned task type");
      return;
    }
    const assignedIds = new Set(assignedRows.map((row) => row.taskTypeId));
    const removed = Object.values(savedRates).filter(
      (rate) => !assignedIds.has(rate.task_type_id),
    );
    saving = true;
    try {
      if (profileChanged()) {
        await payrollApi.updateEmployeeProfile(employee.id, {
          is_monthly: isMonthly,
          is_task_based: isTaskBased,
          base_rate: isMonthly ? text(baseRate) || null : null,
          rate_divisor: Number(rateDivisor),
          hours_per_day: text(hoursPerDay),
        });
      }
      for (const rate of removed) {
        await payrollApi.deleteEmployeeRate(rate.id);
      }
      for (const { taskTypeId, rate } of assignedRows) {
        const saved = savedRates[taskTypeId];
        const amount = Number(text(rate));
        if (!saved || amount !== Number(saved.rate) || !saved.is_assigned) {
          await payrollApi.saveEmployeeRate(
            {
              user_id: employee.id,
              task_type_id: taskTypeId,
              rate: amount,
              is_assigned: true,
            },
            saved?.id,
          );
        }
      }
      toast.success(`Saved ${employee.full_name}`);
      editorOpen = false;
      await load(page);
    } catch (err: any) {
      toast.error(err.message || "Could not save this employee");
    } finally {
      saving = false;
    }
  }
</script>

<svelte:head>
  <title>Employees · OCMC HQ</title>
  <meta
    name="description"
    content="Set each employee's pay type, pay basis, and task rates."
  />
</svelte:head>

{#if allowed}
  <div class="flex flex-col gap-6">
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">Employees</h1>
        <p class="mt-1 max-w-2xl text-sm text-base-content/60">
          Set how each employee is paid. Monthly pay uses attendance and a base
          salary. Task-based pay uses approved work at the rate set for each
          task type. Both can apply to one employee.
        </p>
      </div>
      <a class="btn btn-outline btn-sm" href="/task-types">
        Task Types
      </a>
    </header>

    <DataTableToolbar
      label="Filter Employees"
      searchLabel="Search Employees"
      placeholder="Search name, username, or email..."
      value={search}
      onsearch={(value) => {
        search = value;
        queueSearch();
      }}
    />

    {#if error}
      <div class="p-8 text-center" role="alert">
        <p class="font-medium text-error">Could Not Load Employees</p>
        <p class="mt-1 text-sm text-base-content/60">{error}</p>
        <button
          type="button"
          class="btn btn-primary btn-sm mt-4"
          onclick={() => load(page)}
        >
          Try Again
        </button>
      </div>
    {:else if loading}
      <div
        class="flex items-center justify-center gap-2 p-8 text-sm text-base-content/60"
        aria-live="polite"
      >
        <span class="loading loading-spinner loading-sm"></span>
        Loading employees…
      </div>
    {:else}
      <DataTable
        data={employees}
        {columns}
        mobileColumns={["pay-type", "task-rates"]}
        caption="Employees"
        emptyText={appliedSearch ? "No matching employees" : "No employees yet"}
        emptyDescription={appliedSearch
          ? "Try another name or email."
          : "Employees appear here once they have an account."}
      >
        {#snippet rowActions(employee: PayrollEmployeeProfile)}
          <button
            type="button"
            class="btn btn-ghost btn-sm btn-square"
            aria-label={`Edit ${employee.full_name}`}
            onclick={() => openEdit(employee)}
          >
            <PencilIcon size={15} aria-hidden="true" />
          </button>
        {/snippet}
      </DataTable>
    {/if}
    <Pagination
      size="sm"
      hideSummaryOnMobile
      {page}
      {pageSize}
      {total}
      {loading}
      pageSizeOptions={[10, 25, 50, 100]}
      onchange={setPage}
      onpagesizechange={(size) => {
        pageSize = size;
        setPage(1);
      }}
    />
  </div>
{/if}

<Dialog.Root bind:open={editorOpen}>
  <Dialog.Content class="max-w-3xl" aria-labelledby="employee-title">
    <form
      class="flex flex-col gap-5"
      onsubmit={(event) => {
        event.preventDefault();
        save();
      }}
    >
      <Dialog.Header>
        <Dialog.Title id="employee-title">
          {editing?.full_name ?? "Employee"}
        </Dialog.Title>
        <Dialog.Description>
          Pay type and pay basis apply to payroll. Task rates apply when that
          work is approved.
        </Dialog.Description>
      </Dialog.Header>

      <fieldset class="fieldset w-full py-2">
        <legend class="text-sm font-semibold">Pay type</legend>
        <label class="label">
          <input
            type="checkbox"
            checked={isMonthly}
            class="checkbox checkbox-sm"
          />
          Monthly salary (attendance and base pay)
        </label>
        <label class="label">
          <input
            type="checkbox"
            checked={isTaskBased}
            class="checkbox checkbox-sm"
          />
          Task-based pay (approved work)
        </label>
      </fieldset>

      <div class="grid gap-4 sm:grid-cols-3">
        <label class="flex flex-col gap-1 text-sm font-medium">
          Monthly base (PHP)
          <input
            type="number"
            min="0"
            step="0.01"
            class="input border-base-300 w-full input-sm"
            bind:value={baseRate}
            placeholder="0.00"
            disabled={!isMonthly}
          />
        </label>
        <label class="flex flex-col gap-1 text-sm font-medium">
          Rate divisor
          <input
            type="number"
            min="1"
            max="366"
            step="1"
            class="input border-base-300 w-full input-sm"
            bind:value={rateDivisor}
            disabled={!isMonthly}
          />
        </label>
        <label class="flex flex-col gap-1 text-sm font-medium">
          Hours per day
          <input
            type="number"
            min="0.01"
            step="0.01"
            class="input border-base-300 w-full input-sm"
            bind:value={hoursPerDay}
            disabled={!isMonthly}
          />
        </label>
      </div>

      <section class="flex flex-col gap-3" aria-labelledby="task-rates-title">
        <div class="flex items-center justify-between gap-3">
          <h3 id="task-rates-title" class="text-sm font-semibold">
            Task types
          </h3>
          <select
            class="select select-sm w-56"
            aria-label="Add task type"
            bind:value={addTaskTypeId}
            onchange={() => {
              if (addTaskTypeId)
                assignedRows = [
                  ...assignedRows,
                  { taskTypeId: addTaskTypeId, rate: "" },
                ];
              addTaskTypeId = "";
            }}
          >
            <option value="">Add task type…</option>
            {#each options.task_types.filter((taskType) => !assignedRows.some((row) => row.taskTypeId === taskType.id)) as taskType (taskType.id)}
              <option value={taskType.id}>{taskType.name}</option>
            {/each}
          </select>
        </div>
        {#if assignedRows.length === 0}
          <p
            class="rounded-box border border-dashed border-base-300 px-3 py-4 text-sm text-base-content/60"
          >
            No task types yet. Add one above to let this employee take that
            work.
          </p>
        {:else}
          <ul
            class="flex flex-col divide-y divide-base-300 rounded-box border border-base-300"
          >
            {#each assignedRows as row, index (row.taskTypeId)}
              <li
                class="grid grid-cols-[1fr_9rem_auto] items-center gap-3 px-3 py-2"
              >
                <span class="text-sm font-medium">
                  {options.task_types.find(
                    (taskType) => taskType.id === row.taskTypeId,
                  )?.name ?? row.taskTypeId}
                </span>
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  aria-label="Rate"
                  class="input border-base-300 w-full input-sm"
                  bind:value={assignedRows[index].rate}
                  placeholder="Rate (PHP)"
                />
                <button
                  type="button"
                  class="btn btn-ghost btn-sm btn-square"
                  aria-label="Remove task type"
                  onclick={() =>
                    (assignedRows = assignedRows.filter((_, i) => i !== index))}
                >
                  <XIcon size={15} aria-hidden="true" />
                </button>
              </li>
            {/each}
          </ul>
        {/if}
      </section>

      <Dialog.Footer>
        <button
          type="button"
          class="btn btn-ghost btn-sm"
          onclick={() => (editorOpen = false)}
        >
          Cancel
        </button>
        <button type="submit" class="btn btn-primary btn-sm" disabled={saving}>
          {saving ? "Saving…" : "Save changes"}
        </button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>
