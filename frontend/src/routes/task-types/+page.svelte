<script lang="ts">
  import { onMount } from "svelte";
  import { toast } from "$lib/notifications";
  import {
    createTaskType,
    deleteTaskType,
    updateTaskType,
    type TaskTypeCreateBody,
  } from "$lib/api/project-tasks";
  import { payrollApi } from "$lib/payroll/api.js";
  import type { PayrollTaskType } from "$lib/payroll/types.js";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";
  import { Input as TextInput } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import * as Stats from "$lib/components/ui/stat/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import XIcon from "@lucide/svelte/icons/x";

  const UNIT_OPTIONS = [
    { value: "per_task", label: "Per Task" },
    { value: "per_hour", label: "Per Hour" },
    { value: "per_deliverable", label: "Per Deliverable" },
    { value: "per_unit", label: "Per Unit" },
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
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let modalOpen = $state(false);
  let isEdit = $state(false);
  let editingId = $state<string | null>(null);
  let saving = $state(false);
  let name = $state("");
  let description = $state("");
  let unit = $state<TaskTypeCreateBody["unit"]>("per_task");
  let requiresApproval = $state(true);
  let submissionMode = $state<TaskTypeCreateBody["submission_mode"]>("link");

  const canManageCatalog = $derived(
    Boolean(appState.workspaceContext?.capabilities?.can_manage_payroll),
  );

  onMount(() => {
    void appState.ensureBoot();
    void loadData(recordsPage);
    return () => clearTimeout(searchTimer);
  });

  async function loadData(page = recordsPage) {
    loading = true;
    error = "";
    try {
      const result = await payrollApi.getTaskTypesPage(
        page,
        recordsPageSize,
        appliedSearch,
      );
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadData(Math.ceil(result.total / recordsPageSize));
      }
      records = result.items;
      recordsTotal = result.total;
      recordsPage = result.page;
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
        record.submission_mode === "text" ? "Pasted text" : "External link",
      sortable: false,
    },
    {
      id: "approval",
      label: "Approval",
      value: (record: PayrollTaskType) =>
        record.requires_approval ? "Required" : "Not required",
      badgeClass: (record: PayrollTaskType) =>
        record.requires_approval
          ? "badge-sm badge-success badge-outline"
          : "badge-sm badge-ghost",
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
    isEdit = false;
    editingId = null;
    name = "";
    description = "";
    unit = "per_task";
    requiresApproval = true;
    submissionMode = "link";
    modalOpen = true;
  }

  const UNIT_VALUES: TaskTypeCreateBody["unit"][] = ["per_task", "per_hour", "per_deliverable", "per_unit"];
  const SUBMISSION_MODE_VALUES: TaskTypeCreateBody["submission_mode"][] = ["link", "text"];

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
    modalOpen = true;
  }

  async function handleSave() {
    if (!name.trim()) {
      toast.error("Task type name is required");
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
    if (!editingId || !confirm("Delete this task type?")) return;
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
  <header class="flex flex-wrap items-end justify-between gap-4">
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Task Types</h1>
      <p class="mt-1 text-sm text-base-content/60">
        One catalog shared by every workspace. Pay is set per employee on the
        Employees page.
      </p>
    </div>
    <div class="flex flex-wrap gap-2">
      <a class="btn btn-outline btn-sm" href="/employees">Employees</a>
      {#if canManageCatalog}
        <button type="button" onclick={openCreate} class="btn btn-primary btn-sm">
          <PlusIcon size={16} />
          Add Task Type
        </button>
      {/if}
    </div>
  </header>

  <Stats.Root
    class="w-full stats-vertical border border-base-300 bg-base-100 lg:stats-horizontal"
    aria-label="Task Type Summary"
  >
    <Stats.Item>
      <Stats.Title>Task Types</Stats.Title>
      <Stats.Value class="tabular-nums">{recordsTotal}</Stats.Value>
      <Stats.Desc>in the catalog</Stats.Desc>
    </Stats.Item>
    <Stats.Item>
      <Stats.Title>Approval Required</Stats.Title>
      <Stats.Value class="tabular-nums"
        >{records.filter((record) => record.requires_approval).length}</Stats.Value
      >
      <Stats.Desc>on this page</Stats.Desc>
    </Stats.Item>
    <Stats.Item>
      <Stats.Title>Employee Rates Set</Stats.Title>
      <Stats.Value class="tabular-nums"
        >{records.reduce((total, record) => total + record.employee_rate_count, 0)}</Stats.Value
      >
      <Stats.Desc>on this page</Stats.Desc>
    </Stats.Item>
  </Stats.Root>

  <section class="flex flex-col gap-3" aria-labelledby="catalog-title">
    <header>
      <h2 id="catalog-title" class="font-semibold">Catalog</h2>
      <p class="text-sm text-base-content/60">
        Work is paid only after the assignee has a rate for its task type.
      </p>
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
    />

    {#if error}
      <div class="p-8 text-center" role="alert">
        <p class="font-medium text-error">Could Not Load Task Types</p>
        <p class="mt-1 text-sm text-base-content/60">{error}</p>
        <button type="button" class="btn btn-primary btn-sm mt-4" onclick={() => loadData(recordsPage)}
          >Try Again</button>
      </div>
    {:else if loading}
      <div
        class="flex items-center justify-center gap-2 p-8 text-sm text-base-content/60"
        aria-live="polite"
      >
        <span class="loading loading-spinner loading-sm"></span>
        Loading task types…
      </div>
    {:else}
      <DataTable
        data={records}
        columns={catalogColumns}
        mobileColumns={["unit", "approval", "employees"]}
        caption="Task Types"
        emptyText={search ? "No matching task types" : "No task types yet"}
        emptyDescription={search
          ? "Try another name."
          : "Add a task type so it can be assigned and paid."}
      >
        {#snippet rowActions(record: PayrollTaskType)}
          {#if canManageCatalog}
            <button
              type="button"
              class="btn btn-ghost btn-sm btn-square"
              aria-label={`Edit ${record.name} task type`}
              onclick={() => openEdit(record)}
            >
              <PencilIcon size={15} aria-hidden="true" />
            </button>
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
  <Dialog.Content class="relative max-w-xl" aria-labelledby="task-type-title">
    <form
      onsubmit={(event) => {
        event.preventDefault();
        handleSave();
      }}
    >
      <Dialog.Close
        class="btn btn-ghost btn-sm btn-circle absolute right-2 top-2"
        aria-label="Close Dialog"
      >
        <XIcon size={16} />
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

      <div class="flex flex-col gap-4">
        <label class="form-field">
          <span>Task Type Name <b>*</b></span>
          <TextInput
            id="tt-name"
            bind:value={name}
            placeholder="e.g. Audio mixing"
            required
            maxlength={255}
          />
        </label>

        <label class="form-field">
          <span>Description <small>Optional</small></span>
          <Textarea
            id="tt-description"
            class="min-h-20 resize-y"
            bind:value={description}
            placeholder="A short note to help the team choose the right type"
            rows={3}
            maxlength={1000}
          />
        </label>

        <label class="form-field">
          <span>Rate Unit <b>*</b></span>
          <Select.Root type="single" bind:value={unit}>
            <Select.Trigger
              class="w-full"
              aria-label="Rate Unit"
              aria-required="true"
            >
              {unitLabel(unit)}
            </Select.Trigger>
            <Select.Content>
              {#each UNIT_OPTIONS as option (option.value)}
                <Select.Item value={option.value} label={option.label}>
                  {option.label}
                </Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
          <small>
            Payroll pays one approved deliverable at the employee's rate.
            Hourly rates stay unavailable until submissions capture hours.
          </small>
        </label>

        <label class="form-field">
          <span>Submission Format <b>*</b></span>
          <Select.Root type="single" bind:value={submissionMode}>
            <Select.Trigger
              class="w-full"
              aria-label="Submission Format"
              aria-required="true"
            >
              {submissionMode === "text" ? "Pasted text" : "External link"}
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="link" label="External Link">
                External Link
              </Select.Item>
              <Select.Item value="text" label="Pasted Text">
                Pasted Text
              </Select.Item>
            </Select.Content>
          </Select.Root>
          <small>
            Link tasks (reels, posters) take a URL; text tasks (articles,
            captions) take pasted content at submission.
          </small>
        </label>

        <label class="approval-setting">
          <Checkbox class="mt-0.5" bind:checked={requiresApproval} />
          <span>
            <strong>Require Approval</strong>
            <small
              >Work must be approved before it can be included in payroll.</small
            >
          </span>
        </label>
      </div>

      <Dialog.Footer class="justify-between">
        {#if isEdit}
          <button type="button" disabled={saving} onclick={handleDelete} class="btn btn-soft btn-error btn-sm">
            <Trash2Icon size={16} />
            Delete
          </button>
        {:else}
          <span></span>
        {/if}
        <div class="flex gap-2">
          <button type="button" onclick={() => (modalOpen = false)} class="btn btn-outline border-base-300 btn-sm">
            Cancel
          </button>
          <button type="submit" disabled={saving} class="btn btn-primary btn-sm">
            {saving ? "Saving…" : isEdit ? "Save changes" : "Create task type"}
          </button>
        </div>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>

<style>
  .form-field {
    display: flex;
    flex-direction: column;
    gap: 7px;
    color: var(--color-base-content);
    font-size: 0.875rem;
    font-weight: 650;
  }
  .form-field > span b {
    color: var(--color-primary);
  }
  .form-field > span small {
    margin-left: 4px;
    color: color-mix(in oklab, var(--color-base-content) 62%, transparent);
    font-weight: 450;
  }
  .form-field > small {
    color: color-mix(in oklab, var(--color-base-content) 62%, transparent);
    font-size: 0.8125rem;
    font-weight: 450;
  }
  .approval-setting {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    font-size: 0.875rem;
  }
  .approval-setting small {
    display: block;
    color: color-mix(in oklab, var(--color-base-content) 62%, transparent);
    font-weight: 450;
  }
</style>
