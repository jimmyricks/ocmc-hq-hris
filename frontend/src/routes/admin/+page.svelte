<script lang="ts">
  import { deleteUser, listUsers, updateUser } from "$lib/api/users";
  import { approveInvite, createInvite, listInvites, rejectInvite, revokeInvite, type Invite } from "$lib/api/invites";
  import { listRoles } from "$lib/api/roles";
  import { onDestroy, onMount } from "svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { toast } from "$lib/notifications";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";

  interface User {
    id: string;
    full_name: string;
    username: string;
    email: string;
    roles: Array<{ id: string; name: string }>;
    is_active: boolean;
  }

  interface Role {
    id: string;
    name: string;
  }

  const appState = useAppState();
  let users = $state<User[]>([]);
  let roles = $state<Role[]>([]);
  let loading = $state(true);
  let usersPage = $state(appState.tablePage("admin-users"));
  let usersPageSize = $state(25);
  let usersTotal = $state(0);
  let userSearch = $state("");
  let roleFilters = $state<string[]>([]);
  let statusFilters = $state<string[]>([]);
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let deleteDialogOpen = $state(false);
  let userToDelete = $state<string | null>(null);
  let editDialogOpen = $state(false);
  let editingUser = $state<User | null>(null);
  let editRoleIds = $state<string[]>([]);
  let editIsActive = $state(true);
  let editSaving = $state(false);
  let inviteDialogOpen = $state(false);
  let inviteEmail = $state("");
  let inviteCreating = $state(false);
  let inviteError = $state("");
  let createdInvite = $state<Invite | null>(null);
  let inviteCopied = $state(false);
  let invites = $state<Invite[]>([]);
  let invitesLoading = $state(true);

  const roleOptions = $derived(
    roles.map((role) => ({ value: role.id, label: role.name })),
  );
  const statusOptions = [
    { value: "active", label: "Active" },
    { value: "inactive", label: "Inactive" },
  ];

  async function loadUsers(page = usersPage) {
    loading = true;
    try {
      const usersData = await listUsers({
        page,
        page_size: usersPageSize,
        search: userSearch.trim() || undefined,
        role: roleFilters,
        is_active: statusFilters.map((status) => status === "active"),
      });
      const result = toPaginatedResult<User>(usersData, page, usersPageSize, [
        "users",
      ]);
      if (!result.items.length && result.total > 0 && page > 1) {
        const lastPage = Math.ceil(result.total / usersPageSize);
        return loadUsers(lastPage);
      }
      users = result.items;
      usersTotal = result.total;
      usersPage = result.page;
      appState.rememberTablePage("admin-users", usersPage);
    } catch (error) {
      console.error("Failed to load data:", error);
    } finally {
      loading = false;
    }
  }

  async function loadRoles() {
    try {
      roles = (await listRoles()).data ?? [];
    } catch (error) {
      console.error("Failed to load roles:", error);
    }
  }

  function setUsersPage(page: number) {
    usersPage = page;
    appState.rememberTablePage("admin-users", page);
    void loadUsers(page);
  }

  function queueUserSearch(value: string) {
    userSearch = value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => setUsersPage(1), 250);
  }

  async function loadInvites() {
    invitesLoading = true;
    try {
      invites = await listInvites();
    } catch (error) {
      console.error("Failed to load invites:", error);
    } finally {
      invitesLoading = false;
    }
  }

  function openInviteDialog() {
    inviteEmail = "";
    inviteError = "";
    createdInvite = null;
    inviteCopied = false;
    inviteDialogOpen = true;
  }

  async function submitInvite() {
    if (inviteCreating) return;
    inviteCreating = true;
    inviteError = "";
    try {
      createdInvite = await createInvite(inviteEmail.trim() || undefined);
      await loadInvites();
    } catch (error) {
      inviteError = error instanceof Error ? error.message : "The invitation could not be created.";
    } finally {
      inviteCreating = false;
    }
  }

  async function copyInviteLink() {
    if (!createdInvite?.registration_url) return;
    try {
      await navigator.clipboard.writeText(createdInvite.registration_url);
      inviteCopied = true;
    } catch {
      inviteError = "Copy failed. Select the link and copy it manually.";
    }
  }

  async function revoke(invite: Invite) {
    try {
      await revokeInvite(invite.id);
      toast.success(`Invitation for ${invite.email} revoked`);
      await loadInvites();
    } catch (error) {
      console.error("Failed to revoke invite:", error);
      toast.error("Failed to revoke invitation");
    }
  }

  async function approve(invite: Invite) {
    try {
      await approveInvite(invite.id);
      toast.success(`Account approved for ${invite.applicant?.username ?? "the applicant"}`);
      await loadInvites();
    } catch (error) {
      console.error("Failed to approve registration:", error);
      toast.error(error instanceof Error ? error.message : "Failed to approve registration");
    }
  }

  async function reject(invite: Invite) {
    try {
      await rejectInvite(invite.id);
      toast.success(`Registration rejected for ${invite.applicant?.username ?? "the applicant"}`);
      await loadInvites();
    } catch (error) {
      console.error("Failed to reject registration:", error);
      toast.error(error instanceof Error ? error.message : "Failed to reject registration");
    }
  }

  function formatDate(value: string | null) {
    if (!value) return "—";
    return new Date(value).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  }

  function openDeleteDialog(userId: string) {
    userToDelete = userId;
    deleteDialogOpen = true;
  }

  function openEditDialog(user: User) {
    editingUser = user;
    editRoleIds = user.roles.map((role) => role.id);
    editIsActive = user.is_active;
    editDialogOpen = true;
  }

  function toggleEditRole(roleId: string, checked: boolean) {
    editRoleIds = checked
      ? [...editRoleIds, roleId]
      : editRoleIds.filter((id) => id !== roleId);
  }

  async function saveEdit() {
    if (!editingUser || editSaving) return;
    editSaving = true;
    try {
      await updateUser(editingUser.id, {
        role_ids: editRoleIds,
        is_active: editIsActive,
      });
      toast.success(`${editingUser.full_name} updated`);
      editDialogOpen = false;
      editingUser = null;
      await loadUsers(usersPage);
    } catch (error) {
      console.error("Failed to update user:", error);
      toast.error("Failed to update user");
    } finally {
      editSaving = false;
    }
  }

  async function confirmDelete() {
    if (!userToDelete) return;
    try {
      await deleteUser(userToDelete);
      toast.success("User deleted successfully");
      await loadUsers(usersPage);
    } catch (error) {
      console.error("Failed to delete user:", error);
      toast.error("Failed to delete user");
    } finally {
      deleteDialogOpen = false;
      userToDelete = null;
    }
  }

  onMount(() => {
    void loadRoles();
    void loadUsers(usersPage);
    void loadInvites();
  });

  onDestroy(() => clearTimeout(searchTimer));
</script>

<div class="flex flex-col gap-6">
  <div class="flex flex-wrap items-end justify-between gap-4">
    <h1 class="text-2xl font-bold tracking-tight">Users</h1>
    <button type="button" class="btn btn-primary btn-sm" onclick={openInviteDialog}>Add User</button>
  </div>

  <DataTableToolbar
    label="Filter Admin Users"
    searchLabel="Search Users"
    placeholder="Search name, username, or email..."
    value={userSearch}
    onsearch={queueUserSearch}
  >
    <DataTableFilter
      label="Role"
      options={roleOptions}
      selected={roleFilters}
      onclear={() => {
        roleFilters = [];
        setUsersPage(1);
      }}
      onchange={(value, checked) => {
        roleFilters = checked
          ? [...roleFilters, value]
          : roleFilters.filter((role) => role !== value);
        setUsersPage(1);
      }}
    />
    <DataTableFilter
      label="Status"
      options={statusOptions}
      selected={statusFilters}
      onclear={() => {
        statusFilters = [];
        setUsersPage(1);
      }}
      onchange={(value, checked) => {
        statusFilters = checked
          ? [...statusFilters, value]
          : statusFilters.filter((status) => status !== value);
        setUsersPage(1);
      }}
    />
  </DataTableToolbar>

  <div class="flex flex-col gap-3">
    {#if loading}
      <div class="flex min-h-48 items-center justify-center rounded-box border border-base-300 bg-base-100">
        <span class="loading loading-spinner loading-sm text-primary size-8" role="status" aria-label="Loading"></span>
      </div>
    {:else}
      <DataTableFrame caption="Admin Users">
        <table class="table table-zebra data-table-responsive">
          <caption class="sr-only">Admin Users</caption>
          <thead>
            <tr>
              <th>User</th>
              <th>Email</th>
              <th>Roles</th>
              <th>Status</th>
              <th class="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {#each users as user (user.id)}
              <tr>
                <td>
                  <div class="data-table-desktop-value">
                    <div class="font-medium">{user.full_name}</div>
                    <div class="text-sm text-base-content/60">
                      {user.username}
                    </div>
                  </div>
                  <div class="data-table-mobile-summary">
                    <div class="font-medium">{user.full_name}</div>
                    <div class="flex flex-wrap gap-x-3 gap-y-1 text-sm text-base-content/65">
                      <span>{user.username}</span>
                      <span>{user.email}</span>
                      <span>{user.roles.map((role) => role.name).join(", ") || "No role"}</span>
                      <span>{user.is_active ? "Active" : "Inactive"}</span>
                    </div>
                    <div class="flex gap-1">
                      <button class="btn btn-ghost btn-sm btn-square" type="button" aria-label={`Edit ${user.full_name}`} onclick={() => openEditDialog(user)}>
                        <PencilIcon size={15} />
                      </button>
                      <button class="btn btn-ghost btn-sm btn-square text-error" type="button" aria-label={`Delete ${user.full_name}`} onclick={() => openDeleteDialog(user.id)}>
                        <Trash2Icon size={15} />
                      </button>
                    </div>
                  </div>
                </td>
                <td>{user.email}</td>
                <td>
                  <div class="flex flex-wrap gap-1">
                    {#each user.roles as role (role.name)}
                      <div class="badge badge-soft badge-secondary">
                        {role.name}
                      </div>
                    {/each}
                  </div>
                </td>
                <td>
                  <div
                    class={`badge badge-soft ${user.is_active ? "badge-success" : "badge-secondary"}`}
                  >
                    {user.is_active ? "Active" : "Inactive"}
                  </div>
                </td>
                <td class="text-right">
                  <button
                    class="btn btn-ghost btn-sm btn-square"
                    type="button"
                    aria-label={`Edit ${user.full_name}`}
                    onclick={() => openEditDialog(user)}
                  >
                    <PencilIcon size={15} />
                  </button>
                  <button
                    class="btn btn-ghost btn-sm btn-square text-error"
                    type="button"
                    aria-label="Delete User"
                    onclick={() => openDeleteDialog(user.id)}
                  >
                    <Trash2Icon size={15} />
                  </button>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan={5} class="text-center">
                  <DataTableEmptyState
                    title={userSearch || roleFilters.length || statusFilters.length
                      ? "No matching users"
                      : "No users found"}
                    description={userSearch || roleFilters.length || statusFilters.length
                      ? "Try a different search or filter."
                      : "Users will appear here once added."}
                  />
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </DataTableFrame>
      {#if usersTotal > 0}
        <Pagination
          page={usersPage}
          pageSize={usersPageSize}
          total={usersTotal}
          {loading}
          pageSizeOptions={[10, 25, 50, 100]}
          onchange={setUsersPage}
          onpagesizechange={(size) => {
            usersPageSize = size;
            setUsersPage(1);
          }}
        />
      {/if}
    {/if}
  </div>

  <div class="flex flex-col gap-3">
    <h2 class="text-xl font-semibold tracking-tight">Invitations</h2>
    {#if invitesLoading}
      <div class="flex min-h-24 items-center justify-center rounded-box border border-base-300 bg-base-100">
        <span class="loading loading-spinner loading-sm text-primary size-8" role="status" aria-label="Loading"></span>
      </div>
    {:else if invites.length === 0}
      <div class="rounded-box border border-base-300 bg-base-100 p-6 text-sm text-base-content/60">
        No invitations yet. Use Add User to create one.
      </div>
    {:else}
      <DataTableFrame caption="Invitations">
        <table class="table table-zebra">
          <caption class="sr-only">Invitations</caption>
          <thead>
            <tr>
              <th>Email</th>
              <th>Status</th>
              <th>Created</th>
              <th>Expires</th>
              <th class="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {#each invites as invite (invite.id)}
              <tr>
                <td>
                  <div>{invite.applicant?.email ?? invite.email ?? "Open invite"}</div>
                  {#if invite.applicant}
                    <div class="text-sm text-base-content/60">{invite.applicant.full_name} ({invite.applicant.username})</div>
                  {/if}
                </td>
                <td>
                  <span class={`badge badge-soft ${
                    invite.status === "registered" ? "badge-success" :
                    invite.status === "awaiting_approval" ? "badge-warning" :
                    invite.status === "pending" ? "badge-info" :
                    "badge-secondary"
                  }`}>
                    {invite.status === "registered" ? "Registered" :
                     invite.status === "awaiting_approval" ? "Awaiting approval" :
                     invite.status === "pending" ? "Pending" :
                     invite.status === "revoked" ? "Revoked" : "Expired"}
                  </span>
                </td>
                <td>{formatDate(invite.created_at)}</td>
                <td>{formatDate(invite.expires_at)}</td>
                <td class="text-right">
                  {#if invite.status === "awaiting_approval"}
                    <div class="flex justify-end gap-2">
                      <button type="button" class="btn btn-ghost btn-sm text-error" onclick={() => reject(invite)}>
                        Reject
                      </button>
                      <button type="button" class="btn btn-primary btn-sm" onclick={() => approve(invite)}>
                        Approve
                      </button>
                    </div>
                  {:else if invite.status === "pending" || invite.status === "expired"}
                    <button type="button" class="btn btn-ghost btn-sm text-error" onclick={() => revoke(invite)}>
                      Revoke
                    </button>
                  {/if}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </DataTableFrame>
    {/if}
  </div>

  <Dialog.Root bind:open={inviteDialogOpen}>
    <Dialog.Content>
      <Dialog.Header>
        <Dialog.Title>Add User</Dialog.Title>
        <Dialog.Description>
          {#if createdInvite}
            Invitation created for {createdInvite.email}. Copy the link now — it is only shown once.
          {:else}
            Enter the person's email, or leave it blank and they enter it themselves when they register. After they register, approve or reject the request in the Invitations list. Roles are assigned to the account afterward.
          {/if}
        </Dialog.Description>
      </Dialog.Header>
      {#if createdInvite}
        <div class="flex flex-col gap-3 py-2">
          <label class="flex flex-col gap-1 text-sm font-semibold" for="invite-link">
            Registration link
            <input id="invite-link" type="text" readonly class="input input-bordered w-full text-sm" value={createdInvite.registration_url} onclick={(e) => e.currentTarget.select()} />
          </label>
          <p class="text-sm text-base-content/60">
            Expires {formatDate(createdInvite.expires_at)}. Every link is tracked in the Invitations list below.
          </p>
        </div>
        <Dialog.Footer>
          <button type="button" class="btn btn-outline border-base-300 btn-sm" onclick={() => (inviteDialogOpen = false)}>Done</button>
          <button type="button" class="btn btn-primary btn-sm" onclick={copyInviteLink}>
            {inviteCopied ? "Copied" : "Copy link"}
          </button>
        </Dialog.Footer>
      {:else}
        <form class="flex flex-col gap-3 py-2" onsubmit={(event) => { event.preventDefault(); void submitInvite(); }}>
          <label class="flex flex-col gap-1 text-sm font-semibold" for="invite-email">
            Email <span class="font-normal text-base-content/60">(optional)</span>
            <input id="invite-email" type="email" autocomplete="off" class="input input-bordered w-full" placeholder="person@example.com" bind:value={inviteEmail} />
          </label>
          {#if inviteError}
            <p class="m-0 text-sm text-error" role="alert">{inviteError}</p>
          {/if}
          <Dialog.Footer>
            <button type="button" class="btn btn-outline border-base-300 btn-sm" onclick={() => (inviteDialogOpen = false)}>Cancel</button>
            <button type="submit" class="btn btn-primary btn-sm" disabled={inviteCreating}>
              {inviteCreating ? "Creating..." : "Create invite"}
            </button>
          </Dialog.Footer>
        </form>
      {/if}
    </Dialog.Content>
  </Dialog.Root>

  <Dialog.Root bind:open={editDialogOpen}>
    <Dialog.Content>
      <Dialog.Header>
        <Dialog.Title>Edit User</Dialog.Title>
        <Dialog.Description>
          {#if editingUser}
            {editingUser.full_name} ({editingUser.username})
          {/if}
        </Dialog.Description>
      </Dialog.Header>
      <div class="flex flex-col gap-4 py-2">
        <fieldset class="flex flex-col gap-2">
          <legend class="text-sm font-semibold">Roles</legend>
          {#each roles as role (role.id)}
            <label class="flex cursor-pointer items-center gap-2 text-sm">
              <input
                type="checkbox"
                class="checkbox checkbox-sm"
                checked={editRoleIds.includes(role.id)}
                onchange={(event) => toggleEditRole(role.id, event.currentTarget.checked)}
              />
              {role.name}
            </label>
          {/each}
          {#if editRoleIds.length === 0}
            <p class="text-sm text-base-content/60">
              With no roles, this user lands on the awaiting-access page after signing in.
            </p>
          {/if}
        </fieldset>
        <label class="flex cursor-pointer items-center gap-2 text-sm font-semibold">
          <input type="checkbox" class="checkbox checkbox-sm" bind:checked={editIsActive} />
          Account is active
        </label>
      </div>
      <Dialog.Footer>
        <button type="button" onclick={() => (editDialogOpen = false)} class="btn btn-outline border-base-300 btn-sm">
          Cancel
        </button>
        <button type="button" onclick={saveEdit} disabled={editSaving} class="btn btn-primary btn-sm">
          {editSaving ? "Saving..." : "Save"}
        </button>
      </Dialog.Footer>
    </Dialog.Content>
  </Dialog.Root>

  <Dialog.Root bind:open={deleteDialogOpen}>
    <Dialog.Content>
      <Dialog.Header>
        <Dialog.Title>Delete User</Dialog.Title>
        <Dialog.Description>
          Are you sure you want to delete this user? This action cannot be
          undone.
        </Dialog.Description>
      </Dialog.Header>
      <Dialog.Footer>
        <button type="button" onclick={() => (deleteDialogOpen = false)} class="btn btn-outline border-base-300 btn-sm">
          Cancel
        </button>
        <button type="button" onclick={confirmDelete} class="btn btn-soft btn-error btn-sm">Delete</button>
      </Dialog.Footer>
    </Dialog.Content>
  </Dialog.Root>
</div>
