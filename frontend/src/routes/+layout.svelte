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
  import { Toaster } from "$lib/components/ui/sonner/index.js";
  import WorkspaceLoadingScreen from "$lib/components/workspace-loading-screen.svelte";
  import NotificationBell from "$lib/components/notification-bell.svelte";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Separator } from "$lib/components/ui/separator/index.js";
  import * as Sidebar from "$lib/components/ui/sidebar/index.js";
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
  let isPublic = $derived(["/login", "/register"].includes(page.url.pathname));
  let isErrorPage = $derived(page.error != null);
  let createProjectOpen = $state(false);
  let projectUsers = $state<User[]>([]);
  let projectUsersRequested = false;
  let afterProjectSaved: ((project: Project) => void) | null = null;

  const user = $derived(appState.user);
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

  const LABEL_OVERRIDES: Record<string, string> = {
    assistant: "AI Chatbot",
    utils: "Tools",
    "task-types": "Task Types",
    workspaces: "Departments",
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
    <div class="min-h-dvh bg-muted text-foreground">
      {@render children()}
    </div>
  {:else if isErrorPage}
    <div class="min-h-dvh bg-muted text-foreground">
      {@render children()}
    </div>
  {:else if !browser || !appState.bootReady || !getToken()}
    <WorkspaceLoadingScreen
      message={appState.bootError || "Loading OC HQ..."}
      progress={appState.prefetchProgress}
    />
  {:else}
    <Sidebar.Provider>
      <AppSidebar onCreateProject={requestProjectCreate} />
      <Sidebar.Inset>
        <header
          class="sticky top-0 z-10 flex h-16 shrink-0 items-center gap-2 border-b bg-background px-4"
        >
          <Sidebar.Trigger class="-ms-1" />
          <Separator
            orientation="vertical"
            class="me-2 data-vertical:h-4 data-vertical:self-auto"
          />
          <Breadcrumbs items={crumbs} class="min-w-0 text-sm" />
          <div class="ms-auto flex items-center gap-2">
            {#if user}
              <NotificationBell />
            {/if}
            <Button
              type="button"
              variant="ghost"
              size="icon-sm"
              aria-label={$theme === "dark"
                ? "Switch to light theme"
                : "Switch to dark theme"}
              aria-pressed={$theme === "dark"}
              title={$theme === "dark"
                ? "Switch to light theme"
                : "Switch to dark theme"}
              onclick={toggleTheme}
            >
              {#if $theme === "dark"}
                <span
                  class="inline-flex"
                  in:fade={{ duration: 140 }}
                  out:blur={{ amount: 4, duration: 140 }}
                >
                  <SunIcon strokeWidth={1.75} aria-hidden="true" />
                </span>
              {:else}
                <span
                  class="inline-flex"
                  in:fade={{ duration: 140 }}
                  out:blur={{ amount: 4, duration: 140 }}
                >
                  <MoonIcon strokeWidth={1.75} aria-hidden="true" />
                </span>
              {/if}
            </Button>
          </div>
        </header>
        <div class="flex flex-1 flex-col px-4 py-5 sm:px-6 sm:py-6">
          {@render children()}
        </div>
      </Sidebar.Inset>
      <ProjectFormModal
        bind:open={createProjectOpen}
        users={projectUsers}
        onSaved={handleProjectSaved}
      />
    </Sidebar.Provider>
  {/if}

  <Toaster />
</QueryClientProvider>
