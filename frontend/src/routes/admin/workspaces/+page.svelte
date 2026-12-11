<script lang="ts">
  import { onMount } from "svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { toast } from "$lib/notifications";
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

<div class="flex flex-col gap-6">
  <header>
    <h1 class="text-2xl font-bold tracking-tight">Departments</h1>
    <p class="mt-1 text-sm text-base-content/60">
      Manage department colors and bookable resources.
    </p>
  </header>

  {#if loading}
    <p class="text-sm text-base-content/60">Loading departments...</p>
  {:else}
    <section class="card bg-base-100 shadow-sm">
      <div class="flex flex-col gap-5 p-5">
        <div class="fieldset min-w-0">
          <label class="label font-semibold text-base-content" for="workspace-select">
            Department
          </label>
          <Select.Root
            type="single"
            value={workspaceId}
            onValueChange={selectWorkspace}
          >
            <Select.Trigger id="workspace-select" class="w-full sm:max-w-md">
              <span class="truncate">
                {selectedWorkspace?.name ?? "Select department"}
              </span>
            </Select.Trigger>
            <Select.Content>
              <Select.Group>
                {#each context?.workspaces ?? [] as workspace (workspace.id)}
                  <Select.Item value={workspace.id} label={workspace.name}>
                    {workspace.name}
                  </Select.Item>
                {/each}
              </Select.Group>
            </Select.Content>
          </Select.Root>
        </div>

        {#if selectedWorkspace}
          <div class="flex flex-wrap items-end gap-3">
            <div class="fieldset min-w-0 w-40">
              <label class="label font-semibold text-base-content" for="workspace-color">
                Planner color
              </label>
              <input
                id="workspace-color"
                type="color"
                class="input border-base-300 w-full input-sm p-1"
                bind:value={workspaceColor}
              />
            </div>
            <button type="button" onclick={saveColor} class="btn btn-primary btn-sm">
              Save color
            </button>
          </div>
        {/if}

        <section class="flex flex-col gap-4 rounded-xl border p-4">
          <div>
            <h2 class="font-semibold">Rooms and resources</h2>
            <p class="mt-1 text-sm text-base-content/60">
              Available to book for events and recurring sessions.
            </p>
          </div>
          <div class="grid gap-3 sm:grid-cols-[minmax(0,1fr)_180px_auto] sm:items-end">
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="resource-name">
                Resource name
              </label>
              <input
                id="resource-name"
                class="input border-base-300 w-full input-sm"
                bind:value={resourceName}
              />
            </div>
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="resource-type">
                Resource type
              </label>
              <Select.Root
                type="single"
                value={resourceType}
                onValueChange={(value) =>
                  (resourceType = (value as typeof resourceType) ?? "room")}
              >
                <Select.Trigger id="resource-type" class="w-full">
                  <span class="capitalize">{resourceType}</span>
                </Select.Trigger>
                <Select.Content>
                  <Select.Group>
                    <Select.Item value="room" label="Room">Room</Select.Item>
                    <Select.Item value="equipment" label="Equipment">Equipment</Select.Item>
                    <Select.Item value="instructor" label="Instructor">Instructor</Select.Item>
                    <Select.Item value="other" label="Other">Other</Select.Item>
                  </Select.Group>
                </Select.Content>
              </Select.Root>
            </div>
            <button
              type="button"
              disabled={!workspaceId || !resourceName.trim() || savingResource}
              onclick={addResource}
              class="btn btn-primary btn-sm"
            >
              {savingResource ? "Saving…" : "Add resource"}
            </button>
          </div>
          <div class="flex flex-wrap gap-2">
            {#each resources as resource (resource.id)}
              <div class="flex items-center gap-2 rounded-lg bg-base-200/50 px-3 py-2">
                <span class="text-sm font-medium">{resource.name}</span>
                <div class="badge badge-soft badge-secondary">
                  {resource.resource_type}
                </div>
                <button
                  type="button"
                  onclick={() => deactivateResource(resource)}
                  class="btn btn-ghost btn-sm"
                >
                  Deactivate
                </button>
              </div>
            {:else}
              <p class="text-sm text-base-content/60">
                No resources configured for this department.
              </p>
            {/each}
          </div>
        </section>
      </div>
    </section>
  {/if}
</div>
