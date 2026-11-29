<script lang="ts">
  import { onMount } from "svelte";
  import { toast } from "$lib/notifications";
  import { saveEntity, deleteEntity } from "$lib/api/index.js";
  import { payrollApi } from "$lib/payroll/api.js";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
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

  interface TaskType {
    id: string;
    name: string;
    workspace_id?: string | null;
    description?: string | null;
    unit_rate?: number | null;
    unit?: string | null;
    requires_approval?: boolean;
    submission_mode?: string;
  }

  const UNIT_OPTIONS = [
    { value: "per_task", label: "Per Task" },
    { value: "per_hour", label: "Per Hour" },
    { value: "per_deliverable", label: "Per Deliverable" },
    { value: "per_unit", label: "Per Unit" },
  ];

  const appState = useAppState();
  let records = $state<TaskType[]>([]);
  const workspaceContext = $derived(appState.workspaceContext);
  let recordsPage = $state(appState.tablePage("task-rates"));
  let recordsPageSize = $state(25);
  let recordsTotal = $state(0);
  let loading = $state(true);
  let error = $state("");
  let search = $state("");
  let appliedSearch = $state("");
  let workspaceFilters = $state<string[]>([]);
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let modalOpen = $state(false);
  let isEdit = $state(false);
  let editingId = $state<string | null>(null);
  let saving = $state(false);
  let name = $state("");
  let workspaceId = $state("");
  let description = $state("");
  let unitRate = $state("");
  let unit = $state("per_task");
  let requiresApproval = $state(true);
  let submissionMode = $state("link");

  const canChooseWorkspace = $derived(
    Boolean(workspaceContext?.can_manage && workspaceContext.is_global),
  );
  const workspaceFilterOptions = $derived(
    (workspaceContext?.workspaces ?? []).map((workspace) => ({
      value: workspace.id,
      label: workspace.name,
    })),
  );
  const visibleRecords = $derived(
    records.filter(
      (record) =>
        !workspaceFilters.length ||
        workspaceFilters.includes(record.workspace_id ?? ""),
    ),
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
        workspaceFilters,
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

  function workspaceName(id: string | null | undefined) {
    if (!id) return "Unassigned";
    return workspaceContext?.workspaces.find((w) => w.id === id)?.name ?? id;
  }

  function unitLabel(value: string | null | undefined) {
    return (
      UNIT_OPTIONS.find((option) => option.value === value)?.label ??
      value ??
      "—"
    );
  }

  function formatRate(value: number | null | undefined) {
    if (value === null || value === undefined) return "—";
    return `₱${Number(value).toLocaleString(undefined, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  }

  const rateColumns = [
    {
      id: "task-type",
      label: "Task Type",
      value: (record: TaskType) => record.name,
      description: (record: TaskType) => record.description ?? "",
      sortable: false,
    },
    {
      id: "workspace",
      label: "Workspace",
      value: (record: TaskType) => workspaceName(record.workspace_id),
      sortable: false,
    },
    {
      id: "rate",
      label: "Rate",
      value: (record: TaskType) => formatRate(record.unit_rate),
      sortable: false,
    },
    {
      id: "unit",
      label: "Rate Unit",
      value: (record: TaskType) => unitLabel(record.unit),
      sortable: false,
    },
    {
      id: "approval",
      label: "Approval",
      value: (record: TaskType) =>
        record.requires_approval ? "Required" : "Not Required",
      badgeClass: (record: TaskType) =>
        record.requires_approval
          ? "badge-sm badge-success badge-outline"
          : "badge-sm badge-ghost",
      sortable: false,
    },
  ];

  function openCreate() {
    isEdit = false;
    editingId = null;
    name = "";
    workspaceId =
      workspaceContext?.active_workspace_id ??
      workspaceContext?.home_workspace_id ??
      "";
    description = "";
    unitRate = "";
    unit = "per_task";
    requiresApproval = true;
    submissionMode = "link";
    modalOpen = true;
  }

  function openEdit(record: TaskType) {
    isEdit = true;
    editingId = record.id;
    name = record.name ?? "";
    workspaceId = record.workspace_id ?? "";
    description = record.description ?? "";
    unitRate = record.unit_rate != null ? String(record.unit_rate) : "";
    unit = record.unit ?? "per_task";
    requiresApproval = record.requires_approval ?? true;
    submissionMode = record.submission_mode ?? "link";
    modalOpen = true;
  }

  async function handleSave() {
    if (!name.trim()) {
      toast.error("Task type name is required");
      return;
    }
    if ((canChooseWorkspace || isEdit) && !workspaceId) {
      toast.error("Company workspace is required");
      return;
    }
    const rate = unitRate.trim() === "" ? null : Number(unitRate);
    if (rate === null || Number.isNaN(rate) || rate <= 0) {
      toast.error("Enter a positive unit rate");
      return;
    }
    saving = true;
    try {
      const data: Record<string, any> = {
        name: name.trim(),
        description: description.trim() || null,
        unit_rate: rate,
        unit,
        requires_approval: requiresApproval,
        submission_mode: submissionMode,
      };
      if (isEdit && editingId) {
        await saveEntity("task_type", data, editingId);
      } else {
        await saveEntity("task_type", {
          ...data,
          workspace_id: workspaceId || null,
    });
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
      await deleteEntity("task_type", editingId);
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
  <title>Tasks & Rates · OCMC HQ</title>
  <meta
    name="description"
    content="Manage task categories, workspace-specific pay rates, and approval rules."
  />
</svelte:head>

<div class="flex flex-col gap-6">
  <header class="flex flex-wrap items-end justify-between gap-4">
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Tasks &amp; Rates</h1>
      <p class="mt-1 text-sm text-base-content/60">
        Set task rates and approval rules by workspace.
      </p>
    </div>
    <div class="flex flex-wrap gap-2">
      <a class="btn btn-outline btn-sm" href="/payroll/employee-rates">
        Employee Overrides
      </a>
      <button type="button" onclick={openCreate} class="btn btn-primary btn-sm">
        <PlusIcon size={16} />
        Add Task Type
      </button>
    </div>
  </header>

  <Stats.Root
    class="w-full stats-vertical border border-base-300 bg-base-100 lg:stats-horizontal"
    aria-label="Rate Catalog Summary"
  >
    <Stats.Item>
      <Stats.Title>Task Types</Stats.Title>
      <Stats.Value class="tabular-nums">{recordsTotal}</Stats.Value>
      <Stats.Desc>matching task types</Stats.Desc>
    </Stats.Item>
    <Stats.Item>
      <Stats.Title>Workspace Rates</Stats.Title>
      <Stats.Value class="tabular-nums"
        >{records.filter((record) => record.workspace_id).length}</Stats.Value
      >
      <Stats.Desc>assigned on this page</Stats.Desc>
    </Stats.Item>
    <Stats.Item>
      <Stats.Title>Approval Required</Stats.Title>
      <Stats.Value class="tabular-nums"
        >{records.filter((record) => record.requires_approval)
          .length}</Stats.Value
      >
      <Stats.Desc>on this page</Stats.Desc>
    </Stats.Item>
  </Stats.Root>

  <section class="flex flex-col gap-3" aria-labelledby="catalog-title">
    <header>
      <h2 id="catalog-title" class="font-semibold">Rate Catalog</h2>
      <p class="text-sm text-base-content/60">
        Workspace cannot be changed after creation.
      </p>
    </header>
    <DataTableToolbar
      label="Filter Task Type Rates"
      searchLabel="Search Task Types"
      placeholder="Search task types..."
      value={search}
      onsearch={(value) => {
        search = value;
        queueSearch();
      }}
    >
      <DataTableFilter
        label="Workspace"
        options={workspaceFilterOptions}
        selected={workspaceFilters}
        onclear={() => {
          workspaceFilters = [];
          setRecordsPage(1);
        }}
        onchange={(value, checked) => {
          workspaceFilters = checked
            ? [...workspaceFilters, value]
            : workspaceFilters.filter((workspace) => workspace !== value);
          setRecordsPage(1);
        }}
      />
    </DataTableToolbar>

    {#if error}
      <div class="p-8 text-center" role="alert">
        <p class="font-medium text-error">Could Not Load Rates</p>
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
        Loading task rates…
      </div>
    {:else}
      <DataTable
        data={visibleRecords}
        columns={rateColumns}
        mobileColumns={["workspace", "rate", "unit", "approval"]}
        caption="Task Type Rates"
        emptyText={search || workspaceFilters.length
          ? "No matching task types"
          : "No task types yet"}
        emptyDescription={search || workspaceFilters.length
          ? "Try another name or workspace."
          : "Add a task type to set its default rate and submission details."}
      >
        {#snippet rowActions(record: TaskType)}
          <button
            type="button"
            class="btn btn-ghost btn-sm btn-square"
            aria-label={`Edit ${record.name} task type`}
            onclick={() => openEdit(record)}
          >
            <PencilIcon size={15} aria-hidden="true" />
          </button>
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
  <Dialog.Content class="relative max-w-xl" aria-labelledby="task-rate-title">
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
        <Dialog.Title id="task-rate-title">
          {isEdit ? "Edit task type" : "Add a task type"}
        </Dialog.Title>
        <Dialog.Description>
          {isEdit
            ? "Update this task type's rate and approval settings."
            : "Set the workspace, rate, and approval rule for this task type."}
        </Dialog.Description>
      </Dialog.Header>

      <div class="flex flex-col gap-4">
        {#if canChooseWorkspace || isEdit}
          <label class="form-field">
            <span>Company Workspace <b>*</b></span>
            <Select.Root
              type="single"
              bind:value={workspaceId}
              disabled={isEdit}
            >
              <Select.Trigger
                class="w-full"
                aria-label="Company Workspace"
                aria-required="true"
              >
                {workspaceId
                  ? workspaceName(workspaceId)
                  : "Select a workspace"}
              </Select.Trigger>
              <Select.Content>
                <Select.Item value="" label="Select a Workspace">
                  Select a Workspace
                </Select.Item>
                {#each workspaceContext?.workspaces ?? [] as workspace (workspace.id)}
                  <Select.Item value={workspace.id} label={workspace.name}>
                    {workspace.name}
                  </Select.Item>
                {/each}
              </Select.Content>
            </Select.Root>
            {#if isEdit}
              <small
                >Workspace attribution cannot be changed after creation.</small
              >
            {/if}
          </label>
        {/if}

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

        <div class="form-grid">
          <label class="form-field">
            <span>Unit Rate <b>*</b></span>
            <div class="rate-input-wrap">
              <span>₱</span>
              <TextInput
                id="tt-rate"
                type="number"
                min="0"
                step="0.01"
                value={unitRate}
                oninput={(event) => (unitRate = event.currentTarget.value)}
                placeholder="0.00"
                required
              />
            </div>
            <small>
              Payroll pays one approved deliverable. Hourly rates stay
              unavailable until submissions capture hours.
            </small>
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
          </label>
        </div>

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
    font-size: 0.75rem;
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
    font-size: 0.75rem;
    font-weight: 450;
  }
  .form-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }
  .rate-input-wrap {
    position: relative;
  }
  .rate-input-wrap > span {
    position: absolute;
    top: 50%;
    left: 11px;
    z-index: 1;
    color: color-mix(in oklab, var(--color-base-content) 62%, transparent);
    font-size: 0.875rem;
    transform: translateY(-50%);
  }
  .rate-input-wrap :global(input) {
    padding-left: 27px;
  }
  .approval-setting {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    border: 1px solid var(--color-base-300);
    border-radius: 9px;
    padding: 12px;
    cursor: pointer;
  }
  .approval-setting strong,
  .approval-setting small {
    display: block;
  }
  .approval-setting strong {
    color: var(--color-base-content);
    font-size: 0.75rem;
  }
  .approval-setting small {
    margin-top: 3px;
    color: color-mix(in oklab, var(--color-base-content) 62%, transparent);
    font-size: 0.75rem;
    font-weight: 450;
    line-height: 1.45;
  }
  @media (max-width: 680px) {
    .form-grid {
      grid-template-columns: 1fr;
    }
  }
</style>
