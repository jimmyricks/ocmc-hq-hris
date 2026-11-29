<script lang="ts">
  import { onDestroy, onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { getToken } from "$lib/auth";
  import { Input } from "$lib/components/ui/input/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import { workspaceApi } from "$lib/workspaces/api";
  import type { DirectoryUser } from "$lib/workspaces/types";
  import { useAppState } from "$lib/app-state.svelte.js";
  import Pagination from "$lib/components/pagination.svelte";
  import DataTable from "$lib/components/data-table.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";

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
  ];

  async function load(targetPage = page) {
    loading = true;
    errorMessage = "";
    try {
      const result = await workspaceApi.getHRDirectory(
        targetPage,
        pageSize,
        appliedSearch,
      );
      if (!result.users.length && result.total > 0 && targetPage > 1) {
        return load(Math.ceil(result.total / pageSize));
      }
      users = result.users;
      total = result.total;
      page = result.page ?? targetPage;
      appState.rememberTablePage("hr-directory", page);
    } catch (error) {
      errorMessage =
        error instanceof Error
          ? error.message
          : "The directory could not load.";
    } finally {
      loading = false;
    }
  }

  function setPage(targetPage: number) {
    page = targetPage;
    appState.rememberTablePage("hr-directory", targetPage);
    void load(targetPage);
  }

  function queueDirectorySearch(value: string) {
    search = value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      appliedSearch = search.trim();
      page = 1;
      appState.rememberTablePage("hr-directory", 1);
      void load(1);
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
    <header class="flex flex-col">
      <h1 class="text-2xl font-bold tracking-tight">User Directory</h1>
      <p class="mt-1 max-w-2xl text-sm text-base-content/60">
        Search employee contact details.
      </p>
    </header>

    <DataTableToolbar
      label="Filter User Directory"
      searchLabel="Search User Directory"
      placeholder="Search name, username, or email..."
      value={search}
      onsearch={queueDirectorySearch}
    />

    {#if errorMessage}
      <p
        class="rounded-lg border border-error/20 bg-error/5 px-4 py-3 text-sm text-error"
        role="alert"
      >
        {errorMessage}
      </p>
    {/if}

    <section class="flex flex-col gap-3">
      {#if loading}
        <div class="flex min-h-48 items-center justify-center rounded-box border border-base-300 bg-base-100">
          <Spinner class="size-7" />
        </div>
      {:else}
        <DataTable
          data={users}
          {columns}
          caption="Employee Directory"
          emptyText="No directory matches"
          emptyDescription="Try another search term or clear the filter."
        />
      {/if}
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
    </section>
  </div>
{/if}
