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
  import FieldHint from "$lib/components/field-hint.svelte";
  import { TOOLBAR_CONTROL_CLASS, TOOLBAR_FILTER_CLASS, TOOLBAR_ICON_CLASS } from "$lib/components/toolbar-styles.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { onMount } from "svelte";
  import { MediaQuery } from "svelte/reactivity";

  const isMobileList = new MediaQuery("max-width: 49.999rem");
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
  import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import XIcon from "@lucide/svelte/icons/x";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";
  import {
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
  const Ui = $derived(dialogParts());
  const UiAlert = $derived(dialogParts(true));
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

<div class="page-canvas page-canvas-flat" data-layout-label="Task Types canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="flex flex-col gap-6">
  {#snippet pageTitle()}
    <span class="inline-flex items-center gap-1.5">
    Task Types
    {#if isMobileList.current}
      <FieldHint label="Task Types" class="size-8 [&_svg]:size-5">
        One catalog shared by every department. Pay is set per employee on the Employees page.
      </FieldHint>
    {/if}
    </span>
  {/snippet}
  <PageHeader
    title={pageTitle}
    subtitle={isMobileList.current ? undefined : "One catalog shared by every department. Pay is set per employee on the Employees page."}
  >
    {#if canManageCatalog}
      <Button size="sm" variant={isMobileList.current ? "outline" : "default"} type="button" aria-label="Add Task Type" class={TOOLBAR_ICON_CLASS} onclick={openCreate}>
        <PlusIcon size={16} class="max-[49.999rem]:size-5" />
        <span class="max-[49.999rem]:sr-only">Add Task Type</span>
      </Button>
    {/if}
  </PageHeader>

  <section class="flex flex-col gap-3">
    <DataTableToolbar
      label="Filter Task Types"
      searchLabel="Search Task Types"
      placeholder="Search task types..."
      searchClass="{TOOLBAR_CONTROL_CLASS} bg-card"
      value={search}
      onsearch={(value) => {
        search = value;
        queueSearch();
      }}
    >
      <div class="flex flex-wrap items-center gap-2">
        <FilterPopover
          label="Approval"
          triggerClass={TOOLBAR_FILTER_CLASS}
          options={APPROVAL_OPTIONS}
          selected={approvalFilters}
          onchange={setApprovalFilter}
          onclear={clearApprovalFilters}
        />
        <FilterPopover
          label="Submission"
          triggerClass={TOOLBAR_FILTER_CLASS}
          options={SUBMISSION_OPTIONS}
          selected={submissionFilters}
          onchange={setSubmissionFilter}
          onclear={clearSubmissionFilters}
        />
        <FilterPopover
          label="Rate Unit"
          triggerClass={TOOLBAR_FILTER_CLASS}
          options={UNIT_FILTER_OPTIONS}
          selected={unitFilters}
          onchange={setUnitFilter}
          onclear={clearUnitFilters}
        />

        <FilterPopover
          label="Project Scope"
          triggerClass={TOOLBAR_FILTER_CLASS}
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
        timeAgo={(row) => row.updated_at}
        columns={catalogColumns}
        mobileColumns={["unit", "approval"]}
        mobileLayout="stacked"
        selectable
        class="task-types-compact-select"
        mobileRowActions={false}
        onRowClick={isMobileList.current && canManageCatalog ? openEdit : undefined}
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
              class="max-[49.999rem]:size-11"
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
  </div>
</div>

<ResponsiveDialog bind:open={modalOpen} class="max-w-xl" labelledBy="task-type-title">
  {#snippet body()}
    <form
      id="task-type-form"
      onsubmit={(event) => {
        event.preventDefault();
        handleSave();
      }} novalidate>
      <Ui.Close>
        {#snippet child({ props })}
          <Button
            {...props}
            variant="ghost"
            size="icon-sm"
            class="absolute top-2 right-2 rounded-full max-[49.999rem]:hidden"
            aria-label="Close Dialog"
          >
            <XIcon />
          </Button>
        {/snippet}
      </Ui.Close>
      <Ui.Header class="max-[49.999rem]:p-0 max-[49.999rem]:pb-2">
        <Ui.Title id="task-type-title">
          {isEdit ? "Edit task type" : "Add a task type"}
        </Ui.Title>
        <Ui.Description class="max-[49.999rem]:hidden">
          {isEdit
            ? "Update this task type's details. Rates are set per employee."
            : "Name the task type and set how its work is submitted and approved."}
        </Ui.Description>
      </Ui.Header>

      <Field.Group>
        <Field.Field data-invalid={!!formErrors.errors.name || undefined}>
          <Field.Label for="tt-name">
            Task Type Name <span class="text-destructive">*</span>
          </Field.Label>
          <Input
            id="tt-name"
            class="text-sm"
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
            class="min-h-[80px] resize-none text-sm"
            bind:value={description}
            placeholder="A short note to help the team choose the right type"
            rows={3}
            maxlength={1000}
          ></Textarea>
        </Field.Field>

        <Field.Field>
          <div class="flex w-full items-center gap-1.5"><Field.Label for="tt-project-scope">Project Scope</Field.Label><FieldHint label="Project Scope" class="ml-auto">All projects keeps the type available everywhere. A specific scope hides it from task forms for other project types.</FieldHint></div>
          <Select.Root
            type="single"
            value={projectScope}
            onValueChange={(v) => (projectScope = v as typeof projectScope)}
            items={PROJECT_SCOPE_OPTIONS}
          >
            <Select.Trigger id="tt-project-scope" class="w-full min-w-0">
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
          
        </Field.Field>

        <div class="grid gap-4 sm:grid-cols-2">
        <Field.Field>
          <div class="flex w-full items-center gap-1.5"><Field.Label for="tt-rate-unit">
            Rate Unit <span class="text-destructive">*</span>
          </Field.Label><FieldHint label="Rate Unit" class="ml-auto">Payroll pays one approved deliverable at the employee's rate. Hourly rates stay unavailable until submissions capture hours.</FieldHint></div>
          <Select.Root
            type="single"
            value={unit}
            onValueChange={(v) => (unit = v as typeof unit)}
            items={UNIT_OPTIONS.map((o) => ({ value: o.value, label: o.label }))}
          >
            <Select.Trigger id="tt-rate-unit" class="w-full min-w-0">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              {#each UNIT_OPTIONS as option (option.value)}
                <Select.Item value={option.value} label={option.label}>{option.label}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
          
        </Field.Field>

        <Field.Field>
          <div class="flex w-full items-center gap-1.5"><Field.Label for="tt-submission-mode">
            Submission Format <span class="text-destructive">*</span>
          </Field.Label><FieldHint label="Submission Format" class="ml-auto">Link tasks (reels, posters) take a URL; text tasks (articles, captions) take pasted content at submission. No-submission tasks (shoots, assistants) need only a status update and notes.</FieldHint></div>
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
            <Select.Trigger id="tt-submission-mode" class="w-full min-w-0">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="link" label="External Link">External Link</Select.Item>
              <Select.Item value="text" label="Pasted Text">Pasted Text</Select.Item>
              <Select.Item value="none" label="No Submission">No Submission</Select.Item>
            </Select.Content>
          </Select.Root>
          
        </Field.Field>
        </div>

        <Field.Field data-invalid={!!formErrors.errors.defaultRate || undefined}>
          <div class="flex w-full items-center gap-1.5"><Field.Label for="tt-default-rate">Default Rate (PHP)</Field.Label><FieldHint label="Default Rate" class="ml-auto">Pre-filled when this task type is added to an employee. Leave blank for no default.</FieldHint></div>
          <Input
            id="tt-default-rate"
            class="text-sm"
            name="default_rate"
            type="number"
            min="0"
            step="0.01"
            bind:value={defaultRate}
            placeholder="0.00"
            aria-invalid={!!formErrors.errors.defaultRate || undefined}
            aria-describedby={formErrors.errors.defaultRate ? "tt-default-rate-error" : undefined}
            oninput={() => formErrors.clearError("defaultRate")}
          />
          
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
            <div class="flex w-full items-center gap-1.5"><Field.Label for="tt-requires-approval">Require Approval</Field.Label><FieldHint label="Require Approval" class="ml-auto">Work must be approved before it can be included in payroll.</FieldHint></div>
            
          </Field.Content>
        </Field.Field>
      </Field.Group>
    </form>
  {/snippet}

  {#snippet footer()}
    <Ui.Footer>
      {#if isEdit && canDeleteCatalog}
        <Button variant="destructive" type="button" class="me-auto max-[49.999rem]:order-last max-[49.999rem]:w-full" disabled={saving} onclick={() => (deleteOpen = true)}>
          <Trash2Icon />
          Delete
        </Button>
      {/if}
      <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" onclick={() => (modalOpen = false)}>
        Cancel
      </Button>
      <Button type="submit" form="task-type-form" disabled={saving} class="max-[49.999rem]:order-first max-[49.999rem]:w-full">
        {saving ? "Saving…" : isEdit ? "Save changes" : "Create task type"}
      </Button>
    </Ui.Footer>
  {/snippet}
</ResponsiveDialog>

<ResponsiveDialog bind:open={deleteOpen} alert>
  {#snippet body()}
    <UiAlert.Header>
      <UiAlert.Title>Delete Task Type</UiAlert.Title>
      <UiAlert.Description class="max-[49.999rem]:hidden">
        Delete this task type? This action cannot be undone.
      </UiAlert.Description>
    </UiAlert.Header>
  {/snippet}

  {#snippet footer()}
    <UiAlert.Footer>
      <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" onclick={() => (deleteOpen = false)}>Cancel</Button>
      <Button variant="destructive" type="button" class="max-[49.999rem]:order-first max-[49.999rem]:w-full" onclick={handleDelete}>Delete</Button>
    </UiAlert.Footer>
  {/snippet}
</ResponsiveDialog>

<style>
  @media (max-width: 49.999rem) {
    :global(.task-types-compact-select td.data-table-select-col),
    :global(.task-types-compact-select th.data-table-select-col) {
      inline-size: 1.625rem;
      padding-inline-end: 0;
    }
  }
</style>
