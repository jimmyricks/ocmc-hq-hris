<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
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
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as AlertDialog from "$lib/components/ui/alert-dialog/index.js";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import XIcon from "@lucide/svelte/icons/x";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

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
  let deleteOpen = $state(false);
  let isEdit = $state(false);
  let editingId = $state<string | null>(null);
  let saving = $state(false);
  let name = $state("");
  let description = $state("");
  let unit = $state<TaskTypeCreateBody["unit"]>("per_task");
  let requiresApproval = $state(true);
  let submissionMode = $state<TaskTypeCreateBody["submission_mode"]>("link");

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
      badgeVariant: (record: PayrollTaskType) =>
        record.requires_approval ? "success" : "outline",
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
      <div class="text-2xl font-semibold tabular-nums">{recordsTotal}</div>
      <div class="text-sm text-muted-foreground">in the catalog</div>
    </Card.Root>
    <Card.Root class="grid gap-1 p-4">
      <div class="text-sm text-muted-foreground">Approval Required</div>
      <div class="text-2xl font-semibold tabular-nums"
        >{records.filter((record) => record.requires_approval).length}</div
      >
      <div class="text-sm text-muted-foreground">on this page</div>
    </Card.Root>
    <Card.Root class="grid gap-1 p-4">
      <div class="text-sm text-muted-foreground">Employee Rates Set</div>
      <div class="text-2xl font-semibold tabular-nums"
        >{records.reduce((total, record) => total + record.employee_rate_count, 0)}</div
      >
      <div class="text-sm text-muted-foreground">on this page</div>
    </Card.Root>
  </div>

  <section class="flex flex-col gap-3" aria-labelledby="catalog-title">
    <header>
      <h2 id="catalog-title" class="font-semibold">Catalog</h2>
      <p class="text-sm text-foreground/60">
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
        <span class="inline-block animate-spin rounded-full border-2 border-current border-t-transparent size-4"></span>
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
  <Dialog.Content class="relative max-w-xl" aria-labelledby="task-type-title">
    <form
      onsubmit={(event) => {
        event.preventDefault();
        handleSave();
      }}
    >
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

      <div class="flex min-w-0 flex-col gap-2">
        <Field.Field>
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
          />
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
          <p id="tt-rate-unit-help" class="text-sm font-medium text-foreground whitespace-normal">
            Payroll pays one approved deliverable at the employee's rate.
            Hourly rates stay unavailable until submissions capture hours.
          </p>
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
            ]}
          >
            <Select.Trigger size="sm" id="tt-submission-mode" class="w-full min-w-0" aria-describedby="tt-submission-mode-help">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="link" label="External Link">External Link</Select.Item>
              <Select.Item value="text" label="Pasted Text">Pasted Text</Select.Item>
            </Select.Content>
          </Select.Root>
          <p id="tt-submission-mode-help" class="text-sm font-medium text-foreground whitespace-normal">
            Link tasks (reels, posters) take a URL; text tasks (articles,
            captions) take pasted content at submission.
          </p>
        </Field.Field>

        <Field.Label class="w-fit cursor-pointer items-start gap-3 py-2">
          <Checkbox
            name="requires_approval"
            class="mt-0.5"
            bind:checked={requiresApproval}
          />
          <span>
            <span class="block font-medium">Require Approval</span>
            <span class="block text-sm text-foreground/60">
              Work must be approved before it can be included in payroll.
            </span>
          </span>
        </Field.Label>
      </div>

      <Dialog.Footer>
        {#if isEdit && canDeleteCatalog}
          <Button variant="destructive" type="button" class="me-auto" disabled={saving} onclick={() => (deleteOpen = true)}>
            <Trash2Icon />
            Delete
          </Button>
        {/if}
        <Button variant="outline" type="button" onclick={() => (modalOpen = false)}>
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
      <AlertDialog.Cancel variant="outline">Cancel</AlertDialog.Cancel>
      <AlertDialog.Action variant="destructive" onclick={handleDelete}>
        Delete
      </AlertDialog.Action>
    </AlertDialog.Footer>
  </AlertDialog.Content>
</AlertDialog.Root>
