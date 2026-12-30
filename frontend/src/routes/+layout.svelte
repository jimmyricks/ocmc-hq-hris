<script lang="ts">
  import { onMount } from "svelte";
  import { page } from "$app/state";
  import { goto } from "$app/navigation";
  import { browser } from "$app/environment";
  import favicon from "$lib/assets/favicon.svg";
  import "../app.css";
  import { getToken, hasSessionHint } from "$lib/auth";
  import { QueryClient, QueryClientProvider } from "@tanstack/svelte-query";
  import { createAppState } from "$lib/app-state.svelte.js";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import type { Project, User } from "$lib/task-manager/types.js";
  import AppHeader from "$lib/components/app-header.svelte";
  import ProjectFormModal from "$lib/components/project-form-modal.svelte";
  import { Toaster } from "$lib/components/ui/sonner/index.js";
  import WorkspaceLoadingScreen from "$lib/components/workspace-loading-screen.svelte";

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
  const workspaceContext = $derived(appState.workspaceContext);
  const activeWorkspace = $derived(
    workspaceContext?.workspaces.find(
      (workspace) => workspace.id === workspaceContext.active_workspace_id,
    ) ?? null,
  );
  const workspaceLabel = $derived(
    activeWorkspace?.name ??
      (workspaceContext && workspaceContext.workspaces.length > 1
        ? `${workspaceContext.workspaces.length} workspaces`
        : "Operations"),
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
    <div class="flex min-h-dvh flex-col text-foreground">
      <div class="app-background" aria-hidden="true"></div>
      <a
        href="#main-content"
        class="absolute top-3 left-3 z-50 -translate-y-20 rounded-md bg-primary px-4 py-2 text-primary-foreground transition-transform focus:translate-y-0 focus:outline-2 focus:outline-offset-2 focus:outline-ring"
      >
        Skip to content
      </a>
      {#if user}
        <AppHeader
          {workspaceLabel}
          user={{
            name: user.full_name,
            email: user.email,
            avatar: user.avatar_url ?? undefined,
          }}
          roles={user.roles ?? []}
          isSuperuser={user.is_superuser}
          isSystemAdmin={Boolean(
            workspaceContext?.capabilities?.is_system_admin,
          )}
        />
      {/if}
      <main
        id="main-content"
        class="flex min-w-0 flex-1 flex-col p-[var(--page-pad)]"
      >
        {@render children()}
      </main>
      <ProjectFormModal
        bind:open={createProjectOpen}
        users={projectUsers}
        onSaved={handleProjectSaved}
      />
    </div>
  {/if}

  <Toaster />
</QueryClientProvider>

<style>
  .app-background {
    --in-oklab: ;
    position: fixed;
    inset: 0;
    z-index: -1;
    pointer-events: none;
    background:
      radial-gradient(
        circle at 8% 0%,
        color-mix(in oklab, var(--info) 20%, transparent),
        transparent 30rem
      ),
      radial-gradient(
        circle at 94% 12%,
        color-mix(in oklab, var(--success) 18%, transparent),
        transparent 28rem
      ),
      radial-gradient(
        circle at 55% 100%,
        color-mix(in oklab, var(--warning) 12%, transparent),
        transparent 30rem
      ),
      linear-gradient(
        135deg var(--in-oklab),
        color-mix(in oklab, var(--info) 10%, var(--background)),
        color-mix(in oklab, var(--success) 7%, var(--background))
      );
  }

  @supports (background: linear-gradient(in oklab, white, black)) {
    .app-background {
      --in-oklab: in oklab;
    }
  }
</style>
