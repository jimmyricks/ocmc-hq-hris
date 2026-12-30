<script lang="ts">
  import * as Alert from "$lib/components/ui/alert/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import * as Sheet from "$lib/components/ui/sheet/index.js";
  import PageHeader from "$lib/components/page-header.svelte";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { createQuery } from "@tanstack/svelte-query";
  import { MediaQuery } from "svelte/reactivity";
  import { page } from "$app/state";
  import { browser } from "$app/environment";
  import { goto, replaceState } from "$app/navigation";
  import { toast } from "svelte-sonner";
  import { taskApi } from "$lib/task-manager/api.js";
  import {
    listAllProjectMembers,
    listMyTasks,
    listTasks,
    updateProject,
  } from "$lib/api/project-tasks";
  import { toPaginatedResult } from "$lib/api/index.js";
  import type { RowSelectionState } from "@tanstack/svelte-table";
  import { queryKeys } from "$lib/api/query-keys.js";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { lookupUsers } from "$lib/api/users";
  import type {
    Project,
    ProjectMember,
    Task,
    TaskCategory,
    TaskType,
    User,
    WorkflowState,
  } from "$lib/task-manager/types.js";
  import * as DropdownMenu from "$lib/components/ui/dropdown-menu/index.js";
  import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts, isMobileDialog } from "$lib/components/responsive-dialog-parts.svelte.js";
  import BulkActionsMenu from "$lib/components/task-manager/bulk-actions-menu.svelte";
  import ProjectTaskTable from "$lib/components/task-manager/project-task-table.svelte";
  import ProjectKanban from "$lib/components/task-manager/project-kanban.svelte";
  import ProjectTaskCards from "$lib/components/task-manager/project-task-cards.svelte";
  import TaskDetailModal from "$lib/components/task-manager/task-detail-modal.svelte";
  import { useAppState } from "$lib/app-state.svelte.js";
  import ProjectFormModal from "$lib/components/project-form-modal.svelte";
  import ViewSettingsDialog from "$lib/components/task-manager/view-settings-dialog.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import FilterPopover from "$lib/components/filter-popover.svelte";
  import {
    PROJECT_TYPE_LABELS,
    PROJECT_TYPE_OPTIONS,
    projectTypeOf,
  } from "$lib/task-manager/project-types.js";

  import MoreVerticalIcon from "@lucide/svelte/icons/more-vertical";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import ListChecksIcon from "@lucide/svelte/icons/list-checks";
  import LayoutGridIcon from "@lucide/svelte/icons/layout-grid";
  import SettingsIcon from "@lucide/svelte/icons/settings";
  import UserPlusIcon from "@lucide/svelte/icons/user-plus";
  import SlidersHorizontalIcon from "@lucide/svelte/icons/sliders-horizontal";
  import XIcon from "@lucide/svelte/icons/x";
  import { TOOLBAR_CONTROL_CLASS as CONTROL_CLASS, TOOLBAR_FILTER_CLASS as FILTER_CLASS, TOOLBAR_ICON_CLASS as ICON_CONTROL_CLASS } from "$lib/components/toolbar-styles.js";

  import LayersIcon from "@lucide/svelte/icons/layers";
  import {
    projectIcon,
    PROJECT_TYPE_DEFAULT_ICONS,
  } from "$lib/task-manager/project-icons.js";

  const appState = useAppState();
  let projectId = $derived(page.params.id ?? "all");
  let projects = $state<Project[]>([]);
  let users = $state<User[]>([]);
  let taskTypes = $state<TaskType[]>([]);
  let taskCategories = $state<TaskCategory[]>([]);
  let tasks = $state<Task[]>([]);
  let members = $state<ProjectMember[]>([]);
  let loading = $state(true);
  let searchQuery = $state("");
  let appliedSearch = $state("");
  let searchTimer: ReturnType<typeof setTimeout> | undefined;
  let taskTypeFilters = $state<string[]>([]);
  let assigneeFilter = $state<string[]>([]);
  let assigneePopoverOpen = $state(false);
  type ProjectView = "table" | "kanban" | "cards";
  let tasksPage = $state(1);
  const isMobileList = new MediaQuery("max-width: 49.999rem");
  let tasksPageSize = $state(isMobileList.current ? 10 : 25);
  const PROJECT_VIEW_STORAGE_KEY = "ocmc-project-task-view";
  const PROJECT_VIEWS: ProjectView[] = ["table", "kanban", "cards"];
  const storedView = browser ? window.localStorage.getItem(PROJECT_VIEW_STORAGE_KEY) : null;
  let viewMode = $state<ProjectView>(
    PROJECT_VIEWS.find((view) => view === storedView) ?? "table",
  );

  $effect(() => {
    if (browser) window.localStorage.setItem(PROJECT_VIEW_STORAGE_KEY, viewMode);
  });

  let detailOpen = $state(false);
  let configOpen = $state(false);
  let createOpen = $state(false);
  let projectsOpen = $state(false);

  $effect(() => {
    page.url.pathname;
    projectsOpen = false;
  });
  let configInitialTab = $state<"details" | "members">("details");
  let viewSettingsOpen = $state(false);
  let closeProjectOpen = $state(false);
  const UiAlert = $derived(dialogParts(true));
  let canManageProjects = $state(false);

  const STATUS_FILTERS: { value: string; label: string }[] = [
    { value: "to_do", label: "To Do" },
    { value: "in_progress", label: "In Progress" },
    { value: "for_review", label: "For Review" },
    { value: "approved", label: "Approved" },
    { value: "closed", label: "Closed" },
  ];
  const STATUS_FILTER_VALUES = new Set(
    STATUS_FILTERS.map((status) => status.value),
  );

  function statusFiltersFromUrl(params: URLSearchParams) {
    const values = params
      .getAll("states")
      .flatMap((value) => value.split(","))
      .map((value) => value.trim())
      .filter((value) => STATUS_FILTER_VALUES.has(value));
    return [...new Set(values)].toSorted();
  }

  const statusFilters = $derived(statusFiltersFromUrl(page.url.searchParams));

  const tasksQuery = createQuery(() => ({
    queryKey: queryKeys.tasks.project(
      appState.user?.id ?? "anonymous",
      projectId,
      tasksPage,
      tasksPageSize,
      appliedSearch,
      statusFilters.join(","),
      taskTypeFilters.join(","),
      assigneeFilter.join(","),
    ),
    queryFn: async () => {
      const query = {
        project_id: projectId === "all" ? undefined : projectId,
        states: statusFilters.length ? statusFilters : undefined,
        task_type_ids: taskTypeFilters.length ? taskTypeFilters : undefined,
        search: appliedSearch.trim() || undefined,
        page: tasksPage,
        page_size: tasksPageSize,
      };
      const response = assigneeFilter.length
        ? await listMyTasks({
            ...query,
            status: "all",
            assignee_ids: assigneeFilter,
          })
        : await listTasks(query);
      return toPaginatedResult<Task>(response, tasksPage, tasksPageSize);
    },
    enabled: browser && viewMode !== "kanban" && Boolean(appState.user?.id),
  }));
  // Kanban needs every matching task, not just the current table page.
  const kanbanTasksQuery = createQuery(() => ({
    queryKey: [
      "tasks",
      "kanban",
      appState.user?.id ?? "anonymous",
      projectId,
      appliedSearch,
      statusFilters.join(","),
      taskTypeFilters.join(","),
      assigneeFilter.join(","),
    ],
    queryFn: async () => {
      const pageSize = 100;
      const all: Task[] = [];
      let page = 1;
      for (let guard = 0; guard < 10; guard += 1) {
        const query = {
          project_id: projectId === "all" ? undefined : projectId,
          states: statusFilters.length ? statusFilters : undefined,
          task_type_ids: taskTypeFilters.length ? taskTypeFilters : undefined,
          search: appliedSearch.trim() || undefined,
          page,
          page_size: pageSize,
        };
        const response = assigneeFilter.length
          ? await listMyTasks({
              ...query,
              status: "all",
              assignee_ids: assigneeFilter,
            })
          : await listTasks(query);
        const result = toPaginatedResult<Task>(response, page, pageSize);
        all.push(...result.items);
        if (result.items.length < pageSize || all.length >= result.total) break;
        page += 1;
      }
      return all;
    },
    enabled: browser && viewMode === "kanban" && Boolean(appState.user?.id),
  }));
  const kanbanTasks = $derived(kanbanTasksQuery.data ?? []);
  const kanbanLoading = $derived(
    kanbanTasksQuery.isPending || kanbanTasksQuery.isFetching,
  );
  const projectAssigneesQuery = createQuery(() => ({
    queryKey: [
      "project-assignees",
      appState.user?.id ?? "anonymous",
      projectId,
    ],
    queryFn: async () => {
      const pageSize = 100;
      const projectUsers: User[] = [];
      let page = 1;

      while (true) {
        const pageUsers = await lookupUsers({
          projectId,
          page,
          pageSize,
        });
        projectUsers.push(...pageUsers);
        if (pageUsers.length < pageSize) return projectUsers;
        page += 1;
      }
    },
    enabled:
      browser &&
      projectId !== "all" &&
      (assigneePopoverOpen || (detailOpen && !canManageProjects)),
    staleTime: 60_000,
  }));
  const directoryUsersQuery = createQuery(() => ({
    queryKey: ["directory-users", appState.user?.id ?? "anonymous"],
    queryFn: () => refCache.getUsers(),
    enabled:
      browser &&
      canManageProjects &&
      (detailOpen ||
        configOpen ||
        createOpen ||
        (assigneePopoverOpen && projectId === "all")),
    staleTime: 60_000,
  }));
  let tasksTotal = $state(0);
  let loadedProjectId = $state("");
  let handledTaskLink = $state("");
  let detailTaskId = $state<string | null>(null);
  let newTaskDraft = $state<Task | null>(null);
  const selectedProject = $derived(
    projectId === "all"
      ? {
          id: "all",
          name: "All Tasks",
          color: "var(--color-foreground)",
          icon: "layers",
          manager_id: "",
          project_type: "general" as const,
        }
      : projects.find((p) => p.id === projectId) || {
          id: projectId,
          name: browser ? projectId : "Loading...",
          color: "var(--color-foreground)",
          icon: "layers",
          manager_id: "",
          project_type: "general" as const,
        },
  );
  const groupedProjects = $derived.by(() => {
    const groups = new Map<string, Project[]>();
    for (const project of projects) {
      const type = projectTypeOf(project.project_type);
      const list = groups.get(type) ?? [];
      list.push(project);
      groups.set(type, list);
    }
    for (const list of groups.values()) {
      list.sort((a, b) => (a.name ?? "").localeCompare(b.name ?? ""));
    }
    return PROJECT_TYPE_OPTIONS.map((option) => ({
      type: option.value,
      label: PROJECT_TYPE_LABELS[option.value],
      projects: groups.get(option.value) ?? [],
    })).filter((group) => group.projects.length > 0);
  });

  const isProjectManager = $derived(
    projectId !== "all" &&
      !!appState.user &&
      (appState.user.id === selectedProject.manager_id ||
        members.some(
          (member) =>
            member.user_id === appState.user?.id &&
            member.role === "manager" &&
            member.is_active !== false,
        )),
  );
  const isProjectMember = $derived(
    projectId !== "all" &&
      !!appState.user &&
      members.some(
        (member) =>
          member.user_id === appState.user?.id && member.is_active !== false,
      ),
  );
  const canManageCurrentProject = $derived(
    projectId !== "all" && (appState.isSystemAdmin || isProjectManager),
  );
  const canCreateTask = $derived(
    (projectId !== "all" || projects.length > 0) &&
      (appState.isSystemAdmin ||
        isProjectManager ||
        isProjectMember ||
        projectId === "all"),
  );
  let taskRowSelection = $state<RowSelectionState>({});
  let taskSelectMode = $state(false);

  function toggleTaskSelect() {
    if (taskSelectMode) taskRowSelection = {};
    taskSelectMode = !taskSelectMode;
  }
  let selectedTasks = $state<Task[]>([]);

  const projectAssigneeUsers = $derived.by((): User[] => {
    const projectUsers = projectAssigneesQuery.data;
    if (!projectUsers) return [];
    const currentUser = appState.user;
    if (
      currentUser &&
      currentUser.id === selectedProject.manager_id &&
      !projectUsers.some((user) => user.id === currentUser.id)
    ) {
      return [{ ...currentUser, is_active: true }, ...projectUsers];
    }
    return projectUsers;
  });
  const assigneeOptions = $derived.by((): User[] => {
    if (projectId !== "all") return projectAssigneeUsers;
    if (canManageProjects) return users;
    return appState.user ? [{ ...appState.user, is_active: true }] : [];
  });
  const assigneeOptionsLoading = $derived(
    assigneeOptions.length === 0 &&
      (projectId === "all"
        ? canManageProjects && directoryUsersQuery.isPending
        : projectAssigneesQuery.isPending),
  );
  const assigneeOptionsError = $derived(
    assigneeOptions.length === 0 &&
      (projectId === "all"
        ? canManageProjects && directoryUsersQuery.isError
        : projectAssigneesQuery.isError),
  );
  const assigneeFilterOptions = $derived(
    assigneeOptions.map((user) => ({
      value: user.id,
      label: user.full_name || user.username || user.email,
    })),
  );
  const taskTypeFilterOptions = $derived.by(() => {
    const selectedType = projectTypeOf(selectedProject.project_type);
    return taskTypes
      .filter(
        (type) =>
          projectId === "all" ||
          !type.project_type ||
          type.project_type === selectedType,
      )
      .map((type) => {
        const name = type.name ?? "Untitled type";
        if (projectId === "all") {
          const scope = type.project_type
            ? PROJECT_TYPE_LABELS[projectTypeOf(type.project_type)]
            : "All projects";
          return { value: type.id, label: `${name} · ${scope}` };
        }
        return { value: type.id, label: name };
      });
  });
  $effect(() => {
    if (canManageProjects && directoryUsersQuery.data) {
      users = directoryUsersQuery.data;
    }

    if (taskTypes.length) {
      const validTypeIds = new Set(
        taskTypeFilterOptions.map((type) => type.value),
      );
      const compatibleTypes = taskTypeFilters.filter((typeId) =>
        validTypeIds.has(typeId),
      );
      if (compatibleTypes.length !== taskTypeFilters.length) {
        taskTypeFilters = compatibleTypes;
        setTasksPage(1);
      }
    }

    if (projectId === "all" || !projectAssigneesQuery.data) return;
    if (!canManageProjects) users = projectAssigneeUsers;

    const availableAssigneeIds = new Set(
      projectAssigneeUsers.map((user) => user.id),
    );
    if (
      assigneeFilter.some((assigneeId) => !availableAssigneeIds.has(assigneeId))
    ) {
      assigneeFilter = assigneeFilter.filter((assigneeId) =>
        availableAssigneeIds.has(assigneeId),
      );
      setTasksPage(1);
    }
  });

  async function loadTasks(): Promise<void> {
    await tasksQuery.refetch();
  }

  $effect(() => {
    if (viewMode !== "table" && Object.keys(taskRowSelection).length > 0) {
      taskRowSelection = {};
    }
  });

  $effect(() => {
    loading = tasksQuery.isPending || tasksQuery.isFetching;
    if (tasksQuery.data) {
      const result = tasksQuery.data;
      tasks = result.items;
      tasksTotal = result.total;
      tasksPage = result.page;
      appState.rememberTablePage("project-tasks", result.page, projectId);
    } else if (tasksQuery.isError) {
      console.error("Failed to load project tasks:", tasksQuery.error);
      tasks = [];
      tasksTotal = 0;
    }
  });

  async function loadData() {
    try {
      // Types are needed for inline task creation; categories and users load
      // from the shared cache when a detail view requests them.
      const [projectsRes, taskTypesRes, boot] = await Promise.all([
        refCache.getProjects(),
        refCache.getTaskTypes().catch(() => [] as TaskType[]),
        appState.ensureBoot(),
      ]);
      projects = projectsRes;
      taskTypes = taskTypesRes;
      canManageProjects = Boolean(boot?.workspace_context?.can_manage);
      const projectMembersRequest =
        projectId !== "all"
          ? listAllProjectMembers(projectId).catch(() => [])
          : Promise.resolve([]);
      // Categories and user directories load only when needed.
      refCache
        .getTaskCategories()
        .then((c) => (taskCategories = c))
        .catch(() => {});
      const projectMembers = await projectMembersRequest;
      members = projectMembers;
    } catch (err) {
      console.error("Failed to load project tasks:", err);
      tasks = [];
    }
  }

  function setTasksPage(targetPage: number) {
    tasksPage = targetPage;
    appState.rememberTablePage("project-tasks", targetPage, projectId);
  }

  function queueSearch() {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      appliedSearch = searchQuery.trim();
      setTasksPage(1);
    }, 300);
  }

  function writeStatusFilters(nextStatuses: string[]) {
    const nextUrl = new URL(page.url);
    nextUrl.searchParams.delete("states");
    for (const status of nextStatuses) {
      nextUrl.searchParams.append("states", status);
    }
    const href = `${nextUrl.pathname}${nextUrl.search}${nextUrl.hash}`;
    const current = `${page.url.pathname}${page.url.search}${page.url.hash}`;
    if (href === current) return;
    setTasksPage(1);
    void goto(href, { replaceState: true, keepFocus: true, noScroll: true });
  }

  function setStatusFilter(value: string, selected: boolean) {
    const nextStatuses = new Set(statusFilters);
    if (selected) nextStatuses.add(value);
    else nextStatuses.delete(value);
    writeStatusFilters([...nextStatuses].toSorted());
  }

  function clearStatusFilters() {
    writeStatusFilters([]);
  }

  function setTaskTypeFilter(taskTypeId: string, selected: boolean) {
    const nextTypes = new Set(taskTypeFilters);
    if (selected) nextTypes.add(taskTypeId);
    else nextTypes.delete(taskTypeId);
    taskTypeFilters = [...nextTypes].sort();
    setTasksPage(1);
  }

  function clearTaskTypeFilters() {
    taskTypeFilters = [];
    setTasksPage(1);
  }

  function clearAssigneeFilters() {
    assigneeFilter = [];
    setTasksPage(1);
  }

  function setAssigneeFilter(assigneeId: string, selected: boolean) {
    const nextAssignees = new Set(assigneeFilter);
    if (selected) nextAssignees.add(assigneeId);
    else nextAssignees.delete(assigneeId);
    assigneeFilter = [...nextAssignees].sort();
    setTasksPage(1);
  }

  function openTask(task: Task) {
    newTaskDraft = null;
    detailTaskId = task.id;
    detailOpen = true;
  }

  function addTask() {
    const defaultProject =
      projectId !== "all" ? projectId : (projects[0]?.id ?? "");
    if (!defaultProject) {
      toast.error("Create a project before adding tasks");
      return;
    }
    detailTaskId = null;
    newTaskDraft = {
      id: "",
      project_id: defaultProject,
      task_type_id: "",
      title: "",
      status: "to_do",
      priority: "medium",
      payroll_locked: false,
      links: [],
      subtask_count: 0,
      comment_count: 0,
    };
    detailOpen = true;
  }

  function onTaskCreated() {
    newTaskDraft = null;
    void loadTasks();
  }

  function onTaskDeleted(id: string) {
    tasks = tasks.filter((t) => t.id !== id);
    tasksTotal = Math.max(0, tasksTotal - 1);
    void loadTasks();
  }

  function configureProject() {
    configInitialTab = "details";
    configOpen = true;
  }

  function addMember() {
    configInitialTab = "members";
    configOpen = true;
  }

  async function closeProject() {
    if (!selectedProject || projectId === "all") return;
    try {
      await updateProject(selectedProject.id, { status: "closed" });
      toast.success("Project closed");
      await loadData();
    } catch (err: any) {
      toast.error(err.message || "Failed to close project");
    }
  }

  async function onProjectSaved(saved: Project) {
    const exists = projects.some((p) => p.id === saved.id);
    projects = exists
      ? projects.map((p) => (p.id === saved.id ? saved : p))
      : [...projects, saved];
    if (!exists) {
      goto(`/project/${saved.id}`);
    } else {
      await loadData();
    }
  }

  $effect(() => {
    if (!browser || loadedProjectId === projectId) return;
    loadedProjectId = projectId;
    assigneeFilter = [];
    users = [];
    assigneePopoverOpen = false;
    tasksPage = appState.tablePage("project-tasks", projectId);
    void loadData();
  });

  $effect(() => {
    if (!browser) return;
    const linkedTaskId = page.url.searchParams.get("task");
    if (!linkedTaskId) {
      handledTaskLink = "";
      return;
    }
    if (handledTaskLink === linkedTaskId) return;
    handledTaskLink = linkedTaskId;
    newTaskDraft = null;
    detailTaskId = linkedTaskId;
    detailOpen = true;
    const cleanUrl = new URL(page.url);
    cleanUrl.searchParams.delete("task");
    setTimeout(
      () =>
        replaceState(
          `${cleanUrl.pathname}${cleanUrl.search}${cleanUrl.hash}`,
          {},
        ),
      0,
    );
  });
</script>

<div class="project-page">
  <div class="project-body">
    <aside
      class="project-list"
      data-layout-label="Projects section"
      data-label-placement="center"
      aria-label="Projects"
    >
      {@render projectNav()}
    </aside>

    {#snippet projectNav()}
      <nav class="project-list-nav scroll-fade">
        <a
          class="project-list-item"
          class:active={projectId === "all"}
          href="/project/all"
          aria-current={projectId === "all" ? "page" : undefined}
        >
          <span class="project-list-icon" aria-hidden="true">
            <LayersIcon size={15} />
          </span>
          <span class="project-list-name">All Tasks</span>
        </a>
        {#if canManageProjects}
          <button
            type="button"
            class="project-list-item project-add-button"
            onclick={() => {
              projectsOpen = false;
              createOpen = true;
            }}
          >
            <span class="project-list-icon" aria-hidden="true">
              <PlusIcon size={15} />
            </span>
            <span class="project-list-name">Add New Project</span>
          </button>
        {/if}
        {#each groupedProjects as group (group.type)}
          <div class="project-list-group">
            <h3 class="project-list-group-label">{group.label}</h3>
            {#each group.projects as project (project.id)}
              {@const IconComponent = projectIcon(
                project.icon ??
                  PROJECT_TYPE_DEFAULT_ICONS[projectTypeOf(project.project_type)],
              )}
              <a
                class="project-list-item"
                class:active={project.id === projectId}
                href="/project/{project.id}"
                aria-current={project.id === projectId ? "page" : undefined}
              >
                <span
                  class="project-list-icon"
                  style="--row-icon-color: {project.color}"
                  aria-hidden="true"
                >
                  <IconComponent weight="fill" size={20} />
                </span>
                <span class="project-list-name">{project.name}</span>
              </a>
            {/each}
          </div>
        {/each}
      </nav>
    {/snippet}

    <Sheet.Root bind:open={projectsOpen}>
      <Sheet.Content side="left" class="w-4/5 gap-0 p-0 sm:max-w-xs">
        <Sheet.Header class="border-b border-border p-4 pr-12">
          <Sheet.Title>Projects</Sheet.Title>
        </Sheet.Header>
        <div class="min-h-0 flex-1 overflow-y-auto p-3">
          {@render projectNav()}
        </div>
      </Sheet.Content>
    </Sheet.Root>

    <section
      class="project-tasks flex min-w-0 flex-col"
      data-layout-label="Tasks section"
      data-label-placement="center"
      aria-label="Project tasks"
    >
      <div class="tasks-scroll scroll-fade flex min-w-0 flex-col gap-6">
  <PageHeader title={selectedProject.name ?? "Project"}>
    {#snippet icon()}
      {@const HeaderIcon = projectIcon(
        selectedProject.icon ??
          PROJECT_TYPE_DEFAULT_ICONS[projectTypeOf(selectedProject.project_type)],
      )}
      <span
        class="grid size-8 shrink-0 place-items-center"
        style:color={selectedProject.color}
        aria-hidden="true"
      >
        <HeaderIcon weight="fill" size={24} />
      </span>
    {/snippet}
    {#snippet titleExtras()}
      {#if projectId !== "all" && projects.some((project) => project.id === projectId)}
        <Badge variant="soft" class="hidden sm:inline-flex">
          {PROJECT_TYPE_LABELS[projectTypeOf(selectedProject.project_type)]}
        </Badge>
      {/if}
    {/snippet}
    <Button
      variant="outline"
      size="icon-sm"
      class="{ICON_CONTROL_CLASS} min-[50rem]:hidden {selectedTasks.length > 0 ? 'max-[49.999rem]:hidden' : ''}"
      aria-label="Show projects"
      title="Show projects"
      onclick={() => (projectsOpen = true)}
    >
      <LayersIcon class="size-5 min-[50rem]:size-4" aria-hidden="true" />
    </Button>
    {#if selectedTasks.length > 0}
      <Button
        variant="ghost"
        size="icon-sm"
        class="size-11 min-[50rem]:size-7"
        aria-label="Cancel selection"
        title="Cancel selection"
        onclick={toggleTaskSelect}
      >
        <XIcon class="size-5 min-[50rem]:size-4" aria-hidden="true" />
      </Button>
      <BulkActionsMenu
        tasks={selectedTasks}
        canApprove={isProjectManager}
        onDone={() => {
          taskRowSelection = {};
          void loadTasks();
        }}
      />
    {:else if canCreateTask}
      <Button
        size="sm"
        type="button"
        class="hidden min-[50rem]:inline-flex"
        onclick={addTask}
        disabled={loading}
        aria-label="Add Task"
      >
        <PlusIcon class="size-5 min-[50rem]:size-4" aria-hidden="true" />
        <span class="hidden sm:inline">Add Task</span>
      </Button>
    {/if}
    {#if browser}
      <DropdownMenu.Root>
        <DropdownMenu.Trigger>
          {#snippet child({ props })}
            <Button
              {...props}
              variant="outline"
              size="icon-sm"
              class="{ICON_CONTROL_CLASS} {canManageCurrentProject ? '' : 'min-[50rem]:hidden'} {selectedTasks.length > 0 ? 'max-[49.999rem]:hidden' : ''}"
              aria-label="More Project Actions"
              title="More Project Actions"
            >
              <MoreVerticalIcon class="size-5 min-[50rem]:size-4" aria-hidden="true" />
            </Button>
          {/snippet}
        </DropdownMenu.Trigger>
        <DropdownMenu.Content class="w-52" align="end">
          {#if canCreateTask}
            <DropdownMenu.Item class="min-[50rem]:hidden" disabled={loading} onclick={addTask}>
              <PlusIcon class="size-4" />
              Add task
            </DropdownMenu.Item>
          {/if}
          {#if viewMode === "table"}
            <DropdownMenu.Item class="min-[50rem]:hidden" onclick={toggleTaskSelect}>
              <ListChecksIcon class="size-4" />
              {taskSelectMode ? "Cancel selection" : "Select tasks"}
            </DropdownMenu.Item>
          {/if}
          <DropdownMenu.Sub>
            <DropdownMenu.SubTrigger class="min-[50rem]:hidden">
              <LayoutGridIcon class="size-4" />
              Change view
            </DropdownMenu.SubTrigger>
            <DropdownMenu.SubContent>
              <DropdownMenu.RadioGroup
                value={viewMode}
                onValueChange={(v) => (viewMode = v as ProjectView)}
              >
                <DropdownMenu.RadioItem value="table">Table</DropdownMenu.RadioItem>
                <DropdownMenu.RadioItem value="kanban">Kanban</DropdownMenu.RadioItem>
                <DropdownMenu.RadioItem value="cards">Cards</DropdownMenu.RadioItem>
              </DropdownMenu.RadioGroup>
            </DropdownMenu.SubContent>
          </DropdownMenu.Sub>
          {#if canManageCurrentProject}
            <DropdownMenu.Separator class="min-[50rem]:hidden" />
            <DropdownMenu.Item onclick={configureProject}>
              <SettingsIcon class="size-4" />
              Configure Project
            </DropdownMenu.Item>
            <DropdownMenu.Item onclick={addMember}>
              <UserPlusIcon class="size-4" />
              Add Member
            </DropdownMenu.Item>
            <DropdownMenu.Item onclick={() => (viewSettingsOpen = true)}>
              <SlidersHorizontalIcon class="size-4" />
              View Settings
            </DropdownMenu.Item>
            <DropdownMenu.Separator />
            <DropdownMenu.Item
              onclick={() => (closeProjectOpen = true)}
              class="text-destructive"
            >
              <XIcon class="size-4" />
              Close Project
            </DropdownMenu.Item>
          {/if}
        </DropdownMenu.Content>
      </DropdownMenu.Root>
    {/if}
  </PageHeader>

  <div class="flex flex-col gap-3">
    <DataTableToolbar
      label="Filter Project Tasks"
      searchLabel="Search Tasks"
      placeholder="Search tasks..."
      searchClass="{CONTROL_CLASS} bg-card"
      value={searchQuery}
      onsearch={(value) => {
        searchQuery = value;
        queueSearch();
      }}
    >
      <div class="flex flex-wrap items-center gap-2">
        <div class="hidden items-center gap-2 min-[50rem]:flex">
          <Select.Root
            type="single"
            value={viewMode}
            onValueChange={(v) => (viewMode = v as ProjectView)}
            items={[
              { value: "table", label: "Table" },
              { value: "kanban", label: "Kanban" },
              { value: "cards", label: "Cards" },
            ]}
          >
            <Select.Trigger
              size="sm"
              class="w-28 min-w-0"
              aria-label="Project view"
            >
              <Select.Value />
            </Select.Trigger>
            <Select.Content>
              <Select.Item value="table" label="Table">Table</Select.Item>
              <Select.Item value="kanban" label="Kanban">Kanban</Select.Item>
              <Select.Item value="cards" label="Cards">Cards</Select.Item>
            </Select.Content>
          </Select.Root>
        </div>

        <FilterPopover
          label="Assigned To"
          triggerClass={FILTER_CLASS}
          options={assigneeFilterOptions}
          selected={assigneeFilter}
          onchange={setAssigneeFilter}
          onclear={clearAssigneeFilters}
          loading={assigneeOptionsLoading}
          error={assigneeOptionsError}
          loadingMessage={projectId === "all"
            ? "Loading users..."
            : "Loading project users..."}
          errorMessage={projectId === "all"
            ? "Could not load users."
            : "Could not load project users."}
          emptyMessage={projectId === "all"
            ? "No users found."
            : "No project users found."}
          onretry={() =>
            void (projectId === "all"
              ? directoryUsersQuery.refetch()
              : projectAssigneesQuery.refetch())}
          onopenchange={(nextOpen) => {
            if (nextOpen) assigneePopoverOpen = true;
          }}
        />

        <FilterPopover
          label="Task Type"
          triggerClass={FILTER_CLASS}
          options={taskTypeFilterOptions}
          selected={taskTypeFilters}
          onchange={setTaskTypeFilter}
          onclear={clearTaskTypeFilters}
          emptyMessage="No task types found for this project type."
          maxInlineSize="20rem"
        />

        <FilterPopover
          label="All Status"
          triggerClass={FILTER_CLASS}
          options={STATUS_FILTERS}
          selected={statusFilters}
          onchange={setStatusFilter}
          onclear={clearStatusFilters}
          maxInlineSize="16rem"
        />
      </div>
    </DataTableToolbar>
    {#if viewMode === "kanban"}
      {#if kanbanTasksQuery.isError}
        <Alert.Root
          variant="destructive"
          class="flex flex-wrap items-center justify-between gap-3"
        >
          <p>Tasks could not be loaded.</p>
          <Button
            variant="ghost"
            size="sm"
            type="button"
            onclick={() => void kanbanTasksQuery.refetch()}
          >
            Try Again
          </Button>
        </Alert.Root>
      {:else}
        <ProjectKanban
          tasks={kanbanTasks}
          loading={kanbanLoading}
          {taskTypes}
          onOpen={openTask}
          onAdd={addTask}
        />
      {/if}
    {:else if viewMode === "cards"}
      <ProjectTaskCards
        {tasks}
        {loading}
        showProject={projectId === "all"}
        canApprove={isProjectManager}
        onOpen={openTask}
        onChanged={() => void loadTasks()}
        onAdd={addTask}
        page={tasksPage}
        pageSize={tasksPageSize}
        total={tasksTotal}
        onPageChange={setTasksPage}
        onPageSizeChange={(size) => {
          tasksPageSize = size;
          setTasksPage(1);
        }}
      />
    {:else}
      <ProjectTaskTable
        {tasks}
        {loading}
        {taskTypes}
        onOpen={openTask}
        onAdd={addTask}
        bind:rowSelection={taskRowSelection}
        bind:selectMode={taskSelectMode}
        onSelectionChange={(selected) => (selectedTasks = selected)}
        page={tasksPage}
        pageSize={tasksPageSize}
        total={tasksTotal}
        onPageChange={setTasksPage}
        onPageSizeChange={(size) => {
          tasksPageSize = size;
          setTasksPage(1);
        }}
      />
    {/if}
  </div>
          </div>
    </section>
  </div>
</div>

<TaskDetailModal
  bind:open={detailOpen}
  taskId={detailTaskId}
  newTask={newTaskDraft}
  {projects}
  {taskTypes}
  {taskCategories}
  {members}
  {users}
  {onTaskCreated}
  {onTaskDeleted}
  onOpenTask={(id) => {
    newTaskDraft = null;
    detailTaskId = id;
  }}
  formId="submit-work-project"
/>

<ProjectFormModal
  bind:open={createOpen}
  {users}
  onSaved={onProjectSaved}
/>

{#if projectId !== "all"}
  <ProjectFormModal
    bind:open={configOpen}
    project={selectedProject}
    {users}
    initialTab={configInitialTab}
    onSaved={onProjectSaved}
    onMembersChanged={(updatedMembers) => {
      members = updatedMembers;
      void projectAssigneesQuery.refetch();
      void loadData();
    }}
  />
  <ViewSettingsDialog bind:open={viewSettingsOpen} />
{/if}

<ResponsiveDialog bind:open={closeProjectOpen} alert>
  {#snippet body()}
    <UiAlert.Header>
      <UiAlert.Title>Close Project</UiAlert.Title>
      <UiAlert.Description class="max-[49.999rem]:hidden">
        Close project "{selectedProject?.name}"? This is a destructive action.
      </UiAlert.Description>
    </UiAlert.Header>
  {/snippet}

  {#snippet footer()}
    <UiAlert.Footer>
      <Button variant={isMobileDialog() ? "outline" : "ghost"} type="button" class="max-[49.999rem]:w-full" onclick={() => (closeProjectOpen = false)}>Cancel</Button>
      <Button variant="destructive" type="button" class="max-[49.999rem]:order-first max-[49.999rem]:w-full" onclick={closeProject}>Close Project</Button>
    </UiAlert.Footer>
  {/snippet}
</ResponsiveDialog>

<style>
  .project-page {
    position: relative;
    display: flex;
    min-width: 0;
    flex-direction: column;
  }

  .project-body {
    display: flex;
    min-width: 0;
    flex-direction: column;
    gap: 1.25rem;
  }

  .project-list {
    display: flex;
    min-width: 0;
    flex-direction: column;
    gap: 0.85rem;
    align-content: start;
    padding: 0.45rem 0.4rem;
    border: 1px solid color-mix(in oklab, var(--foreground) 9%, transparent);
    border-radius: 0.9rem;
    background: color-mix(in oklab, var(--card) 55%, transparent);
    backdrop-filter: blur(14px) saturate(1.3);
    -webkit-backdrop-filter: blur(14px) saturate(1.3);
    box-shadow:
      0 1.25rem 2.75rem -2.4rem color-mix(in oklab, var(--foreground) 38%, transparent),
      0 1px 0 color-mix(in oklab, var(--foreground) 4%, transparent);
  }

  .project-list-nav {
    display: grid;
    align-content: start;
    gap: 0.35rem;
  }

  .project-list-nav > .project-list-group:first-of-type {
    margin-block-start: 0.55rem;
  }

  .project-list-group {
    display: grid;
    gap: 0.35rem;
  }

  .project-list-group + .project-list-group {
    margin-block-start: 0.55rem;
  }

  .project-list-group-label {
    margin: 0;
    padding-inline: 0.4rem;
    color: color-mix(in oklab, var(--foreground) 62%, transparent);
    font-size: 0.85rem;
    font-weight: 650;
    line-height: 1.35;
  }

  .project-list-item {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 0.5rem;
    padding: 0.15rem 0.4rem;
    border: 1px solid transparent;
    border-radius: 0.5rem;
    color: inherit;
    text-decoration: none;
    transition:
      background-color 160ms ease,
      border-color 160ms ease;
  }

  button.project-list-item {
    width: 100%;
    appearance: none;
    border: 1px solid transparent;
    background: transparent;
    cursor: pointer;
    font: inherit;
    text-align: start;
  }

  .project-add-button {
    color: color-mix(in oklab, var(--foreground) 62%, transparent);
  }

  .project-add-button:hover {
    color: var(--foreground);
  }

  .project-list-item:hover {
    background: color-mix(in oklab, var(--card) 65%, transparent);
  }

  .project-list-item:focus-visible {
    outline: 2px solid var(--ring);
    outline-offset: 2px;
  }

  .project-list-item.active {
    border-color: transparent;
    background: var(--foreground);
    color: var(--background);
    box-shadow: 0 0.5rem 1.5rem -1.25rem color-mix(in oklab, var(--foreground) 45%, transparent);
  }

  .project-list-icon {
    display: grid;
    inline-size: 1.3rem;
    block-size: 1.3rem;
    flex: none;
    place-items: center;
    color: var(
      --row-icon-color,
      color-mix(in oklab, var(--foreground) 82%, transparent)
    );
  }

  .project-list-item.active .project-list-icon {
    color: inherit;
  }

  .project-list-name {
    overflow: hidden;
    font-size: 0.875rem;
    font-weight: 500;
    line-height: 1.3;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .project-tasks {
    min-width: 0;
  }

  @media (max-width: 49.999rem) {
    .project-list {
      display: none;
    }
  }

  @media (min-width: 70rem) {
    .project-page {
      block-size: var(--page-canvas-height);
      overflow: clip;
    }

    .project-body {
      display: grid;
      flex: 1;
      min-block-size: 0;
      grid-template-columns: 1fr 4fr;
      gap: 1.25rem;
    }

    .project-list,
    .project-tasks {
      min-block-size: 0;
      overflow: clip;
    }

    .project-list {
      display: flex;
      flex-direction: column;
    }

    .project-list-nav,
    .tasks-scroll {
      flex: 1;
      min-block-size: 0;
      overflow-x: clip;
      overflow-y: auto;
      scrollbar-width: none;
    }

    .project-list-nav::-webkit-scrollbar,
    .tasks-scroll::-webkit-scrollbar {
      display: none;
    }
  }

  [data-layout-label] {
    position: relative;
    outline: 1.5px dashed color-mix(in oklab, var(--destructive) 68%, transparent);
    outline-offset: -1.5px;
  }

  [data-label-placement="center"]::before {
    inset-inline: 0;
    width: max-content;
    margin-inline: auto;
  }

  [data-layout-label]::before {
    content: attr(data-layout-label);
    position: absolute;
    inset-block-start: 0;
    inset-inline-start: 0.35rem;
    z-index: 3;
    max-inline-size: calc(100% - 0.7rem);
    overflow: hidden;
    padding: 0.24rem 0.5rem;
    border-radius: 0.45rem;
    background: var(--foreground);
    color: var(--background);
    font-size: 0.8125rem;
    font-weight: 750;
    line-height: 1.1;
    pointer-events: none;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .project-page::after {
    content: "Project canvas";
    position: absolute;
    inset-block-end: 0.45rem;
    inset-inline-end: 0.55rem;
    z-index: 3;
    padding: 0.24rem 0.5rem;
    border-radius: 0.45rem;
    background: var(--foreground);
    color: var(--background);
    font-size: 0.8125rem;
    font-weight: 750;
    line-height: 1.1;
    pointer-events: none;
  }
</style>
