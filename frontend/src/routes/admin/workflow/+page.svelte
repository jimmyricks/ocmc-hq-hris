<script lang="ts">
  import { Button } from "$lib/components/ui/button/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { onDestroy, onMount } from "svelte";
  import { apiJSON, toPaginatedResult } from "$lib/api/index.js";
  import { toast } from "svelte-sonner";
  import { useAppState } from "$lib/app-state.svelte.js";
  import DataTable from "$lib/components/data-table.svelte";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTableFilter from "$lib/components/data-table-filter.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";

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
  let deleteOpen = $state(false);
  const UiAlert = $derived(dialogParts(true));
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
      badgeVariant: (workflow: Workflow) =>
        workflow.is_default ? "success" : undefined,
      sortable: false,
    },
    {
      id: "status",
      label: "Status",
      value: (workflow: Workflow) =>
        workflow.is_active ? "Active" : "Inactive",
      badgeVariant: (workflow: Workflow) =>
        workflow.is_active ? "success" : "muted",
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
    deleteOpen = true;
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
      deleteOpen = false;
    }
  }

  onMount(() => {
    void loadWorkflows(workflowsPage);
  });

  onDestroy(() => clearTimeout(searchTimer));
</script>

  <div class="page-canvas" data-layout-label="Workflows canvas">
  <div class="page-canvas-scroll scroll-fade no-scrollbar">
<div class="flex flex-col gap-6">
  <PageHeader title="Workflows" subtitle="Set workflow rules by entity.">
    <Button variant="default" size="sm" href="/admin/workflow/new">New Workflow</Button>
  </PageHeader>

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
        <Spinner class="size-8" />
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
        emptyCtaLabel={search || statusFilters.length ? undefined : "New Workflow"}
        emptyCtaHref={search || statusFilters.length ? undefined : "/workflow/new"}
      >
        {#snippet rowActions(workflow: Workflow)}
          {#if !workflow.is_default}
            <Button variant="ghost" size="sm"
              type="button"
              aria-label={`Set Default for ${workflow.name}`}
              onclick={() => makeDefault(workflow.id)}
            >
              Set Default
            </Button>
          {/if}
          <Button variant="ghost" size="sm"
            href={`/admin/workflow/${workflow.id}`}
            aria-label={`Edit ${workflow.name}`}
          >
            Edit
          </Button>
          <Button variant="ghost" size="sm"
            type="button"
            aria-label={`Delete ${workflow.name}`}
            onclick={() => openDeleteDialog(workflow.id)}
          >
            Delete
          </Button>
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

  <ResponsiveDialog bind:open={deleteOpen} alert>
    {#snippet body()}
      <UiAlert.Header>
        <UiAlert.Title>Delete Workflow</UiAlert.Title>
        <UiAlert.Description class="max-[49.999rem]:hidden">
          Are you sure you want to delete this workflow? This action cannot be
          undone.
        </UiAlert.Description>
      </UiAlert.Header>
    {/snippet}

    {#snippet footer()}
      <UiAlert.Footer>
        <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" onclick={() => (deleteOpen = false)}>Cancel</Button>
        <Button variant="destructive" type="button" class="max-[49.999rem]:order-first max-[49.999rem]:w-full" onclick={confirmDelete}>Delete</Button>
      </UiAlert.Footer>
    {/snippet}
  </ResponsiveDialog>
</div>
  </div>
</div>
