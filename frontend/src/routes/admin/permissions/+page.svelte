<script lang="ts">
  import { listRoles } from "$lib/api/roles";
  import { onDestroy, onMount } from "svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import { apiJSON } from "$lib/api/index.js";
  import { toast } from "$lib/notifications";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";

  interface EntityRow {
    name: string;
    label: string;
    module: string;
    sort_order: number;
  }

  interface Role {
    id: string;
    name: string;
  }

  type PermissionFlags = {
    can_read?: boolean;
    can_create?: boolean;
    can_update?: boolean;
    can_delete?: boolean;
    can_select?: boolean;
    can_export?: boolean;
    can_import?: boolean;
    in_sidebar?: boolean;
    row_scope?: string | string[];
  };

  const appState = useAppState();
  const permissionColumns = [
    ["can_read", "Read"],
    ["can_create", "Create"],
    ["can_update", "Update"],
    ["can_delete", "Delete"],
    ["in_sidebar", "Sidebar"],
  ] as const;

  let entities = $state<EntityRow[]>([]);
  let roles = $state<Role[]>([]);
  let rolePermissions = $state<Record<string, PermissionFlags>>({});
  let selectedRoleId = $state("");
  let selectedRole = $derived(
    roles.find((role) => role.id === selectedRoleId) ?? null,
  );
  let loading = $state(true);
  let roleLoading = $state(false);
  let saving = $state(false);
  let entitiesPage = $state(appState.tablePage("admin-permissions"));
  let entitiesPageSize = $state(25);
  let entitiesTotal = $state(0);
  let entitySearch = $state("");
  let entitySearchTimer: ReturnType<typeof setTimeout> | undefined;
  let roleRequest = 0;

  async function loadEntities(page = entitiesPage) {
    loading = true;
    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: String(entitiesPageSize),
      });
      if (entitySearch.trim()) params.set("search", entitySearch.trim());
      const response = await apiJSON(
        `/api/admin/permissions/entities?${params}`,
      );
      const data = response.data ?? {};
      const result = (data.rows ?? []) as EntityRow[];
      const total = Number(data.total ?? data.total_entities ?? result.length);
      if (!result.length && total > 0 && page > 1) {
        return loadEntities(Math.ceil(total / entitiesPageSize));
      }
      entities = result;
      entitiesTotal = total;
      entitiesPage = Number(data.page ?? page);
      appState.rememberTablePage("admin-permissions", entitiesPage);
    } catch (error) {
      console.error("Failed to load entities:", error);
      toast.error("Failed to load permissions");
    } finally {
      loading = false;
    }
  }

  async function loadRoles() {
    try {
      const response = await listRoles();
      roles = response.data ?? [];
      if (roles.length && !selectedRoleId) selectedRoleId = roles[0].id;
    } catch (error) {
      console.error("Failed to load roles:", error);
      toast.error("Failed to load roles");
    }
  }

  async function loadRolePermissions(roleId: string) {
    const request = ++roleRequest;
    roleLoading = true;
    try {
      const response = await apiJSON(`/api/admin/permissions/role/${roleId}`);
      if (request !== roleRequest) return;
      rolePermissions =
        (response.data?.permissions?.entities as Record<
          string,
          PermissionFlags
        >) ?? {};
    } catch (error) {
      console.error("Failed to load role permissions:", error);
      rolePermissions = {};
    } finally {
      if (request === roleRequest) roleLoading = false;
    }
  }

  function setEntitiesPage(page: number) {
    entitiesPage = page;
    appState.rememberTablePage("admin-permissions", page);
    void loadEntities(page);
  }

  function queueEntitySearch(value: string) {
    entitySearch = value;
    clearTimeout(entitySearchTimer);
    entitySearchTimer = setTimeout(() => setEntitiesPage(1), 250);
  }

  function togglePermission(
    entityName: string,
    key: keyof PermissionFlags,
    checked: boolean,
  ) {
    rolePermissions = {
      ...rolePermissions,
      [entityName]: {
        ...(rolePermissions[entityName] ?? {}),
        [key]: checked,
      },
    };
  }

  async function savePermissions() {
    if (!selectedRole) return;
    saving = true;
    try {
      await apiJSON(`/api/admin/permissions/role/${selectedRole.id}`, {
        method: "PUT",
        body: JSON.stringify({
          permissions: { entities: rolePermissions },
        }),
      });
      toast.success("Permissions updated");
      await loadRolePermissions(selectedRole.id);
    } catch (error) {
      console.error("Failed to save permissions:", error);
      toast.error("Failed to save permissions");
    } finally {
      saving = false;
    }
  }

  $effect(() => {
    if (selectedRoleId) void loadRolePermissions(selectedRoleId);
  });

  onMount(() => {
    void loadRoles();
    void loadEntities(entitiesPage);
  });

  onDestroy(() => clearTimeout(entitySearchTimer));
</script>

<div class="flex flex-col gap-6">
  <div class="flex flex-wrap items-end justify-between gap-4">
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Permissions</h1>
      <p class="mt-1 text-sm text-base-content/60">
        Choose what each role can do.
      </p>
    </div>
    <button type="button"
      onclick={savePermissions}
      disabled={saving || !selectedRole || roleLoading}
    class="btn btn-primary btn-sm">
      {saving ? "Saving..." : "Save Changes"}
    </button>
  </div>

  <div class="flex flex-col gap-4">
    <DataTableToolbar
      label="Filter Role Permissions"
      searchLabel="Search Entities"
      placeholder="Search entities or modules..."
      value={entitySearch}
      onsearch={queueEntitySearch}
    >
      <div class="flex items-center gap-3">
        <span class="text-sm font-medium">Role:</span>
        <Select.Root
          type="single"
          value={selectedRoleId}
          onValueChange={(value) => (selectedRoleId = value ?? "")}
        >
          <Select.Trigger class="w-48">
            {selectedRole?.name ?? "Select role..."}
          </Select.Trigger>
          <Select.Content>
            {#each roles as role (role.id)}
              <Select.Item value={role.id} label={role.name}>
                {role.name}
              </Select.Item>
            {/each}
          </Select.Content>
        </Select.Root>
      </div>
      {#if roleLoading}
        <span class="loading loading-spinner loading-sm text-primary size-4" role="status" aria-label="Loading"></span>
      {/if}
    </DataTableToolbar>

    <div class="flex flex-col gap-3">
      {#if loading && !entities.length}
        <div class="flex min-h-48 items-center justify-center rounded-box border border-base-300 bg-base-100">
          <span class="loading loading-spinner loading-sm text-primary size-8" role="status" aria-label="Loading"></span>
        </div>
      {:else}
        <DataTableFrame caption="Role Permissions">
          <table class="table table-zebra data-table-responsive">
            <caption class="sr-only">Role Permissions</caption>
            <thead>
              <tr>
                <th>Entity</th>
                <th>Module</th>
                {#each permissionColumns as [, label] (label)}
                  <th class="text-center">{label}</th>
                {/each}
              </tr>
            </thead>
            <tbody>
              {#each entities as entity (entity.name)}
                <tr>
                  <td>
                    <div class="data-table-desktop-value">
                      <div class="font-medium">{entity.label}</div>
                      <div class="font-mono text-xs text-base-content/60">
                        {entity.name}
                      </div>
                    </div>
                    <div class="data-table-mobile-summary">
                      <div class="font-medium">{entity.label}</div>
                      <div class="font-mono text-sm text-base-content/65">
                        {entity.name} · {entity.module}
                      </div>
                      <div class="grid grid-cols-2 gap-2">
                        {#each permissionColumns as [key, label] (`mobile-${entity.name}-${key}`)}
                          <label class="flex items-center justify-between gap-3 rounded-box border border-base-300 px-3 py-2 text-sm">
                            {label}
                            <input
                              type="checkbox"
                              class="checkbox checkbox-primary"
                              checked={Boolean(rolePermissions[entity.name]?.[key])}
                              disabled={roleLoading || saving}
                              onchange={(event) =>
                                togglePermission(entity.name, key, event.currentTarget.checked)}
                            />
                          </label>
                        {/each}
                      </div>
                    </div>
                  </td>
                  <td class="capitalize">{entity.module}</td>
                  {#each permissionColumns as [key] (`${entity.name}-${key}`)}
                    <td class="text-center">
                      <input
                        type="checkbox"
                        class="checkbox checkbox-primary"
                        checked={Boolean(rolePermissions[entity.name]?.[key])}
                        disabled={roleLoading || saving}
                        onchange={(event) =>
                          togglePermission(entity.name, key, event.currentTarget.checked)}
                      />
                    </td>
                  {/each}
                </tr>
              {:else}
                <tr>
                  <td
                    colspan={2 + permissionColumns.length}
                    class="text-center"
                  >
                    <DataTableEmptyState
                      title={entitySearch
                        ? "No matching entities"
                        : "No entities defined"}
                      description={entitySearch
                        ? "Try another search term."
                        : "Permissions will appear here once entities are registered."}
                    />
                  </td>
                </tr>
              {/each}
            </tbody>
          </table>
        </DataTableFrame>
        {#if entitiesTotal > 0}
          <Pagination
            page={entitiesPage}
            pageSize={entitiesPageSize}
            total={entitiesTotal}
            {loading}
            pageSizeOptions={[10, 25, 50, 100]}
            onchange={setEntitiesPage}
            onpagesizechange={(size) => {
              entitiesPageSize = size;
              setEntitiesPage(1);
            }}
          />
        {/if}
      {/if}
    </div>
  </div>
</div>
