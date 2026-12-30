<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Table from "$lib/components/ui/table/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import * as Field from "$lib/components/ui/field/index.js";
  import { listRoles } from "$lib/api/roles";
  import { onDestroy, onMount } from "svelte";
  import { apiJSON } from "$lib/api/index.js";
  import { toast } from "svelte-sonner";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableEmptyState from "$lib/components/data-table-empty-state.svelte";
  import DataTableFrame from "$lib/components/data-table-frame.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import { Checkbox } from "$lib/components/ui/checkbox/index.js";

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

<div class="page-canvas" data-layout-label="Permissions canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="flex flex-col gap-6">
  <PageHeader title="Permissions" subtitle="Choose what each role can do.">
    <Button size="sm" type="button"
      onclick={savePermissions}
      disabled={saving || !selectedRole || roleLoading}>
      {saving ? "Saving..." : "Save Changes"}
    </Button>
  </PageHeader>

  <div class="flex flex-col gap-4">
    <DataTableToolbar
      label="Filter Role Permissions"
      searchLabel="Search Entities"
      placeholder="Search entities or modules..."
      value={entitySearch}
      onsearch={queueEntitySearch}
    >
      <Field.Field orientation="horizontal" class="w-56">
        <Field.Label for="permissions-role">Role</Field.Label>
        <Select.Root
          type="single"
          value={selectedRoleId}
          onValueChange={(v) => (selectedRoleId = v)}
          items={roles.map((role) => ({ value: role.id, label: role.name }))}
        >
          <Select.Trigger id="permissions-role" size="sm" class="w-full">
            <Select.Value placeholder="Select role..." />
          </Select.Trigger>
          <Select.Content>
            {#each roles as role (role.id)}
              <Select.Item value={role.id} label={role.name}>{role.name}</Select.Item>
            {/each}
          </Select.Content>
        </Select.Root>
      </Field.Field>
      {#if roleLoading}
        <Spinner class="size-4" />
      {/if}
    </DataTableToolbar>

    <div class="flex flex-col gap-3">
      {#if loading && !entities.length}
        <Card.Root class="flex min-h-48 items-center justify-center py-0">
          <Spinner class="size-8" />
        </Card.Root>
      {:else}
        <DataTableFrame caption="Role Permissions">
          <Table.Root class="data-table-responsive">
            <Table.Caption class="sr-only">Role Permissions</Table.Caption>
            <Table.Header>
              <Table.Row>
                <Table.Head>Entity</Table.Head>
                <Table.Head>Module</Table.Head>
                {#each permissionColumns as [, label] (label)}
                  <Table.Head class="text-center">{label}</Table.Head>
                {/each}
              </Table.Row>
            </Table.Header>
            <Table.Body>
              {#each entities as entity (entity.name)}
                <Table.Row>
                  <Table.Cell>
                    <div class="data-table-desktop-value">
                      <div class="font-medium">{entity.label}</div>
                      <div class="font-mono text-xs text-foreground/60">
                        {entity.name}
                      </div>
                    </div>
                    <div class="data-table-mobile-summary">
                      <div class="font-medium">{entity.label}</div>
                      <div class="font-mono text-sm text-foreground/65">
                        {entity.name} · {entity.module}
                      </div>
                      <div class="grid grid-cols-2 gap-2">
                        {#each permissionColumns as [key, label] (`mobile-${entity.name}-${key}`)}
                          <Field.Field orientation="horizontal" class="justify-between rounded-xl border border-border px-3 py-2">
                            <Checkbox
                              id={`perm-mobile-${entity.name}-${key}`}
                              checked={Boolean(rolePermissions[entity.name]?.[key])}
                              disabled={roleLoading || saving}
                              onCheckedChange={(checked) =>
                                togglePermission(entity.name, key, checked === true)}
                            />
                            <Field.Label for={`perm-mobile-${entity.name}-${key}`} class="font-normal">{label}</Field.Label>
                          </Field.Field>
                        {/each}
                      </div>
                    </div>
                  </Table.Cell>
                  <Table.Cell class="capitalize">{entity.module}</Table.Cell>
                  {#each permissionColumns as [key] (`${entity.name}-${key}`)}
                    <Table.Cell class="text-center">
                      <Checkbox
                        checked={Boolean(rolePermissions[entity.name]?.[key])}
                        disabled={roleLoading || saving}
                        onCheckedChange={(checked) =>
                          togglePermission(entity.name, key, checked === true)}
                        aria-label={`${entity.name} ${key}`}
                      />
                    </Table.Cell>
                  {/each}
                </Table.Row>
              {:else}
                <Table.Row>
                  <Table.Cell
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
                  </Table.Cell>
                </Table.Row>
              {/each}
            </Table.Body>
          </Table.Root>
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
  </div>
</div>
