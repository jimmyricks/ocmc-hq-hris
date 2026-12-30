<script lang="ts">
    import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import * as DropdownMenu from "$lib/components/ui/dropdown-menu/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import ChevronDownIcon from "@lucide/svelte/icons/chevron-down";
  import TrashIcon from "@lucide/svelte/icons/trash-2";
  import {
    bulkUpdateTaskStatus,
    type BulkTaskAction,
    type BulkTaskResult,
  } from "$lib/api/project-tasks.js";
  import type { Task } from "$lib/task-manager/types.js";
  import { toast } from "svelte-sonner";

  type Props = {
    tasks: Task[];
    canApprove: boolean;
    onDone: () => void;
  };

  let { tasks, canApprove, onDone }: Props = $props();

  const ACTION_COPY: Record<
    BulkTaskAction,
    { label: string; confirmTitle: string; confirmBody: string }
  > = {
    start: {
      label: "Start",
      confirmTitle: "Start selected tasks?",
      confirmBody:
        "Tasks move from To Do to In Progress. Tasks that are missing an assignee or due date, or already started, are skipped.",
    },
    submit: {
      label: "Submit for review",
      confirmTitle: "Submit selected tasks for review?",
      confirmBody:
        "Tasks move from In Progress to For Review without a deliverable link. Tasks you are not allowed to submit are skipped.",
    },
    approve: {
      label: "Approve",
      confirmTitle: "Approve selected tasks?",
      confirmBody:
        "Tasks in For Review are approved without remarks. Tasks without an outstanding submission are skipped.",
    },
    delete: {
      label: "Delete",
      confirmTitle: "Delete selected tasks?",
      confirmBody:
        "Tasks are permanently removed — this cannot be undone. Tasks beyond In Progress, or with submissions, subtasks, or payroll locks, are skipped.",
    },
  };

  // Bulk pipeline actions only apply when every selected task sits in the
  // same state; mixed selections can only be deleted.
  const distinctStates = $derived(
    new Set(tasks.map((task) => task.workflow_state ?? task.status)),
  );
  const singleState = $derived(
    distinctStates.size === 1 ? [...distinctStates][0] : null,
  );
  const pipelineAction = $derived<BulkTaskAction | null>(
    singleState === "to_do"
      ? "start"
      : singleState === "in_progress" || singleState === "submitted"
        ? "submit"
        : singleState === "for_review" && canApprove
          ? "approve"
          : null,
  );

  let confirmAction = $state<BulkTaskAction | null>(null);
  let busy = $state(false);
  let failures = $state<{ task: Task; error: string }[]>([]);
  let resultsOpen = $state(false);

  const count = $derived(tasks.length);

  function taskLabel(task: Task) {
    return task.title?.trim() || "Untitled task";
  }

  async function runAction(action: BulkTaskAction) {
    if (busy) return;
    busy = true;
    try {
      const response = await bulkUpdateTaskStatus(
        tasks.map((task) => task.id),
        action,
      );
      const byId = new Map(tasks.map((task) => [task.id, task]));
      const failed = response.results.filter((result: BulkTaskResult) => !result.ok);
      if (!failed.length) {
        toast.success(
          response.succeeded === 1
            ? "1 task updated."
            : `${response.succeeded} tasks updated.`,
        );
      } else {
        failures = failed.map((result) => ({
          task: byId.get(result.task_id) ?? ({ id: result.task_id, title: "Unknown task" } as Task),
          error: result.error ?? "This task could not be updated.",
        }));
        resultsOpen = true;
        if (response.succeeded > 0) {
          toast.warning(
            `${response.succeeded} of ${response.results.length} tasks updated. ${failed.length} skipped.`,
          );
        } else {
          toast.error("None of the selected tasks could be updated.");
        }
      }
      onDone();
    } catch (error) {
      console.error("Bulk task update failed:", error);
      toast.error("Tasks could not be updated. Try again.");
    } finally {
      busy = false;
    }
  }
  const Ui = $derived(dialogParts());
  const UiAlert = $derived(dialogParts(true));
</script>

<DropdownMenu.Root>
  <DropdownMenu.Trigger>
    {#snippet child({ props })}
      <Button
        {...props}
        size="sm"
        type="button"
        disabled={busy}
        aria-label="Actions"
        class="h-11 w-11 px-0 min-[50rem]:h-7 min-[50rem]:w-auto min-[50rem]:px-2.5"
      >
        <span class="hidden min-[50rem]:inline">Actions</span>
        <ChevronDownIcon class="size-5 min-[50rem]:size-4" aria-hidden="true" />
      </Button>
    {/snippet}
  </DropdownMenu.Trigger>
  <DropdownMenu.Content class="w-48" align="end">
    {#if pipelineAction}
      <DropdownMenu.Item onclick={() => (confirmAction = pipelineAction)}>
        {ACTION_COPY[pipelineAction].label}
      </DropdownMenu.Item>
      <DropdownMenu.Separator />
    {/if}
    <DropdownMenu.Item
      variant="destructive"
      onclick={() => (confirmAction = "delete")}
    >
      <TrashIcon class="size-4" />
      Delete
    </DropdownMenu.Item>
  </DropdownMenu.Content>
</DropdownMenu.Root>

<ResponsiveDialog
  bind:open={() => confirmAction !== null, (open) => { if (!open && !busy) confirmAction = null; }}
  alert
>
  {#snippet body()}
    {#if confirmAction}
      <UiAlert.Header>
        <UiAlert.Title>{ACTION_COPY[confirmAction].confirmTitle}</UiAlert.Title>
        <UiAlert.Description class="max-[49.999rem]:hidden">
          {count}
          {count === 1 ? "task" : "tasks"} selected. {ACTION_COPY[confirmAction].confirmBody}
        </UiAlert.Description>
      </UiAlert.Header>
    {/if}
  {/snippet}

  {#snippet footer()}
    {#if confirmAction}
      <UiAlert.Footer>
        <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" disabled={busy} onclick={() => (confirmAction = null)}>Cancel</Button>
        <Button
          variant={confirmAction === "delete" ? "destructive" : "default"}
          type="button"
          class="max-[49.999rem]:order-first max-[49.999rem]:w-full"
          disabled={busy}
          onclick={() => {
            const action = confirmAction;
            confirmAction = null;
            if (action) void runAction(action);
          }}
        >
          {ACTION_COPY[confirmAction].label}
        </Button>
      </UiAlert.Footer>
    {/if}
  {/snippet}
</ResponsiveDialog>

<ResponsiveDialog bind:open={resultsOpen} class="max-w-lg">
  {#snippet body()}
    <Ui.Header>
      <Ui.Title>Some tasks were skipped</Ui.Title>
      <Ui.Description class="max-[49.999rem]:hidden">
        These tasks could not be updated. Fix each task individually, then try again.
      </Ui.Description>
    </Ui.Header>
    <ul class="flex max-h-80 flex-col gap-3 overflow-y-auto py-2">
      {#each failures as failure (failure.task.id)}
        <li class="flex flex-col gap-0.5">
          <span class="text-sm font-medium">{taskLabel(failure.task)}</span>
          <span class="text-sm text-muted-foreground">{failure.error}</span>
        </li>
      {/each}
    </ul>
    {/snippet}

    {#snippet footer()}
    <Ui.Footer>
      <Button variant="ghost" onclick={() => (resultsOpen = false)}>Close</Button>
    </Ui.Footer>
    {/snippet}
</ResponsiveDialog>
