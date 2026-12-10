<script lang="ts">
  import { onMount } from "svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { toast } from "$lib/notifications";
  import { assignWorkspaceMember, listWorkspaceMembers, removeWorkspaceMember, updateWorkspace } from "$lib/api/workspaces";
  import { lookupUsers } from "$lib/api/users";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { workspaceApi } from "$lib/workspaces/api.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import type { WorkspaceContext } from "$lib/workspaces/types.js";

  type AdminUser = {
    id: string;
    full_name: string;
    username?: string;
    email: string;
  };
  type Membership = {
    id: string;
    user_id: string;
    membership_role: string;
    is_home: boolean;
  };
  type AdminResource = {
    id: string;
    workspace_id: string;
    name: string;
    resource_type: string;
  };

  const appState = useAppState();
  let context = $state<WorkspaceContext | null>(null);
  let users = $state<AdminUser[]>([]);
  let members = $state<Membership[]>([]);
  let resources = $state<AdminResource[]>([]);
  let workspaceId = $state("");
  let workspaceColor = $state("#45aeee");
  let userId = $state("");
  let loading = $state(true);
  let savingMembership = $state(false);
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
      const [boot, userData] = await Promise.all([
        appState.ensureBoot(),
        refCache.getUsers(),
      ]);
      const workspaceData = boot?.workspace_context;
      if (!workspaceData) throw new Error("Workspace access is unavailable");
      context = workspaceData;
      users = userData as AdminUser[];
      workspaceId =
        workspaceData.active_workspace_id ??
        workspaceData.workspaces[0]?.id ??
        "";
      workspaceColor =
        workspaceData.workspaces.find(
          (workspace) => workspace.id === workspaceId,
        )?.color ?? "#45aeee";
      if (workspaceId) await Promise.all([loadMembers(), loadResources()]);
    } catch (error) {
      console.error("Failed to load workspace administration:", error);
      toast.error("Could not load workspace administration");
    } finally {
      loading = false;
    }
  }

  async function loadMembers() {
    if (!workspaceId) return;
    members = await listWorkspaceMembers(workspaceId);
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
    Promise.all([loadMembers(), loadResources()]).catch((error) => {
      console.error("Failed to load workspace members:", error);
    });
  }

  function searchDirectoryUsers(search: string) {
    return lookupUsers({ search, pageSize: 5 });
  }

  function selectDirectoryUser(user: { id: string }) {
    userId = user.id;
  }

  function userName(id: string) {
    const user = users.find((item) => item.id === id);
    return user?.full_name || user?.username || id;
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
      toast.success("Workspace color saved");
    } catch (error: any) {
      toast.error(error.message || "Could not save workspace color");
    }
  }

  async function addMembership() {
    if (!workspaceId || !userId) return;
    savingMembership = true;
    try {
      await assignWorkspaceMember(workspaceId, userId, "supervisor");
      userId = "";
      await loadMembers();
      toast.success("Workspace access assigned");
    } catch (error: any) {
      toast.error(error.message || "Could not assign workspace access");
    } finally {
      savingMembership = false;
    }
  }

  async function removeMembership(member: Membership) {
    try {
      await removeWorkspaceMember(workspaceId, member.id);
      await loadMembers();
      toast.success("Workspace access removed");
    } catch (error: any) {
      toast.error(error.message || "Could not remove workspace access");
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
      toast.success("Workspace resource added");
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
  <title>Workspaces · OCMC HQ</title>
</svelte:head>

<div class="flex flex-col gap-6">
  <header>
    <h1 class="text-2xl font-bold tracking-tight">Workspaces</h1>
    <p class="mt-1 text-sm text-base-content/60">
      Manage access, resources, and legacy records.
    </p>
  </header>

  {#if loading}
    <p class="text-sm text-base-content/60">
      Loading workspaces...
    </p>
  {:else}
    <section class="card bg-base-100 shadow-sm">
      <header class="flex flex-col gap-2 p-5 pb-4">
        <h3 class="card-title text-base font-semibold">Company Workspaces</h3>
        <p class="text-sm text-base-content/60">
          Workspace color marks calendar activities.
        </p>
      </header>
      <div class="px-5 pb-5 flex flex-col gap-5">
        <div class="fieldset min-w-0">
          <label class="label font-semibold text-base-content" for="workspace-select"
            >Selected Company</label
          >
          <Select.Root
            type="single"
            value={workspaceId}
            onValueChange={selectWorkspace}
          >
            <Select.Trigger id="workspace-select" class="w-full sm:max-w-md">
              <span class="truncate"
                >{selectedWorkspace?.name ?? "Select workspace"}</span
              >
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
              <label class="label font-semibold text-base-content" for="workspace-color"
                >Calendar Color</label
              >
              <input
                id="workspace-color"
                type="color"
                class="input border-base-300 w-full input-sm p-1"
                bind:value={workspaceColor}
              />
            </div>
            <button type="button" onclick={saveColor} class="btn btn-primary btn-sm">Save Color</button>
          </div>
        {/if}

        <section class="flex flex-col gap-4 rounded-xl border p-4">
          <div>
            <h2 class="font-semibold">Rooms and Resources</h2>
            <p class="mt-1 text-xs text-base-content/60">
              Available to book for events and recurring sessions.
            </p>
          </div>
          <div
            class="grid gap-3 sm:grid-cols-[minmax(0,1fr)_180px_auto] sm:items-end"
          >
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="resource-name"
                >Resource Name</label
              >
              <input
                id="resource-name"
                class="input border-base-300 w-full input-sm"
                bind:value={resourceName}
              />
            </div>
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="resource-type"
                >Resource Type</label
              >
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
                    <Select.Item value="equipment" label="Equipment">
                      Equipment
                    </Select.Item>
                    <Select.Item value="instructor" label="Instructor">
                      Instructor
                    </Select.Item>
                    <Select.Item value="other" label="Other">Other</Select.Item>
                  </Select.Group>
                </Select.Content>
              </Select.Root>
            </div>
            <button type="button"
              disabled={!workspaceId || !resourceName.trim() || savingResource}
              onclick={addResource}
            class="btn btn-primary btn-sm">
              {savingResource ? "Saving…" : "Add resource"}
            </button>
          </div>
          <div class="flex flex-wrap gap-2">
            {#each resources as resource (resource.id)}
              <div
                class="flex items-center gap-2 rounded-lg bg-base-200/50 px-3 py-2"
              >
                <span class="text-sm font-medium">{resource.name}</span>
                <div class="badge badge-soft badge-secondary">
                  {resource.resource_type}
                </div>
                <button type="button"
                  onclick={() => deactivateResource(resource)}
                class="btn btn-ghost btn-sm">
                  Deactivate
                </button>
              </div>
            {:else}
              <p class="text-xs text-base-content/60">
                No resources configured for this workspace.
              </p>
            {/each}
          </div>
        </section>

        <div class="grid gap-6 xl:grid-cols-2">
          <section class="flex flex-col gap-4 rounded-xl border p-4">
            <div>
              <h2 class="font-semibold">Assign Supervisor Access</h2>
              <p class="mt-1 text-xs text-base-content/60">
                Supervisors can access multiple workspaces.
              </p>
            </div>
            <div class="fieldset min-w-0">
              <label class="label font-semibold text-base-content" for="workspace-user"
                >User</label
              >
              <UserCombobox
                id="workspace-user"
                bind:value={userId}
                selectedLabel={userId ? userName(userId) : ""}
                fetchOptions={searchDirectoryUsers}
                onSelect={selectDirectoryUser}
                placeholder="Search users..."
                ariaLabel="Workspace User"
              />
            </div>
            <button type="button"
              class="btn btn-primary btn-sm self-start"
              disabled={!workspaceId || !userId || savingMembership}
              onclick={addMembership}
            >
              {savingMembership ? "Saving…" : "Assign access"}
            </button>

            <div class="flex flex-col gap-2 border-t pt-4">
              {#each members as member (member.id)}
                <div
                  class="flex items-center justify-between gap-3 rounded-lg bg-base-200/40 px-3 py-2"
                >
                  <div class="min-w-0">
                    <p class="truncate text-sm font-medium">
                      {userName(member.user_id)}
                    </p>
                    <div class="mt-1 flex gap-2">
                      <div class="badge badge-soft badge-secondary">
                        {member.membership_role}
                      </div>
                      {#if member.is_home}
                        <div class="badge badge-soft badge-primary">Home</div>
                      {/if}
                    </div>
                  </div>
                  <button type="button"
                    onclick={() => removeMembership(member)}
                  class="btn btn-ghost btn-sm">
                    Remove
                  </button>
                </div>
              {:else}
                <p class="text-xs text-base-content/60">
                  No supervisors assigned to this workspace yet.
                </p>
              {/each}
            </div>
          </section>

        </div>
      </div>
    </section>
  {/if}
</div>
