<script lang="ts">
  import { goto } from "$app/navigation";
  import { page } from "$app/state";
  import { onMount } from "svelte";
  import logo from "$lib/assets/OCMClogo.png";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import type { Project } from "$lib/task-manager/types.js";
  import NavUser from "./nav-user.svelte";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";

  import LayoutDashboardIcon from "@lucide/svelte/icons/layout-dashboard";
  import CalendarDaysIcon from "@lucide/svelte/icons/calendar-days";
  import BanknoteIcon from "@lucide/svelte/icons/banknote";
  import ListChecksIcon from "@lucide/svelte/icons/list-checks";
  import ClipboardListIcon from "@lucide/svelte/icons/clipboard-list";
  import ClipboardCheckIcon from "@lucide/svelte/icons/clipboard-check";
  import BoxesIcon from "@lucide/svelte/icons/boxes";
  import PackageIcon from "@lucide/svelte/icons/package";
  import Settings2Icon from "@lucide/svelte/icons/settings-2";
  import WrenchIcon from "@lucide/svelte/icons/wrench";
  import XIcon from "@lucide/svelte/icons/x";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import LayersIcon from "@lucide/svelte/icons/layers";
  import SparklesIcon from "@lucide/svelte/icons/sparkles";

  let {
    onClose,
    onCreateProject,
  }: {
    onClose?: () => void;
    onCreateProject?: (onSaved: (project: Project) => void) => void;
  } = $props();

  let projects = $state<Project[]>([]);
  let projectsLoading = $state(true);

  const workspaceItems = [
    { title: "Overview", url: "/dashboard", icon: LayoutDashboardIcon },
    { title: "Planner", url: "/planner", icon: CalendarDaysIcon },
  ];
  const inventoryItems = [
    { title: "Items", url: "/inventory?view=items", icon: PackageIcon },
    { title: "Inventory", url: "/inventory?view=inventory", icon: BoxesIcon },
    {
      title: "Purchase Requests",
      url: "/inventory?view=requests",
      icon: ClipboardCheckIcon,
    },
  ];
  const payrollItems = [
    { title: "Payroll", url: "/payroll", icon: BanknoteIcon },
    { title: "Task Rates", url: "/payroll/tasks-rates", icon: ListChecksIcon },
  ];
  const peopleItems = [
    { title: "User Directory", url: "/hr/directory", icon: ClipboardListIcon },
  ];
  const attendanceReviewItem = {
    title: "Attendance Review",
    url: "/hr/attendance",
    icon: ClipboardCheckIcon,
  };
  const toolsItem = { title: "Tools", url: "/utils", icon: WrenchIcon };
  const assistantItem = { title: "AI Chatbot", url: "/assistant", icon: SparklesIcon };

  const adminItems = [
    { title: "Workspaces", url: "/admin/workspaces", icon: Settings2Icon },
    { title: "Audit & Ledger", url: "/audit", icon: ClipboardListIcon },
    { title: "Admin", url: "/admin", icon: Settings2Icon },
    { title: "Permissions", url: "/admin/permissions", icon: Settings2Icon },
    { title: "Workflows", url: "/workflow", icon: Settings2Icon },
  ];

  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  const user = $derived(appState.user);
  const canManageProjects = $derived(workspaceContext?.can_manage ?? false);
  const isSystemAdmin = $derived(
    workspaceContext?.capabilities?.is_system_admin ??
      Boolean(
        user?.is_superuser ||
          user?.roles?.some((role) =>
            ["Administrator", "SystemManager"].includes(role),
          ),
      ),
  );
  const canManagePayroll = $derived(
    Boolean(workspaceContext?.capabilities?.can_manage_payroll),
  );
  const canViewHRDirectory = $derived(
    Boolean(workspaceContext?.capabilities?.can_view_hr_directory),
  );
  const canViewPayroll = $derived(canManagePayroll || isSystemAdmin);
  const canViewAttendanceReview = $derived(canViewHRDirectory || isSystemAdmin);
  const canViewInventory = $derived(
    isSystemAdmin ||
      Boolean(
        workspaceContext?.workspaces.some((workspace) => workspace.can_manage),
      ),
  );
  const visiblePeopleItems = $derived(canViewHRDirectory ? peopleItems : []);
  const visibleAdminItems = $derived(isSystemAdmin ? adminItems : []);
  const visibleWorkspaceItems = workspaceItems;
  const activeWorkspaceLabel = $derived(
    workspaceContext?.workspaces.find(
      (workspace) => workspace.id === workspaceContext?.active_workspace_id,
    )?.name ??
      (isSystemAdmin
        ? "All companies"
        : canManagePayroll
          ? "HR workspace"
          : "Workspace"),
  );

  function isActive(url: string) {
    if (url.startsWith("/inventory?")) {
      const view = new URLSearchParams(url.split("?")[1] ?? "").get("view");
      return (
        page.url.pathname === "/inventory" &&
        (page.url.searchParams.get("view") ?? "items") === view
      );
    }
    if (url === "/inventory") return page.url.pathname === url;
    if (url === "/attendance" || url === "/hr/attendance")
      return page.url.pathname === url;
    if (url === "/payroll/invoices")
      return page.url.pathname === "/payroll/invoices";
    if (url === "/payroll/tasks-rates") return page.url.pathname === url;
    if (url === "/payroll")
      return (
        page.url.pathname === "/payroll" ||
        (page.url.pathname.startsWith("/payroll/") &&
          !page.url.pathname.startsWith("/payroll/tasks-rates") &&
          !page.url.pathname.startsWith("/payroll/invoices"))
      );
    if (url === "/workflow") {
      return (
        page.url.pathname === url || page.url.pathname.startsWith("/workflow/")
      );
    }
    if (url === "/utils") {
      return (
        page.url.pathname === url || page.url.pathname.startsWith("/utils/")
      );
    }
    return page.url.pathname === url;
  }

  function closeAfterNavigate() {
    onClose?.();
  }

  onMount(() => {
    void loadProjects();
  });

  async function loadProjects() {
    projectsLoading = true;
    try {
      projects = await refCache.getProjects();
    } catch (error) {
      console.error("Failed to load projects:", error);
      projects = [];
    } finally {
      projectsLoading = false;
    }
  }

  function handleCreateProject() {
    if (!canManageProjects) return;
    onCreateProject?.(onProjectSaved);
  }

  function onProjectSaved(saved: Project) {
    refCache.invalidate("projects");
    const exists = projects.some((project) => project.id === saved.id);
    projects = exists
      ? projects.map((project) => (project.id === saved.id ? saved : project))
      : [...projects, saved];
    if (!exists) goto(`/project/${saved.id}`);
  }
</script>

<aside
  id="app-sidebar"
  class="flex h-dvh w-64 flex-col border-r border-base-300 bg-base-100"
  aria-label="Main Navigation"
>
  <!-- Header -->
  <div class="flex min-h-12 shrink-0 items-center gap-3 px-4 py-2">
    <a
      href="/dashboard"
      class="flex min-w-0 flex-1 items-center gap-2.5 text-base-content no-underline"
      onclick={closeAfterNavigate}
    >
      <span class="grid size-11 shrink-0 place-items-center bg-base-100">
        <img class="size-11 object-contain" src={logo} alt="" />
      </span>
      <span class="grid min-w-0 gap-0.5">
        <strong class="text-sm font-semibold tracking-tight">OCMC HQ</strong>
        <small class="truncate text-xs text-base-content/60"
          >{activeWorkspaceLabel}</small
        >
      </span>
    </a>
    <label
      for="app-nav-drawer"
      class="ml-auto grid size-8 place-items-center rounded-lg border border-base-300 bg-base-100 text-base-content hover:bg-base-200 lg:hidden"
      aria-label="Close Navigation"
    >
      <XIcon size={16} aria-hidden="true" />
    </label>
  </div>

  <!-- Navigation -->
  <nav
    class="min-h-0 flex-1 overflow-y-auto py-4"
    aria-label="Primary Navigation"
  >
    <div class="flex flex-col space-y-4 mx-2">
      <!-- Workspace -->
      {#if visibleWorkspaceItems.length}
        <ul class="menu menu-md w-full gap-0.5 p-0">
          {#each visibleWorkspaceItems as item (item.url)}
            <li>
              <a
                class={{ "menu-active": isActive(item.url) }}
                href={item.url}
                aria-current={isActive(item.url) ? "page" : undefined}
                onclick={closeAfterNavigate}
              >
                <item.icon size={16} aria-hidden="true" />
                {item.title}
              </a>
            </li>
          {/each}
          <ul class="menu menu-md w-full gap-0.5 p-0">
            <li>
              <a
                class={{ "menu-active": isActive(toolsItem.url) }}
                href={toolsItem.url}
                aria-current={isActive(toolsItem.url) ? "page" : undefined}
                onclick={closeAfterNavigate}
              >
                <toolsItem.icon size={16} aria-hidden="true" />
                {toolsItem.title}
              </a>
            </li>
            <li>
              <a
                class={{ "menu-active": isActive(assistantItem.url) }}
                href={assistantItem.url}
                aria-current={isActive(assistantItem.url) ? "page" : undefined}
                onclick={closeAfterNavigate}
              >
                <assistantItem.icon size={16} aria-hidden="true" />
                {assistantItem.title}
              </a>
            </li>
          </ul>
        </ul>
      {/if}

      <!-- Projects -->
      <ul class="menu menu-md w-full gap-0.5 p-0">
        <li class="menu-title flex flex-row items-center justify-between py-0">
          <span class="uppercase text-sm">Projects</span>
          {#if canManageProjects}
            <button type="button"
              aria-label="Add Project"
              onclick={handleCreateProject}
            class="btn btn-ghost btn-sm btn-square">
              <PlusIcon size={14} aria-hidden="true" />
            </button>
          {/if}
        </li>
        <li>
          <a
            class={{ "menu-active": page.url.pathname === "/project/all" }}
            href="/project/all"
            aria-current={page.url.pathname === "/project/all"
              ? "page"
              : undefined}
            onclick={closeAfterNavigate}
          >
            <LayersIcon size={16} aria-hidden="true" />
            All Tasks
          </a>
        </li>
        {#if projectsLoading}
          <li class="menu-disabled">
            <span class="sr-only">Loading Projects</span>
            <span class="grid gap-2" aria-hidden="true">
              <Skeleton class="h-2.5 w-4/5" />
              <Skeleton class="h-2.5 w-3/5" />
            </span>
          </li>
        {:else if projects.length === 0}
          <li class="menu-disabled"><span>No projects yet</span></li>
        {:else}
          {#each projects as project (project.id)}
            <li>
              <a
                class={{
                  "menu-active": page.url.pathname === `/project/${project.id}`,
                }}
                href="/project/{project.id}"
                aria-current={page.url.pathname === `/project/${project.id}`
                  ? "page"
                  : undefined}
                onclick={closeAfterNavigate}
              >
                <span
                  class="size-2 shrink-0 rounded-sm"
                  style:background-color={project.color ||
                    "var(--color-base-content)"}
                  aria-hidden="true"
                ></span>
                <span class="truncate">{project.name}</span>
              </a>
            </li>
          {/each}
        {/if}
      </ul>

      <!-- Inventory -->
      {#if canViewInventory}
        <ul class="menu menu-md w-full gap-0.5 p-0">
          <li
            class="menu-title flex flex-row items-center justify-between py-0"
          >
            <span class="uppercase text-sm">Inventory</span>
          </li>
          {#each inventoryItems as item (item.url)}
            <li class="pr-3">
              <a
                class={{ "menu-active": isActive(item.url) }}
                href={item.url}
                aria-current={isActive(item.url) ? "page" : undefined}
                onclick={closeAfterNavigate}
              >
                <item.icon size={16} aria-hidden="true" />
                {item.title}
              </a>
            </li>
          {/each}
        </ul>
      {/if}

      <!-- HRIS -->
      {#if canViewPayroll || canViewAttendanceReview || visiblePeopleItems.length}
        <ul class="menu menu-md w-full gap-0.5 p-0">
          <li
            class="menu-title flex flex-row items-center justify-between py-0"
          >
            <span class="uppercase text-sm">HRIS</span>
          </li>
          {#if canViewPayroll}
            {#each payrollItems as item (item.url)}
              <li>
                <a
                  class={{ "menu-active": isActive(item.url) }}
                  href={item.url}
                  aria-current={isActive(item.url) ? "page" : undefined}
                  onclick={closeAfterNavigate}
                >
                  <item.icon size={16} aria-hidden="true" />
                  {item.title}
                </a>
              </li>
            {/each}
          {/if}
          {#if canViewAttendanceReview}
            <li>
              <a
                class={{
                  "menu-active": isActive(attendanceReviewItem.url),
                }}
                href={attendanceReviewItem.url}
                aria-current={isActive(attendanceReviewItem.url)
                  ? "page"
                  : undefined}
                onclick={closeAfterNavigate}
              >
                <attendanceReviewItem.icon size={16} aria-hidden="true" />
                {attendanceReviewItem.title}
              </a>
            </li>
          {/if}
          {#each visiblePeopleItems as item (item.url)}
            <li>
              <a
                class={{ "menu-active": isActive(item.url) }}
                href={item.url}
                aria-current={isActive(item.url) ? "page" : undefined}
                onclick={closeAfterNavigate}
              >
                <item.icon size={16} aria-hidden="true" />
                {item.title}
              </a>
            </li>
          {/each}
        </ul>
      {/if}

      <!-- Admin config -->
      {#if visibleAdminItems.length}
        <ul class="menu menu-md w-full gap-0.5 p-0">
          <li
            class="menu-title flex flex-row items-center justify-between py-0"
          >
            <span class="uppercase text-sm">Admin Config</span>
          </li>
          {#each visibleAdminItems as item (item.url)}
            <li>
              <a
                class={{ "menu-active": isActive(item.url) }}
                href={item.url}
                aria-current={isActive(item.url) ? "page" : undefined}
                onclick={closeAfterNavigate}
              >
                <item.icon size={16} aria-hidden="true" />
                {item.title}
              </a>
            </li>
          {/each}
        </ul>
      {/if}
    </div>
  </nav>

  <div class="border-t p-2">
    <NavUser
      user={{
        name: user?.full_name || user?.username || "User",
        email: user?.email ?? "",
      }}
      {onClose}
    />
  </div>
</aside>
