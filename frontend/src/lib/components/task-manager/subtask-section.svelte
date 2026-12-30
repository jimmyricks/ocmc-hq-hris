<script lang="ts">
  import { browser } from "$app/environment";
  import { toast } from "svelte-sonner";
    import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import DataTable from "$lib/components/data-table.svelte";
  import MultiUserCombobox from "$lib/components/multi-user-combobox.svelte";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import {
    listSubtasks,
    createSubtask,
    updateSubtask,
    quickAddSubtasks,
    type SubtaskRow,
  } from "$lib/api/project-tasks";
  import { lookupUsers } from "$lib/api/users";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import { stateBadge, taskState } from "$lib/task-manager/utils.js";
  import {
    PROJECT_TYPE_LABELS,
    projectTypeOf,
  } from "$lib/task-manager/project-types.js";
  import type {
    TaskType,
    User,
  } from "$lib/task-manager/types.js";

  import PlusIcon from "@lucide/svelte/icons/plus";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import SparklesIcon from "@lucide/svelte/icons/sparkles";

  interface Props {
    /** The parent song task. */
    taskId: string;
    projectId: string;
    projectType?: string | null;
    taskTypes?: TaskType[];
    /** Project managers/admins can add subtasks and change assignments. */
    canManage?: boolean;
    onOpenTask?: (taskId: string) => void;
    onSubtasksChange?: (subtasks: SubtaskRow[]) => void;
  }

  let {
    taskId,
    projectId,
    projectType = null,
    taskTypes = [],
    canManage = false,
    onOpenTask,
    onSubtasksChange,
  }: Props = $props();

  const STANDARD_SUBTASKS = [
    "Writing",
    "Arrangement",
    "Recording",
    "Mixing and mastering",
  ] as const;

  type SubtaskReviewFields = {
    latest_review_decision?: string | null;
    latest_review_note?: string | null;
  };

  function reviewNoteFor(subtask: SubtaskRow): string {
    const review = subtask as SubtaskRow & SubtaskReviewFields;
    if (
      review.latest_review_decision !== "rejected" &&
      review.latest_review_decision !== "needs_revision"
    ) {
      return "";
    }
    return review.latest_review_note?.trim() ?? "";
  }

  function setSubtasks(rows: SubtaskRow[]) {
    subtasks = rows;
    onSubtasksChange?.(rows);
  }

  let subtasks = $state<SubtaskRow[]>([]);
  let projectUsers = $state<User[]>([]);
  let loading = $state(true);
  let loadError = $state("");
  let directoryLoaded = $state(false);

  let formOpen = $state(false);
  let editingId = $state<string | null>(null);
  let formTitle = $state("");
  let formTypeId = $state("");
  let formAssignees = $state<string[]>([]);
  let saving = $state(false);
  let quickAddBusy = $state(false);

  const formErrors = createFormErrors();
  const currentProjectType = $derived(projectTypeOf(projectType));

  function normalizeName(value: string): string {
    return value.toLowerCase().replace(/[^a-z0-9]+/g, "");
  }

  const assigneeOptions = $derived.by((): User[] => {
    return projectUsers.filter((user) => user.is_active !== false);
  });
  const inactiveFormAssignees = $derived(
    directoryLoaded
      ? formAssignees.filter(
          (assigneeId) => !assigneeOptions.some((user) => user.id === assigneeId),
        )
      : [],
  );

  function assigneeIdsForSave(): string[] {
    if (!directoryLoaded) return formAssignees;
    return formAssignees.filter((assigneeId) =>
      assigneeOptions.some((user) => user.id === assigneeId),
    );
  }

  function userName(id: string): string {
    const user = projectUsers.find((candidate) => candidate.id === id);
    return user ? user.full_name || user.username || user.email : "Former member";
  }

  function taskTypeName(typeId: string | null | undefined): string {
    if (!typeId) return "";
    return taskTypes.find((type) => type.id === typeId)?.name ?? "";
  }

  const applicableTaskTypes = $derived(
    taskTypes.filter(
      (type) =>
        !type.project_type || type.project_type === currentProjectType,
    ),
  );
  const selectableTaskTypes = $derived.by(() => {
    const options = [...applicableTaskTypes];
    if (formTypeId && !options.some((type) => type.id === formTypeId)) {
      const currentType = taskTypes.find((type) => type.id === formTypeId);
      if (currentType) options.push(currentType);
    }
    return options;
  });
  const scopedTaskTypeOptions = $derived(
    selectableTaskTypes.filter((type) => type.project_type === currentProjectType),
  );
  const sharedTaskTypeOptions = $derived(
    selectableTaskTypes.filter((type) => !type.project_type),
  );
  const legacyTaskTypeOptions = $derived(
    selectableTaskTypes.filter(
      (type) => type.project_type && type.project_type !== currentProjectType,
    ),
  );

  const existingTitles = $derived(
    new Set(subtasks.map((subtask) => normalizeName(subtask.title ?? ""))),
  );

  const missingSubtasks = $derived(
    STANDARD_SUBTASKS.filter((subtask) => !existingTitles.has(normalizeName(subtask))),
  );

  const quickAddDisabled = $derived(
    quickAddBusy || saving || missingSubtasks.length === 0,
  );

  const approvedSubtaskCount = $derived(
    subtasks.filter((subtask) =>
      ["approved", "closed"].includes(taskState(subtask))
    ).length,
  );

  let subtaskRequest = 0;
  let directoryRequest = 0;

  async function load(silent = false) {
    const request = ++subtaskRequest;
    if (!silent) loading = true;
    loadError = "";
    try {
      const rows = await listSubtasks(taskId);
      if (request !== subtaskRequest) return;
      setSubtasks(rows);
    } catch (err: any) {
      if (request !== subtaskRequest) return;
      loadError = err?.message || "Subtasks could not be loaded.";
      setSubtasks([]);
    } finally {
      if (request === subtaskRequest) loading = false;
    }
  }

  $effect(() => {
    if (!browser || !taskId) return;
    void load();
    directoryLoaded = false;
    const request = ++directoryRequest;
    void lookupUsers({ projectId, pageSize: 100 })
      .then((users) => {
        if (request !== directoryRequest) return;
        projectUsers = users;
        directoryLoaded = true;
      })
      .catch(() => {
        if (request !== directoryRequest) return;
        projectUsers = [];
        directoryLoaded = false;
      });
  });

  $effect(() => {
    if (!browser) return;
    return subscribeEntityInvalidation(
      (entity) => entity.startsWith("task"),
      () => {
        if (!saving) void load(true);
      },
      500,
    );
  });

  function openCreateForm() {
    editingId = null;
    formTitle = "";
    formTypeId = "";
    formAssignees = [];
    formErrors.clearAll();
    formOpen = true;
  }

  function openEditForm(subtask: SubtaskRow) {
    editingId = subtask.id;
    formTitle = subtask.title ?? "";
    formTypeId = subtask.task_type_id ?? "";
    formAssignees = (subtask.assignees ?? []).map((assignee) => assignee.user_id);
    formErrors.clearAll();
    formOpen = true;
  }

  function closeForm() {
    formOpen = false;
    editingId = null;
    formErrors.clearAll();
  }

  async function handleSave() {
    formErrors.clearAll();
    const titleValid = formErrors.requireText("title", formTitle, "Subtask name");
    const typeValid = formErrors.requireText("task_type", formTypeId, "Task type");
    if (!titleValid || !typeValid) return;
    saving = true;
    try {
      if (editingId) {
        await updateSubtask(editingId, {
          title: formTitle.trim(),
          task_type_id: formTypeId,
          assignee_ids: assigneeIdsForSave(),
        });
        toast.success("Subtask updated");
      } else {
        await createSubtask(taskId, {
          task_type_id: formTypeId,
          title: formTitle.trim(),
          priority: "medium",
          assignee_ids: assigneeIdsForSave(),
        });
        toast.success("Subtask added");
      }
      closeForm();
      await load(true);
    } catch (err: any) {
      toast.error(err?.message || "The subtask could not be saved.");
    } finally {
      saving = false;
    }
  }

  async function handleQuickAdd() {
    if (quickAddBusy) return;
    quickAddBusy = true;
    try {
      setSubtasks(await quickAddSubtasks(taskId));
      toast.success("Subtasks added");
    } catch (err: any) {
      toast.error(err?.message || "The subtasks could not be added.");
      await load(true);
    } finally {
      quickAddBusy = false;
    }
  }

  function assigneeNames(subtask: SubtaskRow): string {
    const assignees = subtask.assignees ?? [];
    if (assignees.length === 0) return "Unassigned";
    return assignees
      .map((assignee) => assignee.name || userName(assignee.user_id))
      .join(", ");
  }

  function openSubtask(subtask: SubtaskRow) {
    onOpenTask?.(subtask.id);
  }

  const subtaskColumns = $derived([
    {
      id: "subtask",
      label: "Subtask",
      value: (subtask: SubtaskRow) => subtask.title ?? "",
      description: (subtask: SubtaskRow) => reviewNoteFor(subtask),
      sortable: false,
    },
    {
      id: "type",
      label: "Task Type",
      value: (subtask: SubtaskRow) => taskTypeName(subtask.task_type_id) || "—",
      sortable: false,
    },
    {
      id: "assigned",
      label: "Assigned To",
      value: (subtask: SubtaskRow) => assigneeNames(subtask),
      sortable: false,
    },
    {
      id: "status",
      label: "Status",
      value: (subtask: SubtaskRow) =>
        stateBadge({
          workflow_state: subtask.workflow_state,
          status: subtask.status,
        }).label,
      badgeVariant: (subtask: SubtaskRow) =>
        stateBadge({
          workflow_state: subtask.workflow_state,
          status: subtask.status,
        }).badgeVariant,
      sortable: false,
    },
  ]);
  const Ui = $derived(dialogParts());
</script>

<section class="mt-4 flex min-w-0 flex-col gap-3" aria-labelledby="subtasks-heading">
  <div class="flex flex-wrap items-center justify-between gap-2">
    <div class="flex min-w-0 items-baseline gap-2">
      <h3 id="subtasks-heading" class="text-sm font-medium">Subtasks</h3>
      {#if subtasks.length > 0}
        <span class="text-sm text-foreground/60">
          {approvedSubtaskCount} of {subtasks.length} approved
        </span>
      {/if}
    </div>
    {#if canManage}
      <div class="flex items-center gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          onclick={() => void handleQuickAdd()}
          disabled={quickAddDisabled}
          title={missingSubtasks.length === 0
            ? "All four standard subtasks already exist"
            : "Add the standard subtasks that are missing"}
        >
          <SparklesIcon data-icon="inline-start" />
          {quickAddBusy ? "Adding subtasks..." : "Add standard subtasks"}
        </Button>
        <Button type="button" size="sm" onclick={openCreateForm}>
          <PlusIcon data-icon="inline-start" />
          Add subtask
        </Button>
      </div>
    {/if}
  </div>

  {#if loading}
    <div class="flex flex-col gap-2">
      <Skeleton class="h-10 w-full" aria-hidden="true"></Skeleton>
      <Skeleton class="h-10 w-full" aria-hidden="true"></Skeleton>
    </div>
  {:else if loadError}
    <p class="text-sm text-destructive">{loadError}</p>
  {:else}
    <DataTable
      data={subtasks}
      columns={subtaskColumns}
      caption="Subtasks for this song"
      size="sm"
      mobileColumns={["type", "assigned", "status"]}
      rowKey={(subtask) => subtask.id}
      emptyText="No subtasks yet"
      emptyDescription="Split this song into subtasks like writing and recording."
      emptyCtaLabel={canManage ? "Add subtask" : undefined}
      onEmptyCta={canManage ? openCreateForm : undefined}
    >
      {#snippet rowActions(subtask: SubtaskRow)}
        {#if onOpenTask}
          <Button
            type="button"
            variant="ghost"
            size="sm"
            aria-label={`Open ${subtask.title}`}
            onclick={() => openSubtask(subtask)}
          >
            Open
          </Button>
        {/if}
        {#if canManage}
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            aria-label={`Edit ${subtask.title}`}
            onclick={() => openEditForm(subtask)}
          >
            <PencilIcon />
          </Button>
        {/if}
      {/snippet}
    </DataTable>
  {/if}
</section>

<ResponsiveDialog bind:open={formOpen} class="max-w-lg">
  {#snippet body()}
    <form
      id="subtask-form"
      onsubmit={(event) => {
        event.preventDefault();
        void handleSave();
      }}
      novalidate
    >
      <Ui.Header>
        <Ui.Title>{editingId ? "Edit subtask" : "Add subtask"}</Ui.Title>
        <Ui.Description class="max-[49.999rem]:hidden">
          Choose the work type and the project members responsible for this subtask.
        </Ui.Description>
      </Ui.Header>

      <Field.Group>
        <Field.Field data-invalid={!!formErrors.errors.title || undefined}>
          <Field.Label for="subtask-title">Subtask Name</Field.Label>
          <Input
            type="text"
            id="subtask-title"
            class="text-sm"
            name="title"
            placeholder="e.g. Writing"
            bind:value={formTitle}
            required
            maxlength={255}
            aria-invalid={!!formErrors.errors.title || undefined}
            oninput={() => formErrors.clearError("title")}
          />
          <FormError errors={formErrors.errors} field="title" />
        </Field.Field>

        <Field.Field data-invalid={!!formErrors.errors.task_type || undefined}>
          <Field.Label for="subtask-type">Task Type</Field.Label>
          <Select.Root
            type="single"
            value={formTypeId}
            onValueChange={(value) => {
              formTypeId = value;
              formErrors.clearError("task_type");
            }}
            items={selectableTaskTypes.map((type) => ({ value: type.id, label: type.name ?? "" }))}
          >
            <Select.Trigger
              id="subtask-type"
              class="w-full min-w-0"
              aria-invalid={!!formErrors.errors.task_type || undefined}
            >
              <Select.Value placeholder="Select a task type..." />
            </Select.Trigger>
            <Select.Content>
              {#if scopedTaskTypeOptions.length}
                <Select.Group>
                  <Select.Label>{PROJECT_TYPE_LABELS[currentProjectType]}</Select.Label>
                  {#each scopedTaskTypeOptions as type (type.id)}
                    <Select.Item value={type.id} label={type.name ?? ""}>{type.name}</Select.Item>
                  {/each}
                </Select.Group>
              {/if}
              {#if sharedTaskTypeOptions.length}
                {#if scopedTaskTypeOptions.length}<Select.Separator />{/if}
                <Select.Group>
                  <Select.Label>All projects</Select.Label>
                  {#each sharedTaskTypeOptions as type (type.id)}
                    <Select.Item value={type.id} label={type.name ?? ""}>{type.name}</Select.Item>
                  {/each}
                </Select.Group>
              {/if}
              {#if legacyTaskTypeOptions.length}
                {#if scopedTaskTypeOptions.length || sharedTaskTypeOptions.length}<Select.Separator />{/if}
                <Select.Group>
                  <Select.Label>Current selection</Select.Label>
                  {#each legacyTaskTypeOptions as type (type.id)}
                    <Select.Item value={type.id} label={type.name ?? ""}>{type.name}</Select.Item>
                  {/each}
                </Select.Group>
              {/if}
            </Select.Content>
          </Select.Root>
          <FormError errors={formErrors.errors} field="task_type" />
        </Field.Field>

        <Field.Field>
          <Field.Label for="subtask-assignees">Assigned To</Field.Label>
          <MultiUserCombobox
            id="subtask-assignees"
            bind:values={formAssignees}
            options={assigneeOptions}
            placeholder={assigneeOptions.length ? "Select project members..." : "No active project members found"}
            disabled={!assigneeOptions.length}
            ariaDescribedby="subtask-assignees-help"
          />
          <Field.Description id="subtask-assignees-help">
            Choose one or more active project members.
            {#if inactiveFormAssignees.length}
              Inactive or removed members will be removed when this subtask is saved.
            {/if}
          </Field.Description>
        </Field.Field>
      </Field.Group>
    </form>
  {/snippet}

  {#snippet footer()}
    <Ui.Footer>
      <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" onclick={closeForm}>Cancel</Button>
      <Button type="submit" form="subtask-form" disabled={saving} class="max-[49.999rem]:order-first max-[49.999rem]:w-full">
        {saving ? "Saving..." : editingId ? "Save subtask" : "Add subtask"}
      </Button>
    </Ui.Footer>
  {/snippet}
</ResponsiveDialog>
