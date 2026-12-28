<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { onMount } from "svelte";
  import { toast } from "svelte-sonner";
  import {
    createTaskType,
    deleteTaskType,
    updateTaskType,
    type TaskTypeCreateBody,
  } from "$lib/api/project-tasks";
  import { payrollApi } from "$lib/payroll/api.js";
  import type { PayrollTaskType } from "$lib/payroll/types.js";
  import { formatPeso } from "$lib/payroll/pay-type.js";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import FilterPopover from "$lib/components/filter-popover.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as AlertDialog from "$lib/components/ui/alert-dialog/index.js";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import XIcon from "@lucide/svelte/icons/x";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";
  import {
    PROJECT_TYPE_LABELS,
    PROJECT_TYPE_OPTIONS,
    type ProjectType,
  } from "$lib/task-manager/project-types.js";

  const UNIT_OPTIONS = [
    { value: "per_task", label: "Per Task" },
    { value: "per_hour", label: "Per Hour" },
    { value: "per_deliverable", label: "Per Deliverable" },
    { value: "per_unit", label: "Per Unit" },
  ];
  const PROJECT_SCOPE_OPTIONS = [
    { value: "shared", label: "All projects" },
    ...PROJECT_TYPE_OPTIONS.map(({ value, label }) => ({ value, label })),
  ];

  const appState = useAppState();
  let records = $state<PayrollTaskType[]>([]);
  let recordsPage = $state(appState.tablePage("task-rates"));
  let recordsPageSize = $state(25);
  let recordsTotal = $state(0);
  let loading = $state(true);
  let error = $state("");
  let search = $state("");
  let appliedSearch = $state("");
  let approvalFilters = $state<string[]>([]);
  let submissionFilters = $state<string[]>([]);
  let unitFilters = $state<string[]>([]);
  let projectTypeFilters = $state<string[]>([]);
  let summary = $state<{
    total: number;
    requires_approval_count: number;
    employee_rate_total: number;
  } | null>(null);
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let modalOpen = $state(false);
  let deleteOpen = $state(false);
  let isEdit = $state(false);
  let editingId = $state<string | null>(null);
  let saving = $state(false);
  let name = $state("");
  let description = $state("");
  let unit = $state<TaskTypeCreateBody["unit"]>("per_task");
  let requiresApproval = $state(true);
  let submissionMode = $state<TaskTypeCreateBody["submission_mode"]>("link");
  let projectScope = $state<"shared" | ProjectType>("shared");
  let defaultRate = $state("");

  const canManageCatalog = $derived(appState.can("task_type", "can_create"));
  const canDeleteCatalog = $derived(appState.can("task_type", "can_delete"));

  onMount(() => {
    void appState.ensureBoot();
    void loadData(recordsPage);
    const stopSync = subscribeEntityInvalidation(
      (entity) => entity === "task_type",
      () => void loadData(recordsPage),
    );
    return () => {
      clearTimeout(searchTimer);
      stopSync();
    };
  });

  const APPROVAL_OPTIONS = [
    { value: "true", label: "Required" },
    { value: "false", label: "Not required" },
  ];
  const SUBMISSION_OPTIONS = [
    { value: "link", label: "External Link" },
    { value: "text", label: "Pasted Text" },
  ];
  const UNIT_FILTER_OPTIONS = UNIT_OPTIONS;

  function requiresApprovalFilter(): boolean | undefined {
    if (approvalFilters.length !== 1) return undefined;
    return approvalFilters[0] === "true";
  }

  function singleFilter(selected: string[]): string | undefined {
    return selected.length === 1 ? selected[0] : undefined;
  }

  function text(value: unknown) {
    return value === null || value === undefined ? "" : String(value).trim();
  }

  function toggleFilter(
    current: string[],
    value: string,
    selected: boolean,
  ): string[] {
    const next = new Set(current);
    if (selected) next.add(value);
    else next.delete(value);
    return [...next].sort();
  }

  const filtersActive = $derived(
    approvalFilters.length > 0 ||
      submissionFilters.length > 0 ||
      unitFilters.length > 0 ||
      projectTypeFilters.length > 0,
  );

  async function loadData(page = recordsPage) {
    loading = true;
    error = "";
    try {
      const result = await payrollApi.getTaskTypesPage(
        page,
        recordsPageSize,
        appliedSearch,
        {
          requiresApproval: requiresApprovalFilter(),
          submissionMode: singleFilter(submissionFilters),
          unit: singleFilter(unitFilters),
          projectType: singleFilter(projectTypeFilters),
        },
      );
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadData(Math.ceil(result.total / recordsPageSize));
      }
      records = result.items;
      recordsTotal = result.total;
      recordsPage = result.page;
      summary = result.summary;
      appState.rememberTablePage("task-rates", recordsPage);
    } catch (err: any) {
      error = err.message || "Failed to load task types";
    } finally {
      loading = false;
    }
  }

  function setRecordsPage(page: number) {
    recordsPage = page;
    appState.rememberTablePage("task-rates", page);
    void loadData(page);
  }

  function queueSearch() {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      appliedSearch = search.trim();
      setRecordsPage(1);
    }, 300);
  }

  function setApprovalFilter(value: string, checked: boolean) {
    approvalFilters = toggleFilter(approvalFilters, value, checked);
    setRecordsPage(1);
  }

  function clearApprovalFilters() {
    approvalFilters = [];
    setRecordsPage(1);
  }

  function setSubmissionFilter(value: string, checked: boolean) {
    submissionFilters = toggleFilter(submissionFilters, value, checked);
    setRecordsPage(1);
  }

  function clearSubmissionFilters() {
    submissionFilters = [];
    setRecordsPage(1);
  }

  function setUnitFilter(value: string, checked: boolean) {
    unitFilters = toggleFilter(unitFilters, value, checked);
    setRecordsPage(1);
  }

  function clearUnitFilters() {
    unitFilters = [];
    setRecordsPage(1);
  }

  function setProjectTypeFilter(value: string, checked: boolean) {
    projectTypeFilters = toggleFilter(projectTypeFilters, value, checked);
    setRecordsPage(1);
  }

  function clearProjectTypeFilters() {
    projectTypeFilters = [];
    setRecordsPage(1);
  }

  function projectScopeLabel(value: string | null | undefined) {
    if (!value) return "All projects";
    return PROJECT_TYPE_LABELS[value as ProjectType] ?? value;
  }

  function unitLabel(value: string | null | undefined) {
    return (
      UNIT_OPTIONS.find((option) => option.value === value)?.label ??
      value ??
      "—"
    );
  }

  const catalogColumns = [
    {
      id: "task-type",
      label: "Task Type",
      value: (record: PayrollTaskType) => record.name,
      description: (record: PayrollTaskType) => record.description ?? "",
      sortable: false,
    },
    {
      id: "project-scope",
      label: "Project Scope",
      value: (record: PayrollTaskType) => projectScopeLabel(record.project_type),
      sortable: false,
    },
    {
      id: "unit",
      label: "Rate Unit",
      value: (record: PayrollTaskType) => unitLabel(record.unit),
      sortable: false,
    },
    {
      id: "submission",
      label: "Submission",
      value: (record: PayrollTaskType) =>
        record.submission_mode === "text" ? "Pasted text" : record.submission_mode === "none" ? "No submission" : "External link",
      sortable: false,
    },
    {
      id: "approval",
      label: "Approval",
      value: (record: PayrollTaskType) =>
        record.requires_approval ? "Required" : "Not required",
      badgeVariant: (record: PayrollTaskType) =>
        record.requires_approval ? "success" : "outline",
      sortable: false,
    },
    {
      id: "default-rate",
      label: "Default Rate",
      value: (record: PayrollTaskType) => formatPeso(record.default_rate),
      sortable: false,
    },
    {
      id: "employees",
      label: "Employees With a Rate",
      value: (record: PayrollTaskType) => String(record.employee_rate_count),
      sortable: false,
    },
  ];

  function openCreate() {
    formErrors.clearAll();
    isEdit = false;
    editingId = null;
    name = "";
    description = "";
    unit = "per_task";
    requiresApproval = true;
    submissionMode = "link";
    projectScope = "shared";
    defaultRate = "";
    modalOpen = true;
  }

  const UNIT_VALUES: TaskTypeCreateBody["unit"][] = ["per_task", "per_hour", "per_deliverable", "per_unit"];
  const SUBMISSION_MODE_VALUES: TaskTypeCreateBody["submission_mode"][] = ["link", "text", "none"];

  function asUnit(value: string | null | undefined): TaskTypeCreateBody["unit"] {
    return UNIT_VALUES.find((option) => option === value) ?? "per_task";
  }

  function asSubmissionMode(value: string | null | undefined): TaskTypeCreateBody["submission_mode"] {
    return SUBMISSION_MODE_VALUES.find((option) => option === value) ?? "link";
  }

  function openEdit(record: PayrollTaskType) {
    isEdit = true;
    editingId = record.id;
    name = record.name ?? "";
    description = record.description ?? "";
    unit = asUnit(record.unit);
    requiresApproval = record.requires_approval ?? true;
    submissionMode = asSubmissionMode(record.submission_mode);
    projectScope = (record.project_type as ProjectType | null) ?? "shared";
    defaultRate = record.default_rate != null ? String(record.default_rate) : "";
    formErrors.clearAll();
    modalOpen = true;
  }

  const formErrors = createFormErrors();

  async function handleSave() {
    formErrors.clearAll();
    const nameValid = formErrors.requireText("name", name, "Task type name");
    const rateText = text(defaultRate);
    const rateValid =
      !rateText ||
      formErrors.requirePositiveNumber("defaultRate", rateText, "Default rate", { allowZero: true });
    if (!nameValid || !rateValid) {
      return;
    }
    saving = true;
    try {
      const data: TaskTypeCreateBody = {
        name: name.trim(),
        description: description.trim() || null,
        unit,
        requires_approval: requiresApproval,
        submission_mode: submissionMode,
        project_type: projectScope === "shared" ? null : projectScope,
        default_rate: rateText ? Number(rateText) : null,
      };
      if (isEdit && editingId) {
        await updateTaskType(editingId, data);
      } else {
        await createTaskType(data);
      }
      toast.success(isEdit ? "Task type updated" : "Task type created");
      await loadData(recordsPage);
      refCache.invalidate("task_types");
      modalOpen = false;
    } catch (err: any) {
      toast.error(err.message || "Failed to save task type");
    } finally {
      saving = false;
    }
  }

  async function handleDelete() {
    if (!editingId) return;
    saving = true;
    try {
      await deleteTaskType(editingId);
      toast.success("Task type deleted");
      await loadData(recordsPage);
      refCache.invalidate("task_types");
      modalOpen = false;
    } catch (err: any) {
      toast.error(err.message || "Failed to delete task type");
    } finally {
      saving = false;
    }
  }
</script>

<svelte:head>
  <title>Task Types · OCMC HQ</title>
  <meta
    name="description"
    content="Maintain the shared task type catalog, its submission format, and approval rule."
  />
</svelte:head>

<div class="flex flex-col gap-6">
  <PageHeader
    title="Task Types"
    subtitle="One catalog shared by every department. Pay is set per employee on the Employees page."
  >
    <Button variant="outline" size="sm" href="/employees">Employees</Button>
    {#if canManageCatalog}
      <Button size="sm" type="button" onclick={openCreate}>
        <PlusIcon size={16} />
        Add Task Type
      </Button>
    {/if}
  </PageHeader>

  <div
    class="grid gap-3 w-full grid-flow-row border border-border bg-card lg:grid-flow-col lg:auto-cols-fr"
    aria-label="Task Type Summary"
  >
    <Card.Root class="grid gap-1 p-4">
      <div class="text-sm text-muted-foreground">Task Types</div>
      <div class="text-2xl font-semibold tabular-nums">
        {summary?.total ?? recordsTotal}
      </div>
      <div class="text-sm text-muted-foreground">
        {filtersActive ? "matching filters" : "in the catalog"}
      </div>
    </Card.Root>
    <Card.Root class="grid gap-1 p-4">
      <div class="text-sm text-muted-foreground">Approval Required</div>
      <div class="text-2xl font-semibold tabular-nums"
        >{summary?.requires_approval_count ??
          records.filter((record) => record.requires_approval).length}</div
      >
      <div class="text-sm text-muted-foreground">
        {filtersActive ? "matching filters" : "in the catalog"}
      </div>
    </Card.Root>
    <Card.Root class="grid gap-1 p-4">
      <div class="text-sm text-muted-foreground">Employee Rates Set</div>
      <div class="text-2xl font-semibold tabular-nums"
        >{summary?.employee_rate_total ??
          records.reduce((total, record) => total + record.employee_rate_count, 0)}</div
      >
      <div class="text-sm text-muted-foreground">
        {filtersActive ? "matching filters" : "in the catalog"}
      </div>
    </Card.Root>
  </div>

  <section class="flex flex-col gap-3" aria-labelledby="catalog-title">
    <header>
      <h2 id="catalog-title" class="font-semibold">Catalog</h2>
    </header>
    <DataTableToolbar
      label="Filter Task Types"
      searchLabel="Search Task Types"
      placeholder="Search task types..."
      value={search}
      onsearch={(value) => {
        search = value;
        queueSearch();
      }}
    >
      <div class="flex flex-wrap items-center gap-2">
        <FilterPopover
          label="Approval"
          options={APPROVAL_OPTIONS}
          selected={approvalFilters}
          onchange={setApprovalFilter}
          onclear={clearApprovalFilters}
        />
        <FilterPopover
          label="Submission"
          options={SUBMISSION_OPTIONS}
          selected={submissionFilters}
          onchange={setSubmissionFilter}
          onclear={clearSubmissionFilters}
        />
        <FilterPopover
          label="Rate Unit"
          options={UNIT_FILTER_OPTIONS}
          selected={unitFilters}
          onchange={setUnitFilter}
          onclear={clearUnitFilters}
        />

        <FilterPopover
          label="Project Scope"
          options={PROJECT_SCOPE_OPTIONS}
          selected={projectTypeFilters}
          onchange={setProjectTypeFilter}
          onclear={clearProjectTypeFilters}
        />
      </div>
    </DataTableToolbar>

    {#if error}
      <div class="p-8 text-center" role="alert">
        <p class="font-medium text-destructive">Could Not Load Task Types</p>
        <p class="mt-1 text-sm text-foreground/60">{error}</p>
        <Button size="sm" type="button" class="mt-4" onclick={() => loadData(recordsPage)}
          >Try Again</Button>
      </div>
    {:else if loading}
      <div
        class="flex items-center justify-center gap-2 p-8 text-sm text-foreground/60"
        aria-live="polite"
      >
        <Spinner class="size-4" />
        Loading task types…
      </div>
    {:else}
      <DataTable
        data={records}
        columns={catalogColumns}
        mobileColumns={["project-scope", "unit", "approval"]}
        caption="Task Types"
        emptyText={appliedSearch || filtersActive
          ? "No matching task types"
          : "No task types yet"}
        emptyDescription={appliedSearch || filtersActive
          ? "Try another search or filter."
          : "Add a task type so it can be assigned and paid."}
        emptyCtaLabel={!appliedSearch && !filtersActive && canManageCatalog
          ? "Add Task Type"
          : undefined}
        onEmptyCta={openCreate}
      >
        {#snippet rowActions(record: PayrollTaskType)}
          {#if canManageCatalog}
            <Button variant="ghost" size="icon-sm"
              type="button"
              aria-label={`Edit ${record.name} task type`}
              onclick={() => openEdit(record)}
            >
              <PencilIcon size={15} aria-hidden="true" />
            </Button>
          {/if}
        {/snippet}
      </DataTable>
    {/if}
    <Pagination
      size="sm"
      hideSummaryOnMobile
      page={recordsPage}
      pageSize={recordsPageSize}
      total={recordsTotal}
      {loading}
      pageSizeOptions={[10, 25, 50, 100]}
      onchange={setRecordsPage}
      onpagesizechange={(size) => {
        recordsPageSize = size;
        setRecordsPage(1);
      }}
    />
  </section>
</div>

<Dialog.Root bind:open={modalOpen}>
  <Dialog.Content class="max-w-xl" aria-labelledby="task-type-title">
    <form
      onsubmit={(event) => {
        event.preventDefault();
        handleSave();
      }} novalidate>
      <Dialog.Close>
        {#snippet child({ props })}
          <Button
            {...props}
            variant="ghost"
            size="icon-sm"
            class="absolute top-2 right-2 rounded-full"
            aria-label="Close Dialog"
          >
            <XIcon />
          </Button>
        {/snippet}
      </Dialog.Close>
      <Dialog.Header>
        <Dialog.Title id="task-type-title">
          {isEdit ? "Edit task type" : "Add a task type"}
        </Dialog.Title>
        <Dialog.Description>
          {isEdit
            ? "Update this task type's details. Rates are set per employee."
            : "Name the task type and set how its work is submitted and approved."}
        </Dialog.Description>
      </Dialog.Header>

      <Field.Group>
        <Field.Field data-invalid={!!formErrors.errors.name || undefined}>
          <Field.Label for="tt-name">
            Task Type Name <span class="text-primary">*</span>
          </Field.Label>
          <Input
            id="tt-name"
            name="name"
            type="text"
            bind:value={name}
            placeholder="e.g. Audio mixing"
            required
            maxlength={255}
            aria-invalid={!!formErrors.errors.name || undefined}
            aria-describedby={formErrors.errors.name ? "tt-name-error" : undefined}
            oninput={() => formErrors.clearError("name")}
          />
          <FormError errors={formErrors.errors} field="name" id="tt-name-error" />
        </Field.Field>

        <Field.Field>
          <Field.Label for="tt-description">Description</Field.Label>
          <Textarea
            id="tt-description"
            name="description"
            class="min-h-[80px] resize-none"
            bind:value={description}
            placeholder="A short note to help the team choose the right type"
            rows={3}
            maxlength={1000}
          ></Textarea>
        </Field.Field>

        <Field.Field>
          <Field.Label for="tt-project-scope">Project Scope</Field.Label>
          <Select.Root
            type="single"
            value={projectScope}
            onValueChange={(v) => (projectScope = v as typeof projectScope)}
            items={PROJECT_SCOPE_OPTIONS}
          >
            <Select.Trigger size="sm" id="tt-project-scope" class="w-full min-w-0" aria-describedby="tt-project-scope-help">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Group>
                {#each PROJECT_SCOPE_OPTIONS as option (option.value)}
                  <Select.Item value={option.value} label={option.label}>{option.label}</Select.Item>
                {/each}
              </Select.Group>
            </Select.Content>
          </Select.Root>
          <Field.Description id="tt-project-scope-help" class="whitespace-normal">
            All projects keeps the type available everywhere. A specific scope hides it
            from task forms for other project types.
          </Field.Description>
        </Field.Field>

        <div class="grid gap-4 sm:grid-cols-2">
        <Field.Field>
          <Field.Label for="tt-rate-unit">
            Rate Unit <span class="text-primary">*</span>
          </Field.Label>
          <Select.Root
            type="single"
            value={unit}
            onValueChange={(v) => (unit = v as typeof unit)}
            items={UNIT_OPTIONS.map((o) => ({ value: o.value, label: o.label }))}
          >
            <Select.Trigger size="sm" id="tt-rate-unit" class="w-full min-w-0" aria-describedby="tt-rate-unit-help">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              {#each UNIT_OPTIONS as option (option.value)}
                <Select.Item value={option.value} label={option.label}>{option.label}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
          <Field.Description id="tt-rate-unit-help" class="whitespace-normal">
            Payroll pays one approved deliverable at the employee's rate.
            Hourly rates stay unavailable until submissions capture hours.
          </Field.Description>
        </Field.Field>

        <Field.Field>
          <Field.Label for="tt-submission-mode">
            Submission Format <span class="text-primary">*</span>
          </Field.Label>
          <Select.Root
            type="single"
            value={submissionMode}
            onValueChange={(v) => (submissionMode = v as typeof submissionMode)}
            items={[
              { value: "link", label: "External Link" },
              { value: "text", label: "Pasted Text" },
              { value: "none", label: "No Submission" },
            ]}
          >
            <Select.Trigger size="sm" id="tt-submission-mode" class="w-full min-w-0" aria-describedby="tt-submission-mode-help">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="link" label="External Link">External Link</Select.Item>
              <Select.Item value="text" label="Pasted Text">Pasted Text</Select.Item>
              <Select.Item value="none" label="No Submission">No Submission</Select.Item>
            </Select.Content>
          </Select.Root>
          <Field.Description id="tt-submission-mode-help" class="whitespace-normal">
            Link tasks (reels, posters) take a URL; text tasks (articles,
            captions) take pasted content at submission. No-submission tasks
            (shoots, assistants) need only a status update and notes.
          </Field.Description>
        </Field.Field>
        </div>

        <Field.Field data-invalid={!!formErrors.errors.defaultRate || undefined}>
          <Field.Label for="tt-default-rate">Default Rate (PHP)</Field.Label>
          <Input
            id="tt-default-rate"
            name="default_rate"
            type="number"
            min="0"
            step="0.01"
            bind:value={defaultRate}
            placeholder="0.00"
            aria-invalid={!!formErrors.errors.defaultRate || undefined}
            aria-describedby={formErrors.errors.defaultRate ? "tt-default-rate-error" : "tt-default-rate-help"}
            oninput={() => formErrors.clearError("defaultRate")}
          />
          <Field.Description id="tt-default-rate-help">
            Pre-filled when this task type is added to an employee. Leave blank for no default.
          </Field.Description>
          <FormError errors={formErrors.errors} field="defaultRate" id="tt-default-rate-error" />
        </Field.Field>

        <Field.Field orientation="horizontal">
          <Checkbox
            id="tt-requires-approval"
            name="requires_approval"
            class="mt-0.5"
            bind:checked={requiresApproval}
          />
          <Field.Content>
            <Field.Label for="tt-requires-approval">Require Approval</Field.Label>
            <Field.Description>
              Work must be approved before it can be included in payroll.
            </Field.Description>
          </Field.Content>
        </Field.Field>
      </Field.Group>

      <Dialog.Footer>
        {#if isEdit && canDeleteCatalog}
          <Button variant="destructive" type="button" class="me-auto" disabled={saving} onclick={() => (deleteOpen = true)}>
            <Trash2Icon />
            Delete
          </Button>
        {/if}
        <Button variant="ghost" type="button" onclick={() => (modalOpen = false)}>
          Cancel
        </Button>
        <Button type="submit" disabled={saving}>
          {saving ? "Saving…" : isEdit ? "Save changes" : "Create task type"}
        </Button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>


<AlertDialog.Root bind:open={deleteOpen}>
  <AlertDialog.Content size="sm">
    <AlertDialog.Header>
      <AlertDialog.Title>Delete Task Type</AlertDialog.Title>
      <AlertDialog.Description>
        Delete this task type? This action cannot be undone.
      </AlertDialog.Description>
    </AlertDialog.Header>
    <AlertDialog.Footer>
      <AlertDialog.Cancel variant="ghost">Cancel</AlertDialog.Cancel>
      <AlertDialog.Action variant="destructive" onclick={handleDelete}>
        Delete
      </AlertDialog.Action>
    </AlertDialog.Footer>
  </AlertDialog.Content>
</AlertDialog.Root>
