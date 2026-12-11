<script lang="ts">
  import { onDestroy, onMount } from "svelte";
  import { apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { toast } from "$lib/notifications";
  import { useAppState } from "$lib/app-state.svelte.js";
  import DataTable from "$lib/components/data-table.svelte";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";

  import type { WorkflowSummary as Workflow } from "$lib/workflow/types";

  const appState = useAppState();
  let workflows = $state<Workflow[]>([]);
  let workflowsPage = $state(appState.tablePage("workflows"));
  let workflowsPageSize = $state(25);
  let workflowsTotal = $state(0);
  let loading = $state(true);
  let search = $state("");
  let statusFilters = $state<string[]>([]);
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let workflowToDelete = $state<string | null>(null);
  let deleteDialog = $state<HTMLDialogElement>();
  const statusOptions = [
    { value: "active", label: "Active" },
    { value: "inactive", label: "Inactive" },
  ];
  const workflowColumns = [
    {
      id: "name",
      label: "Name",
      value: (workflow: Workflow) => workflow.name,
      sortable: false,
    },
    {
      id: "target-entity",
      label: "Target Entity",
      value: (workflow: Workflow) => workflow.target_entity,
      sortable: false,
    },
    {
      id: "scope",
      label: "Scope",
      value: (workflow: Workflow) => workflow.workspace_name || "All departments",
      sortable: false,
    },
    {
      id: "default",
      label: "Default",
      value: (workflow: Workflow) =>
        workflow.is_default ? "Default" : "Not default",
      badgeClass: (workflow: Workflow) =>
        workflow.is_default ? "badge-soft badge-success" : "",
      sortable: false,
    },
    {
      id: "status",
      label: "Status",
      value: (workflow: Workflow) =>
        workflow.is_active ? "Active" : "Inactive",
      badgeClass: (workflow: Workflow) =>
        workflow.is_active
          ? "badge-soft badge-success"
          : "badge-soft badge-neutral",
      sortable: false,
    },
  ];

  async function loadWorkflows(page = workflowsPage) {
    loading = true;
    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: String(workflowsPageSize),
      });
      if (search.trim()) params.set("search", search.trim());
      for (const status of statusFilters) {
        params.append("is_active", String(status === "active"));
      }
      const data = await apiJSON(
        `/api/workflow?${params}`,
      );
      const result = toPaginatedResult<Workflow>(data, page, workflowsPageSize);
      if (!result.items.length && result.total > 0 && page > 1) {
        return loadWorkflows(Math.ceil(result.total / workflowsPageSize));
      }
      workflows = result.items;
      workflowsTotal = result.total;
      workflowsPage = result.page;
      appState.rememberTablePage("workflows", workflowsPage);
    } catch (error) {
      console.error("Failed to load workflows:", error);
    } finally {
      loading = false;
    }
  }

  async function makeDefault(workflowId: string) {
    try {
      await apiJSON(`/api/workflow/${workflowId}`, {
        method: "PUT",
        body: JSON.stringify({ is_default: true }),
      });
      toast.success("Default workflow updated");
      await loadWorkflows();
    } catch (error: any) {
      toast.error(error?.message || "Failed to update default workflow");
    }
  }

  function setWorkflowsPage(page: number) {
    workflowsPage = page;
    appState.rememberTablePage("workflows", page);
    void loadWorkflows(page);
  }

  function queueWorkflowSearch(value: string) {
    search = value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => setWorkflowsPage(1), 250);
  }

  function openDeleteDialog(workflowId: string) {
    workflowToDelete = workflowId;
    deleteDialog?.showModal();
  }

  async function confirmDelete() {
    if (!workflowToDelete) return;
    try {
      await apiJSON(`/api/workflow/${workflowToDelete}`, { method: "DELETE" });
      toast.success("Workflow deleted successfully");
      await loadWorkflows(workflowsPage);
    } catch (error) {
      console.error("Failed to delete workflow:", error);
      toast.error("Failed to delete workflow");
    } finally {
      workflowToDelete = null;
      deleteDialog?.close();
    }
  }

  onMount(() => {
    void loadWorkflows(workflowsPage);
  });

  onDestroy(() => clearTimeout(searchTimer));
</script>

  <div class="flex flex-col gap-6">
  <div class="flex flex-wrap items-end justify-between gap-4">
    <div>
      <h1 class="text-2xl font-bold tracking-tight">Workflows</h1>
      <p class="mt-1 text-sm text-base-content/60">
        Set workflow rules by entity.
      </p>
    </div>
    <a class="btn btn-sm btn-primary" href="/workflow/new">New Workflow</a>
  </div>

  <DataTableToolbar
    label="Filter Workflows"
    searchLabel="Search Workflows"
    placeholder="Search workflow name or entity..."
    value={search}
    onsearch={queueWorkflowSearch}
  >
    <DataTableFilter
      label="Status"
      options={statusOptions}
      selected={statusFilters}
      onclear={() => {
        statusFilters = [];
        setWorkflowsPage(1);
      }}
      onchange={(value, checked) => {
        statusFilters = checked
          ? [...statusFilters, value]
          : statusFilters.filter((status) => status !== value);
        setWorkflowsPage(1);
      }}
    />
  </DataTableToolbar>

  <section class="flex flex-col gap-3">
    {#if loading}
      <div class="flex items-center justify-center py-12">
        <span
          class="loading loading-spinner loading-lg text-primary"
          role="status"
          aria-label="Loading"
        ></span>
      </div>
    {:else}
      <DataTable
        data={workflows}
        columns={workflowColumns}
        mobileColumns={["target-entity", "scope", "default", "status"]}
        caption="Workflows"
        emptyText={search || statusFilters.length
          ? "No matching workflows"
          : "No workflows found"}
        emptyDescription={search || statusFilters.length
          ? "Try a different search or status filter."
          : "Create a workflow to get started."}
      >
        {#snippet rowActions(workflow: Workflow)}
          {#if !workflow.is_default}
            <button
              type="button"
              class="btn btn-ghost btn-sm"
              aria-label={`Set Default for ${workflow.name}`}
              onclick={() => makeDefault(workflow.id)}
            >
              Set Default
            </button>
          {/if}
          <a
            class="btn btn-ghost btn-sm"
            href={`/workflow/${workflow.id}`}
            aria-label={`Edit ${workflow.name}`}
          >
            Edit
          </a>
          <button
            type="button"
            class="btn btn-ghost btn-sm"
            aria-label={`Delete ${workflow.name}`}
            onclick={() => openDeleteDialog(workflow.id)}
          >
            Delete
          </button>
        {/snippet}
      </DataTable>
    {/if}
    <Pagination
      size="sm"
      hideSummaryOnMobile
      page={workflowsPage}
      pageSize={workflowsPageSize}
      total={workflowsTotal}
      {loading}
      pageSizeOptions={[10, 25, 50, 100]}
      onchange={setWorkflowsPage}
      onpagesizechange={(size) => {
        workflowsPageSize = size;
        setWorkflowsPage(1);
      }}
    />
  </section>

  <dialog bind:this={deleteDialog} class="modal">
    <div class="modal-box">
      <h3 class="text-lg font-bold">Delete Workflow</h3>
      <p class="py-4 text-sm text-base-content/70">
        Are you sure you want to delete this workflow? This action cannot be
        undone.
      </p>
      <form method="dialog" class="modal-action">
        <button class="btn btn-sm">Cancel</button>
        <button
          type="button"
          class="btn btn-sm btn-soft btn-error"
          onclick={confirmDelete}>Delete</button
        >
      </form>
    </div>
    <form method="dialog" class="modal-backdrop">
      <button aria-label="Close Dialog">close</button>
    </form>
  </dialog>
</div>
