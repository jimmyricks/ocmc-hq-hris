<script lang="ts">
  import { toast } from "$lib/notifications";
  import { taskApi } from "$lib/task-manager/api.js";
  import {
    addProjectMember,
    listAllProjectMembers,
    removeProjectMember,
  } from "$lib/api/project-tasks";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import { cn } from "$lib/utils.js";
  import UserPlusIcon from "@lucide/svelte/icons/user-plus";
  import type {
    Project,
    ProjectMember,
    User,
  } from "$lib/task-manager/types.js";

  interface Props {
    project?: Project | null;
    open?: boolean;
    active?: boolean;
    onChanged?: (members: ProjectMember[]) => void;
  }

  let { project = null, open = false, active = false, onChanged }: Props = $props();

  let projectId = $derived(project?.id ?? "");
  let members = $state<ProjectMember[]>([]);
  let directoryUsers = $state<User[]>([]);
  let loading = $state(false);
  let loadError = $state("");
  let selectedUserId = $state("");
  let selectedRole = $state<"member" | "manager">("member");
  let memberError = $state("");
  let adding = $state(false);
  let removeConfirmId = $state("");
  let removingId = $state("");
  let loadedProjectId = "";
  let wasOpen = false;
  let requestId = 0;

  $effect(() => {
    const opening = open && !wasOpen;
    wasOpen = open;
    if (opening) {
      selectedUserId = "";
      selectedRole = "member";
      memberError = "";
      removeConfirmId = "";
      loadedProjectId = "";
    }
    if (!active || !projectId || loadedProjectId === projectId) return;
    loadedProjectId = projectId;
    void loadProjectData(projectId);
  });

  async function loadProjectData(id: string) {
    const request = ++requestId;
    loading = true;
    loadError = "";
    try {
      const [projectMembers, users] = await Promise.all([
        listAllProjectMembers(id),
        taskApi.getProjectMemberCandidates(id),
      ]);
      if (request !== requestId) return;
      members = projectMembers;
      directoryUsers = users;
    } catch (err: any) {
      if (request !== requestId) return;
      members = [];
      directoryUsers = [];
      loadError = err.message || "Failed to load project members";
    } finally {
      if (request === requestId) loading = false;
    }
  }

  async function reloadMembers(): Promise<ProjectMember[]> {
    const updated = await listAllProjectMembers(projectId);
    members = updated;
    return updated;
  }

  function memberUser(member: ProjectMember): User | undefined {
    return directoryUsers.find((user) => user.id === member.user_id);
  }

  function workspaceRoleLabel(user: User | undefined): string {
    if (!user?.memberships?.length) return user ? "Company-wide user" : "";
    return user.memberships
      .map(
        (membership) =>
          `${membership.workspace_name} (${membership.membership_role})`,
      )
      .join(", ");
  }

  function initials(name: string): string {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "?";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return parts
      .slice(0, 2)
      .map((part) => part[0])
      .join("")
      .toUpperCase();
  }

  let activeMembers = $derived(
    members.filter((member) => member.is_active !== false),
  );
  let availableUsers = $derived(
    directoryUsers.filter(
      (user) =>
        user.is_active &&
        !activeMembers.some((member) => member.user_id === user.id),
    ),
  );
  let selectedUser = $derived(
    directoryUsers.find((user) => user.id === selectedUserId),
  );
  let selectedUserLabel = $derived(
    selectedUser
      ? selectedUser.full_name || selectedUser.username || selectedUser.email
      : "",
  );

  function searchCandidates(search: string): Promise<User[]> {
    const query = search.trim().toLowerCase();
    if (!query) return Promise.resolve(availableUsers.slice(0, 8));
    return Promise.resolve(
      availableUsers
        .filter((user) =>
          [user.full_name, user.email, workspaceRoleLabel(user)].some((value) =>
            value?.toLowerCase().includes(query),
          ),
        )
        .slice(0, 8),
    );
  }

  function selectCandidate(user: User) {
    selectedUserId = user.id;
    memberError = "";
    removeConfirmId = "";
  }

  async function handleAdd() {
    if (!selectedUserId) {
      memberError = "Select a user before adding them to the project.";
      document.getElementById("project-member-user")?.focus();
      return;
    }
    if (!projectId) return;
    adding = true;
    try {
      await addProjectMember(projectId, {
        user_id: selectedUserId,
        role: selectedRole,
      });
      selectedUserId = "";
      selectedRole = "member";
      memberError = "";
      const updatedMembers = await reloadMembers();
      onChanged?.(updatedMembers);
      toast.success("Member added");
    } catch (err: any) {
      toast.error(err.message || "Failed to add member");
    } finally {
      adding = false;
    }
  }

  async function handleRemove(member: ProjectMember) {
    if (removeConfirmId !== member.id) {
      removeConfirmId = member.id;
      return;
    }
    removingId = member.id;
    try {
      await removeProjectMember(member.id);
      removeConfirmId = "";
      const updatedMembers = await reloadMembers();
      onChanged?.(updatedMembers);
      toast.success("Member removed");
    } catch (err: any) {
      toast.error(err.message || "Failed to remove member");
    } finally {
      removingId = "";
    }
  }
</script>

<div class="grid gap-5">
  <section
    aria-labelledby="add-project-member-heading"
    class="rounded-xl border border-base-300 p-4"
  >
    <div class="mb-4 flex items-start gap-3">
      <div class="grid size-10 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
        <UserPlusIcon class="size-5" aria-hidden="true" />
      </div>
      <div>
        <h3 id="add-project-member-heading" class="font-semibold">
          Add a member
        </h3>
        <p class="mt-1 text-sm text-base-content/65">
          Members handle tasks. Managers can also review submissions.
        </p>
      </div>
    </div>

    <form
      class="space-y-4"
      onsubmit={(event) => {
        event.preventDefault();
        void handleAdd();
      }}
    >
      <fieldset class="fieldset">
        <label class="label" for="project-member-user">User</label>
        <UserCombobox
          id="project-member-user"
          bind:value={selectedUserId}
          selectedLabel={selectedUserLabel}
          fetchOptions={searchCandidates}
          onSelect={selectCandidate}
          placeholder="Search by name, email, or workspace..."
          size="md"
          showAvatars
          clearOnInput
          invalid={Boolean(memberError)}
          ariaDescribedby={memberError ? "project-member-user-error" : undefined}
          disabled={loading || Boolean(loadError)}
        />
        {#if memberError}
          <p id="project-member-user-error" class="mt-1 text-sm text-error" role="alert">
            {memberError}
          </p>
        {/if}
      </fieldset>

      <fieldset class="fieldset">
        <legend class="label">Project role</legend>
        <div class="grid gap-2">
          <label
            class={cn(
              "flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-base-300 p-3 transition-colors",
              selectedRole === "member" && "border-primary bg-primary/5",
            )}
          >
            <input
              type="radio"
              name="project-member-role"
              value="member"
              bind:group={selectedRole}
              class="radio radio-primary mt-1"
            />
            <span>
              <span class="block font-medium">Member</span>
              <span class="block text-sm text-base-content/60">Works on assigned tasks</span>
            </span>
          </label>
          <label
            class={cn(
              "flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-base-300 p-3 transition-colors",
              selectedRole === "manager" && "border-primary bg-primary/5",
            )}
          >
            <input
              type="radio"
              name="project-member-role"
              value="manager"
              bind:group={selectedRole}
              class="radio radio-primary mt-1"
            />
            <span>
              <span class="block font-medium">Manager</span>
              <span class="block text-sm text-base-content/60">Reviews submitted work</span>
            </span>
          </label>
        </div>
      </fieldset>

      <button type="submit" class="btn btn-primary btn-sm w-full" disabled={adding || loading}>
        {adding ? "Adding..." : "Add Member"}
      </button>
    </form>
  </section>

  <section aria-labelledby="current-project-members-heading" class="min-w-0">
    <div class="mb-3 flex items-center justify-between gap-3">
      <h3 id="current-project-members-heading" class="font-semibold">
        Current members
      </h3>
      {#if activeMembers.length}
        <span class="badge badge-soft badge-primary">
          {activeMembers.length}
        </span>
      {/if}
    </div>

    {#if loading}
      <div class="space-y-2" aria-label="Loading project members">
        <div class="skeleton h-16 w-full" aria-hidden="true"></div>
        <div class="skeleton h-16 w-full" aria-hidden="true"></div>
      </div>
    {:else if loadError}
      <div class="rounded-lg border border-error/30 bg-error/5 p-4" role="alert">
        <p class="font-medium text-error">Members could not be loaded.</p>
        <p class="mt-1 text-sm text-base-content/65">{loadError}</p>
        <button
          type="button"
          class="btn btn-outline border-base-300 btn-sm mt-3"
          onclick={() => void loadProjectData(projectId)}
        >
          Try again
        </button>
      </div>
    {:else if activeMembers.length === 0}
      <div class="rounded-lg border border-dashed border-base-300 p-5 text-center">
        <p class="font-medium">No members yet</p>
        <p class="mt-1 text-sm text-base-content/60">
          Add someone to make them available for task assignments.
        </p>
      </div>
    {:else}
      <ul class="space-y-2">
        {#each activeMembers as member (member.id)}
          {@const user = memberUser(member)}
          {@const displayName = user?.full_name ?? member.user_id ?? "Unknown user"}
          <li class="flex items-center gap-3 rounded-xl border border-base-300 p-3">
            <div class="avatar avatar-placeholder shrink-0">
              <div class="w-10 rounded-full bg-primary/10 font-semibold text-primary">
                <span>{initials(displayName)}</span>
              </div>
            </div>
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-x-2 gap-y-1">
                <p class="truncate font-medium">{displayName}</p>
                {#if member.role === "manager"}
                  <span class="badge badge-soft badge-secondary">Manager</span>
                {/if}
              </div>
              {#if user?.email}
                <p class="truncate text-sm text-base-content/60">{user.email}</p>
              {/if}
              {#if workspaceRoleLabel(user)}
                <p class="truncate text-sm text-base-content/60">
                  {workspaceRoleLabel(user)}
                </p>
              {/if}
            </div>
            <button
              type="button"
              class="btn btn-outline border-base-300 btn-sm text-error hover:bg-error/10 hover:text-error"
              disabled={removingId === member.id}
              onclick={() => handleRemove(member)}
            >
              {removingId === member.id
                ? "Removing..."
                : removeConfirmId === member.id
                  ? "Confirm"
                  : "Remove"}
            </button>
          </li>
        {/each}
      </ul>
    {/if}
  </section>
</div>
