<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Input } from "$lib/components/ui/input/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { onDestroy, onMount } from "svelte";
  import { MediaQuery } from "svelte/reactivity";
  import FieldHint from "$lib/components/field-hint.svelte";
  import { TOOLBAR_CONTROL_CLASS, TOOLBAR_FILTER_CLASS } from "$lib/components/toolbar-styles.js";

  const isMobileList = new MediaQuery("max-width: 49.999rem");
  import { goto } from "$app/navigation";
  import { toast } from "svelte-sonner";
  import { payrollApi } from "$lib/payroll/api.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import { formatPeso, payTypeLabel } from "$lib/payroll/pay-type.js";
  import type {
    EmployeeRateOptions,
    PayrollEmployeeProfile,
    UserTaskRate,
  } from "$lib/payroll/types.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import FilterPopover from "$lib/components/filter-popover.svelte";
  import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import XIcon from "@lucide/svelte/icons/x";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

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
  let payTypeFilters = $state<string[]>([]);
  let taskRateFilters = $state<string[]>([]);
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let options = $state<EmployeeRateOptions>({
    workspaces: [],
    users: [],
    task_types: [],
  });

  let editorOpen = $state(false);
  const Ui = $derived(dialogParts());
  let saving = $state(false);
  let editing = $state<PayrollEmployeeProfile | null>(null);
  let savedRates = $state<Record<string, UserTaskRate>>({});
  let isMonthly = $state(false);
  let isTaskBased = $state(false);
  let baseRate = $state("");
  let rateDivisor = $state("313");
  let hoursPerDay = $state("8");
  let assignedRows = $state<Array<{ taskTypeId: string; rate: string }>>([]);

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
      badgeVariant: (employee: PayrollEmployeeProfile) =>
        employee.is_monthly && employee.is_task_based
          ? "success"
          : employee.is_monthly
            ? "info"
            : employee.is_task_based
              ? "soft"
              : "muted",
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

  onMount(() => {
    const stopSync = subscribeEntityInvalidation(
      (entity) =>
        entity === "payroll_employee_profile" ||
        entity === "user_task_rate" ||
        entity === "task_type",
      () => void load(page),
    );
    void (async () => {
      try {
        const boot = await appState.ensureBoot();
        allowed = Boolean(
          boot?.workspace_context?.capabilities?.can_manage_pay_profiles ??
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
    })();
    return stopSync;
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
        { payTypes: payTypeFilters, taskRates: taskRateFilters },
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

  const PAY_TYPE_OPTIONS = [
    { value: "monthly", label: "Monthly" },
    { value: "task_based", label: "Task-based" },
  ];
  const TASK_RATE_OPTIONS = [
    { value: "set", label: "Has task rates" },
    { value: "none", label: "No task rates" },
  ];

  function toggleFilter(
    current: string[],
    value: string,
    checked: boolean,
  ): string[] {
    const next = new Set(current);
    if (checked) next.add(value);
    else next.delete(value);
    return [...next].sort();
  }

  function setPayTypeFilter(value: string, checked: boolean) {
    payTypeFilters = toggleFilter(payTypeFilters, value, checked);
    setPage(1);
  }

  function clearPayTypeFilters() {
    payTypeFilters = [];
    setPage(1);
  }

  function setTaskRateFilter(value: string, checked: boolean) {
    taskRateFilters = toggleFilter(taskRateFilters, value, checked);
    setPage(1);
  }

  function clearTaskRateFilters() {
    taskRateFilters = [];
    setPage(1);
  }

  function text(value: unknown) {
    return value === null || value === undefined ? "" : String(value).trim();
  }

  function defaultRate(taskTypeId: string) {
    return options.task_types.find((taskType) => taskType.id === taskTypeId)?.default_rate;
  }

  function defaultRatePlaceholder(taskTypeId: string) {
    const rate = defaultRate(taskTypeId);
    return rate != null ? `Base: ${formatPeso(rate)}` : "Override (PHP)";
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
          rate: rate.rate == null ? "" : String(rate.rate),
        }));
      isMonthly = employee.is_monthly;
      isTaskBased = employee.is_task_based;
      baseRate = employee.base_rate != null ? String(employee.base_rate) : "";
      rateDivisor = String(employee.rate_divisor);
      hoursPerDay = String(employee.hours_per_day);
      formErrors.clearAll();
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

  const formErrors = createFormErrors();

  async function save() {
    if (!editing) return;
    const employee = editing;
    formErrors.clearAll();
    let valid = true;
    if (isMonthly) {
      valid = formErrors.requirePositiveNumber("baseRate", baseRate, "Monthly base", { allowZero: true }) && valid;
    }
    if (assignedRows.some(({ taskTypeId, rate }) => !(Number(text(rate) || defaultRate(taskTypeId)) > 0))) {
      formErrors.setError("taskRates", "Set a rate above zero for every assigned task type.");
      valid = false;
    }
    if (!valid) return;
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
        const overrideText = text(rate);
        const amount = overrideText ? Number(overrideText) : null;
        const savedOverrideText = saved?.rate == null ? "" : String(saved.rate);
        if (!saved || overrideText !== savedOverrideText || !saved.is_assigned) {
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
  <div class="page-canvas page-canvas-flat" data-layout-label="Employees canvas">
    <div class="page-canvas-scroll scroll-fade no-scrollbar">
  <div class="flex flex-col gap-6">
    {#snippet pageTitle()}
      <span class="inline-flex items-center gap-1.5">
        Employees
        {#if isMobileList.current}
          <FieldHint label="Employees" class="size-8 [&_svg]:size-5">
            Set how each employee is paid. Monthly pay uses attendance and a base salary. Task-based pay uses approved work at the rate set for each task type. Both can apply to one employee.
          </FieldHint>
        {/if}
      </span>
    {/snippet}
    <PageHeader
      title={pageTitle}
      subtitle={isMobileList.current ? undefined : "Set how each employee is paid. Monthly pay uses attendance and a base salary. Task-based pay uses approved work at the rate set for each task type. Both can apply to one employee."}
    />


  <div class="flex flex-col gap-3">
    <DataTableToolbar
      label="Filter Employees"
      searchLabel="Search Employees"
      placeholder="Search name, username, or email..."
      searchClass="{TOOLBAR_CONTROL_CLASS} bg-card"
      value={search}
      onsearch={(value) => {
        search = value;
        queueSearch();
      }}
    >
      <div class="flex flex-wrap items-center gap-2">
        <FilterPopover
          label="Pay Type"
          triggerClass={TOOLBAR_FILTER_CLASS}
          options={PAY_TYPE_OPTIONS}
          selected={payTypeFilters}
          onchange={setPayTypeFilter}
          onclear={clearPayTypeFilters}
        />
        <FilterPopover
          label="Task Rates"
          triggerClass={TOOLBAR_FILTER_CLASS}
          options={TASK_RATE_OPTIONS}
          selected={taskRateFilters}
          onchange={setTaskRateFilter}
          onclear={clearTaskRateFilters}
        />
      </div>
    </DataTableToolbar>

    {#if error}
      <div class="p-8 text-center" role="alert">
        <p class="font-medium text-destructive">Could Not Load Employees</p>
        <p class="mt-1 text-sm text-foreground/60">{error}</p>
        <Button size="sm"
          type="button"
          class="mt-4"
          onclick={() => load(page)}
        >
          Try Again
        </Button>
      </div>
    {:else if loading}
      <div
        class="flex items-center justify-center gap-2 p-8 text-sm text-foreground/60"
        aria-live="polite"
      >
        <Spinner class="size-4" />
        Loading employees…
      </div>
    {:else}
      <DataTable
        data={employees}
        {columns}
        timeAgo={(row) => row.updated_at}
        mobileColumns={["pay-type", "task-rates"]}
        hideMobileDetailLabels
        mobileRowActions={false}
        onRowClick={isMobileList.current ? openEdit : undefined}
        caption="Employees"
        emptyText={appliedSearch || payTypeFilters.length || taskRateFilters.length
          ? "No matching employees"
          : "No employees yet"}
        emptyDescription={appliedSearch || payTypeFilters.length || taskRateFilters.length
          ? "Try another search or filter."
          : "Employees appear here once they have an account."}
        emptyCtaLabel={!appliedSearch && !payTypeFilters.length && !taskRateFilters.length && appState.isSystemAdmin
          ? "Add User"
          : undefined}
        emptyCtaHref="/admin"
      >
        {#snippet rowActions(employee: PayrollEmployeeProfile)}
          <Button variant="ghost" size="icon-sm"
            type="button"
            aria-label={`Edit ${employee.full_name}`}
            onclick={() => openEdit(employee)}
          >
            <PencilIcon size={15} aria-hidden="true" />
          </Button>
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
  </div>
    </div>
  </div>
{/if}

<ResponsiveDialog bind:open={editorOpen} class="sm:max-w-lg" labelledBy="employee-title">
  {#snippet body()}
    <form
      id="employee-form"
      class="flex flex-col gap-5"
      onsubmit={(event) => {
        event.preventDefault();
        save();
      }} novalidate>
      <Ui.Header class="max-[49.999rem]:p-0 max-[49.999rem]:pb-2">
        <Ui.Title id="employee-title">
          {editing?.full_name ?? "Employee"}
        </Ui.Title>
        <Ui.Description class="max-[49.999rem]:hidden">
          Pay type and pay basis apply to payroll. Task rates apply when that
          work is approved.
        </Ui.Description>
      </Ui.Header>

      <Field.Set class="w-full py-2">
        <Field.Legend variant="label">Pay type</Field.Legend>
        <Field.Field orientation="horizontal">
          <Checkbox id="emp-is-monthly" bind:checked={isMonthly} />
          <Field.Label for="emp-is-monthly" class="font-normal">Monthly salary (attendance and base pay)</Field.Label>
        </Field.Field>
        <Field.Field orientation="horizontal">
          <Checkbox id="emp-is-task-based" bind:checked={isTaskBased} />
          <Field.Label for="emp-is-task-based" class="font-normal">Task-based pay (approved work)</Field.Label>
        </Field.Field>
      </Field.Set>

      <div class="grid gap-4 sm:grid-cols-3">
        <Field.Field data-invalid={!!formErrors.errors.baseRate || undefined}>
          <Field.Label for="emp-monthly-base">Monthly base (PHP)</Field.Label>
          <Input
            id="emp-monthly-base"
            class="text-sm"
            type="number"
            min="0"
            step="0.01"
            bind:value={baseRate}
            placeholder="0.00"
            disabled={!isMonthly}
            required={isMonthly}
            aria-invalid={!!formErrors.errors.baseRate || undefined}
            aria-describedby={formErrors.errors.baseRate ? "emp-base-error" : undefined}
            oninput={() => formErrors.clearError("baseRate")}
          />
          <FormError errors={formErrors.errors} field="baseRate" id="emp-base-error" />
        </Field.Field>
        <Field.Field>
          <Field.Label for="emp-rate-divisor">Rate divisor</Field.Label>
          <Input
            id="emp-rate-divisor"
            class="text-sm"
            type="number"
            min="1"
            max="366"
            step="1"
            bind:value={rateDivisor}
            disabled={!isMonthly}
          />
        </Field.Field>
        <Field.Field>
          <Field.Label for="emp-hours-per-day">Hours per day</Field.Label>
          <Input
            id="emp-hours-per-day"
            class="text-sm"
            type="number"
            min="0.01"
            step="0.01"
            bind:value={hoursPerDay}
            disabled={!isMonthly}
          />
        </Field.Field>
      </div>

      <section class="flex flex-col gap-3" aria-labelledby="task-rates-title">
        <div class="flex items-center justify-between gap-3">
          <div class="flex items-center gap-1">
            <h3 id="task-rates-title" class="text-sm font-semibold">
              Task types
            </h3>
            <FieldHint label="task type rates">
              Leave a rate blank to use the task type's base rate. Enter an
              amount only when this employee needs an override.
            </FieldHint>
          </div>
          <Select.Root
            type="single"
            value=""
            items={options.task_types
              .filter((taskType) => !assignedRows.some((row) => row.taskTypeId === taskType.id))
              .map((taskType) => ({ value: taskType.id, label: taskType.name ?? "" }))}
            onValueChange={(v) => {
              if (v)
                assignedRows = [
                  ...assignedRows,
                  { taskTypeId: v, rate: "" },
                ];
            }}
          >
            <Select.Trigger class="min-w-0 w-56" aria-label="Add task type">
              <Select.Value placeholder="Add task type…" />
            </Select.Trigger>
            <Select.Content>
              {#each options.task_types.filter((taskType) => !assignedRows.some((row) => row.taskTypeId === taskType.id)) as taskType (taskType.id)}
                <Select.Item value={taskType.id} label={taskType.name ?? ""}>{taskType.name}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
        </div>
        <FormError errors={formErrors.errors} field="taskRates" />
        {#if assignedRows.length === 0}
          <Empty.Root class="border px-3 py-4">
            <Empty.Header>
              <Empty.Title>No task types yet</Empty.Title>
              <Empty.Description>
                Add one above to let this employee take that work.
              </Empty.Description>
            </Empty.Header>
          </Empty.Root>
        {:else}
          <Item.Group
            class="gap-0 has-data-[size=sm]:gap-0 divide-y divide-border rounded-xl border border-border"
          >
            {#each assignedRows as row, index (row.taskTypeId)}
              <Item.Root role="listitem" size="sm" class="rounded-none py-1.5">
                <Item.Content class="min-w-0">
                  <Item.Title class="w-full truncate">
                    {options.task_types.find(
                      (taskType) => taskType.id === row.taskTypeId,
                    )?.name ?? row.taskTypeId}
                  </Item.Title>
                </Item.Content>
                <Item.Actions class="ml-auto shrink-0 gap-2">
                  <Input
                    type="number"
                    min="0.01"
                    step="0.01"
                    class="w-36 text-sm"
                    aria-label={`${options.task_types.find(
                      (taskType) => taskType.id === row.taskTypeId,
                    )?.name ?? "Task type"} override rate`}
                    bind:value={assignedRows[index].rate}
                    placeholder={defaultRatePlaceholder(row.taskTypeId)}
                  />
                  <Button variant="ghost" size="icon-sm"
                    type="button"
                    aria-label="Remove task type"
                    onclick={() =>
                      (assignedRows = assignedRows.filter((_, i) => i !== index))}
                  >
                    <XIcon size={15} aria-hidden="true" />
                  </Button>
                </Item.Actions>
              </Item.Root>
            {/each}
          </Item.Group>
        {/if}
      </section>
    </form>
  {/snippet}

  {#snippet footer()}
    <Ui.Footer>
      <Button variant={isMobileDialog() ? "outline" : "ghost"}
        type="button"
        class="max-[49.999rem]:w-full"
        onclick={() => (editorOpen = false)}
      >
        Cancel
      </Button>
      <Button type="submit" form="employee-form" disabled={saving} class="max-[49.999rem]:order-first max-[49.999rem]:w-full">
        {saving ? "Saving…" : "Save changes"}
      </Button>
    </Ui.Footer>
  {/snippet}
</ResponsiveDialog>
