<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { toast } from "svelte-sonner";
  import { taskApi } from "$lib/task-manager/api.js";
  import {
    addProjectMember,
    listAllProjectMembers,
    removeProjectMember,
  } from "$lib/api/project-tasks";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import { cn } from "$lib/utils.js";
  import UserPlusIcon from "@lucide/svelte/icons/user-plus";
  import * as RadioGroup from "$lib/components/ui/radio-group/index.js";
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
          [user.full_name, user.email].some((value) =>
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
    class="rounded-xl border border-border p-4"
  >
    <div class="mb-4 flex items-start gap-3">
      <div class="grid size-10 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
        <UserPlusIcon class="size-5" aria-hidden="true" />
      </div>
      <div>
        <h3 id="add-project-member-heading" class="font-semibold">
          Add a member
        </h3>
        <p class="mt-1 text-sm text-foreground/65">
          Members handle tasks. Managers can also review submissions.
        </p>
      </div>
    </div>

    <form
      class="space-y-4"
      onsubmit={(event) => {
        event.preventDefault();
        void handleAdd();
      }} novalidate>
      <Field.Field>
        <Field.Label for="project-member-user">User</Field.Label>
        <UserCombobox
          id="project-member-user"
          bind:value={selectedUserId}
          selectedLabel={selectedUserLabel}
          fetchOptions={searchCandidates}
          onSelect={selectCandidate}
          placeholder="Search by name or email..."
          size="md"
          showAvatars
          clearOnInput
          invalid={Boolean(memberError)}
          ariaDescribedby={memberError ? "project-member-user-error" : undefined}
          disabled={loading || Boolean(loadError)}
        />
        {#if memberError}
          <Field.Error id="project-member-user-error" class="mt-1">
            {memberError}
          </Field.Error>
        {/if}
      </Field.Field>

      <Field.Set>
        <Field.Legend variant="label">Project role</Field.Legend>
        <RadioGroup.Root bind:value={selectedRole} class="grid gap-2">
          <Field.Label
            class={cn(
              "flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-border p-3 transition-colors",
              selectedRole === "member" && "border-primary bg-primary/5",
            )}
          >
            <RadioGroup.Item value="member" class="mt-1" aria-label="Member" />
            <span>
              <span class="block font-medium">Member</span>
              <span class="block text-sm text-foreground/60">Works on assigned tasks</span>
            </span>
          </Field.Label>
          <Field.Label
            class={cn(
              "flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-border p-3 transition-colors",
              selectedRole === "manager" && "border-primary bg-primary/5",
            )}
          >
            <RadioGroup.Item value="manager" class="mt-1" aria-label="Manager" />
            <span>
              <span class="block font-medium">Manager</span>
              <span class="block text-sm text-foreground/60">Reviews submitted work</span>
            </span>
          </Field.Label>
        </RadioGroup.Root>
      </Field.Set>

      <Button size="sm" type="submit" class="w-full" disabled={adding || loading}>
        {adding ? "Adding..." : "Add Member"}
      </Button>
    </form>
  </section>

  <section aria-labelledby="current-project-members-heading" class="min-w-0">
    <div class="mb-3 flex items-center justify-between gap-3">
      <h3 id="current-project-members-heading" class="font-semibold">
        Current members
      </h3>
      {#if activeMembers.length}
        <Badge variant="soft">
          {activeMembers.length}
        </Badge>
      {/if}
    </div>

    {#if loading}
      <div class="space-y-2" aria-label="Loading project members">
        <Skeleton class="h-16 w-full" aria-hidden="true"></Skeleton>
        <Skeleton class="h-16 w-full" aria-hidden="true"></Skeleton>
      </div>
    {:else if loadError}
      <Alert.Root variant="destructive" class="flex flex-wrap items-center justify-between gap-3">
        <p class="font-medium text-destructive">Members could not be loaded.</p>
        <p class="mt-1 text-sm text-foreground/65">{loadError}</p>
        <Button variant="outline" size="sm"
          type="button"
          class="mt-3"
          onclick={() => void loadProjectData(projectId)}
        >
          Try again
        </Button>
      </Alert.Root>
    {:else if activeMembers.length === 0}
      <Empty.Root class="p-5">
        <Empty.Header>
          <Empty.Title>No members yet</Empty.Title>
          <Empty.Description>Add someone to make them available for task assignments.</Empty.Description>
        </Empty.Header>
      </Empty.Root>
    {:else}
      <Item.Group class="gap-2">
        {#each activeMembers as member (member.id)}
          {@const user = memberUser(member)}
          {@const displayName = user?.full_name ?? member.user_id ?? "Unknown user"}
          <Item.Root variant="outline" role="listitem">
            <Item.Media>
              <Avatar.Root>
                {#if user?.avatar_url}
                  <Avatar.Image src={user.avatar_url} alt={displayName} />
                {/if}
                <Avatar.Fallback seed={displayName}>{initials(displayName)}</Avatar.Fallback>
              </Avatar.Root>
            </Item.Media>
            <Item.Content class="min-w-0">
              <Item.Title class="w-full truncate">
                {displayName}
                {#if member.role === "manager"}
                  <Badge variant="secondary">Manager</Badge>
                {/if}
              </Item.Title>
              {#if user?.email}
                <Item.Description class="truncate">{user.email}</Item.Description>
              {/if}
            </Item.Content>
            <Item.Actions class="ml-auto shrink-0">
              <Button variant="destructive" size="sm"
                type="button"
                disabled={removingId === member.id}
                onclick={() => handleRemove(member)}
              >
                {removingId === member.id
                  ? "Removing..."
                  : removeConfirmId === member.id
                    ? "Confirm"
                    : "Remove"}
              </Button>
            </Item.Actions>
          </Item.Root>
        {/each}
      </Item.Group>
    {/if}
  </section>
</div>
