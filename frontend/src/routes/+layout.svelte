<script lang="ts">
  import { blur, fade } from "svelte/transition";
  import { onMount } from "svelte";
  import { page } from "$app/state";
  import { goto } from "$app/navigation";
  import { browser } from "$app/environment";
  import favicon from "$lib/assets/favicon.svg";
  import "../app.css";
  import { getToken, hasSessionHint } from "$lib/auth";
  import { QueryClient, QueryClientProvider } from "@tanstack/svelte-query";
  import { createAppState } from "$lib/app-state.svelte.js";
  import { theme, toggleTheme } from "$lib/theme";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { payrollApi } from "$lib/payroll/api.js";
  import { workflowApi } from "$lib/workflow/api";
  import type { Project, User } from "$lib/task-manager/types.js";
  import AppSidebar from "$lib/components/app-sidebar.svelte";
  import ProjectFormModal from "$lib/components/project-form-modal.svelte";
  import Breadcrumbs from "$lib/components/breadcrumbs.svelte";
  import Toaster from "$lib/components/toaster.svelte";
  import WorkspaceLoadingScreen from "$lib/components/workspace-loading-screen.svelte";
  import * as Select from "$lib/components/ui/select/index.js";
  import MenuIcon from "@lucide/svelte/icons/menu";
  import PanelLeftCloseIcon from "@lucide/svelte/icons/panel-left-close";
  import PanelLeftOpenIcon from "@lucide/svelte/icons/panel-left-open";
  import MoonIcon from "@lucide/svelte/icons/moon";
  import SunIcon from "@lucide/svelte/icons/sun";

  let { children } = $props();
  const appState = createAppState();
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: 1,
        refetchOnWindowFocus: false,
        staleTime: 5 * 60_000,
      },
    },
  });
  onMount(() => {
    const clearQueries = () => queryClient.clear();
    const invalidateQueries = (event: Event) => {
      const queryKey = (event as CustomEvent<readonly unknown[]>).detail;
      if (Array.isArray(queryKey)) {
        void queryClient.invalidateQueries({ queryKey: [...queryKey] });
      }
    };
    window.addEventListener("oc:clear-query-cache", clearQueries);
    window.addEventListener("oc:invalidate-query", invalidateQueries);
    return () => {
      window.removeEventListener("oc:clear-query-cache", clearQueries);
      window.removeEventListener("oc:invalidate-query", invalidateQueries);
    };
  });
  let isPublic = $derived(["/login", "/register", "/verify-email"].includes(page.url.pathname));
  let navOpen = $state(false);
  let desktopSidebarCollapsed = $state(false);
  let createProjectOpen = $state(false);
  let projectUsers = $state<User[]>([]);
  let projectUsersRequested = false;
  let afterProjectSaved: ((project: Project) => void) | null = null;

  const workspaceContext = $derived(appState.workspaceContext);
  let switchingWorkspace = $state(false);
  const user = $derived(appState.user);
  const isSystemAdmin = $derived(
    workspaceContext?.capabilities?.is_system_admin ??
      Boolean(
        user?.is_superuser ||
          user?.roles?.some((role) =>
            ["administrator"].includes(role),
          ),
      ),
  );
  const canSwitchWorkspace = $derived(
    isSystemAdmin ||
      (!workspaceContext?.is_global &&
        (workspaceContext?.workspaces.length ?? 0) > 1),
  );
  const activeWorkspaceLabel = $derived(
    workspaceContext?.workspaces.find(
      (workspace) => workspace.id === workspaceContext?.active_workspace_id,
    )?.name ??
      (isSystemAdmin
        ? "All companies"
        : workspaceContext?.capabilities?.can_manage_payroll
          ? "HR workspace"
          : "Workspace"),
  );

  function requestProjectCreate(onSaved: (project: Project) => void) {
    afterProjectSaved = onSaved;
    createProjectOpen = true;
    if (projectUsersRequested) return;
    projectUsersRequested = true;
    refCache
      .getUsers()
      .then((rows) => (projectUsers = rows))
      .catch(() => {});
  }

  function handleProjectSaved(project: Project) {
    const onSaved = afterProjectSaved;
    afterProjectSaved = null;
    onSaved?.(project);
  }

  $effect(() => {
    if (!createProjectOpen) afterProjectSaved = null;
  });

  $effect(() => {
    if (!browser || isPublic) return;
    if (!getToken() && !hasSessionHint()) {
      void goto("/login");
      return;
    }
    if (appState.boot) return;
    void appState.ensureBoot();
  });

  $effect(() => {
    if (!browser || isPublic || !appState.bootReady) return;
    const currentUser = appState.user;
    if (
      currentUser &&
      !currentUser.is_superuser &&
      currentUser.roles.length === 0 &&
      page.url.pathname !== "/awaiting-access"
    ) {
      window.location.replace("/awaiting-access");
    }
  });

  async function handleWorkspaceChange(value: string) {
    if (!value || switchingWorkspace) return;
    const workspaceId = value === "all" ? null : value;
    switchingWorkspace = true;
    try {
      await appState.selectWorkspace(workspaceId);
      window.location.reload();
    } catch (error) {
      console.error("Failed to switch workspace:", error);
    } finally {
      switchingWorkspace = false;
    }
  }

  const LABEL_OVERRIDES: Record<string, string> = {
    assistant: "AI Chatbot",
    utils: "Tools",
    "task-types": "Task Types",
    "task-type": "Task Types",
    "oc-audit-log": "Audit Logs",
    "task-assignment": "Task Assignments",
    "task-submission": "Task Submissions",
    "task-approval": "Task Approvals",
  };

  let crumbNames = $state<Record<string, string>>({});

  $effect(() => {
    const parts = page.url.pathname.split("/").filter(Boolean);
    const names: Record<string, string> = {};
    const jobs: Promise<void>[] = [];
    const collect = (
      href: string,
      promise: Promise<string | null | undefined>,
    ) => {
      jobs.push(
        promise
          .then((label) => {
            if (label) names[href] = label;
          })
          .catch(() => {}),
      );
    };

    if (parts[0] === "project" && parts[1]) {
      const id = parts[1];
      if (id === "all") {
        names["/project/all"] = "All Tasks";
      } else {
        collect(
          `/project/${id}`,
          refCache
            .getProjects()
            .then((projects) => projects.find((p) => p.id === id)?.name),
        );
      }
    }

    if (parts[0] === "payroll" && parts[1]) {
      const periodId = parts[1];
      collect(
        `/payroll/${periodId}`,
        payrollApi.getPeriod(periodId).then((period) => period.label),
      );
      if (parts[2]) {
        const runId = parts[2];
        collect(
          `/payroll/${periodId}/${runId}`,
          payrollApi.getRun(runId).then((detail) => detail.employee.full_name),
        );
      }
    }

    if (parts[0] === "workflow" && parts[1]) {
      const id = parts[1];
      if (id === "new") {
        names["/workflow/new"] = "New Workflow";
      } else {
        collect(
          `/workflow/${id}`,
          workflowApi.get(id).then((workflow) => workflow.name),
        );
      }
    }

    let cancelled = false;
    void Promise.all(jobs).then(() => {
      if (!cancelled) crumbNames = { ...names };
    });
    return () => {
      cancelled = true;
    };
  });

  function formatSegment(segment: string) {
    return (
      LABEL_OVERRIDES[segment] ||
      segment
        .replace(/-/g, " ")
        .replace(/_/g, " ")
        .replace(/\b\w/g, (c) => c.toUpperCase())
    );
  }

  function fallbackLabel(parts: string[], i: number, segment: string) {
    if (parts[i - 1] === "project")
      return segment === "all" ? "All Tasks" : "Project";
    if (parts[0] === "payroll") return i === 1 ? "Period" : "Entry";
    if (parts[0] === "workflow")
      return segment === "new" ? "New Workflow" : "Workflow";
    return segment;
  }

  function buildCrumbs(
    pathname: string,
    routeId: string | null,
    names: Record<string, string>,
  ) {
    const parts = pathname.split("/").filter(Boolean);
    const routeParts = (routeId || "").split("/").filter(Boolean);
    const out: { label: string; href: string }[] = [];
    let href = "";
    for (let i = 0; i < parts.length; i++) {
      const segment = parts[i];
      href += `/${segment}`;
      const match = (routeParts[i] || "").match(/^\[(\w+)\]$/);
      const label = match ? (names[href] ?? fallbackLabel(parts, i, segment)) : formatSegment(segment);
      out.push({ label, href });
    }
    return out.length ? out : [{ label: "Home", href: "/dashboard" }];
  }

  const crumbs = $derived(
    buildCrumbs(page.url.pathname, page.route?.id ?? null, crumbNames),
  );
</script>

<svelte:head>
  <title>OCMC HQ</title>
  <link rel="icon" type="image/png" href={favicon} />
  <link rel="apple-touch-icon" href={favicon} />
</svelte:head>

<QueryClientProvider client={queryClient}>
  {#if isPublic}
    <div class="min-h-dvh bg-base-200 text-base-content">
      {@render children()}
    </div>
  {:else if !browser || !appState.bootReady || !getToken()}
    <WorkspaceLoadingScreen
      message={appState.bootError || "Loading your workspace..."}
    />
  {:else}
    <div class="drawer min-h-dvh lg:drawer-open">
    <input
      id="app-nav-drawer"
      type="checkbox"
      class="drawer-toggle"
      bind:checked={navOpen}
    />
    <div class="drawer-content min-h-dvh">
      <header
        class="sticky top-0 z-20 flex min-h-16 items-center gap-3 border-b border-base-300 bg-base-100/90 px-4 backdrop-blur sm:px-6"
      >
        <button type="button"
          class="btn btn-ghost btn-sm btn-square drawer-button lg:hidden"
          aria-label={navOpen ? "Close navigation" : "Open navigation"}
          aria-controls="app-sidebar"
          aria-expanded={navOpen}
          onclick={() => (navOpen = !navOpen)}
        >
          <MenuIcon size={16} aria-hidden="true" />
        </button>
        <button type="button"
          class="btn btn-ghost btn-sm btn-square hidden lg:inline-flex"
          aria-label={desktopSidebarCollapsed ? "Show sidebar" : "Hide sidebar"}
          aria-controls="app-sidebar"
          aria-expanded={!desktopSidebarCollapsed}
          onclick={() => (desktopSidebarCollapsed = !desktopSidebarCollapsed)}
        >
          {#if desktopSidebarCollapsed}
            <PanelLeftOpenIcon size={16} aria-hidden="true" />
          {:else}
            <PanelLeftCloseIcon size={16} aria-hidden="true" />
          {/if}
        </button>
        <Breadcrumbs items={crumbs} class="text-sm" />
        <div class="ml-auto flex items-center gap-2">
          <div class="hidden items-center gap-2 sm:flex">
            {#if canSwitchWorkspace}
              <Select.Root
                type="single"
                value={workspaceContext?.active_workspace_id ??
                  (workspaceContext?.is_global ? "all" : "")}
                onValueChange={handleWorkspaceChange}
                disabled={switchingWorkspace || !workspaceContext}
                class="w-64"
              >
                <Select.Trigger
                  size="sm"
                  class="w-full font-medium"
                  aria-label="Select Company Workspace"
                >
                  {workspaceContext?.active_workspace_id
                    ? (workspaceContext.workspaces.find(
                        (workspace) =>
                          workspace.id ===
                          workspaceContext?.active_workspace_id,
                      )?.name ?? "Select workspace")
                    : workspaceContext?.is_global
                      ? "All companies"
                      : "Select workspace"}
                </Select.Trigger>
                <Select.Content>
                  {#if isSystemAdmin}
                    <Select.Item value="all" label="All Companies">
                      All Companies
                    </Select.Item>
                  {/if}
                  {#each workspaceContext?.workspaces ?? [] as workspace (workspace.id)}
                    <Select.Item value={workspace.id} label={workspace.name}>
                      {workspace.name}
                    </Select.Item>
                  {/each}
                </Select.Content>
              </Select.Root>
            {:else}
              <span
                class="flex items-center gap-2 text-sm font-medium tracking-normal text-base-content/60"
              >
                <span class="size-2 rounded-full bg-success" aria-hidden="true"
                ></span>
                {activeWorkspaceLabel}
              </span>
            {/if}
          </div>
          <button type="button"
            aria-label={$theme === "hq-dark"
              ? "Switch to light theme"
              : "Switch to dark theme"}
            aria-pressed={$theme === "hq-dark"}
            title={$theme === "hq-dark"
              ? "Switch to light theme"
              : "Switch to dark theme"}
            onclick={toggleTheme}
          class="btn btn-ghost btn-sm btn-square">
            {#if $theme === "hq-dark"}
              <span
                class="inline-flex"
                in:fade={{ duration: 140 }}
                out:blur={{ amount: 4, duration: 140 }}
              >
                <SunIcon size={16} strokeWidth={1.75} aria-hidden="true" />
              </span>
            {:else}
              <span
                class="inline-flex"
                in:fade={{ duration: 140 }}
                out:blur={{ amount: 4, duration: 140 }}
              >
                <MoonIcon size={16} strokeWidth={1.75} aria-hidden="true" />
              </span>
            {/if}
          </button>
        </div>
      </header>
      <main class="w-full min-w-0 px-4 py-5 sm:px-6 sm:py-6">
        {@render children()}
      </main>
    </div>
    <div
      class={desktopSidebarCollapsed
        ? "drawer-side z-40 lg:hidden"
        : "drawer-side z-40"}
    >
      <label
        for="app-nav-drawer"
        aria-label="Close Navigation"
        class="drawer-overlay"
      ></label>
      <AppSidebar
        onClose={() => (navOpen = false)}
        onCreateProject={requestProjectCreate}
      />
    </div>
    </div>
    <ProjectFormModal
      bind:open={createProjectOpen}
      users={projectUsers}
      onSaved={handleProjectSaved}
    />
  {/if}

  <Toaster />
</QueryClientProvider>
