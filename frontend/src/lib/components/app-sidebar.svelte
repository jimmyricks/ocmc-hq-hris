<script lang="ts">
  import { goto } from "$app/navigation";
  import { onMount } from "svelte";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import NavMain from "./nav-main.svelte";
  import NavProjects from "./nav-projects.svelte";
  import NavUser from "./nav-user.svelte";
  import TeamSwitcher from "./team-switcher.svelte";
  import * as Sidebar from "$lib/components/ui/sidebar/index.js";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import type { Project } from "$lib/task-manager/types.js";
  import type { Component, ComponentProps } from "svelte";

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
  import SparklesIcon from "@lucide/svelte/icons/sparkles";

  type NavMainItem = {
    title: string;
    url?: string;
    icon?: Component;
    disabled?: boolean;
    disabledReason?: string;
    items?: {
      title: string;
      url: string;
    }[];
  };

  let {
    ref = $bindable(null),
    collapsible = "icon",
    onCreateProject,
    ...restProps
  }: ComponentProps<typeof Sidebar.Root> & {
    onCreateProject?: (onSaved: (project: Project) => void) => void;
  } = $props();

  let projects = $state<Project[]>([]);
  let projectsLoading = $state(true);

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
    { title: "Task Types", url: "/task-types", icon: ListChecksIcon },
  ];
  const hrDashboardItem = {
    title: "Dashboard",
    url: "/hr/dashboard",
    icon: LayoutDashboardIcon,
  };
  const peopleItems = [
    { title: "Employees", url: "/employees", icon: ClipboardListIcon },
  ];
  const adminItems = [
    { title: "Departments", url: "/admin/workspaces", icon: Settings2Icon },
    { title: "Audit & Ledger", url: "/admin/audit", icon: ClipboardListIcon },
    { title: "Admin", url: "/admin", icon: Settings2Icon },
    { title: "Permissions", url: "/admin/permissions", icon: Settings2Icon },
    { title: "Workflows", url: "/admin/workflow", icon: Settings2Icon },
  ];

  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  const user = $derived(appState.user);
  const canManageProjects = $derived(workspaceContext?.can_manage ?? false);
  const canReadProjects = $derived(appState.can("project", "can_read"));
  const isHRAdmin = $derived(Boolean(user?.roles?.includes("hr")));
  const isSystemAdmin = $derived(
    workspaceContext?.capabilities?.is_system_admin ??
      Boolean(
        user?.is_superuser ||
          user?.roles?.some((role) =>
            ["administrator"].includes(role),
          ),
      ),
  );
  const canManagePayroll = $derived(
    Boolean(workspaceContext?.capabilities?.can_manage_payroll),
  );
  const canViewHRDirectory = $derived(
    Boolean(workspaceContext?.capabilities?.can_view_hr_directory),
  );
  const canAccessPayroll = $derived(
    Boolean(workspaceContext?.capabilities?.can_access_payroll),
  );
  const canManagePayProfiles = $derived(
    Boolean(workspaceContext?.capabilities?.can_manage_pay_profiles),
  );
  const canViewPayroll = $derived(
    canManagePayroll || isSystemAdmin || canViewHRDirectory || canAccessPayroll,
  );
  const canViewPeople = $derived(canViewHRDirectory || canManagePayProfiles);
  const canViewInventory = $derived(
    isSystemAdmin || Boolean(workspaceContext?.can_manage),
  );
  const activeWorkspace = $derived(
    workspaceContext?.workspaces.find(
      (workspace) => workspace.id === workspaceContext.active_workspace_id,
    ),
  );
  const workspaceLabel = $derived(
    workspaceContext?.is_global || !workspaceContext?.active_workspace_id
      ? "All workspaces"
      : (activeWorkspace?.name ?? "Operations"),
  );

  const mainNavItems = $derived.by((): NavMainItem[] => {
    const items: NavMainItem[] = [
      { title: "Overview", url: "/dashboard", icon: LayoutDashboardIcon },
      { title: "Planner", url: "/planner", icon: CalendarDaysIcon },
      { title: "Tools", url: "/utils", icon: WrenchIcon },
      {
        title: "AI Chatbot",
        url: "/assistant",
        icon: SparklesIcon,
        disabled: true,
        disabledReason: "AI Chatbot is coming soon",
      },
    ];

    if (canViewInventory) {
      items.push({
        title: "Inventory",
        icon: BoxesIcon,
        items: inventoryItems.map(({ title, url }) => ({ title, url })),
      });
    }

    const hrisItems = [
      ...(isHRAdmin ? [hrDashboardItem] : []),
      ...(canViewPayroll ? payrollItems : []),
      ...(canViewPeople ? peopleItems : []),
    ];
    if (hrisItems.length) {
      items.push({
        title: "HRIS",
        icon: ClipboardListIcon,
        items: hrisItems.map(({ title, url }) => ({ title, url })),
      });
    }

    if (isSystemAdmin) {
      items.push({
        title: "Admin Config",
        icon: Settings2Icon,
        items: adminItems.map(({ title, url }) => ({ title, url })),
      });
    }

    return items;
  });

  $effect(() => {
    if (!appState.bootReady) return;
    if (!canReadProjects) {
      projects = [];
      projectsLoading = false;
      return;
    }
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

  async function refreshProjects() {
    try {
      projects = await refCache.getProjects();
    } catch {
      // Keep the stale list when the refresh fails.
    }
  }

  onMount(() =>
    subscribeEntityInvalidation(
      (entity) => entity === "project" || entity === "project_member",
      () => void refreshProjects(),
    ),
  );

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

<Sidebar.Root bind:ref {collapsible} {...restProps}>
  <Sidebar.Header>
    <TeamSwitcher {workspaceLabel} />
  </Sidebar.Header>
  <Sidebar.Content>
    <NavMain items={mainNavItems} />
    <NavProjects
      {projects}
      loading={projectsLoading}
      canManage={canManageProjects}
      onCreateProject={handleCreateProject}
    />
  </Sidebar.Content>
  <Sidebar.Footer>
    <NavUser
      user={{
        name: user?.nickname || user?.full_name || user?.username || "User",
        email: user?.email ?? "",
        avatar: user?.avatar_url ?? undefined,
      }}
    />
  </Sidebar.Footer>
  <Sidebar.Rail />
</Sidebar.Root>
