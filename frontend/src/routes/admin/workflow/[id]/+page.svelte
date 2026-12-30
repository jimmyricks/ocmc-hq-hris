<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as RadioGroup from "$lib/components/ui/radio-group/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { page } from "$app/state";
  import { goto } from "$app/navigation";
  import WorkflowGraph from "$lib/components/workflow/workflow-graph.svelte";
  import { workflowApi } from "$lib/workflow/api";
  import type {
    WorkflowCatalogAction,
    WorkflowCatalogState,
    WorkflowSavePayload,
  } from "$lib/workflow/types";
  import { getWorkspaceContext } from "$lib/api/workspaces";
  import type { WorkspaceContext } from "$lib/workspaces/types";
  import { toast } from "svelte-sonner";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import ArrowLeftIcon from "@lucide/svelte/icons/arrow-left";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

  interface EditorState {
    key: string;
    stateId: string;
    label: string;
    slug: string;
    isInitial: boolean;
    x: number;
    y: number;
  }

  interface EditorTransition {
    key: string;
    fromKey: string;
    toKey: string;
    actionId: string;
    actionText: string;
    memberAllowed: boolean;
    supervisorAllowed: boolean;
  }

  const defaultStateLabels = [
    "Draft",
    "Pending",
    "For Approval",
    "Approved",
    "Needs Revision",
    "Done",
  ];
  const defaultTransitions = [
    {
      from: "Draft",
      to: "Pending",
      action: "Start",
      member: true,
      supervisor: true,
    },
    {
      from: "Pending",
      to: "For Approval",
      action: "Submit For Review",
      member: true,
      supervisor: false,
    },
    {
      from: "For Approval",
      to: "Approved",
      action: "Approve",
      member: false,
      supervisor: true,
    },
    {
      from: "For Approval",
      to: "Needs Revision",
      action: "Request Changes",
      member: false,
      supervisor: true,
    },
    {
      from: "For Approval",
      to: "Pending",
      action: "Reject",
      member: false,
      supervisor: true,
    },
    {
      from: "Needs Revision",
      to: "For Approval",
      action: "Submit For Review",
      member: true,
      supervisor: false,
    },
    {
      from: "Approved",
      to: "Done",
      action: "Complete",
      member: false,
      supervisor: true,
    },
  ];

  let workflowId = $derived(page.params.id ?? "");
  let isNew = $derived(workflowId === "new");
  let loading = $state(true);
  let saving = $state(false);
  let workspaceContext = $state<WorkspaceContext | null>(null);
  let catalogStates = $state<WorkflowCatalogState[]>([]);
  let catalogActions = $state<WorkflowCatalogAction[]>([]);
  let editorStates = $state<EditorState[]>([]);
  let editorTransitions = $state<EditorTransition[]>([]);
  let selectedStateKey = $state<string | null>(null);
  let newStateLabel = $state("");
  let newTransition = $state({
    fromKey: "",
    toKey: "",
    actionText: "",
    memberAllowed: true,
    supervisorAllowed: false,
  });

  let formData = $state({
    name: "",
    target_entity: "task",
    is_active: true,
    is_default: false,
    workspace_id: null as string | null,
  });

  function key() {
    return crypto.randomUUID();
  }

  function normalize(value: string) {
    return value
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_");
  }

  function findState(label: string) {
    const slug = normalize(label);
    return catalogStates.find(
      (state) =>
        state.slug === slug ||
        state.label.toLowerCase() === label.trim().toLowerCase(),
    );
  }

  function findAction(label: string) {
    const slug = normalize(label);
    return catalogActions.find(
      (action) =>
        action.slug === slug ||
        action.label.toLowerCase() === label.trim().toLowerCase(),
    );
  }

  function applyDefaultTemplate() {
    editorStates = defaultStateLabels.map((label, index) => {
      const state = findState(label);
      return {
        key: key(),
        stateId: state?.id ?? "",
        label,
        slug: state?.slug ?? normalize(label),
        isInitial: index === 0,
        x: index * 240,
        y: index % 2 ? 140 : 40,
      };
    });
    editorTransitions = defaultTransitions.map((transition) => {
      const from = editorStates.find(
        (state) => state.label === transition.from,
      )!;
      const to = editorStates.find((state) => state.label === transition.to)!;
      const action = findAction(transition.action);
      return {
        key: key(),
        fromKey: from.key,
        toKey: to.key,
        actionId: action?.id ?? "",
        actionText: transition.action,
        memberAllowed: transition.member,
        supervisorAllowed: transition.supervisor,
      };
    });
    selectedStateKey = editorStates[0]?.key ?? null;
  }

  async function loadWorkflow() {
    loading = true;
    try {
      const [states, actions, context] = await Promise.all([
        workflowApi.listStates().catch(() => [] as WorkflowCatalogState[]),
        workflowApi.listActions().catch(() => [] as WorkflowCatalogAction[]),
        getWorkspaceContext().catch(() => null),
      ]);
      catalogStates = states;
      catalogActions = actions;
      workspaceContext = context;

      if (isNew) {
        formData = {
          name: "",
          target_entity: "task",
          is_active: true,
          is_default: false,
          workspace_id: null,
        };
        applyDefaultTemplate();
        return;
      }

      const workflow = await workflowApi.get(workflowId);
      formData = {
        name: workflow.name,
        target_entity: workflow.target_entity,
        is_active: workflow.is_active,
        is_default: workflow.is_default,
        workspace_id: workflow.workspace_id ?? null,
      };
      editorStates = workflow.state_links.map((link, index) => ({
        key: link.id,
        stateId: link.state_id,
        label: link.state_label,
        slug: link.state_slug,
        isInitial: link.is_initial,
        x: Number(link.visual_config?.x ?? index * 240),
        y: Number(link.visual_config?.y ?? (index % 2 ? 140 : 40)),
      }));
      const keyByLinkId = new Map(
        workflow.state_links.map((link, index) => [
          link.id,
          editorStates[index].key,
        ]),
      );
      editorTransitions = workflow.transitions.map((transition) => ({
        key: transition.id,
        fromKey: keyByLinkId.get(transition.from_state_link_id) ?? "",
        toKey: keyByLinkId.get(transition.to_state_link_id) ?? "",
        actionId: transition.action_id,
        actionText: transition.action_label ?? transition.action_slug,
        memberAllowed:
          transition.allowed_roles.includes("project:member") ||
          transition.allowed_roles.includes("workspace:member"),
        supervisorAllowed:
          transition.allowed_roles.includes("project:manager") ||
          transition.allowed_roles.includes("workspace:supervisor"),
      }));
      selectedStateKey = editorStates[0]?.key ?? null;
    } catch (error: any) {
      toast.error(error?.message || "Failed to load workflow");
    } finally {
      loading = false;
    }
  }

  const workflowErrors = createFormErrors();

  function formErrorsRequireName() {
    return workflowErrors.requireText("name", formData.name, "Workflow name");
  }

  function addState() {
    const label = newStateLabel.trim();
    if (!label) return;
    workflowErrors.clearError("stateName");
    if (
      editorStates.some((state) => normalize(state.label) === normalize(label))
    ) {
      workflowErrors.setError("stateName", "A state with that name already exists.");
      return;
    }
    const catalogState = findState(label);
    const state = {
      key: key(),
      stateId: catalogState?.id ?? "",
      label,
      slug: catalogState?.slug ?? normalize(label),
      isInitial: editorStates.length === 0,
      x: 80 + editorStates.length * 220,
      y: 220,
    };
    editorStates = [...editorStates, state];
    selectedStateKey = state.key;
    newStateLabel = "";
  }

  function removeState(stateKey: string) {
    editorStates = editorStates.filter((state) => state.key !== stateKey);
    editorTransitions = editorTransitions.filter(
      (transition) =>
        transition.fromKey !== stateKey && transition.toKey !== stateKey,
    );
    if (selectedStateKey === stateKey) selectedStateKey = null;
  }

  const initialStateKey = $derived(editorStates.find((state) => state.isInitial)?.key ?? "");

  function setInitial(stateKey: string) {
    if (!stateKey) return;
    editorStates = editorStates.map((state) => ({
      ...state,
      isInitial: state.key === stateKey,
    }));
  }

  function addTransition(
    fromKey = newTransition.fromKey,
    toKey = newTransition.toKey,
    actionText = newTransition.actionText,
    memberAllowed = newTransition.memberAllowed,
    supervisorAllowed = newTransition.supervisorAllowed,
  ) {
    workflowErrors.clearError("transition");
    if (!fromKey || !toKey || fromKey === toKey) {
      workflowErrors.setError("transition", "Choose two different states.");
      return;
    }
    if (!memberAllowed && !supervisorAllowed) {
      workflowErrors.setError("transition", "Select at least one project role for the transition.");
      return;
    }
    const label = actionText.trim() || "Move";
    if (
      editorTransitions.some(
        (transition) =>
          transition.fromKey === fromKey && transition.toKey === toKey,
      )
    ) {
      workflowErrors.setError("transition", "A transition already connects those states.");
      return;
    }
    const action = findAction(label);
    editorTransitions = [
      ...editorTransitions,
      {
        key: key(),
        fromKey,
        toKey,
        actionId: action?.id ?? "",
        actionText: label,
        memberAllowed,
        supervisorAllowed,
      },
    ];
    newTransition = {
      fromKey: "",
      toKey: "",
      actionText: "",
      memberAllowed: true,
      supervisorAllowed: false,
    };
  }

  function removeTransition(transitionKey: string) {
    editorTransitions = editorTransitions.filter(
      (transition) => transition.key !== transitionKey,
    );
  }

  function handleCanvasConnection(fromKey: string, toKey: string) {
    addTransition(fromKey, toKey, "Move", false, true);
  }

  function handleNodePosition(stateKey: string, x: number, y: number) {
    editorStates = editorStates.map((state) =>
      state.key === stateKey ? { ...state, x, y } : state,
    );
  }

  function stateLabel(stateKey: string) {
    return (
      editorStates.find((state) => state.key === stateKey)?.label ?? "Unknown"
    );
  }

  async function resolveState(
    state: EditorState,
  ): Promise<WorkflowCatalogState> {
    const existing = findState(state.label);
    if (existing) return existing;
    const created = await workflowApi.createState(state.label);
    const catalogState = {
      color: "neutral",
      ...created,
      label: created.label ?? state.label,
    };
    catalogStates = [...catalogStates, catalogState];
    return catalogState;
  }

  async function resolveAction(label: string): Promise<WorkflowCatalogAction> {
    const existing = findAction(label);
    if (existing) return existing;
    const created = await workflowApi.createAction(label);
    const catalogAction = { ...created, label: created.label ?? label };
    catalogActions = [...catalogActions, catalogAction];
    return catalogAction;
  }

  async function save() {
    workflowErrors.clearError("name");
    workflowErrors.clearError("states");
    let valid = true;
    if (!formErrorsRequireName()) valid = false;
    if (!editorStates.length) {
      workflowErrors.setError("states", "Add at least one workflow state.");
      valid = false;
    } else if (!editorStates.some((state) => state.isInitial)) {
      workflowErrors.setError("states", "Choose an initial state.");
      valid = false;
    }
    if (!valid) return;

    saving = true;
    try {
      const stateIds = new Map<string, string>();
      for (const state of editorStates) {
        if (!state.label.trim()) throw new Error("Every state needs a label");
        const catalogState = await resolveState(state);
        state.stateId = catalogState.id;
        state.slug = catalogState.slug;
        stateIds.set(state.key, catalogState.id);
      }

      const transitions = [];
      for (const transition of editorTransitions) {
        const fromStateId = stateIds.get(transition.fromKey);
        const toStateId = stateIds.get(transition.toKey);
        if (!fromStateId || !toStateId) {
          throw new Error(
            "Every transition must connect states in this workflow",
          );
        }
        if (!transition.memberAllowed && !transition.supervisorAllowed) {
          throw new Error("Every transition needs at least one project role");
        }
        const action = await resolveAction(
          transition.actionText.trim() || "Move",
        );
        transition.actionId = action.id;
        transitions.push({
          from_state_id: fromStateId,
          action_id: action.id,
          to_state_id: toStateId,
          allowed_roles: [
            ...(transition.memberAllowed ? ["project:member"] : []),
            ...(transition.supervisorAllowed ? ["project:manager"] : []),
          ],
        });
      }

      const payload: WorkflowSavePayload = {
        name: formData.name.trim(),
        target_entity: formData.target_entity,
        workspace_id: formData.workspace_id,
        is_active: formData.is_active,
        is_default: formData.is_default,
        state_links: editorStates.map((state, index) => ({
          state_id: stateIds.get(state.key)!,
          is_initial: state.isInitial,
          sort_order: index,
          visual_config: { x: state.x, y: state.y },
        })),
        transitions,
      };

      if (isNew) {
        const created = await workflowApi.create(payload);
        toast.success("Workflow created");
        await goto(`/workflow/${created.id}`);
      } else {
        await workflowApi.update(workflowId, payload);
        toast.success("Workflow saved");
        await loadWorkflow();
      }
    } catch (error: any) {
      toast.error(error?.message || "Failed to save workflow");
    } finally {
      saving = false;
    }
  }

  $effect(() => {
    if (workflowId) loadWorkflow();
  });
</script>

<div class="page-canvas" data-layout-label="Workflow canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="flex flex-col gap-6">
  <PageHeader
    title={isNew ? "New Workflow" : formData.name || "Workflow"}
    subtitle="Set states, transitions, and access rules."
  >
    {#snippet above()}
      <Button variant="ghost" size="sm" href="/admin/workflow">
        <ArrowLeftIcon class="size-4" />
        Back
      </Button>
    {/snippet}
    <Button size="sm"
      type="button"
      onclick={save}
      disabled={saving || loading}
    >
      {saving ? "Saving..." : isNew ? "Create workflow" : "Save workflow"}
    </Button>
  </PageHeader>

  {#if loading}
    <Card.Root
      class="flex items-center justify-center py-20"
    >
      <Spinner class="size-8" />
    </Card.Root>
  {:else}
    <Card.Root role="region" class="py-0">
      <div class="p-5 grid gap-4 sm:px-6 md:grid-cols-5">
        <Field.Field class="md:col-span-2" data-invalid={!!workflowErrors.errors.name || undefined}>
          <Field.Label for="wf-name">Workflow Name</Field.Label>
          <Input
            id="wf-name"
            bind:value={formData.name}
            placeholder="Task workflow"
            required
            maxlength={255}
            aria-invalid={!!workflowErrors.errors.name || undefined}
            oninput={() => workflowErrors.clearError("name")}
          />
          <FormError errors={workflowErrors.errors} field="name" />
        </Field.Field>
        <Field.Field>
          <span class="text-sm text-foreground font-semibold">Department</span>
          <Select.Root
            type="single"
            value={formData.workspace_id ?? "default"}
            onValueChange={(v) => (formData.workspace_id = v === "default" ? null : v)}
            items={[
              { value: "default", label: "Default workflow" },
              ...(workspaceContext?.workspaces ?? []).map((workspace) => ({
                value: workspace.id,
                label: workspace.name,
              })),
            ]}
          >
            <Select.Trigger size="sm" class="w-full min-w-0" aria-label="Department">
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="default" label="Default workflow">Default workflow</Select.Item>
              {#each workspaceContext?.workspaces ?? [] as workspace (workspace.id)}
                <Select.Item value={workspace.id} label={workspace.name}>{workspace.name}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
        </Field.Field>
        <Field.Field>
          <Field.Label for="wf-active">Active</Field.Label>
          <div class="flex h-10 items-center">
            <Checkbox id="wf-active" bind:checked={formData.is_active} />
          </div>
        </Field.Field>
        <Field.Field>
          <Field.Label for="wf-default">Default</Field.Label>
          <div class="flex h-10 items-center">
            <Checkbox id="wf-default" bind:checked={formData.is_default} />
          </div>
        </Field.Field>
      </div>
    </Card.Root>

    <Card.Root role="region" class="py-0">
      <div class="p-5 gap-4 sm:px-6">
        <div class="flex flex-row items-start justify-between gap-3">
          <div>
            <h2 class="font-semibold tracking-tight text-base">Workflow Diagram</h2>
            <p class="mt-1 text-xs text-foreground/60">
              Connect states to add transitions. Select a state to find it in
              the table.
            </p>
          </div>
          <Badge variant="info">{editorStates.length} states</Badge>
        </div>
        <WorkflowGraph
          states={editorStates.map((state) => ({
            key: state.key,
            label: state.label,
            isInitial: state.isInitial,
            x: state.x,
            y: state.y,
          }))}
          transitions={editorTransitions.map((transition) => ({
            key: transition.key,
            fromKey: transition.fromKey,
            toKey: transition.toKey,
            label: transition.actionText,
          }))}
          selectedKey={selectedStateKey}
          onconnect={handleCanvasConnection}
          onnodeposition={handleNodePosition}
          onnodeselect={(stateKey) => (selectedStateKey = stateKey)}
        />
      </div>
    </Card.Root>

    <Card.Root role="region" class="py-0">
      <div class="p-5 gap-4 sm:px-6">
        <div
          class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
        >
          <div>
            <h2 class="font-semibold tracking-tight text-base">Workflow States</h2>
            <p class="mt-1 text-xs text-foreground/60">
              Rename states and choose the entry point for new tasks.
            </p>
          </div>
          <form
            class="flex w-full gap-2 sm:w-auto"
            onsubmit={(event) => {
              event.preventDefault();
              addState();
            }} novalidate>
            <Input
              id="new-state-label"
              bind:value={newStateLabel}
              placeholder="Add a state"
              list="workflow-state-options"
              aria-label="New State Name"
            />
            <Button variant="outline" size="sm"
              type="submit"
              aria-label="Add State"
            >
              <PlusIcon class="size-4" />
              <span class="hidden sm:inline">Add State</span>
            </Button>
          </form>
          <div>
            <FormError errors={workflowErrors.errors} field="stateName" />
            <FormError errors={workflowErrors.errors} field="states" />
          </div>
          <datalist id="workflow-state-options">
            {#each catalogStates as state}
              <option value={state.label}></option>
            {/each}
          </datalist>
        </div>
      </div>
      <RadioGroup.Root
        value={initialStateKey}
        onValueChange={(value) => setInitial(value)}
        class="contents"
      >
      <DataTableFrame caption="Workflow States">
        <Table.Root>
          <Table.Header>
            <Table.Row>
              <Table.Head class="w-14">#</Table.Head>
              <Table.Head>State Name</Table.Head>
              <Table.Head>Entry State</Table.Head>
              <Table.Head>Outgoing Actions</Table.Head>
              <Table.Head class="w-20 text-right">Remove</Table.Head>
            </Table.Row>
          </Table.Header>
          <Table.Body>
            {#each editorStates as state, index (state.key)}
              <Table.Row
                class={selectedStateKey === state.key
                  ? "bg-primary/10"
                  : "cursor-pointer hover:bg-muted"}
                onclick={() => (selectedStateKey = state.key)}
              >
                <Table.Cell class="font-mono text-xs text-foreground/50">
                  {String(index + 1).padStart(2, "0")}
                </Table.Cell>
                <Table.Cell class="min-w-52">
                  <Field.Label class="sr-only" for={`state-${state.key}`}
                    >State Name</Field.Label>
                  <Input
                    id={`state-${state.key}`}
                    class="max-w-sm"
                    bind:value={state.label}
                    aria-label={`State name for row ${index + 1}`}
                  />
                </Table.Cell>
                <Table.Cell>
                  <div class="flex items-center gap-2">
                    <RadioGroup.Item
                      value={state.key}
                      id={`initial-${state.key}`}
                      aria-label={`Set ${state.label} as initial state`}
                      onclick={(event) => event.stopPropagation()}
                    />
                    <Field.Label for={`initial-${state.key}`} class="cursor-pointer">
                      {#if state.isInitial}
                        <Badge variant="soft">Initial</Badge>
                      {:else}
                        <span class="text-sm text-foreground/60"
                          >Set Initial</span
                        >
                      {/if}
                    </Field.Label>
                  </div>
                </Table.Cell>
                <Table.Cell>
                  <div class="flex flex-wrap gap-1.5">
                    {#each editorTransitions.filter((transition) => transition.fromKey === state.key) as transition (transition.key)}
                      <Badge variant="outline">
                        {stateLabel(transition.toKey)}
                      </Badge>
                    {:else}
                      <span class="text-sm text-foreground/45"
                        >No Next State</span
                      >
                    {/each}
                  </div>
                </Table.Cell>
                <Table.Cell class="text-right">
                  <Button variant="ghost" size="icon-sm"
                    type="button"
                    aria-label={`Remove ${state.label}`}
                    onclick={(event) => {
                      event.stopPropagation();
                      removeState(state.key);
                    }}
                  >
                    <Trash2Icon class="size-4" />
                  </Button>
                </Table.Cell>
              </Table.Row>
            {:else}
              <Table.Row>
                <Table.Cell colspan={5} class="text-center">
                  <DataTableEmptyState
                    title="No states yet"
                    description="Add a state to start building this workflow."
                    ctaLabel="Add State"
                    onCta={() => document.getElementById("new-state-label")?.focus()}
                  />
                </Table.Cell>
              </Table.Row>
            {/each}
          </Table.Body>
        </Table.Root>
      </DataTableFrame>
      </RadioGroup.Root>
    </Card.Root>

    <Card.Root role="region" class="py-0">
      <div class="p-5 gap-5 sm:px-6">
        <div class="flex flex-row items-start justify-between gap-3">
          <div>
            <h2 class="font-semibold tracking-tight text-base">
              Transition Matrix
            </h2>
            <p class="mt-1 text-xs text-foreground/60">
              Set allowed moves between task states.
            </p>
          </div>
          <Badge variant="outline">{editorTransitions.length} transitions</Badge>
        </div>
        <form
          class="grid gap-3 rounded-2xl bg-muted/60 p-4 lg:grid-cols-[1fr_1fr_1fr_auto] lg:items-end"
          onsubmit={(event) => {
            event.preventDefault();
            addTransition();
          }} novalidate>
          <Field.Field>
            <Field.Label for="new-transition-from"
              >Before</Field.Label>
            <Select.Root
              type="single"
              bind:value={newTransition.fromKey}
              items={editorStates.map((state) => ({ value: state.key, label: state.label }))}
            >
              <Select.Trigger size="sm" id="new-transition-from" class="w-full min-w-0">
                <Select.Value placeholder="Choose Current State" />
              </Select.Trigger>
              <Select.Content>
                {#each editorStates as state (state.key)}
                  <Select.Item value={state.key} label={state.label}>{state.label}</Select.Item>
                {/each}
              </Select.Content>
            </Select.Root>
          </Field.Field>
          <Field.Field>
            <Field.Label for="new-transition-action"
              >Action Label</Field.Label>
            <Input
              id="new-transition-action"
              bind:value={newTransition.actionText}
              placeholder="e.g. Submit for review"
              list="workflow-action-options"
            />
          </Field.Field>
          <Field.Field>
            <Field.Label for="new-transition-to"
              >After / Next State</Field.Label>
            <Select.Root
              type="single"
              bind:value={newTransition.toKey}
              items={editorStates.map((state) => ({ value: state.key, label: state.label }))}
            >
              <Select.Trigger size="sm" id="new-transition-to" class="w-full min-w-0">
                <Select.Value placeholder="Choose Next State" />
              </Select.Trigger>
              <Select.Content>
                {#each editorStates as state (state.key)}
                  <Select.Item value={state.key} label={state.label}>{state.label}</Select.Item>
                {/each}
              </Select.Content>
            </Select.Root>
          </Field.Field>
          <Button size="sm"
            type="submit"
            class="lg:mb-0.5"
            disabled={editorStates.length < 2}
          >
            <PlusIcon class="size-4" />
            Add Transition
          </Button>
          <div class="flex flex-wrap gap-4 lg:col-span-4">
            <Field.Field orientation="horizontal">
              <Checkbox id="nt-member-allowed" bind:checked={newTransition.memberAllowed} />
              <Field.Label for="nt-member-allowed" class="font-normal">Project members can move</Field.Label>
            </Field.Field>
            <Field.Field orientation="horizontal">
              <Checkbox id="nt-supervisor-allowed" bind:checked={newTransition.supervisorAllowed} />
              <Field.Label for="nt-supervisor-allowed" class="font-normal">Project managers can move</Field.Label>
            </Field.Field>
          </div>
          <div class="lg:col-span-4">
            <FormError errors={workflowErrors.errors} field="transition" />
          </div>
        </form>

        <datalist id="workflow-action-options">
          {#each catalogActions as action}
            <option value={action.label}></option>
          {/each}
        </datalist>

        <DataTableFrame caption="Workflow Transitions">
          <Table.Root>
            <Table.Header>
              <Table.Row>
                <Table.Head>Before</Table.Head>
                <Table.Head>Action</Table.Head>
                <Table.Head>After / Next State</Table.Head>
                <Table.Head>Who Can Move It?</Table.Head>
                <Table.Head class="w-16"><span class="sr-only">Remove</span></Table.Head>
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {#each editorTransitions as transition (transition.key)}
                <Table.Row>
                  <Table.Cell class="min-w-44">
                    <Badge variant="muted">
                      {stateLabel(transition.fromKey)}
                    </Badge>
                  </Table.Cell>
                  <Table.Cell class="min-w-48">
                    <Field.Label class="sr-only" for={`action-${transition.key}`}
                      >Action Label</Field.Label>
                    <Input
                      id={`action-${transition.key}`}
                      bind:value={transition.actionText}
                      placeholder="Action label"
                    />
                  </Table.Cell>
                  <Table.Cell class="min-w-52">
                    <Select.Root
                      type="single"
                      bind:value={transition.toKey}
                      items={editorStates.map((state) => ({ value: state.key, label: state.label }))}
                    >
                      <Select.Trigger size="sm" class="w-full min-w-0" aria-label={`Next state after ${stateLabel(transition.fromKey)}`}>
                        <Select.Value placeholder="Select State" />
                      </Select.Trigger>
                      <Select.Content>
                        {#each editorStates as state (state.key)}
                          <Select.Item value={state.key} label={state.label}>{state.label}</Select.Item>
                        {/each}
                      </Select.Content>
                    </Select.Root>
                  </Table.Cell>
                  <Table.Cell class="min-w-64">
                    <div class="flex flex-wrap gap-x-4 gap-y-2">
                      <Field.Field orientation="horizontal">
                        <Checkbox id={`tm-${transition.key}`} bind:checked={transition.memberAllowed} aria-label="Members can perform this transition" />
                        <Field.Label for={`tm-${transition.key}`} class="cursor-pointer">
                          <Badge variant={transition.memberAllowed ? "info" : "outline"}
                          >
                            Project member
                          </Badge>
                        </Field.Label>
                      </Field.Field>
                      <Field.Field orientation="horizontal">
                        <Checkbox id={`ts-${transition.key}`} bind:checked={transition.supervisorAllowed} aria-label="Supervisors can perform this transition" />
                        <Field.Label for={`ts-${transition.key}`} class="cursor-pointer">
                          <Badge variant={transition.supervisorAllowed ? "warning" : "outline"}
                          >
                            Project manager
                          </Badge>
                        </Field.Label>
                      </Field.Field>
                    </div>
                  </Table.Cell>
                  <Table.Cell class="text-right">
                    <Button variant="ghost" size="icon-sm"
                      type="button"
                      aria-label={`Remove transition from ${stateLabel(transition.fromKey)} to ${stateLabel(transition.toKey)}`}
                      onclick={() => removeTransition(transition.key)}
                    >
                      <Trash2Icon class="size-4" />
                    </Button>
                  </Table.Cell>
                </Table.Row>
              {:else}
                <Table.Row>
                  <Table.Cell colspan={5} class="text-center">
                    <DataTableEmptyState
                      title="No transitions yet"
                      description="Connect states in the diagram or add a before/after action above."
                      ctaLabel="Add Transition"
                      onCta={() => document.getElementById("new-transition-from")?.focus()}
                    />
                  </Table.Cell>
                </Table.Row>
              {/each}
            </Table.Body>
          </Table.Root>
        </DataTableFrame>
      </div>
    </Card.Root>
  {/if}
</div>
  </div>
</div>
