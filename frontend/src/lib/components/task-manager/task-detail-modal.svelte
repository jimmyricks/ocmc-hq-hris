<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";
  import { createFormErrors } from "$lib/forms/validation.svelte.js";
  import FormError from "$lib/components/form-error.svelte";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { Input } from "$lib/components/ui/input/index.js";
  import * as Select from "$lib/components/ui/select/index.js";
  import { browser } from "$app/environment";
  import { toast } from "svelte-sonner";
  import { taskApi } from "$lib/task-manager/api.js";
  import * as projectTasks from "$lib/api/project-tasks";
  import { listAllProjectMembers } from "$lib/api/project-tasks";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { lookupUsers } from "$lib/api/users";
  import { getTaskWorkflowProgress, transitionTask } from "$lib/api/workflow";
  import { dispatchEntityInvalidation } from "$lib/entity-sync.js";
  import { listTaskComments } from "$lib/api/comments";
  import { getTaskActivity, type TaskActivity } from "$lib/api/project-tasks";
  import type {
    ApprovalDecision,
    Comment,
    Project,
    ProjectMember,
    Task,
    TaskAssignment,
    TaskSubmission,
    TaskSummary,
    TaskType,
    TaskCategory,
    User,
    WorkflowProgress,
    WorkflowTransition,
  } from "$lib/task-manager/types.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import {
    PRIORITY_META,
    priorityOf,
    stateBadge,
    stateIcon,
    WORKFLOW_STATE_META,
    submissionModeOf,
    formatDueDate,
    taskState,
    hasSubtasks,
    isApprovalTransition,
  } from "$lib/task-manager/utils.js";

  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as Drawer from "$lib/components/ui/drawer/index.js";
  import { MediaQuery } from "svelte/reactivity";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import * as ToggleGroup from "$lib/components/ui/toggle-group/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import DatePicker from "$lib/components/ui/date-picker.svelte";
  import UserCombobox from "$lib/components/user-combobox.svelte";
  import * as DropdownMenu from "$lib/components/ui/dropdown-menu/index.js";
  import TaskCommentsTab from "$lib/components/task-manager/task-comments-tab.svelte";
  import SubtaskSection from "$lib/components/task-manager/subtask-section.svelte";
  import {
    PROJECT_TYPE_LABELS,
    projectTypeOf,
  } from "$lib/task-manager/project-types.js";
  import { cn } from "$lib/utils.js";

  import PlayIcon from "$lib/components/icons/hero/play.svelte";
  import SendIcon from "$lib/components/icons/hero/paper-airplane.svelte";
  import CheckIcon from "$lib/components/icons/hero/check.svelte";
  import XIcon from "$lib/components/icons/hero/x-mark.svelte";
  import RefreshCwIcon from "$lib/components/icons/hero/arrow-path.svelte";
  import LockIcon from "$lib/components/icons/hero/lock-closed.svelte";
  import ExternalLinkIcon from "$lib/components/icons/hero/arrow-top-right-on-square.svelte";
  import ChevronDownIcon from "$lib/components/icons/hero/chevron-down.svelte";
  import FileTextIcon from "@lucide/svelte/icons/file-text";
  import MessageSquareIcon from "@lucide/svelte/icons/message-square";

  interface Props {
    open?: boolean;
    taskId: string | null;
    /** When set, the modal opens in "new task" create mode with these defaults. */
    newTask?: Task | null;
    projects?: Project[];
    taskTypes?: TaskType[];
    taskCategories?: TaskCategory[];
    members?: ProjectMember[];
    users?: User[];
    onTaskUpdated?: () => void;
    onTaskCreated?: (task: Task) => void;
    onTaskDeleted?: (id: string) => void;
    /** Open another task in this modal (used for subtask rows). */
    onOpenTask?: (id: string) => void;
    formId?: string;
  }

  let {
    open = $bindable(false),
    taskId,
    newTask = null,
    projects = [],
    taskTypes: taskTypesProp = [],
    taskCategories: taskCategoriesProp = [],
    members: membersProp = [],
    users: usersProp = [],
    onTaskUpdated,
    onTaskCreated,
    onTaskDeleted,
    onOpenTask,
    formId = "submit-work-form",
  }: Props = $props();

  const appState = useAppState();
  const isMobile = new MediaQuery("max-width: 49.999rem");
  const Ui = $derived(isMobile.current ? Drawer : Dialog);
  const currentUser = $derived(appState.user);
  let task = $state<Task | null>(null);
  let project = $state<Project | null>(null);
  let taskTypes = $state<TaskType[]>([]);
  let taskCategories = $state<TaskCategory[]>([]);
  let assignments = $state<TaskAssignment[]>([]);
  let submissions = $state<TaskSubmission[]>([]);
  let comments = $state<Comment[]>([]);
  let members = $state<ProjectMember[]>([]);
  let users = $state<User[]>([]);
  let workflowProgress = $state<WorkflowProgress | null>(null);
  let workflowActions = $state<WorkflowTransition[]>([]);
  let subtaskCounts = $state<Record<string, number>>({});
  let deliverable = $state<TaskSummary | null>(null);
  let loading = $state(true);
  let error = $state("");
  let activeTab = $state("details");
  // Create mode
  let isNew = $derived(!!newTask);
  let selectedAssigneeId = $state<string>("");
  let deleteConfirm = $state(false);

  // Editable draft of the task
  const emptyTask: Task = {
    id: "",
    project_id: "",
    task_type_id: "",
    title: "",
    description: "",
    status: "to_do",
    priority: "medium",
    payroll_locked: false,
    links: [],
    subtask_count: 0,
    comment_count: 0,
  };
  function normalizeTaskDraft(task: Partial<Task> = {}): Task {
    return {
      ...emptyTask,
      ...task,
      description: task.description ?? "",
    };
  }

  let draft = $state<Task>(normalizeTaskDraft());

  let saving = $state(false);
  let dueDateInput = $state("");

  // Create-mode starting deliverable
  let createDeliverableLink = $state("");
  let createDeliverableContent = $state("");

  // Submit-work dialog (text-mode tasks only)
  let submitOpen = $state(false);
  let content = $state("");
  let submitting = $state(false);

  // Review dialog
  let reviewOpen = $state(false);
  let reviewDecision = $state<ApprovalDecision | "">("approved");
  let reviewRemarks = $state("");
  let reviewing = $state(false);
  let reviewSubmission = $state<TaskSubmission | null>(null);
  let transitionBusy = $state(false);
  let lastOwnMutationAt = 0;

  const draftProject = $derived(
    project ?? projects.find((candidate) => candidate.id === draft.project_id) ?? null,
  );
  const projectDisplayName = $derived(task?.project_name ?? project?.name ?? "");
  const isSubtask = $derived(
    Boolean((task as { parent_task_id?: string | null } | null)?.parent_task_id),
  );
  // Subtasks exist only on Album / EP song tasks — never on General or
  // Event projects, and not on a subtask itself.
  const showSubtasks = $derived(
    !isNew &&
      Boolean(task) &&
      projectTypeOf(draftProject?.project_type) === "album_ep" &&
      !isSubtask,
  );
  const fallbackSubtaskCount = $derived(
    task?.id ? (subtaskCounts[task.id] ?? 0) : 0,
  );
  const subtaskApprovalLocked = $derived(
    !isSubtask && hasSubtasks(task, fallbackSubtaskCount),
  );
  const visibleWorkflowActions = $derived(
    workflowActions.filter(
      (transition) =>
        !(subtaskApprovalLocked && isApprovalTransition(transition)),
    ),
  );
  let isPM = $derived(
    appState.isSystemAdmin ||
      draftProject?.manager_id === currentUser?.id ||
      members.some(
        (member) =>
          member.user_id === currentUser?.id &&
          member.role === "manager" &&
          member.is_active !== false,
      ),
  );
  let myAssignment = $derived(
    assignments.find(
      (a) => a.user_id === currentUser?.id && a.is_active !== false,
    ),
  );
  let isAssignee = $derived(!!myAssignment);

  let stateValue = $derived(task ? taskState(task) : null);
  let badge = $derived.by(() => {
    if (!task) return null;
    const meta = stateBadge({
      workflow_state: task.workflow_state,
      status: task.status,
    });
    return {
      ...meta,
      label: workflowProgress?.node?.current_state_label ?? meta.label,
    };
  });
  let isForReview = $derived(
    stateValue === "for_review" ||
      stateValue === "for_approval" ||
      stateValue === "submitted",
  );
  let isClosed = $derived(
    stateValue === "closed" || stateValue === "cancelled",
  );
  let isPayrollLocked = $derived(Boolean(task?.payroll_locked));
  let canEditTask = $derived(appState.can("task", "can_update"));
  let canDeleteTask = $derived(
    Boolean(task) &&
      appState.can("task", "can_delete") &&
      !isPayrollLocked &&
      ["to_do", "in_progress", "draft", "draft_assigned", "pending"].includes(
        stateValue ?? "",
      ),
  );
  // Only supervisors (project managers/admins) edit task details; employees
  // interact through submission and comments.
  let fieldsLocked = $derived(
    isForReview || isClosed || isPayrollLocked || (!isNew && !canEditTask),
  );
  let taskTypeLocked = $derived(fieldsLocked || stateValue === "approved");
  let assigneeDisabled = $derived(
    (isNew && !canEditTask) || (!isNew && (fieldsLocked || !canEditTask || saving)),
  );
  let submissionMode = $derived(
    submissionModeOf(
      taskTypes.find(
        (tt) => tt.id === (draft.task_type_id || task?.task_type_id),
      )?.submission_mode ?? deliverable?.submission_mode,
    ),
  );
  let activity = $state<TaskActivity | null>(null);

  // Dirty check: the draft against the last loaded/saved task snapshot. The
  // footer save/cancel actions only appear once something actually changed.
  const baselineDraft = $derived(task ? normalizeTaskDraft(task) : null);
  const formDirty = $derived.by(() => {
    if (!baselineDraft || isNew) return false;
    const dateOf = (value?: string | null) => (value ? value.split("T")[0] : "");
    const assigneeDirty =
      Boolean(selectedAssigneeId) && selectedAssigneeId !== activeAssigneeId;
    return (
      (draft.title ?? "") !== (baselineDraft.title ?? "") ||
      (draft.description ?? "") !== (baselineDraft.description ?? "") ||
      priorityOf(draft.priority) !== priorityOf(baselineDraft.priority) ||
      (draft.task_type_id ?? "") !== (baselineDraft.task_type_id ?? "") ||
      (draft.category_id ?? "") !== (baselineDraft.category_id ?? "") ||
      dateOf(draft.due_date) !== dateOf(baselineDraft.due_date) ||
      assigneeDirty
    );
  });

  function humanizeSlug(slug: string | null | undefined): string {
    return (slug ?? "").replace(/[_-]+/g, " ").trim();
  }

  function activityActionText(entry: {
    action: string | null;
    previous_state: string | null;
    next_state: string;
  }): string {
    const verbs: Record<string, string> = {
      start: "started work",
      begin: "started work",
      submit: "submitted for review",
      submit_for_review: "submitted for review",
      approve: "approved the submission",
      revise: "sent it back for revision",
      request_changes: "requested changes",
      reject: "rejected the submission",
      close: "closed the task",
      reopen: "reopened the task",
      cancel: "cancelled the task",
      assign: "assigned the task",
    };
    if (entry.action && verbs[entry.action]) return verbs[entry.action];
    if (entry.previous_state) {
      return `moved it from ${humanizeSlug(entry.previous_state)} to ${humanizeSlug(entry.next_state)}`;
    }
    return `set it to ${humanizeSlug(entry.next_state)}`;
  }

  function activityTimestamp(iso: string): string {
    return new Date(iso).toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  }

  let reviewableSubmission = $derived(
    submissions.find(
      (s) => s.status === "submitted" || s.status === "under_review",
    ),
  );

  const decisionLabel: Record<ApprovalDecision, string> = {
    approved: "Approve",
    rejected: "Reject",
    needs_revision: "Request Revision",
  };

  const reviewDecisionEntries = $derived(
    Object.entries(decisionLabel).filter(
      ([decision]) => !(subtaskApprovalLocked && decision === "approved"),
    ),
  );

  $effect(() => {
    if (subtaskApprovalLocked && reviewDecision === "approved") {
      reviewDecision = "";
    }
  });

  let due = $derived(formatDueDate(draft.due_date));
  let priorityMeta = $derived(PRIORITY_META[priorityOf(draft.priority)]);

  // Primary active assignee for existing tasks (first active assignment)
  let activeAssigneeId = $derived(
    assignments.find((a) => a.is_active !== false)?.user_id ?? "",
  );

  // Reset + load when taskId or newTask changes
  $effect(() => {
    if (!browser || !open) return;
    activeTab = "details";
    deleteConfirm = false;
    submitOpen = false;
    content = "";
    reviewOpen = false;
    reviewSubmission = null;
    reviewDecision = "approved";
    reviewRemarks = "";
    if (newTask) {
      // Create mode — use props for types/categories/users, no API load
      task = null;
      createDeliverableLink = "";
      createDeliverableContent = "";
      draft = normalizeTaskDraft(newTask);
      // Employees can only assign tasks to themselves, so pre-select them.
      selectedAssigneeId = currentUser?.roles.includes("employee")
        ? currentUser.id
        : "";
      taskTypes = taskTypesProp;
      taskCategories = taskCategoriesProp;
      users = mergeUsers(
        usersProp,
        currentUser ? [{ ...currentUser, is_active: true }] : [],
      );
      members = membersProp;
      assignments = [];
      submissions = [];
      comments = [];
      loading = false;
      error = "";
      dueDateInput = newTask.due_date ? newTask.due_date.split("T")[0] : "";
    } else if (taskId) {
      load();
    }
  });

  $effect(() => {
    if (!browser || !open || !isNew) return;
    const projectId = draft.project_id;
    if (!projectId) {
      members = [];
      return;
    }
    let cancelled = false;
    void listAllProjectMembers(projectId)
      .then((projectMembers) => {
        if (!cancelled) members = projectMembers;
      })
      .catch(() => {
        if (!cancelled) members = [];
      });
    return () => {
      cancelled = true;
    };
  });

  function mergeUsers(...lists: User[][]): User[] {
    const merged = new Map<string, User>();
    for (const list of lists) {
      for (const user of list) merged.set(user.id, user);
    }
    return [...merged.values()];
  }

  async function load(silent = false) {
    if (!taskId) return;
    if (!silent) loading = true;
    error = "";
    try {
      const { data: t } = await projectTasks.getTask(taskId);
      task = t;
      draft = normalizeTaskDraft(t);
      // Only fetch task-specific data (assignments, submissions, comments).
      // Reference data (users, task_types, task_categories) comes from props
      // or the shared ref-cache — no redundant API calls.
      const [a, subs, cmts, act, prog, del, types, cats] = await Promise.all([
        projectTasks
          .listTaskAssignments(taskId)
          .then((res) => res.data)
          .catch(() => [] as TaskAssignment[]),
        projectTasks
          .listTaskSubmissions(taskId)
          .then((res) => res.data)
          .catch(() => [] as TaskSubmission[]),
        listTaskComments(taskId).catch(() => [] as Comment[]),
        getTaskActivity(taskId).catch(() => null as TaskActivity | null),
        getTaskWorkflowProgress(taskId)
          .then((res) => res.data)
          .catch(() => null as WorkflowProgress | null),
        projectTasks
          .getTaskDeliverable(taskId)
          .then((res) => res.data)
          .catch(() => null as TaskSummary | null),
        taskTypesProp.length > 0
          ? Promise.resolve(taskTypesProp)
          : refCache.getTaskTypes().catch(() => [] as TaskType[]),
        taskCategoriesProp.length > 0
          ? Promise.resolve(taskCategoriesProp)
          : refCache.getTaskCategories().catch(() => [] as TaskCategory[]),
      ]);
      assignments = a ?? [];
      selectedAssigneeId =
        assignments.find((assignment) => assignment.is_active !== false)
          ?.user_id ?? "";
      submissions = subs ?? [];
      comments = cmts ?? [];
      activity = act ?? null;
      deliverable = del ?? null;
      users = mergeUsers(
        usersProp,
        currentUser ? [{ ...currentUser, is_active: true }] : [],
      );
      taskTypes = types ?? [];
      taskCategories = cats ?? [];
      workflowProgress = prog;
      workflowActions =
        prog?.node?.next_actions ??
        (await taskApi
          .getAvailableWorkflowTransitions("task", taskState(t), taskId)
          .catch(() => [] as WorkflowTransition[]));
      project = projects.find((p) => p.id === t.project_id) ?? null;
      if (project?.id) {
        const projectMembers = membersProp.length
          ? membersProp
          : await listAllProjectMembers(project.id).catch(
              () => [] as ProjectMember[],
            );
        members = projectMembers;
      }
      dueDateInput = t.due_date ? t.due_date.split("T")[0] : "";
    } catch (err: any) {
      error = err.message || "Failed to load task";
    } finally {
      loading = false;
    }
  }

  function applyTaskSnapshot(updated: Task) {
    task = { ...(task ?? {}), ...updated } as Task;
    draft = normalizeTaskDraft(task);
    dueDateInput = task.due_date ? task.due_date.split("T")[0] : "";
  }

  async function refreshAfterAssignment() {
    if (!taskId) return;
    const [{ data: latest }, assignmentPage, prog] = await Promise.all([
      projectTasks.getTask(taskId),
      projectTasks
        .listTaskAssignments(taskId)
        .then((res) => res.data)
        .catch(() => [] as TaskAssignment[]),
      getTaskWorkflowProgress(taskId)
        .then((res) => res.data)
        .catch(() => null as WorkflowProgress | null),
    ]);
    applyTaskSnapshot(latest as Task);
    assignments = assignmentPage ?? [];
    selectedAssigneeId =
      assignments.find((assignment) => assignment.is_active !== false)?.user_id ??
      "";
    workflowProgress = prog;
    workflowActions =
      prog?.node?.next_actions ??
      (await taskApi
        .getAvailableWorkflowTransitions("task", taskState(latest as Task), taskId)
        .catch(() => [] as WorkflowTransition[]));
  }

  // Live refresh: when another actor changes this task (state moves,
  // submissions, comments), reload silently — but never clobber an
  // in-progress edit.
  $effect(() => {
    if (!browser || !open || newTask) return;
    return subscribeEntityInvalidation(
      (entity) =>
        entity.startsWith("task") || entity === "oc_comment",
      () => {
        if (saving || transitionBusy || !taskId) return;
        if (Date.now() - lastOwnMutationAt < 1200) return;
        const draftDirty =
          task &&
          JSON.stringify(draft) !== JSON.stringify(normalizeTaskDraft(task));
        if (!draftDirty) void load(true);
      },
      500,
    );
  });

  function userName(id: string): string {
    if (task?.assignee_user_id === id && task.assignee_name) {
      return task.assignee_name;
    }
    const u = users.find((x) => x.id === id);
    if (u) return u.full_name || u.username || u.email;
    return id;
  }

  let eligibility = $state<Array<{ user_id: string; task_type_id: string }>>(
    [],
  );
  let eligibilityLoaded = $state(false);
  let eligibilityUnavailable = $state(false);
  let eligibilityRequest = 0;

  async function loadEligibility() {
    const request = ++eligibilityRequest;
    try {
      const rows = await taskApi.getEligibility();
      if (request !== eligibilityRequest) return;
      eligibility = rows;
      eligibilityLoaded = true;
      eligibilityUnavailable = false;
    } catch {
      if (request !== eligibilityRequest) return;
      eligibility = [];
      eligibilityLoaded = true;
      eligibilityUnavailable = true;
    }
  }

  $effect(() => {
    if (!browser || !open) return;
    void loadEligibility();
    return subscribeEntityInvalidation(
      (entity) => entity === "user_task_rate",
      () => void loadEligibility(),
      100,
    );
  });

  function isEligible(userId: string, taskTypeId: string) {
    if (!eligibilityLoaded || eligibilityUnavailable) return true;
    return eligibility.some(
      (row) => row.user_id === userId && row.task_type_id === taskTypeId,
    );
  }

  const currentProjectType = $derived(projectTypeOf(draftProject?.project_type));
  const projectScopedTaskTypes = $derived(
    taskTypes.filter(
      (taskType) =>
        !taskType.project_type || taskType.project_type === currentProjectType,
    ),
  );
  const assignableTaskTypes = $derived(
    selectedAssigneeId
      ? projectScopedTaskTypes.filter((tt) => isEligible(selectedAssigneeId, tt.id))
      : projectScopedTaskTypes,
  );
  const selectableTaskTypes = $derived.by(() => {
    const options = [...assignableTaskTypes];
    const currentId = draft.task_type_id || task?.task_type_id;
    if (currentId && !options.some((taskType) => taskType.id === currentId)) {
      const currentType = taskTypes.find((taskType) => taskType.id === currentId);
      if (currentType) options.push(currentType);
    }
    return options;
  });
  const scopedTaskTypeOptions = $derived(
    selectableTaskTypes.filter(
      (taskType) => taskType.project_type === currentProjectType,
    ),
  );
  const sharedTaskTypeOptions = $derived(
    selectableTaskTypes.filter((taskType) => !taskType.project_type),
  );
  const legacyTaskTypeOptions = $derived(
    selectableTaskTypes.filter(
      (taskType) =>
        taskType.project_type && taskType.project_type !== currentProjectType,
    ),
  );

  function searchAssignableUsers(search: string) {
    const projectId = draft.project_id || project?.id;
    if (!projectId) return Promise.resolve([]);
    const taskTypeId = draft.task_type_id || task?.task_type_id;
    return lookupUsers({ search, projectId, pageSize: 5 }).then((found) =>
      taskTypeId
        ? found.filter((user) => isEligible(user.id, taskTypeId))
        : found,
    );
  }

  function selectAssignee(user: User) {
    users = mergeUsers(users, [user]);
  }

  function userInitials(id: string): string {
    const name = userName(id);
    return name
      .split(" ")
      .map((p) => p[0])
      .filter(Boolean)
      .slice(0, 2)
      .join("")
      .toUpperCase();
  }

  function onDateChange(value: string) {
    dueDateInput = value;
    draft.due_date = value ? `${value}T00:00:00` : undefined;
  }

  const detailErrors = createFormErrors();

  async function handleSave() {
    lastOwnMutationAt = Date.now();
    detailErrors.clearAll();
    if (!detailErrors.requireText("title", draft.title, "Task name")) {
      return;
    }
    const startingLink = createDeliverableLink.trim();
    const startingContent = createDeliverableContent.trim();
    if (isNew && startingLink) {
      try {
        const parsed = new URL(startingLink);
        if (!["http:", "https:"].includes(parsed.protocol)) throw new Error();
      } catch {
        detailErrors.errors.deliverable_url = "Enter a valid URL, including https://";
        return;
      }
    }
    saving = true;
    try {
      if (isNew) {
        const { data: created } = await projectTasks.createTask(
          {
            project_id: draft.project_id ?? "",
            task_type_id: draft.task_type_id ?? "",
            title: draft.title ?? "",
            category_id: draft.category_id,
            priority: priorityOf(draft.priority),
            due_date: draft.due_date,
            description: draft.description,
            deliverable_url: startingLink || undefined,
            deliverable_content: startingContent || undefined,
          },
          { invalidate: false },
        );
        try {
          if (selectedAssigneeId) {
            await projectTasks.assignTask(
              created.id,
              {
                user_id: selectedAssigneeId,
              },
              { invalidate: false },
            );
          }
        } finally {
          dispatchEntityInvalidation("task");
        }
        toast.success("Task created");
        onTaskCreated?.(created);
        open = false;
      } else if (task) {
        const { data: updated } = await projectTasks.updateTask(
          draft.id,
          {
            title: draft.title ?? undefined,
            description: draft.description,
            priority: priorityOf(draft.priority),
            due_date: draft.due_date,
            category_id: draft.category_id,
            task_type_id: draft.task_type_id,
          },
          { invalidate: false },
        );
        try {
          const assignmentChanged =
            !isSubtask && selectedAssigneeId && selectedAssigneeId !== activeAssigneeId;
          if (assignmentChanged) {
            await projectTasks.assignTask(
              task.id,
              {
                user_id: selectedAssigneeId,
              },
              { invalidate: false },
            );
            // Assignment side-effects can change the task status.
            await refreshAfterAssignment();
          } else if (updated) {
            applyTaskSnapshot(updated as Task);
          }
        } finally {
          dispatchEntityInvalidation("task");
        }
        toast.success("Task saved");
        onTaskUpdated?.();
      }
    } catch (err: any) {
      toast.error(err.message || "Failed to save task");
    } finally {
      saving = false;
    }
  }

  async function handleDelete() {
    if (!task) return;
    if (!deleteConfirm) {
      deleteConfirm = true;
      return;
    }
    try {
      await projectTasks.deleteTask(task.id);
      toast.success("Task deleted");
      onTaskDeleted?.(task.id);
      open = false;
    } catch (err: any) {
      toast.error(err.message || "Failed to delete task");
    }
  }

  // --- Workflow actions ---
  const submissionActions = new Set([
    "submit",
    "submit_for_review",
    "submit_for_approval",
  ]);
  const reviewActionDecisions: Record<string, ApprovalDecision> = {
    approve: "approved",
    request_changes: "needs_revision",
    revise: "needs_revision",
    reject: "rejected",
  };

  function transitionDisabled(transition: WorkflowTransition): boolean {
    const action = transition.action_slug;
    if (subtaskApprovalLocked && isApprovalTransition(transition)) return true;
    if (submissionActions.has(action)) return !myAssignment;
    if (action in reviewActionDecisions) return !reviewableSubmission;
    return false;
  }

  async function handleWorkflowAction(transition: WorkflowTransition) {
    if (!task || transitionDisabled(transition)) return;
    if (subtaskApprovalLocked && isApprovalTransition(transition)) return;
    const action = transition.action_slug;
    if (submissionActions.has(action)) {
      // One click submits whenever the deliverable already exists: the backend
      // falls back to the task's current link or stored content. The minimal
      // form only appears for text-mode tasks that have no content yet —
      // pasted text is the work itself, so there is nothing to inherit.
      if (submissionMode === "text" && !deliverable?.deliverable_content) {
        openSubmit();
      } else {
        void handleSubmit();
      }
      return;
    }
    if (action in reviewActionDecisions && reviewableSubmission) {
      openReview(reviewableSubmission, reviewActionDecisions[action]);
      return;
    }

    transitionBusy = true;
    try {
      lastOwnMutationAt = Date.now();
      await transitionTask(task.id, action);
      toast.success(transition.action_label || "Status updated");
      // Only refetch what a state change can affect: the task itself, its
      // workflow position, the activity feed, and submissions (submit-style
      // transitions can create them). Assignments, comments, deliverable and
      // members are unchanged by a transition.
      if (taskId) {
        const [{ data: latest }, act, prog, subs] = await Promise.all([
          projectTasks.getTask(taskId),
          getTaskActivity(taskId).catch(() => null as TaskActivity | null),
          getTaskWorkflowProgress(taskId)
            .then((res) => res.data)
            .catch(() => null as WorkflowProgress | null),
          projectTasks
            .listTaskSubmissions(taskId)
            .then((res) => res.data)
            .catch(() => [] as TaskSubmission[]),
        ]);
        applyTaskSnapshot(latest as Task);
        activity = act ?? null;
        submissions = subs ?? [];
        workflowProgress = prog;
        workflowActions =
          prog?.node?.next_actions ??
          (await taskApi
            .getAvailableWorkflowTransitions("task", taskState(latest as Task), taskId)
            .catch(() => [] as WorkflowTransition[]));
      }
      onTaskUpdated?.();
    } catch (err: any) {
      toast.error(err.message || "Failed to update task status");
    } finally {
      transitionBusy = false;
    }
  }

  let canReview = $derived(
    Boolean(reviewableSubmission) &&
      visibleWorkflowActions.some(
        (transition) => transition.action_slug in reviewActionDecisions,
      ),
  );

  function openSubmit() {
    content = deliverable?.deliverable_content ?? "";
    activeTab = "details";
    submitOpen = true;
  }

  async function handleSubmit() {
    if (!myAssignment) return;
    if (
      submissionMode === "text" &&
      !content.trim() &&
      !deliverable?.deliverable_content
    ) {
      toast.error("Add the completed work before submitting.");
      return;
    }
    submitting = true;
    try {
      await projectTasks.submitWork({
        task_assignment_id: myAssignment.id,
        content: submissionMode === "text" ? content || undefined : undefined,
      });
      submitOpen = false;
      toast.success("Work submitted for review");
      await load();
      onTaskUpdated?.();
    } catch (err: any) {
      toast.error(err.message || "Failed to submit work");
    } finally {
      submitting = false;
    }
  }

  function openReview(
    submission: TaskSubmission,
    decision: ApprovalDecision = "approved",
  ) {
    reviewSubmission = submission;
    reviewDecision =
      subtaskApprovalLocked && decision === "approved" ? "" : decision;
    reviewRemarks = "";
    activeTab = "details";
    reviewOpen = true;
  }

  async function handleReview() {
    if (!reviewSubmission || !reviewDecision) return;
    if (subtaskApprovalLocked && reviewDecision === "approved") return;
    if (reviewDecision !== "approved" && !reviewRemarks.trim()) {
      toast.error("Remarks are required for reject or revision requests");
      return;
    }
    reviewing = true;
    try {
      await projectTasks.approveSubmission(reviewSubmission.id, {
        decision: reviewDecision,
        remarks: reviewRemarks || undefined,
      });
      reviewOpen = false;
      toast.success("Review submitted");
      await load();
      onTaskUpdated?.();
    } catch (err: any) {
      toast.error(err.message || "Review failed");
    } finally {
      reviewing = false;
    }
  }
</script>

{#snippet detailBody()}
  {#if loading}
    <Ui.Header>
      <Ui.Title>Loading task...</Ui.Title>
    </Ui.Header>
    <div class="space-y-4 py-2">
      <Skeleton class="h-8 w-2/3" aria-hidden="true"></Skeleton>
      <Skeleton class="h-64 w-full" aria-hidden="true"></Skeleton>
    </div>
  {:else if error}
    <Ui.Header>
      <Ui.Title>{error}</Ui.Title>
      <Ui.Description class="max-[49.999rem]:hidden">The task may have been removed.</Ui.Description>
    </Ui.Header>
  {:else if task || isNew}
    <Ui.Header class="mb-0! max-[49.999rem]:p-0">
      <div>
        {#if isNew}
          <Ui.Title>New Task</Ui.Title>
          <Ui.Description class="max-[49.999rem]:hidden">
            Create a new task and assign it to a project member.
          </Ui.Description>
        {:else}
          <div class="flex items-center gap-2.5">
            <Ui.Title class="flex min-w-0 flex-1 items-center gap-2">
              {#if projectDisplayName}
                <span
                  class="size-2 shrink-0 rounded-full max-[49.999rem]:hidden"
                  style:background-color={project?.color ??
                    "var(--color-foreground)"}
                ></span>
                <span class="truncate max-[49.999rem]:hidden">{projectDisplayName}</span>
                <span class="hidden max-[49.999rem]:inline">Task</span>
              {:else}
                Task
              {/if}
            </Ui.Title>
            {#if fieldsLocked || taskTypeLocked}
              <Badge variant="secondary">
                <LockIcon class="size-3" />
                <span class="sr-only">
                  {isForReview ? "Locked for review" : "Locked"}
                </span>
              </Badge>
            {/if}

            <DropdownMenu.DropdownMenu>
              <DropdownMenu.DropdownMenuTrigger>
                {#snippet child({ props })}
                  <Button
                    {...props}
                    variant="outline"
                    disabled={visibleWorkflowActions.length === 0}
                  >
                    {@const BadgeIcon = stateIcon(stateValue)}
                    {#if BadgeIcon}
                      <BadgeIcon
                        class="size-4"
                        style="color: {badge?.color || 'var(--color-foreground)'}"
                      />
                    {/if}
                    {badge?.label}
                    <ChevronDownIcon class="size-4 opacity-60" />
                  </Button>
                {/snippet}
              </DropdownMenu.DropdownMenuTrigger>
              <DropdownMenu.DropdownMenuContent class="w-56" align="end">
                {#if visibleWorkflowActions.length === 0}
                  <DropdownMenu.DropdownMenuItem disabled>
                    No actions available
                  </DropdownMenu.DropdownMenuItem>
                {:else}
                  {#each visibleWorkflowActions as transition}
                    <DropdownMenu.DropdownMenuItem
                      disabled={transitionBusy ||
                        transitionDisabled(transition)}
                      onclick={() => handleWorkflowAction(transition)}
                    >
                      {@const TargetIcon = stateIcon(transition.to_state)}
                      {#if TargetIcon}
                        <TargetIcon
                          class="size-4"
                          style="color: {WORKFLOW_STATE_META[
                            transition.to_state
                          ]?.color ?? 'currentColor'}"
                        />
                      {:else}
                        <PlayIcon class="size-4" />
                      {/if}
                      <span>{transition.action_label}</span>
                      {#if transition.to_state_label}
                        <span class="ml-auto text-xs text-foreground/50">
                          → {transition.to_state_label}
                        </span>
                      {/if}
                    </DropdownMenu.DropdownMenuItem>
                  {/each}
                {/if}
              </DropdownMenu.DropdownMenuContent>
            </DropdownMenu.DropdownMenu>
          </div>
        {/if}
      </div>
    </Ui.Header>

    <Tabs.Root bind:value={activeTab} class="mt-4 min-w-0 max-[49.999rem]:mt-0">
      <Tabs.List class="w-full">
        <Tabs.Trigger value="details">
          <FileTextIcon />
          Details
        </Tabs.Trigger>
        {#if !isNew}
          <Tabs.Trigger value="comments">
            <MessageSquareIcon />
            Comments
            {#if comments.length}
              <Badge variant="secondary" class="rounded-full px-1.5">
                {comments.length}
              </Badge>
            {/if}
          </Tabs.Trigger>
        {/if}
      </Tabs.List>

      <Tabs.Content value="details" class="min-w-0 pt-4">

        {#if task || isNew}
          <form
            id="task-details-form"
            class="flex min-w-0 flex-col gap-5"
            onsubmit={(event) => {
              event.preventDefault();
              void handleSave();
            }} novalidate>
            <!-- Title -->
            <Field.Field data-invalid={!!detailErrors.errors.title || undefined}>
              <Field.Label for="task-title">Task Name</Field.Label>
              <Input
                type="text"
                id="task-title"
                class="text-sm"
                placeholder="Task Name"
                bind:value={() => draft.title ?? "", (v) => (draft.title = v)}
                disabled={fieldsLocked}
                required
                maxlength={255}
                aria-invalid={!!detailErrors.errors.title || undefined}
                oninput={() => detailErrors.clearError("title")}
              />
              <FormError errors={detailErrors.errors} field="title" />
            </Field.Field>

            <!-- Description -->
            <Field.Field>
              <Field.Label for="task-description">Description</Field.Label>
              <Textarea
                id="task-description"
                class="min-h-[80px] resize-none text-sm"
                placeholder="Add details..."
                bind:value={
                  () => draft.description ?? "", (v) => (draft.description = v)
                }
                disabled={fieldsLocked}></Textarea>
            </Field.Field>

            <div class="grid grid-cols-2 gap-4">
              <!-- Task Type -->
              <Field.Field>
                <Field.Label for="task-type">Task Type</Field.Label>
                <Select.Root
                  type="single"
                  disabled={taskTypeLocked || selectableTaskTypes.length === 0}
                  value={draft.task_type_id ?? ""}
                  onValueChange={(v) => (draft.task_type_id = v)}
                  items={selectableTaskTypes.map((tt) => ({ value: tt.id, label: tt.name ?? "" }))}
                >
                  <Select.Trigger id="task-type" class="w-full min-w-0">
                    <Select.Value placeholder="Select..." />
                  </Select.Trigger>
                  <Select.Content>
                    {#if scopedTaskTypeOptions.length}
                      <Select.Group>
                        <Select.Label>{PROJECT_TYPE_LABELS[currentProjectType]}</Select.Label>
                        {#each scopedTaskTypeOptions as tt (tt.id)}
                          <Select.Item value={tt.id} label={tt.name ?? ""}>{tt.name}</Select.Item>
                        {/each}
                      </Select.Group>
                    {/if}
                    {#if sharedTaskTypeOptions.length}
                      {#if scopedTaskTypeOptions.length}<Select.Separator />{/if}
                      <Select.Group>
                        <Select.Label>All projects</Select.Label>
                        {#each sharedTaskTypeOptions as tt (tt.id)}
                          <Select.Item value={tt.id} label={tt.name ?? ""}>{tt.name}</Select.Item>
                        {/each}
                      </Select.Group>
                    {/if}
                    {#if legacyTaskTypeOptions.length}
                      {#if scopedTaskTypeOptions.length || sharedTaskTypeOptions.length}<Select.Separator />{/if}
                      <Select.Group>
                        <Select.Label>Current selection</Select.Label>
                        {#each legacyTaskTypeOptions as tt (tt.id)}
                          <Select.Item value={tt.id} label={tt.name ?? ""}>{tt.name}</Select.Item>
                        {/each}
                      </Select.Group>
                    {/if}
                  </Select.Content>
                </Select.Root>
              </Field.Field>

              <!-- Priority -->
              <Field.Field>
                <Field.Label for="task-priority">Priority</Field.Label>
                <Select.Root
                  type="single"
                  disabled={fieldsLocked}
                  value={priorityOf(draft.priority)}
                  onValueChange={(v) => (draft.priority = v as any)}
                  items={Object.entries(PRIORITY_META).map(([value, meta]) => ({ value, label: meta.label }))}
                >
                  <Select.Trigger id="task-priority" class="w-full min-w-0">
                    <Select.Value />
                  </Select.Trigger>
                  <Select.Content>
                    {#each Object.entries(PRIORITY_META) as [value, meta] (value)}
                      <Select.Item {value} label={meta.label}>{meta.label}</Select.Item>
                    {/each}
                  </Select.Content>
                </Select.Root>
              </Field.Field>
            </div>

            <div class="grid grid-cols-2 gap-4">
              <!-- Due Date -->
              <Field.Field>
                <Field.Label for="task-due">Due Date</Field.Label>
                <DatePicker
                  id="task-due"
                  label="Due Date"
                  value={dueDateInput}
                  disabled={fieldsLocked}
                  onValueChange={onDateChange}
                />
              </Field.Field>

              <!-- Assigned To: subtasks keep a multi-assignee list, edited from the song's subtask list. -->
              {#if !isSubtask}
                <Field.Field>
                  <Field.Label for="task-assignee">Assigned To</Field.Label>
                  <UserCombobox
                    id="task-assignee"
                    bind:value={selectedAssigneeId}
                    selectedLabel={userName(selectedAssigneeId)}
                    fetchOptions={searchAssignableUsers}
                    onSelect={selectAssignee}
                    placeholder={selectedAssigneeId || isNew
                      ? "Search project members..."
                      : "Unassigned"}
                    disabled={assigneeDisabled}
                    showAvatars
                    clearOnInput
                    size="md"
                  />
                </Field.Field>
              {/if}
            </div>

            {#if isNew && submissionMode === "text" && draft.task_type_id}
              <Field.Field>
                <Field.Label for="task-deliverable-content">Deliverable content (optional)</Field.Label>
                <Textarea
                  id="task-deliverable-content"
                  class="min-h-[120px] resize-none text-sm"
                  placeholder="Paste existing work (e.g. article, caption draft)"
                  bind:value={createDeliverableContent}
                ></Textarea>
                <Field.Description>
                  Attach work that already exists — the task starts In progress instead of To do.
                </Field.Description>
              </Field.Field>
            {/if}

            {#if isNew && submissionMode === "link" && draft.task_type_id}
              <Field.Field data-invalid={!!detailErrors.errors.deliverable_url || undefined}>
                <Field.Label for="task-deliverable-link">Deliverable link (optional)</Field.Label>
                <Input
                  type="url"
                  id="task-deliverable-link"
                  class="text-sm"
                  placeholder="https://…"
                  bind:value={createDeliverableLink}
                  aria-invalid={!!detailErrors.errors.deliverable_url || undefined}
                  oninput={() => detailErrors.clearError("deliverable_url")}
                />
                <Field.Description>
                  Attach work that already exists — the task starts In progress instead of To do.
                </Field.Description>
                <FormError errors={detailErrors.errors} field="deliverable_url" />
              </Field.Field>
            {/if}
          </form>

          {#if showSubtasks && task}
            <SubtaskSection
              taskId={task.id}
              projectId={task.project_id ?? draft.project_id ?? ""}
              projectType={draftProject?.project_type}
              {taskTypes}
              canManage={isPM}
              {onOpenTask}
              onSubtasksChange={(rows) => {
                if (task) {
                  subtaskCounts = { ...subtaskCounts, [task.id]: rows.length };
                }
              }}
            />
          {/if}

          {#if !isNew}
            <section
              class="space-y-2 mt-4 min-w-0"
              aria-labelledby="deliverable-heading"
            >
              <div class="flex items-center justify-between">
                <h3 id="deliverable-heading" class="text-sm font-medium">
                  Deliverable
                </h3>
                {#if activity && activity.revision_count > 0}
                  <Badge variant="warning" class="align-middle">
                    {activity.revision_count}
                    {activity.revision_count === 1 ? "revision" : "revisions"}
                  </Badge>
                {/if}
              </div>
              {#if deliverable?.has_deliverable}
                {#if deliverable.deliverable_content}
                  <div
                    class="truncate rounded-lg border border-border bg-muted/50 px-3 py-2 text-sm"
                    title={deliverable.deliverable_content}
                  >
                    {deliverable.deliverable_content}
                  </div>
                {:else if deliverable.deliverable_url}
                  <a
                    class="flex w-full max-w-full min-w-0 items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm hover:bg-muted"
                    href={deliverable.deliverable_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    title={deliverable.deliverable_url}
                  >
                    <ExternalLinkIcon class="size-4 shrink-0" />
                    <span class="min-w-0 flex-1 truncate">
                      {deliverable.deliverable_url}
                    </span>
                  </a>
                {/if}
              {:else}
                <p class="text-sm text-foreground/60">
                  No deliverable has been submitted yet.
                </p>
              {/if}

              {#if submitOpen}
                <form
                  class="flex min-w-0 flex-col gap-3 rounded-lg border border-border p-3"
                  onsubmit={(event) => {
                    event.preventDefault();
                    handleSubmit();
                  }} novalidate>
                  <Field.Field>
                    <Field.Label for="submission-content">
                      Content
                    </Field.Label>
                    <Textarea
                      id="submission-content"
                      class="min-h-[160px] text-sm"
                      bind:value={content}
                      placeholder="Paste the completed text (e.g. article, caption)"
                      required></Textarea>
                  </Field.Field>
                  <div class="flex justify-end gap-2">
                    <Button variant="ghost"
                      type="button"
                      onclick={() => (submitOpen = false)}
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      disabled={submitting}
                    >
                      <SendIcon class="size-4" />
                      {submitting ? "Submitting..." : "Submit for Review"}
                    </Button>
                  </div>
                </form>
              {/if}

              {#if canReview && !reviewOpen}
                <div class="pt-1">
                  <Button
                    type="button"
                    onclick={() => openReview(reviewableSubmission!)}
                  >
                    <CheckIcon class="size-4" />
                    Review submission
                  </Button>
                </div>
              {/if}

              {#if reviewOpen && reviewableSubmission}
                <form
                  class="flex min-w-0 flex-col gap-3 rounded-lg border border-border p-3"
                  onsubmit={(event) => {
                    event.preventDefault();
                    handleReview();
                  }} novalidate>
                  <Field.Field>
                    <span class="text-sm font-medium text-foreground">Decision</span>
                    <div class="flex flex-wrap items-center gap-2">
                      <ToggleGroup.Root
                        type="single"
                        bind:value={reviewDecision}
                        variant="outline"
                        spacing={1}
                        aria-label="Review decision"
                      >
                        {#each reviewDecisionEntries as [value, label] (value)}
                          <ToggleGroup.Item {value} aria-label={label}>
                            {label}
                          </ToggleGroup.Item>
                        {/each}
                      </ToggleGroup.Root>
                      <Button
                        type="button"
                        variant="ghost"
                        disabled={!reviewDecision}
                        onclick={() => (reviewDecision = "")}
                      >
                        Clear
                      </Button>
                    </div>
                  </Field.Field>
                  <Field.Field>
                    <Field.Label for="review-remarks">Remarks</Field.Label>
                    <Textarea
                      id="review-remarks"
                      class="min-h-[100px] resize-none text-sm"
                      bind:value={reviewRemarks}
                      placeholder="Feedback for the worker..."></Textarea>
                  </Field.Field>
                  <div class="flex justify-end gap-2">
                    <Button variant="outline"
                      type="button"
                      onclick={() => (reviewOpen = false)}
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      disabled={reviewing || !reviewDecision}
                    >
                      {#if reviewDecision === "approved"}
                        <CheckIcon class="size-4" />
                      {:else if reviewDecision === "rejected"}
                        <XIcon class="size-4" />
                      {:else}
                        <RefreshCwIcon class="size-4" />
                      {/if}
                      {reviewing
                        ? "Submitting..."
                        : reviewDecision
                          ? decisionLabel[reviewDecision]
                          : "Select a decision"}
                    </Button>
                  </div>
                </form>
              {/if}
            </section>
          {/if}
        {/if}
      </Tabs.Content>

      {#if !isNew}
        <Tabs.Content value="comments" class="pt-4">

          <TaskCommentsTab
            taskId={taskId ?? ""}
            bind:comments
            {users}
            currentUser={currentUser as User | null}
          />
          {#if activity && activity.entries.length > 0}
            <section aria-labelledby="activity-heading" class="pt-2">
              <h3 id="activity-heading" class="text-sm font-semibold pb-2">
                Activity
              </h3>
              <ul class="space-y-2">
                {#each activity.entries as entry (entry.id)}
                  {@const EntryIcon = stateIcon(entry.next_state)}
                  <li class="flex flex-col gap-1 text-sm">
                    <div class="flex items-center gap-2">
                      {#if EntryIcon}
                        <EntryIcon
                          class="size-4 shrink-0 text-foreground/50"
                          aria-hidden="true"
                        />
                      {/if}
                      <span class="shrink-0 font-medium">{entry.actor_name}</span>
                      <span class="text-foreground/70">
                        {activityActionText(entry)}
                      </span>
                      {#if entry.changed_at}
                        <span
                          class="ml-auto shrink-0 text-xs text-foreground/50"
                        >
                          {activityTimestamp(entry.changed_at)}
                        </span>
                      {/if}
                    </div>
                    {#if entry.notes}
                      <p class="pl-6 text-sm text-foreground/70 whitespace-pre-wrap">
                        {entry.notes}
                      </p>
                    {/if}
                  </li>
                {/each}
              </ul>
            </section>
          {/if}
        </Tabs.Content>
      {/if}
    </Tabs.Root>
  {/if}
{/snippet}

{#snippet detailFooter()}
  {#if (task || isNew) && !loading && !error && activeTab !== "comments" && (canEditTask || isNew) && (isNew || formDirty || (!isNew && canDeleteTask))}
    <Ui.Footer class="mt-8 max-[49.999rem]:mt-0">
      {#if !isNew && canDeleteTask}
        <Button
          variant="destructive"
          type="button"
          class="me-auto max-[49.999rem]:order-last max-[49.999rem]:w-full"
          onclick={handleDelete}
          aria-label={deleteConfirm ? "Confirm task deletion" : "Delete task"}
        >
          {deleteConfirm ? "Click again to confirm" : "Delete"}
        </Button>
      {/if}
      {#if isNew || formDirty}
        <Button
          variant={isMobile.current ? "outline" : "ghost"}
          type="button"
          class="max-[49.999rem]:w-full"
          onclick={() => (open = false)}
        >
          Cancel
        </Button>
        <Button
          type="submit"
          form="task-details-form"
          disabled={saving || (!isNew && isClosed)}
          class="max-[49.999rem]:order-first max-[49.999rem]:w-full"
        >
          {saving
            ? isNew
              ? "Creating..."
              : "Saving..."
            : isNew
              ? "Create Task"
              : "Save Changes"}
        </Button>
      {/if}
    </Ui.Footer>
  {/if}
{/snippet}

{#if isMobile.current}
  <Drawer.Root bind:open direction="bottom">
    <Drawer.Content class="max-h-[90dvh] gap-0 p-0 [&>div:first-child]:!hidden">
      <div class="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto p-4 pb-10 [mask-image:linear-gradient(to_bottom,black_calc(100%_-_2rem),transparent)]">
        {@render detailBody()}
      </div>
      {@render detailFooter()}
    </Drawer.Content>
  </Drawer.Root>
{:else}
  <Dialog.Root bind:open>
    <Dialog.Content class="max-h-[95dvh] overflow-y-auto max-w-2xl!">
      {@render detailBody()}
      {@render detailFooter()}
    </Dialog.Content>
  </Dialog.Root>
{/if}


