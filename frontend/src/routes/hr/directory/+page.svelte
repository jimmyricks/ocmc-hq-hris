<script lang="ts">
  import { onDestroy, onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { workspaceApi } from "$lib/workspaces/api";
  import type { DirectoryUser } from "$lib/workspaces/types";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";

  import UsersIcon from "@lucide/svelte/icons/users";

  const appState = useAppState();
  let users = $state<DirectoryUser[]>([]);
  let loading = $state(true);
  let allowed = $state(false);
  let search = $state("");
  let appliedSearch = $state("");
  let page = $state(appState.tablePage("hr-directory"));
  let pageSize = $state(25);
  let total = $state(0);
  let errorMessage = $state("");
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let requestId = 0;
  const columns = [
    {
      id: "name",
      label: "Name",
      value: (user: DirectoryUser) => user.full_name,
      sortable: false,
    },
    {
      id: "username",
      label: "Username",
      value: (user: DirectoryUser) => user.username,
      sortable: false,
    },
    {
      id: "email",
      label: "Email",
      value: (user: DirectoryUser) => user.email,
      sortable: false,
    },
    {
      id: "status",
      label: "Status",
      value: (user: DirectoryUser) => (user.is_active ? "Active" : "Inactive"),
      badgeClass: (user: DirectoryUser) =>
        user.is_active
          ? "badge-soft badge-success"
          : "badge-soft badge-secondary",
      sortable: false,
    },
  ];

  async function load(targetPage = page, targetSearch = appliedSearch) {
    const currentRequest = ++requestId;
    const currentPageSize = pageSize;
    loading = true;
    errorMessage = "";
    try {
      const result = await workspaceApi.getHRDirectory(
        targetPage,
        currentPageSize,
        targetSearch,
      );
      if (currentRequest !== requestId) return;
      const lastPage = Math.max(1, Math.ceil(result.total / currentPageSize));
      if (targetPage > lastPage) {
        total = result.total;
        page = lastPage;
        return await load(lastPage, targetSearch);
      }
      users = result.users;
      total = result.total;
      page = result.page ?? targetPage;
      appState.rememberTablePage("hr-directory", page);
    } catch (error) {
      if (currentRequest !== requestId) return;
      users = [];
      errorMessage =
        error instanceof Error
          ? error.message
          : "The directory could not load.";
    } finally {
      if (currentRequest === requestId) loading = false;
    }
  }

  function setPage(targetPage: number) {
    clearTimeout(searchTimer);
    appliedSearch = search.trim();
    page = targetPage;
    appState.rememberTablePage("hr-directory", targetPage);
    void load(targetPage, appliedSearch);
  }

  function queueDirectorySearch(value: string) {
    search = value;
    requestId += 1;
    loading = true;
    users = [];
    total = 0;
    errorMessage = "";
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      appliedSearch = search.trim();
      page = 1;
      appState.rememberTablePage("hr-directory", 1);
      void load(1, appliedSearch);
    }, 250);
  }

  onMount(async () => {
    if (!getToken()) {
      await goto("/login");
      return;
    }
    try {
      const boot = await appState.ensureBoot();
      allowed = Boolean(
        boot?.workspace_context?.capabilities?.can_view_hr_directory,
      );
      if (!allowed) {
        await goto("/dashboard");
        return;
      }
      await load(page);
    } catch {
      await goto("/dashboard");
    }
  });

  onDestroy(() => clearTimeout(searchTimer));
</script>

<svelte:head>
  <title>User Directory · OCMC HQ</title>
  <meta
    name="description"
    content="Read-only global directory for HR and system administrators."
  />
</svelte:head>

{#if allowed}
  <div class="flex flex-col gap-6">
    <header class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">User Directory</h1>
        <p class="mt-1 max-w-2xl text-base-content/70">
          Find active employees by name, username, or email.
        </p>
      </div>
    </header>

    <div class="flex items-center gap-3 rounded-box border border-base-300 bg-base-100 px-4 py-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
        <UsersIcon class="size-5" aria-hidden="true" />
      </span>
      <div>
        <p class="text-sm text-base-content/70">
          {appliedSearch ? "Matching people" : "Active people"}
        </p>
        <p class="text-xl font-semibold tabular-nums">{loading ? "—" : total}</p>
      </div>
    </div>

    <DataTableToolbar
      label="Filter User Directory"
      searchLabel="Search User Directory"
      placeholder="Search name, username, or email..."
      value={search}
      onsearch={queueDirectorySearch}
    />

    {#if errorMessage}
      <div class="flex flex-col items-start gap-3 rounded-box border border-error/30 bg-error/5 p-5" role="alert">
        <p class="text-error">{errorMessage}</p>
        <button type="button" class="btn btn-outline btn-sm" onclick={() => void load()}>
          Try again
        </button>
      </div>
    {/if}

    <section aria-label="Employee Directory" aria-busy={loading} class="flex flex-col gap-3">
      {#if loading && users.length === 0}
        <div class="space-y-3">
          {#each [1, 2, 3, 4] as item (item)}
            <Skeleton class="h-12 w-full rounded-box" />
          {/each}
        </div>
      {:else if errorMessage}
        <p class="rounded-box border border-base-300 bg-base-100 px-5 py-8 text-center text-base-content/70">
          Directory results are unavailable until the request succeeds.
        </p>
      {:else}
        <DataTable
          data={users}
          {columns}
          caption="Employee Directory"
          emptyText={appliedSearch ? "No matching people" : "No directory records"}
          emptyDescription="Try another search term or clear the filter."
        />
      {/if}
      {#if !errorMessage && total > 0}
        <Pagination
          size="sm"
          hideSummaryOnMobile
          {page}
          {pageSize}
          {total}
          {loading}
          pageSizeOptions={[10, 25, 50, 100]}
          onchange={setPage}
          onpagesizechange={(size) => {
            pageSize = size;
            setPage(1);
          }}
        />
      {/if}
    </section>
  </div>
{:else}
  <div class="space-y-3" aria-busy="true">
    <Skeleton class="h-10 w-64" />
    <Skeleton class="h-12 w-full rounded-box" />
    <Skeleton class="h-56 w-full rounded-box" />
  </div>
{/if}
