<script lang="ts">
  import { createQuery } from "@tanstack/svelte-query";
  import { page } from "$app/state";
  import { browser } from "$app/environment";
  import { goto } from "$app/navigation";
  import { toast } from "$lib/notifications";
  import { taskApi } from "$lib/task-manager/api.js";
  import {
    listAllProjectMembers,
    listMyTasks,
    listTasks,
    updateProject,
  } from "$lib/api/project-tasks";
  import { toPaginatedResult } from "$lib/api/index.js";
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
  import ProjectTaskTable from "$lib/components/task-manager/project-task-table.svelte";
  import ProjectKanban from "$lib/components/task-manager/project-kanban.svelte";
  import TaskDetailModal from "$lib/components/task-manager/task-detail-modal.svelte";
  import { useAppState } from "$lib/app-state.svelte.js";
  import ProjectFormModal from "$lib/components/project-form-modal.svelte";
  import ViewSettingsDialog from "$lib/components/task-manager/view-settings-dialog.svelte";
  import DataTableToolbar from "$lib/components/data-table-toolbar.svelte";
  import {
    PROJECT_TYPE_LABELS,
    projectTypeOf,
  } from "$lib/task-manager/project-types.js";

  import MoreVerticalIcon from "@lucide/svelte/icons/more-vertical";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import SettingsIcon from "@lucide/svelte/icons/settings";
  import UserPlusIcon from "@lucide/svelte/icons/user-plus";
  import SlidersHorizontalIcon from "@lucide/svelte/icons/sliders-horizontal";
  import XIcon from "@lucide/svelte/icons/x";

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
  let statusFilters = $state<string[]>([]);
  let assigneeFilter = $state<string[]>([]);
  let assigneePopoverOpen = $state(false);
  let statusPopoverOpen = $state(false);
  let tasksPage = $state(1);
  let tasksPageSize = $state(25);
  let viewMode = $state<"table" | "kanban">("table");
  let detailOpen = $state(false);
  let configOpen = $state(false);
  let configInitialTab = $state<"details" | "members">("details");
  let viewSettingsOpen = $state(false);
  let canManageWorkspace = $state(false);
  const tasksQuery = createQuery(() => ({
    queryKey: queryKeys.tasks.project(
      appState.user?.id ?? "anonymous",
      appState.workspaceContext?.active_workspace_id ?? "global",
      projectId,
      tasksPage,
      tasksPageSize,
      appliedSearch,
      statusFilters.join(","),
      assigneeFilter.join(","),
    ),
    queryFn: async () => {
      const query = {
        project_id: projectId === "all" ? undefined : projectId,
        states: statusFilters.length ? statusFilters : undefined,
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
    enabled: browser && viewMode === "table" && Boolean(appState.user?.id),
  }));
  // Kanban needs every matching task, not just the current table page.
  const kanbanTasksQuery = createQuery(() => ({
    queryKey: [
      "tasks",
      "kanban",
      appState.user?.id ?? "anonymous",
      appState.workspaceContext?.active_workspace_id ?? "global",
      projectId,
      appliedSearch,
      statusFilters.join(","),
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
      appState.workspaceContext?.active_workspace_id ?? "global",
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
      (assigneePopoverOpen || (detailOpen && !canManageWorkspace)),
    staleTime: 60_000,
  }));
  const workspaceUsersQuery = createQuery(() => ({
    queryKey: [
      "workspace-users",
      appState.user?.id ?? "anonymous",
      appState.workspaceContext?.active_workspace_id ?? "global",
    ],
    queryFn: () => refCache.getUsers(),
    enabled:
      browser &&
      canManageWorkspace &&
      (detailOpen ||
        configOpen ||
        (assigneePopoverOpen && projectId === "all")),
    staleTime: 60_000,
  }));
  let tasksTotal = $state(0);
  let loadedProjectId = $state("");
  let detailTaskId = $state<string | null>(null);
  let newTaskDraft = $state<Task | null>(null);
  const canCreateTask = $derived(
    canManageWorkspace && (projectId !== "all" || projects.length > 0),
  );
  const selectedProject = $derived(
    projectId === "all"
      ? {
          id: "all",
          name: "All Tasks",
          color: "var(--color-base-content)",
          icon: "layers",
          manager_id: "",
          project_type: "general" as const,
        }
      : projects.find((p) => p.id === projectId) || {
          id: projectId,
          name: browser ? projectId : "Loading...",
          color: "var(--color-base-content)",
          icon: "layers",
          manager_id: "",
          project_type: "general" as const,
        },
  );
  const STATUS_FILTERS: { value: string; label: string }[] = [
    { value: "to_do", label: "To Do" },
    { value: "in_progress", label: "In Progress" },
    { value: "for_review", label: "For Review" },
    { value: "approved", label: "Approved" },
    { value: "closed", label: "Closed" },
  ];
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
    if (canManageWorkspace) return users;
    return appState.user ? [{ ...appState.user, is_active: true }] : [];
  });
  const assigneeOptionsLoading = $derived(
    assigneeOptions.length === 0 &&
      (projectId === "all"
        ? canManageWorkspace && workspaceUsersQuery.isPending
        : projectAssigneesQuery.isPending),
  );
  const assigneeOptionsError = $derived(
    assigneeOptions.length === 0 &&
      (projectId === "all"
        ? canManageWorkspace && workspaceUsersQuery.isError
        : projectAssigneesQuery.isError),
  );
  $effect(() => {
    if (canManageWorkspace && workspaceUsersQuery.data) {
      users = workspaceUsersQuery.data;
    }
    if (projectId === "all" || !projectAssigneesQuery.data) return;
    if (!canManageWorkspace) users = projectAssigneeUsers;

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
      canManageWorkspace = Boolean(boot?.workspace_context?.can_manage);
      const projectMembersRequest =
        projectId !== "all" && canManageWorkspace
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

  function setStatusFilter(value: string, selected: boolean) {
    const nextStatuses = new Set(statusFilters);
    if (selected) nextStatuses.add(value);
    else nextStatuses.delete(value);
    statusFilters = [...nextStatuses].sort();
    setTasksPage(1);
  }

  function clearStatusFilters() {
    statusFilters = [];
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
    if (
      !confirm(
        `Close project "${selectedProject.name}"? This is a destructive action.`,
      )
    )
      return;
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
    statusPopoverOpen = false;
    tasksPage = appState.tablePage("project-tasks", projectId);
    void loadData();
  });
</script>

<div class="flex flex-col gap-6">
  <header class="flex flex-wrap items-center justify-between gap-4">
    <div class="flex min-w-0 flex-wrap items-center gap-2.5">
      <span
        class="size-3 rounded-full"
        style:background-color={selectedProject.color}
      ></span>
      <h1 class="text-2xl font-bold tracking-tight">
        {selectedProject.name}
      </h1>
      {#if projectId !== "all" && projects.some((project) => project.id === projectId)}
        <div class="badge badge-soft badge-primary hidden sm:inline-flex">
          {PROJECT_TYPE_LABELS[projectTypeOf(selectedProject.project_type)]}
        </div>
      {/if}
    </div>
    <div class="flex flex-wrap items-center gap-2">
      {#if canManageWorkspace}
        <button
          type="button"
          onclick={addTask}
          disabled={loading || !canCreateTask}
          aria-label="Add Task"
          class="btn btn-primary btn-sm"
        >
          <PlusIcon size={16} aria-hidden="true" />
          <span class="hidden sm:inline">Add Task</span>
        </button>
      {/if}
      {#if browser && projectId !== "all" && canManageWorkspace}
        <DropdownMenu.Root>
          <DropdownMenu.Trigger>
            <button
              type="button"
              aria-label="More Project Actions"
              title="More Project Actions"
              class="btn btn-outline border-base-300 btn-sm btn-square"
            >
              <MoreVerticalIcon size={16} aria-hidden="true" />
            </button>
          </DropdownMenu.Trigger>
          <DropdownMenu.Content class="w-48" align="end">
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
            <DropdownMenu.Item onclick={closeProject} class="text-error">
              <XIcon class="size-4" />
              Close Project
            </DropdownMenu.Item>
          </DropdownMenu.Content>
        </DropdownMenu.Root>
      {/if}
    </div>
  </header>

  <div class="flex flex-col gap-3">
    <DataTableToolbar
      label="Filter Project Tasks"
      searchLabel="Search Tasks"
      placeholder="Search tasks..."
      value={searchQuery}
      onsearch={(value) => {
        searchQuery = value;
        queueSearch();
      }}
    >
      <div class="flex flex-wrap items-center gap-2">
        <select
          class="select select-sm select-bordered w-40"
          bind:value={viewMode}
          aria-label="Task view"
        >
          <option value="table">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              class="lucide lucide-sheet preview-icon"
            >
              <rect width="18" height="18" x="3" y="3" rx="2" ry="2" /><line
                x1="3"
                x2="21"
                y1="9"
                y2="9"
              /><line x1="3" x2="21" y1="15" y2="15" /><line
                x1="9"
                x2="9"
                y1="9"
                y2="21"
              /><line x1="15" x2="15" y1="9" y2="21" />
            </svg>Table
          </option>
          <option value="kanban">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              class="lucide lucide-kanban preview-icon"
            >
              <path d="M5 3v14" /><path d="M12 3v8" /><path d="M19 3v18" />
            </svg>Kanban
          </option>
        </select>
        <button
          type="button"
          class="btn btn-sm btn-soft"
          {...{ popovertarget: "project-assignee-filter-popover" } as any}
          aria-haspopup="dialog"
          aria-controls="project-assignee-filter-popover"
          aria-expanded={assigneePopoverOpen}
        >
          Assigned To
          {#if assigneeFilter.length > 0}
            <div class="badge badge-sm badge-error text-white rounded-full">
              {assigneeFilter.length}
            </div>
          {/if}
        </button>
        <button
          type="button"
          class="btn btn-sm btn-soft"
          {...{ popovertarget: "project-status-filter-popover" } as any}
          aria-haspopup="dialog"
          aria-controls="project-status-filter-popover"
          aria-expanded={statusPopoverOpen}
        >
          All Status
          {#if statusFilters.length > 0}
            <div class="badge badge-sm badge-error text-white rounded-full">
              {statusFilters.length}
            </div>
          {/if}
        </button>

        <div
          id="project-assignee-filter-popover"
          class="project-filter-popover rounded-box border border-base-300 bg-base-100 p-3 shadow-lg"
          style="--project-filter-popover-max-inline-size: 20rem"
          {...{ popover: "auto" } as any}
          role="dialog"
          aria-label="Filter tasks by assignee"
          ontoggle={(event) => {
            assigneePopoverOpen = (event as ToggleEvent).newState === "open";
          }}
        >
          {#if assigneeOptionsLoading}
            <p class="text-sm text-base-content/70" role="status">
              {projectId === "all"
                ? "Loading users..."
                : "Loading project users..."}
            </p>
          {:else if assigneeOptionsError}
            <div class="flex flex-col items-start gap-2">
              <p class="text-sm text-base-content/70">
                {projectId === "all"
                  ? "Could not load users."
                  : "Could not load project users."}
              </p>
              <button
                type="button"
                class="btn btn-sm btn-ghost"
                onclick={() =>
                  void (projectId === "all"
                    ? workspaceUsersQuery.refetch()
                    : projectAssigneesQuery.refetch())}
              >
                Try again
              </button>
            </div>
          {:else if assigneeOptions.length === 0}
            <p class="text-sm text-base-content/70">
              {projectId === "all"
                ? "No users found."
                : "No project users found."}
            </p>
          {:else}
            <form
              class="filter flex max-w-full flex-wrap content-start gap-1"
              aria-label="Filter tasks by assignee"
              onsubmit={(event) => event.preventDefault()}
              onreset={(event) => {
                event.preventDefault();
                clearAssigneeFilters();
              }}
            >
              {#each assigneeOptions as user (user.id)}
                <input
                  class="btn btn-sm btn-soft"
                  type="checkbox"
                  name="task-assignee-filter"
                  value={user.id}
                  aria-label={user.full_name || user.username || user.email}
                  checked={assigneeFilter.includes(user.id)}
                  onchange={(event) =>
                    setAssigneeFilter(user.id, event.currentTarget.checked)}
                />
              {/each}
              <input
                class="btn btn-square btn-sm btn-soft"
                type="reset"
                value="×"
                aria-label="Clear assignee filters"
                disabled={assigneeFilter.length === 0}
              />
            </form>
          {/if}
        </div>

        <div
          id="project-status-filter-popover"
          class="project-filter-popover rounded-box border border-base-300 bg-base-100 p-3 shadow-lg"
          style="--project-filter-popover-max-inline-size: 16rem"
          {...{ popover: "auto" } as any}
          role="dialog"
          aria-label="Filter tasks by status"
          ontoggle={(event) => {
            statusPopoverOpen = (event as ToggleEvent).newState === "open";
          }}
        >
          <form
            class="filter flex max-w-full flex-wrap content-start gap-1"
            aria-label="Filter tasks by status"
            onsubmit={(event) => event.preventDefault()}
            onreset={(event) => {
              event.preventDefault();
              clearStatusFilters();
            }}
          >
            {#each STATUS_FILTERS as filter (filter.value)}
              <input
                class="btn btn-sm btn-soft"
                type="checkbox"
                name="task-status-filter"
                value={filter.value}
                aria-label={filter.label}
                checked={statusFilters.includes(filter.value)}
                onchange={(event) =>
                  setStatusFilter(filter.value, event.currentTarget.checked)}
              />
            {/each}
            <input
              class="btn btn-square btn-sm btn-soft"
              type="reset"
              value="×"
              aria-label="Clear status filters"
              disabled={statusFilters.length === 0}
            />
          </form>
        </div>
      </div>
    </DataTableToolbar>
    {#if viewMode === "kanban"}
      {#if kanbanTasksQuery.isError}
        <div
          class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-error/20 bg-error/5 px-4 py-3 text-error"
          role="alert"
        >
          <p>Tasks could not be loaded.</p>
          <button
            type="button"
            class="btn btn-ghost btn-sm"
            onclick={() => void kanbanTasksQuery.refetch()}
          >
            Try Again
          </button>
        </div>
      {:else}
        <ProjectKanban
          tasks={kanbanTasks}
          loading={kanbanLoading}
          {taskTypes}
          onOpen={openTask}
        />
      {/if}
    {:else}
      <ProjectTaskTable
        {tasks}
        {loading}
        {taskTypes}
        onOpen={openTask}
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

<TaskDetailModal
  bind:open={detailOpen}
  taskId={detailTaskId}
  newTask={newTaskDraft}
  {projects}
  {taskTypes}
  {taskCategories}
  {members}
  {users}
  onTaskUpdated={loadData}
  {onTaskCreated}
  {onTaskDeleted}
  formId="submit-work-project"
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

<style>
  .project-filter-popover {
    inline-size: fit-content;
    min-inline-size: min(12rem, calc(100vw - 2rem));
    max-inline-size: min(
      var(--project-filter-popover-max-inline-size, 20rem),
      calc(100vw - 2rem)
    );
    max-height: min(70dvh, 30rem);
    overflow: auto;
  }

  @supports (position-area: block-end) {
    .project-filter-popover {
      inset: auto;
      margin: 0;
      position-area: block-end span-inline-end;
      position-try-fallbacks:
        flip-block,
        flip-inline,
        flip-block flip-inline;
    }
  }

  @supports not (position-area: block-end) {
    .project-filter-popover {
      position: fixed;
      inset: auto 1rem 1rem;
      margin: 0 auto;
    }
  }
</style>
