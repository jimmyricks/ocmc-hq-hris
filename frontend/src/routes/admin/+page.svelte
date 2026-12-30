<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Input } from "$lib/components/ui/input/index.js";
  import { deleteUser, listUsers, updateUser } from "$lib/api/users";
  import { approveInvite, createInvite, listInvites, rejectInvite, revokeInvite, rotateInviteLink, type Invite } from "$lib/api/invites";
  import { listRoles } from "$lib/api/roles";
  import { onDestroy, onMount } from "svelte";
  import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import { toPaginatedResult } from "$lib/api/index.js";
  import { toast } from "svelte-sonner";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
  import DataTableSort from "$lib/components/data-table-sort.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import PencilIcon from "@lucide/svelte/icons/pencil";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import CheckIcon from "@lucide/svelte/icons/check";
  import XIcon from "@lucide/svelte/icons/x";
  import CopyIcon from "@lucide/svelte/icons/copy";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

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
  let userSortField = $state("full_name");
  let userSortOrder = $state<"asc" | "desc">("asc");
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let deleteDialogOpen = $state(false);
  let userToDelete = $state<string | null>(null);
  let editDialogOpen = $state(false);
  let editingUser = $state<User | null>(null);
  let editRoleIds = $state<string[]>([]);
  let editIsActive = $state(true);
  let editSaving = $state(false);
  let inviteDialogOpen = $state(false);
  const Ui = $derived(dialogParts());
  let inviteEmail = $state("");
  let inviteCreating = $state(false);
  let inviteError = $state("");
  let createdInvite = $state<Invite | null>(null);
  let inviteCopied = $state(false);
  let invites = $state<Invite[]>([]);
  let invitesLoading = $state(true);
  let invitesPage = $state(appState.tablePage("admin-invites"));
  let invitesPageSize = $state(25);
  let invitesTotal = $state(0);
  let inviteSortField = $state("created_at");
  let inviteSortOrder = $state<"asc" | "desc">("desc");

  const userSortOptions = [
    { value: "full_name", label: "Name" },
    { value: "username", label: "Username" },
    { value: "email", label: "Email" },
    { value: "is_active", label: "Status" },
    { value: "created_at", label: "Created" },
  ];
  const inviteSortOptions = [
    { value: "email", label: "Email" },
    { value: "status", label: "Status" },
    { value: "created_at", label: "Created" },
    { value: "expires_at", label: "Expires" },
  ];
  const userColumns = [
    {
      id: "user",
      label: "User",
      value: (user: User) => user.full_name,
      description: (user: User) => user.username,
    },
    { id: "email", label: "Email", value: (user: User) => user.email },
    {
      id: "roles",
      label: "Roles",
      value: (user: User) =>
        user.roles.map((role) => role.name).join(", ") || "No role",
    },
    {
      id: "status",
      label: "Status",
      value: (user: User) => (user.is_active ? "Active" : "Inactive"),
      badgeVariant: (user: User) =>
        user.is_active ? "success" : "secondary",
    },
  ];
  const inviteColumns = [
    {
      id: "invite",
      label: "Email",
      value: (invite: Invite) =>
        invite.email ?? invite.applicant?.email ?? "Open invite",
      description: inviteDescription,
    },
    {
      id: "status",
      label: "Status",
      value: (invite: Invite) => inviteStatusLabel(invite.status),
      badgeVariant: (invite: Invite) => inviteStatusVariant(invite.status),
    },
    {
      id: "created",
      label: "Created",
      value: (invite: Invite) => formatDate(invite.created_at),
    },
    {
      id: "expires",
      label: "Expires",
      value: (invite: Invite) => formatDate(invite.expires_at),
    },
  ];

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
        sort: userSortField,
        order: userSortOrder,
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

  function setUserSortField(field: string) {
    userSortField = field;
    setUsersPage(1);
  }

  function setUserSortOrder(order: "asc" | "desc") {
    userSortOrder = order;
    setUsersPage(1);
  }

  async function loadInvites(page = invitesPage) {
    invitesLoading = true;
    try {
      const result = await listInvites({
        page,
        page_size: invitesPageSize,
        sort: inviteSortField,
        order: inviteSortOrder,
      });
      if (!result.invites.length && result.total > 0 && page > 1) {
        const lastPage = Math.ceil(result.total / invitesPageSize);
        return loadInvites(lastPage);
      }
      invites = result.invites;
      invitesTotal = result.total;
      invitesPage = result.page;
      appState.rememberTablePage("admin-invites", invitesPage);
    } catch (error) {
      console.error("Failed to load invites:", error);
    } finally {
      invitesLoading = false;
    }
  }

  function setInvitesPage(page: number) {
    invitesPage = page;
    appState.rememberTablePage("admin-invites", page);
    void loadInvites(page);
  }

  function setInviteSortField(field: string) {
    inviteSortField = field;
    setInvitesPage(1);
  }

  function setInviteSortOrder(order: "asc" | "desc") {
    inviteSortOrder = order;
    setInvitesPage(1);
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

  let copyingInviteId = $state<string | null>(null);

  async function copyInviteForRow(invite: Invite) {
    if (copyingInviteId) return;
    copyingInviteId = invite.id;
    try {
      const rotated = await rotateInviteLink(invite.id);
      if (!rotated.registration_url) throw new Error("No link returned");
      await navigator.clipboard.writeText(rotated.registration_url);
      toast.success(`Invitation link copied for ${invite.email ?? "the invite"}. Any previously shared link no longer works.`);
    } catch (error) {
      console.error("Failed to copy invitation link:", error);
      toast.error(error instanceof Error ? error.message : "Failed to copy invitation link");
    } finally {
      copyingInviteId = null;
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

  function inviteStatusLabel(status: Invite["status"]) {
    return status === "registered"
      ? "Registered"
      : status === "awaiting_approval"
        ? "Awaiting approval"
        : status === "pending"
          ? "Pending"
          : status === "revoked"
            ? "Revoked"
            : "Expired";
  }

  function inviteStatusVariant(status: Invite["status"]) {
    return status === "registered"
      ? "success"
      : status === "awaiting_approval"
        ? "warning"
        : status === "pending"
          ? "info"
          : "secondary";
  }

  function inviteDescription(invite: Invite) {
    if (invite.applicant) {
      const who =
        invite.status === "awaiting_approval"
          ? "Requested by"
          : invite.status === "registered"
            ? "Registered as"
            : "Submitted by";
      return `${who} ${invite.applicant.full_name} (${invite.applicant.username})`;
    }
    return invite.email ? "" : "Email is collected when they register";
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

<div class="page-canvas" data-layout-label="Admin canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="flex flex-col gap-6">
  <PageHeader title="Users">
    <Button size="sm" type="button" onclick={openInviteDialog}>Add User</Button>
  </PageHeader>

  <DataTableToolbar
    label="Filter Admin Users"
    searchLabel="Search Users"
    placeholder="Search name, username, or email..."
    value={userSearch}
    onsearch={queueUserSearch}
  >
    <DataTableSort
      label="Sort Users"
      options={userSortOptions}
      field={userSortField}
      order={userSortOrder}
      onfieldchange={setUserSortField}
      onorderchange={setUserSortOrder}
    />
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
      <Card.Root class="flex min-h-48 items-center justify-center py-0">
        <Spinner class="size-8" />
      </Card.Root>
    {:else}
      {#snippet userRowActions(user: User)}
        <Button variant="ghost" size="icon-sm"
          type="button"
          aria-label={`Edit ${user.full_name}`}
          onclick={() => openEditDialog(user)}
        >
          <PencilIcon size={15} />
        </Button>
        <Button variant="destructive" size="icon-sm"
          type="button"
          aria-label={`Delete ${user.full_name}`}
          onclick={() => openDeleteDialog(user.id)}
        >
          <Trash2Icon size={15} />
        </Button>
      {/snippet}
      <DataTable
        data={users}
        columns={userColumns}
        caption="Admin Users"
        selectable
        rowKey={(user) => user.id}
        rowActions={userRowActions}
        mobileColumns={["status"]}
        hideMobileDetailLabels={true}
        mobileRowActions={false}
        onRowClick={(user) => openEditDialog(user)}
        emptyText={userSearch || roleFilters.length || statusFilters.length
          ? "No matching users"
          : "No users found"}
        emptyDescription={userSearch || roleFilters.length || statusFilters.length
          ? "Try a different search or filter."
          : "Users will appear here once added."}
        emptyCtaLabel={userSearch || roleFilters.length || statusFilters.length
          ? undefined
          : "Add User"}
        onEmptyCta={openInviteDialog}
      />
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
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="text-xl font-semibold tracking-tight">Invitations</h2>
      <DataTableSort
        label="Sort Invitations"
        options={inviteSortOptions}
        field={inviteSortField}
        order={inviteSortOrder}
        onfieldchange={setInviteSortField}
        onorderchange={setInviteSortOrder}
      />
    </div>
    {#if invitesLoading}
      <Card.Root class="flex min-h-24 items-center justify-center py-0">
        <Spinner class="size-8" />
      </Card.Root>
    {:else}
      {#snippet inviteRowActions(invite: Invite)}
        {#if invite.status === "awaiting_approval"}
          <Button variant="destructive" size="icon-sm" type="button" aria-label={`Reject ${invite.email ?? invite.applicant?.username ?? "registration"}`} onclick={() => reject(invite)}>
            <XIcon size={15} />
          </Button>
          <Button size="icon-sm" type="button" aria-label={`Approve ${invite.email ?? invite.applicant?.username ?? "registration"}`} onclick={() => approve(invite)}>
            <CheckIcon size={15} />
          </Button>
        {:else if invite.status === "pending" || invite.status === "expired"}
          {#if invite.status === "pending"}
            <Button variant="ghost" size="icon-sm" type="button" aria-label={`Copy a new invitation link for ${invite.email ?? "this invite"}`} disabled={copyingInviteId === invite.id} onclick={() => copyInviteForRow(invite)}>
              <CopyIcon size={15} />
            </Button>
          {/if}
          <Button variant="destructive" size="icon-sm" type="button" aria-label={`Revoke invitation for ${invite.email ?? "this invite"}`} onclick={() => revoke(invite)}>
            <XIcon size={15} />
          </Button>
        {/if}
      {/snippet}
      <DataTable
        data={invites}
        columns={inviteColumns}
        caption="Invitations"
        selectable
        rowKey={(invite) => invite.id}
        rowActions={inviteRowActions}
        mobileColumns={["status"]}
        hideMobileDetailLabels={true}
        emptyText="No invitations yet"
        emptyDescription="Use Add User to create one."
        emptyCtaLabel="Add User"
        onEmptyCta={openInviteDialog}
      />
      {#if invitesTotal > 0}
        <Pagination
          page={invitesPage}
          pageSize={invitesPageSize}
          total={invitesTotal}
          loading={invitesLoading}
          pageSizeOptions={[10, 25, 50, 100]}
          onchange={setInvitesPage}
          onpagesizechange={(size) => {
            invitesPageSize = size;
            setInvitesPage(1);
          }}
        />
      {/if}
    {/if}
  </div>

  <ResponsiveDialog bind:open={inviteDialogOpen}>
    {#snippet body()}
      <Ui.Header>
        <Ui.Title>Add User</Ui.Title>
        <Ui.Description class="max-[49.999rem]:hidden">
          {#if createdInvite}
            Invitation created for {createdInvite.email}. Copy the link now — it is only shown once.
          {:else}
            Enter the person's email, or leave it blank and they enter it themselves when they register. After they register, approve or reject the request in the Invitations list. Roles are assigned to the account afterward.
          {/if}
        </Ui.Description>
      </Ui.Header>
      {#if createdInvite}
        <div class="flex flex-col gap-3 py-2">
          <Field.Field>
            <Field.Label for="invite-link">Registration link</Field.Label>
            <Input id="invite-link" class="text-sm" type="text" readonly value={createdInvite.registration_url} onclick={(e) => e.currentTarget.select()} />
          </Field.Field>
          <p class="text-sm text-foreground/60">
            Expires {formatDate(createdInvite.expires_at)}. Every link is tracked in the Invitations list below.
          </p>
        </div>
      {:else}
        <form id="invite-form" class="flex flex-col gap-3 py-2" onsubmit={(event) => { event.preventDefault(); void submitInvite(); }} novalidate>
          <Field.Field>
            <Field.Label for="invite-email">
              Email <span class="font-normal text-foreground/60">(optional)</span>
            </Field.Label>
            <Input id="invite-email" class="text-sm" type="email" autocomplete="off" placeholder="person@example.com" bind:value={inviteEmail} />
          </Field.Field>
          {#if inviteError}
            <Field.Error>{inviteError}</Field.Error>
          {/if}
        </form>
      {/if}
    {/snippet}

    {#snippet footer()}
      {#if createdInvite}
        <Ui.Footer>
          <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" onclick={() => (inviteDialogOpen = false)}>Done</Button>
          <Button type="button" class="max-[49.999rem]:order-first max-[49.999rem]:w-full" onclick={copyInviteLink}>
            {inviteCopied ? "Copied" : "Copy link"}
          </Button>
        </Ui.Footer>
      {:else}
        <Ui.Footer>
          <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" onclick={() => (inviteDialogOpen = false)}>Cancel</Button>
          <Button type="submit" form="invite-form" disabled={inviteCreating} class="max-[49.999rem]:order-first max-[49.999rem]:w-full">
            {inviteCreating ? "Creating..." : "Create invite"}
          </Button>
        </Ui.Footer>
      {/if}
    {/snippet}
  </ResponsiveDialog>

  <ResponsiveDialog bind:open={editDialogOpen}>
    {#snippet body()}
      <Ui.Header>
        <Ui.Title>Edit User</Ui.Title>
        <Ui.Description class="max-[49.999rem]:hidden">
          {#if editingUser}
            {editingUser.full_name} ({editingUser.username})
          {/if}
        </Ui.Description>
      </Ui.Header>
      <div class="flex flex-col gap-4 py-2">
        <Field.Set>
          <Field.Legend variant="label">Roles</Field.Legend>
          {#each roles as role (role.id)}
            <Field.Field orientation="horizontal">
              <Checkbox
                id={`role-${role.id}`}
                checked={editRoleIds.includes(role.id)}
                onCheckedChange={(checked) => toggleEditRole(role.id, checked === true)}
              />
              <Field.Label for={`role-${role.id}`} class="font-normal">{role.name}</Field.Label>
            </Field.Field>
          {/each}
          {#if editRoleIds.length === 0}
            <p class="text-sm text-foreground/60">
              With no roles, this user lands on the awaiting-access page after signing in.
            </p>
          {/if}
        </Field.Set>
        <Field.Field orientation="horizontal">
          <Checkbox id="edit-is-active" bind:checked={editIsActive} />
          <Field.Label for="edit-is-active" class="font-normal">Account is active</Field.Label>
        </Field.Field>
      </div>
    {/snippet}

    {#snippet footer()}
      <Ui.Footer>
        <Button variant={isMobileDialog() ? "outline" : "ghost"} size="sm" type="button" class="max-[49.999rem]:w-full" onclick={() => (editDialogOpen = false)}>
          Cancel
        </Button>
        <Button size="sm" type="button" class="max-[49.999rem]:order-first max-[49.999rem]:w-full" onclick={saveEdit} disabled={editSaving}>
          {editSaving ? "Saving..." : "Save"}
        </Button>
      </Ui.Footer>
    {/snippet}
  </ResponsiveDialog>

  <ResponsiveDialog bind:open={deleteDialogOpen}>
    {#snippet body()}
      <Ui.Header>
        <Ui.Title>Delete User</Ui.Title>
        <Ui.Description class="max-[49.999rem]:hidden">
          Are you sure you want to delete this user? This action cannot be
          undone.
        </Ui.Description>
      </Ui.Header>
    {/snippet}

    {#snippet footer()}
      <Ui.Footer>
        <Button variant={isMobileDialog() ? "outline" : "ghost"} size="sm" type="button" class="max-[49.999rem]:w-full" onclick={() => (deleteDialogOpen = false)}>
          Cancel
        </Button>
        <Button variant="destructive" size="sm" type="button" class="max-[49.999rem]:order-first max-[49.999rem]:w-full" onclick={confirmDelete}>Delete</Button>
      </Ui.Footer>
    {/snippet}
  </ResponsiveDialog>
</div>
  </div>
</div>
