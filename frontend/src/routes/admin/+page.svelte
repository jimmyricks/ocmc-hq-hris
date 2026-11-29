<script lang="ts">
  import { onDestroy, onMount } from "svelte";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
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
    roles: Array<{ name: string }>;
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
      const params = new URLSearchParams({
        page: String(page),
        page_size: String(usersPageSize),
      });
      if (userSearch.trim()) params.set("search", userSearch.trim());
      for (const role of roleFilters) params.append("role", role);
      for (const status of statusFilters) {
        params.append("is_active", String(status === "active"));
      }
      const usersData = await apiJSON(
        `/api/admin/users?${params}`,
      );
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
      const rolesData = await apiJSON("/api/admin/roles");
      roles = rolesData.data || [];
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

  function openDeleteDialog(userId: string) {
    userToDelete = userId;
    deleteDialogOpen = true;
  }

  async function confirmDelete() {
    if (!userToDelete) return;
    try {
      await apiJSON(`/api/admin/users/${userToDelete}`, { method: "DELETE" });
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
  });

  onDestroy(() => clearTimeout(searchTimer));
</script>

<div class="flex flex-col gap-6">
  <div class="flex flex-wrap items-end justify-between gap-4">
    <h1 class="text-2xl font-bold tracking-tight">Users</h1>
    <button type="button" class="btn btn-primary btn-sm">Add User</button>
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
        <Spinner class="size-8" />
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
                      <button class="btn btn-ghost btn-sm btn-square" type="button" aria-label={`Edit ${user.full_name}`}>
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
                    aria-label="Edit User"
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
