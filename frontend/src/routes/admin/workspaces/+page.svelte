<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { onMount } from "svelte";
  import { toast } from "svelte-sonner";
  import { updateWorkspace } from "$lib/api/workspaces";
  import { workspaceApi } from "$lib/workspaces/api.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import type { WorkspaceContext } from "$lib/workspaces/types.js";

  type AdminResource = {
    id: string;
    workspace_id: string | null;
    name: string;
    resource_type: string;
  };

  const appState = useAppState();
  let context = $state<WorkspaceContext | null>(null);
  let resources = $state<AdminResource[]>([]);
  let workspaceId = $state("");
  let workspaceColor = $state("#45aeee");
  let loading = $state(true);
  let resourceName = $state("");
  let resourceType = $state<"room" | "equipment" | "instructor" | "other">(
    "room",
  );
  let savingResource = $state(false);

  const selectedWorkspace = $derived(
    context?.workspaces.find((workspace) => workspace.id === workspaceId),
  );

  onMount(load);

  async function load() {
    loading = true;
    try {
      const boot = await appState.ensureBoot();
      const workspaceData = boot?.workspace_context;
      if (!workspaceData) throw new Error("Department access is unavailable");
      context = workspaceData;
      workspaceId = workspaceData.workspaces[0]?.id ?? "";
      workspaceColor = workspaceData.workspaces[0]?.color ?? "#45aeee";
      if (workspaceId) await loadResources();
    } catch (error) {
      console.error("Failed to load department administration:", error);
      toast.error("Could not load department administration");
    } finally {
      loading = false;
    }
  }

  async function loadResources() {
    if (!workspaceId) return;
    resources = await workspaceApi.getResources(workspaceId);
  }

  function selectWorkspace(value: string | undefined) {
    if (!value) return;
    workspaceId = value;
    workspaceColor =
      context?.workspaces.find((workspace) => workspace.id === value)?.color ??
      "#45aeee";
    loadResources().catch((error) => {
      console.error("Failed to load department resources:", error);
    });
  }

  async function saveColor() {
    if (!workspaceId) return;
    try {
      await updateWorkspace(workspaceId, {
        color: workspaceColor,
      });
      if (context) {
        context = {
          ...context,
          workspaces: context.workspaces.map((workspace) =>
            workspace.id === workspaceId
              ? { ...workspace, color: workspaceColor }
              : workspace,
          ),
        };
      }
      toast.success("Department color saved");
    } catch (error: any) {
      toast.error(error.message || "Could not save department color");
    }
  }

  async function addResource() {
    if (!workspaceId || !resourceName.trim()) return;
    savingResource = true;
    try {
      await workspaceApi.createResource({
        workspace_id: workspaceId,
        name: resourceName.trim(),
        resource_type: resourceType,
      });
      resourceName = "";
      await loadResources();
      toast.success("Department resource added");
    } catch (error: any) {
      toast.error(error.message || "Could not add resource");
    } finally {
      savingResource = false;
    }
  }

  async function deactivateResource(resource: AdminResource) {
    try {
      await workspaceApi.updateResource(resource.id, { is_active: false });
      await loadResources();
      toast.success("Resource deactivated");
    } catch (error: any) {
      toast.error(error.message || "Could not deactivate resource");
    }
  }
</script>

<svelte:head>
  <title>Departments · OCMC HQ</title>
</svelte:head>

<div class="page-canvas" data-layout-label="Workspaces canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="flex flex-col gap-6">
  <PageHeader
    title="Departments"
    subtitle="Manage department colors and bookable resources."
  />

  {#if loading}
    <p class="text-sm text-foreground/60">Loading departments...</p>
  {:else}
    <Card.Root role="region" class="py-0">
      <div class="flex flex-col gap-5 p-5">
        <Field.Field>
          <Field.Label for="workspace-select">
            Department
          </Field.Label>
          <Select.Root
            type="single"
            value={workspaceId}
            onValueChange={(v) => selectWorkspace(v)}
            items={(context?.workspaces ?? []).map((workspace) => ({
              value: workspace.id,
              label: workspace.name,
            }))}
          >
            <Select.Trigger size="sm" id="workspace-select" class="w-full min-w-0 sm:max-w-md">
              <Select.Value placeholder="Select department" />
            </Select.Trigger>
            <Select.Content>
              {#each context?.workspaces ?? [] as workspace (workspace.id)}
                <Select.Item value={workspace.id} label={workspace.name}>{workspace.name}</Select.Item>
              {/each}
            </Select.Content>
          </Select.Root>
        </Field.Field>

        {#if selectedWorkspace}
          <div class="flex flex-wrap items-end gap-3">
            <Field.Field class="w-40">
              <Field.Label for="workspace-color">
                Planner color
              </Field.Label>
              <Input
                id="workspace-color"
                type="color"
                class="p-1"
                bind:value={workspaceColor}
              />
            </Field.Field>
            <Button size="sm" type="button" onclick={saveColor}>
              Save color
            </Button>
          </div>
        {/if}

        <section class="flex flex-col gap-4 rounded-xl border p-4">
          <div>
            <h2 class="font-semibold">Rooms and resources</h2>
            <p class="mt-1 text-sm text-foreground/60">
              Available to book for events and recurring sessions.
            </p>
          </div>
          <form
            class="grid gap-3 sm:grid-cols-[minmax(0,1fr)_180px_auto] sm:items-end"
            onsubmit={(event) => {
              event.preventDefault();
              void addResource();
            }} novalidate>
            <Field.Field>
              <Field.Label for="resource-name">
                Resource name
              </Field.Label>
              <Input
                id="resource-name"
                bind:value={resourceName}
              />
            </Field.Field>
            <Field.Field>
              <Field.Label for="resource-type">
                Resource type
              </Field.Label>
              <Select.Root
                type="single"
                value={resourceType}
                onValueChange={(v) => (resourceType = v as typeof resourceType)}
                items={[
                  { value: "room", label: "Room" },
                  { value: "equipment", label: "Equipment" },
                  { value: "instructor", label: "Instructor" },
                  { value: "other", label: "Other" },
                ]}
              >
                <Select.Trigger size="sm" id="resource-type" class="w-full min-w-0">
                  <Select.Value />
                </Select.Trigger>
                <Select.Content>
                  <Select.Item value="room" label="Room">Room</Select.Item>
                  <Select.Item value="equipment" label="Equipment">Equipment</Select.Item>
                  <Select.Item value="instructor" label="Instructor">Instructor</Select.Item>
                  <Select.Item value="other" label="Other">Other</Select.Item>
                </Select.Content>
              </Select.Root>
            </Field.Field>
            <Button size="sm"
              type="submit"
              disabled={!workspaceId || !resourceName.trim() || savingResource}
            >
              {savingResource ? "Saving…" : "Add resource"}
            </Button>
          </form>
          <div class="flex flex-wrap gap-2">
            {#each resources as resource (resource.id)}
              <div class="flex items-center gap-2 rounded-lg bg-muted/50 px-3 py-2">
                <span class="text-sm font-medium">{resource.name}</span>
                <Badge variant="secondary">
                  {resource.resource_type}
                </Badge>
                <Button variant="ghost" size="sm"
                  type="button"
                  onclick={() => deactivateResource(resource)}
                >
                  Deactivate
                </Button>
              </div>
            {:else}
              <p class="text-sm text-foreground/60">
                No resources configured for this department.
              </p>
            {/each}
          </div>
        </section>
      </div>
    </Card.Root>
  {/if}
</div>
  </div>
</div>
