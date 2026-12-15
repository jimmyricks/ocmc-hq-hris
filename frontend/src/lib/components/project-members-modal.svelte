<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { toast } from "svelte-sonner";
  import { taskApi } from "$lib/task-manager/api.js";
  import { addProjectMember, listAllProjectMembers, removeProjectMember } from "$lib/api/project-tasks";
  import type {
    Project,
    ProjectMember,
    User,
  } from "$lib/task-manager/types.js";

  interface Props {
    open?: boolean;
    project?: Project | null;
    onChanged?: (members: ProjectMember[]) => void;
  }

  let { open = $bindable(false), project = null, onChanged }: Props = $props();

  let projectId = $derived(project?.id ?? "");
  let members = $state<ProjectMember[]>([]);
  let candidates = $state<User[]>([]);
  let loading = $state(false);
  let loadingCandidates = $state(false);
  let candidateError = $state("");
  let selectedUserId = $state("");
  let selectedRole = $state<"member" | "manager">("member");
  let adding = $state(false);
  let lastLoadedProjectId = "";

  $effect(() => {
    const id = projectId;
    if (!open) {
      lastLoadedProjectId = "";
      return;
    }
    if (!id || lastLoadedProjectId === id) return;
    lastLoadedProjectId = id;
    candidateError = "";
    candidates = [];
    members = [];
    void loadProjectData(id);
  });

  async function loadProjectData(id: string) {
    loading = true;
    loadingCandidates = true;
    try {
      const [projectMembers, projectCandidates] = await Promise.all([
        listAllProjectMembers(id),
        taskApi.getProjectMemberCandidates(id),
      ]);
      members = projectMembers;
      candidates = projectCandidates;
      candidateError = "";
    } catch (err: any) {
      candidateError = err.message || "Failed to load project users";
      toast.error(candidateError);
    } finally {
      loading = false;
      loadingCandidates = false;
    }
  }

  async function loadMembers(id: string): Promise<ProjectMember[]> {
    members = await listAllProjectMembers(id);
    return members;
  }

  let directoryUsers = $derived(candidates);

  function memberUser(member: ProjectMember): User | undefined {
    return directoryUsers.find((u) => u.id === member.user_id);
  }

  function initials(name: string): string {
    return name
      .split(" ")
      .map((p) => p[0])
      .filter(Boolean)
      .slice(0, 2)
      .join("")
      .toUpperCase();
  }

  // Users not already members
  let availableUsers = $derived(
    directoryUsers.filter(
      (user) =>
        user.is_active &&
        !members.some(
          (member) => member.user_id === user.id && member.is_active !== false,
        ),
    ),
  );
  async function handleAdd() {
    if (!selectedUserId || !projectId) return;
    adding = true;
    try {
      await addProjectMember(projectId, { user_id: selectedUserId, role: selectedRole });
      selectedUserId = "";
      selectedRole = "member";
      const updatedMembers = await loadMembers(projectId);
      onChanged?.(updatedMembers);
      toast.success("Member added");
    } catch (err: any) {
      toast.error(err.message || "Failed to add member");
    } finally {
      adding = false;
    }
  }

  async function handleRemove(member: ProjectMember) {
    try {
      await removeProjectMember(member.id);
      const updatedMembers = await loadMembers(projectId);
      onChanged?.(updatedMembers);
      toast.success("Member removed");
    } catch (err: any) {
      toast.error(err.message || "Failed to remove member");
    }
  }
</script>

<Dialog.Root bind:open>
  <Dialog.Content class="flex h-[80dvh] max-w-lg flex-col">
    <Dialog.Header>
      <Dialog.Title>Project Members</Dialog.Title>
      <Dialog.Description>
        {project?.name ?? ""} — members handle tasks; managers review submissions.
      </Dialog.Description>
    </Dialog.Header>

    <div class="min-h-0 flex-1 space-y-4 overflow-y-auto py-2">
      <!-- Add member -->
      <div class="space-y-2">
        <div class="flex items-end gap-2">
          <Field.Field class="flex-1">
            <Field.Label for="member-select"
              >Add Member</Field.Label>
            <UserCombobox
              id="member-select"
              bind:value={selectedUserId}
              fetchOptions={async (search) => {
                const query = search.trim().toLowerCase();
                if (!query) return availableUsers;
                return availableUsers.filter((user) =>
                  [user.full_name, user.email].some((value) =>
                    value?.toLowerCase().includes(query),
                  ),
                );
              }}
              placeholder={loadingCandidates
                ? "Loading users..."
                : candidateError
                  ? "Could not load users"
                  : "Select user..."}
              disabled={loadingCandidates || candidateError !== ""}
              showAvatars
            />
            {#if !loadingCandidates && !candidateError && availableUsers.length === 0}
              <p class="font-medium text-foreground text-xs">No eligible users found</p>
            {/if}
          </Field.Field>
          <Field.Field class="w-36">
            <Field.Label for="member-role"
              >Project Role</Field.Label>
            <Select.Root
              type="single"
              value={selectedRole}
              onValueChange={(v) => (selectedRole = v === "manager" ? "manager" : "member")}
              items={[
                { value: "member", label: "Member" },
                { value: "manager", label: "Manager" },
              ]}
            >
              <Select.Trigger id="member-role" class="w-full min-w-0">
                <Select.Value />
              </Select.Trigger>
              <Select.Content>
                <Select.Item value="member" label="Member">Member</Select.Item>
                <Select.Item value="manager" label="Manager">Manager</Select.Item>
              </Select.Content>
            </Select.Root>
          </Field.Field>
          <Button
            type="button"
            disabled={!selectedUserId || adding}
            onclick={handleAdd}
          >
            {adding ? "Adding..." : "Add"}
          </Button>
        </div>
      </div>

      <hr class="my-2 h-px w-full border-0 bg-muted" aria-orientation="horizontal" />

      <!-- Current members -->
      <div class="space-y-2">
        <p class="text-sm font-medium">Current Members</p>
        {#if loading}
          <p class="text-sm text-foreground/60">Loading...</p>
        {:else if members.length === 0}
          <Empty.Root class="border">
            <Empty.Header>
              <Empty.Title>No members yet</Empty.Title>
              <Empty.Description>
                Add a member above to get started.
              </Empty.Description>
            </Empty.Header>
          </Empty.Root>
        {:else}
          <Item.Group class="gap-2">
            {#each members as member (member.id)}
              {@const user = memberUser(member)}
              <Item.Root variant="outline" role="listitem" size="sm">
                <Item.Media>
                  <Avatar.Root>
                    {#if user?.avatar_url}
                      <Avatar.Image src={user.avatar_url} alt={user?.full_name ?? ""} />
                    {/if}
                    <Avatar.Fallback>{initials(user?.full_name ?? member.user_id ?? "")}</Avatar.Fallback>
                  </Avatar.Root>
                </Item.Media>
                <Item.Content class="min-w-0">
                  <Item.Title class="w-full truncate">
                    {user?.full_name ?? member.user_id}
                    {#if member.role === "manager"}
                      <span class="text-xs font-normal text-foreground/60">Project manager</span>
                    {/if}
                  </Item.Title>
                  {#if user?.email}
                    <Item.Description class="truncate">{user.email}</Item.Description>
                  {/if}
                </Item.Content>
                <Item.Actions class="ml-auto shrink-0">
                  <Button variant="destructive"
                    type="button"
                    onclick={() => handleRemove(member)}
                  >
                    Remove
                  </Button>
                </Item.Actions>
              </Item.Root>
            {/each}
          </Item.Group>
        {/if}
      </div>
    </div>

    <Dialog.Footer>
      <Button variant="outline"
        type="button"
        onclick={() => (open = false)}>Done</Button>
    </Dialog.Footer>
  </Dialog.Content>
</Dialog.Root>
