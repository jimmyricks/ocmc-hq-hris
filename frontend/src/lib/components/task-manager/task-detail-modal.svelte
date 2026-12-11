<script lang="ts">
  import { browser } from "$app/environment";
  import { onMount, onDestroy } from "svelte";
  import { on } from "svelte/events";
  import { toast } from "$lib/notifications";
  import { taskApi } from "$lib/task-manager/api.js";
  import * as projectTasks from "$lib/api/project-tasks";
  import { listAllProjectMembers } from "$lib/api/project-tasks";
  import { refCache } from "$lib/task-manager/ref-cache.js";
  import { lookupUsers } from "$lib/api/users";
  import { getTaskWorkflowProgress, transitionTask } from "$lib/api/workflow";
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
  import {
    PRIORITY_META,
    priorityOf,
    stateBadge,
    stateIcon,
    WORKFLOW_STATE_META,
    submissionModeOf,
    formatDueDate,
    taskState,
  } from "$lib/task-manager/utils.js";

  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import * as DropdownMenu from "$lib/components/ui/dropdown-menu/index.js";
  import TaskCommentsTab from "$lib/components/task-manager/task-comments-tab.svelte";
  import { cn } from "$lib/utils.js";

  import PlayIcon from "$lib/components/icons/hero/play.svelte";
  import SendIcon from "$lib/components/icons/hero/paper-airplane.svelte";
  import CheckIcon from "$lib/components/icons/hero/check.svelte";
  import XIcon from "$lib/components/icons/hero/x-mark.svelte";
  import RefreshCwIcon from "$lib/components/icons/hero/arrow-path.svelte";
  import LockIcon from "$lib/components/icons/hero/lock-closed.svelte";
  import ExternalLinkIcon from "$lib/components/icons/hero/arrow-top-right-on-square.svelte";
  import Trash2Icon from "$lib/components/icons/hero/trash.svelte";
  import SaveIcon from "$lib/components/icons/hero/save.svelte";
  import ChevronDownIcon from "$lib/components/icons/hero/chevron-down.svelte";
  import CalendarDaysIcon from "$lib/components/icons/hero/calendar-days.svelte";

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
    formId = "submit-work-form",
  }: Props = $props();

  const appState = useAppState();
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
  };
  function normalizeTaskDraft(task: Partial<Task> = {}): Task {
    return {
      ...emptyTask,
      ...task,
      description: task.description ?? "",
    };
  }

  let draft = $state<Task>(normalizeTaskDraft());

  // The priority/task-type selects are deliberately uncontrolled: reactive
  // value bindings break option selection in customizable selects that use
  // the <button>/<selectedcontent> trigger (sveltejs/svelte#18347). Sync the
  // DOM value imperatively — this effect never runs mid-commit.
  let prioritySelectEl = $state<HTMLSelectElement>() as HTMLSelectElement;
  let taskTypeSelectEl = $state<HTMLSelectElement>() as HTMLSelectElement;

  $effect(() => {
    if (prioritySelectEl) prioritySelectEl.value = priorityOf(draft.priority);
  });

  $effect(() => {
    if (taskTypeSelectEl) taskTypeSelectEl.value = draft.task_type_id ?? "";
  });

  let saving = $state(false);
  let dueDateInput = $state("");

  // Submit-work dialog
  let submitOpen = $state(false);
  let externalLink = $state("");
  let content = $state("");
  let notes = $state("");
  let submitting = $state(false);

  // Review dialog
  let reviewOpen = $state(false);
  let reviewDecision = $state<ApprovalDecision | "">("approved");
  let reviewRemarks = $state("");
  let reviewing = $state(false);
  let reviewSubmission = $state<TaskSubmission | null>(null);
  let transitionBusy = $state(false);

  const draftProject = $derived(
    project ?? projects.find((candidate) => candidate.id === draft.project_id) ?? null,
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
  // Only supervisors (project managers/admins) edit task details; employees
  // interact through submission and comments.
  let fieldsLocked = $derived(
    isForReview || isClosed || isPayrollLocked || (!isNew && !isPM),
  );
  let taskTypeLocked = $derived(fieldsLocked || stateValue === "approved");
  let submissionMode = $derived(
    submissionModeOf(
      taskTypes.find(
        (tt) => tt.id === (draft.task_type_id || task?.task_type_id),
      )?.submission_mode ?? deliverable?.submission_mode,
    ),
  );
  let activity = $state<TaskActivity | null>(null);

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
    if (newTask) {
      // Create mode — use props for types/categories/users, no API load
      task = null;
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

  async function load() {
    if (!taskId) return;
    loading = true;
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

  function userName(id: string): string {
    const u = users.find((x) => x.id === id);
    if (u) return u.full_name || u.username || u.email;
    if (task?.assignee_user_id === id && task.assignee_name) {
      return task.assignee_name;
    }
    return id;
  }

  let eligibility = $state<Array<{ user_id: string; task_type_id: string }>>(
    [],
  );
  void taskApi
    .getEligibility()
    .then((rows) => (eligibility = rows))
    .catch(() => {});

  function isEligible(userId: string, taskTypeId: string) {
    return eligibility.some(
      (row) => row.user_id === userId && row.task_type_id === taskTypeId,
    );
  }

  const assignableTaskTypes = $derived(
    selectedAssigneeId
      ? taskTypes.filter((tt) => isEligible(selectedAssigneeId, tt.id))
      : taskTypes,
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

  // Assignee combobox (inlined user search select)
  let assigneeQuery = $state("");
  let assigneeOptions = $state<User[]>([]);
  let assigneeActiveIndex = $state(-1);
  let assigneeOpen = $state(false);
  let assigneeSearching = $state(false);
  let assigneeLookupError = $state(false);
  let assigneeSynced = $state("");
  let assigneeRequestId = 0;
  let assigneeDebounce: ReturnType<typeof setTimeout> | undefined;

  onDestroy(() => {
    clearTimeout(assigneeDebounce);
    assigneeRequestId += 1;
  });

  $effect(() => {
    const currentValue = selectedAssigneeId;
    const label = userName(currentValue);
    if (currentValue !== assigneeSynced) {
      assigneeSynced = currentValue;
      assigneeQuery = label;
    } else if (!assigneeOpen && assigneeQuery !== label) {
      assigneeQuery = label;
    }
  });

  async function loadAssigneeOptions(search: string) {
    const request = ++assigneeRequestId;
    assigneeSearching = true;
    assigneeLookupError = false;
    try {
      const results = await searchAssignableUsers(search);
      if (request === assigneeRequestId) {
        assigneeOptions = results;
        assigneeActiveIndex = results.length ? 0 : -1;
      }
    } catch {
      if (request === assigneeRequestId) {
        assigneeOptions = [];
        assigneeActiveIndex = -1;
        assigneeLookupError = true;
      }
    } finally {
      if (request === assigneeRequestId) assigneeSearching = false;
    }
  }

  function handleAssigneeInput(event: Event) {
    assigneeQuery = (event.currentTarget as HTMLInputElement).value;
    assigneeRequestId += 1;
    assigneeOptions = [];
    assigneeActiveIndex = -1;
    assigneeSearching = true;
    assigneeOpen = true;
    clearTimeout(assigneeDebounce);
    assigneeDebounce = setTimeout(
      () => void loadAssigneeOptions(assigneeQuery),
      250,
    );
  }

  function selectAssigneeOption(user: User) {
    clearTimeout(assigneeDebounce);
    assigneeRequestId += 1;
    assigneeQuery = user.full_name || user.username || user.email;
    assigneeSynced = user.id;
    selectedAssigneeId = user.id;
    assigneeOpen = false;
    selectAssignee(user);
  }

  function openAssigneeOptions() {
    if (assigneeDisabled) return;
    assigneeOpen = true;
    const search =
      selectedAssigneeId && assigneeQuery === userName(selectedAssigneeId)
        ? ""
        : assigneeQuery;
    void loadAssigneeOptions(search);
  }

  function handleAssigneeKeydown(event: KeyboardEvent) {
    if (event.isComposing) return;
    if (event.key === "Escape") {
      assigneeOpen = false;
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!assigneeOpen) {
        openAssigneeOptions();
      } else if (assigneeOptions.length) {
        const direction = event.key === "ArrowDown" ? 1 : -1;
        assigneeActiveIndex =
          assigneeActiveIndex < 0
            ? direction > 0
              ? 0
              : assigneeOptions.length - 1
            : (assigneeActiveIndex + direction + assigneeOptions.length) %
              assigneeOptions.length;
      }
    } else if (
      event.key === "Enter" &&
      assigneeOpen &&
      assigneeActiveIndex >= 0
    ) {
      event.preventDefault();
      const user = assigneeOptions[assigneeActiveIndex];
      if (user) selectAssigneeOption(user);
    }
  }

  let assigneeDisabled = $derived(
    (isNew && !isPM) || (!isNew && (fieldsLocked || !isPM || saving)),
  );

  let assigneeListEl = $state<HTMLUListElement>() as HTMLUListElement;

  // The listbox lives in the top layer (popover) so it is never clipped by
  // the modal's scroll container. manual + imperative sync with assigneeOpen.
  $effect(() => {
    const el = assigneeListEl;
    if (!el) return;
    if (assigneeOpen) {
      if (!el.matches(":popover-open")) el.showPopover();
    } else if (el.matches(":popover-open")) {
      el.hidePopover();
    }
  });

  function assigneeInitials(name: string): string {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "?";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return parts
      .slice(0, 2)
      .map((part) => part[0])
      .join("")
      .toUpperCase();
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

  // Due-date calendar popover (cally)
  const modalInstanceId = $props.id();
  const duePopoverId = `task-due-calendar-${modalInstanceId}`;
  let dueTrigger = $state<HTMLButtonElement>() as HTMLButtonElement;
  let duePopover = $state<HTMLDivElement>() as HTMLDivElement;
  let calendarReady = $state(false);
  let dueCalendarOpen = $state(false);

  onMount(() => {
    void import("cally").then(() => {
      calendarReady = true;
    });
  });

  function closeDuePopover() {
    duePopover?.hidePopover();
    dueTrigger?.focus();
  }

  function clearDueDate() {
    onDateChange("");
    if (dueCalendarOpen && duePopover?.matches(":popover-open")) {
      duePopover.hidePopover();
    }
    dueTrigger?.focus();
  }

  function handleCalendarChange(event: Event) {
    const calendar = event.currentTarget as HTMLElement & { value: string };
    onDateChange(calendar.value);
    closeDuePopover();
  }

  function listenForCalendarChange(node: HTMLElement) {
    // Cally emits a non-bubbling change event, so attach the listener directly.
    return { destroy: on(node, "change", handleCalendarChange) };
  }

  function handleDuePopoverToggle(event: Event) {
    dueCalendarOpen = (event as ToggleEvent).newState === "open";
  }

  async function handleSave() {
    saving = true;
    try {
      if (isNew) {
        const { data: created } = await projectTasks.createTask({
          project_id: draft.project_id ?? "",
          task_type_id: draft.task_type_id ?? "",
          title: draft.title ?? "",
          category_id: draft.category_id,
          priority: priorityOf(draft.priority),
          due_date: draft.due_date,
          description: draft.description,
        });
        if (selectedAssigneeId) {
          await projectTasks.assignTask(created.id, {
            user_id: selectedAssigneeId,
          });
        }
        toast.success("Task created");
        onTaskCreated?.(created);
        open = false;
      } else if (task) {
        await projectTasks.updateTask(draft.id, {
          title: draft.title ?? undefined,
          description: draft.description,
          priority: priorityOf(draft.priority),
          due_date: draft.due_date,
          category_id: draft.category_id,
        });
        if (selectedAssigneeId && selectedAssigneeId !== activeAssigneeId) {
          await projectTasks.assignTask(task.id, {
            user_id: selectedAssigneeId,
          });
        }
        // Reload assignments, submissions, and workflow state — assignment
        // side-effects can change the task status.
        await load();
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
    if (submissionActions.has(action)) return !myAssignment;
    if (action in reviewActionDecisions) return !reviewableSubmission;
    return false;
  }

  async function handleWorkflowAction(transition: WorkflowTransition) {
    if (!task || transitionDisabled(transition)) return;
    const action = transition.action_slug;
    if (submissionActions.has(action)) {
      openSubmit();
      return;
    }
    if (action in reviewActionDecisions && reviewableSubmission) {
      openReview(reviewableSubmission, reviewActionDecisions[action]);
      return;
    }

    transitionBusy = true;
    try {
      await transitionTask(task.id, action);
      toast.success(transition.action_label || "Status updated");
      await load();
      onTaskUpdated?.();
    } catch (err: any) {
      toast.error(err.message || "Failed to update task status");
    } finally {
      transitionBusy = false;
    }
  }

  let canSubmitWork = $derived(
    Boolean(myAssignment) &&
      workflowActions.some((transition) =>
        submissionActions.has(transition.action_slug),
      ),
  );

  let canReview = $derived(
    Boolean(reviewableSubmission) &&
      workflowActions.some(
        (transition) => transition.action_slug in reviewActionDecisions,
      ),
  );

  function openSubmit() {
    // Revisions keep the current deliverable link; assignees change it only
    // when they intend to replace the task's link.
    externalLink = deliverable?.deliverable_url ?? "";
    content = "";
    notes = "";
    activeTab = "details";
    submitOpen = true;
  }

  async function handleSubmit() {
    if (!myAssignment) return;
    if (submissionMode === "text") {
      if (!content.trim()) {
        toast.error("Add the completed work before submitting.");
        return;
      }
    } else {
      try {
        const url = new URL(externalLink);
        if (!["http:", "https:"].includes(url.protocol)) throw new Error();
      } catch {
        toast.error("Enter a complete HTTP or HTTPS link.");
        return;
      }
    }
    submitting = true;
    try {
      await projectTasks.submitWork({
        task_assignment_id: myAssignment.id,
        notes: notes || undefined,
        external_link:
          submissionMode === "text" ? undefined : externalLink || undefined,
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
    reviewDecision = decision;
    reviewRemarks = "";
    activeTab = "details";
    reviewOpen = true;
  }

  async function handleReview() {
    if (!reviewSubmission || !reviewDecision) return;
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
    <Dialog.Header>
      <Dialog.Title>Loading task...</Dialog.Title>
    </Dialog.Header>
    <div class="space-y-4 py-2">
      <div class="skeleton h-8 w-2/3" aria-hidden="true"></div>
      <div class="skeleton h-64 w-full" aria-hidden="true"></div>
    </div>
  {:else if error}
    <Dialog.Header>
      <Dialog.Title>{error}</Dialog.Title>
      <Dialog.Description>The task may have been removed.</Dialog.Description>
    </Dialog.Header>
  {:else if task || isNew}
    <Dialog.Header class="mb-0!">
      <div>
        {#if isNew}
          <Dialog.Title>New Task</Dialog.Title>
          <Dialog.Description>
            Create a new task and assign it to a project member.
          </Dialog.Description>
        {:else}
          <div class="flex items-center gap-2.5">
            <Dialog.Title class="flex min-w-0 flex-1 items-center gap-2">
              {#if project}
                <span
                  class="size-2 shrink-0 rounded-full"
                  style:background-color={project.color ??
                    "var(--color-base-content)"}
                ></span>
                <span class="truncate">{project.name}</span>
              {:else}
                Task
              {/if}
            </Dialog.Title>
            {#if fieldsLocked || taskTypeLocked}
              <div class="badge badge-soft badge-secondary badge-xl gap-1">
                <LockIcon class="size-3" />
                <span class="sr-only">
                  {isForReview ? "Locked for review" : "Locked"}
                </span>
              </div>
            {/if}

            <DropdownMenu.DropdownMenu>
              <DropdownMenu.DropdownMenuTrigger
                class="btn btn-outline border-base-300 btn-sm gap-2 px-3 font-medium"
                role="button"
              >
                {@const BadgeIcon = stateIcon(stateValue)}
                {#if BadgeIcon}
                  <BadgeIcon
                    class="size-4"
                    style="color: {badge?.color || 'var(--color-base-content)'}"
                  />
                {/if}
                {badge?.label}
                <ChevronDownIcon class="size-4 opacity-60" />
              </DropdownMenu.DropdownMenuTrigger>
              <DropdownMenu.DropdownMenuContent class="w-56" align="end">
                {#if workflowActions.length === 0}
                  <DropdownMenu.DropdownMenuItem disabled>
                    No actions available
                  </DropdownMenu.DropdownMenuItem>
                {:else}
                  {#each workflowActions as transition}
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
                        <span class="ml-auto text-xs text-base-content/50">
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
    </Dialog.Header>

    <!-- DETAILS TAB -->
    <div class="tabs tabs-border mt-4">
      <label class="tab gap-2">
        <input
          type="radio"
          name="task-detail-tabs-{modalInstanceId}"
          value="details"
          bind:group={activeTab}
        />
        <svg
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 24 24"
          fill="currentColor"
          class="size-4"
        >
          <path
            fill-rule="evenodd"
            d="M7.502 6h7.128A3.375 3.375 0 0 1 18 9.375v9.375a3 3 0 0 0 3-3V6.108c0-1.505-1.125-2.811-2.664-2.94a48.972 48.972 0 0 0-.673-.05A3 3 0 0 0 15 1.5h-1.5a3 3 0 0 0-2.663 1.618c-.225.015-.45.032-.673.05C8.662 3.295 7.554 4.542 7.502 6ZM13.5 3A1.5 1.5 0 0 0 12 4.5h4.5A1.5 1.5 0 0 0 15 3h-1.5Z"
            clip-rule="evenodd"
          />
          <path
            fill-rule="evenodd"
            d="M3 9.375C3 8.339 3.84 7.5 4.875 7.5h9.75c1.036 0 1.875.84 1.875 1.875v11.25c0 1.035-.84 1.875-1.875 1.875h-9.75A1.875 1.875 0 0 1 3 20.625V9.375ZM6 12a.75.75 0 0 1 .75-.75h.008a.75.75 0 0 1 .75.75v.008a.75.75 0 0 1-.75.75H6.75a.75.75 0 0 1-.75-.75V12Zm2.25 0a.75.75 0 0 1 .75-.75h3.75a.75.75 0 0 1 0 1.5H9a.75.75 0 0 1-.75-.75ZM6 15a.75.75 0 0 1 .75-.75h.008a.75.75 0 0 1 .75.75v.008a.75.75 0 0 1-.75.75H6.75a.75.75 0 0 1-.75-.75V15Zm2.25 0a.75.75 0 0 1 .75-.75h3.75a.75.75 0 0 1 0 1.5H9a.75.75 0 0 1-.75-.75ZM6 18a.75.75 0 0 1 .75-.75h.008a.75.75 0 0 1 .75.75v.008a.75.75 0 0 1-.75.75H6.75a.75.75 0 0 1-.75-.75V18Zm2.25 0a.75.75 0 0 1 .75-.75h3.75a.75.75 0 0 1 0 1.5H9a.75.75 0 0 1-.75-.75Z"
            clip-rule="evenodd"
          />
        </svg>
        Details
      </label>
      <div
        class="tab-content bg-base-100 border-t-base-300 rounded-t-none pt-2"
      >
        {#if task || isNew}
          <div class="flex min-w-0 flex-col gap-2">
            <!-- Title -->
            <fieldset class="fieldset">
              <label class="label" for="task-title">Task Name</label>
              <input
                type="text"
                id="task-title"
                class="input w-full"
                placeholder="Task Name"
                bind:value={() => draft.title ?? "", (v) => (draft.title = v)}
                disabled={fieldsLocked}
              />
            </fieldset>

            <!-- Description -->
            <fieldset class="fieldset">
              <label class="label" for="task-description">Description</label>
              <textarea
                id="task-description"
                class="textarea w-full min-h-[80px] resize-none"
                placeholder="Add details..."
                bind:value={
                  () => draft.description ?? "", (v) => (draft.description = v)
                }
                disabled={fieldsLocked}></textarea>
            </fieldset>

            <div class="grid grid-cols-2 gap-4">
              <!-- Task Type -->
              <fieldset class="fieldset">
                <label class="label" for="task-type">Task Type</label>
                <select
                  id="task-type"
                  class="select w-full"
                  disabled={taskTypeLocked || taskTypes.length === 0}
                  bind:this={taskTypeSelectEl}
                  oninput={(e) => (draft.task_type_id = e.currentTarget.value)}
                >
                  <option value="" disabled>Select...</option>
                  {#each assignableTaskTypes as tt (tt.id)}
                    <option value={tt.id}>{tt.name}</option>
                  {/each}
                </select>
              </fieldset>

              <!-- Priority -->
              <fieldset class="fieldset">
                <label class="label" for="task-priority">Priority</label>
                <select
                  id="task-priority"
                  class="select w-full"
                  disabled={fieldsLocked}
                  bind:this={prioritySelectEl}
                  oninput={(e) =>
                    (draft.priority = e.currentTarget.value as any)}
                >
                  <button>
                    <selectedcontent></selectedcontent>
                  </button>
                  {#each Object.entries(PRIORITY_META) as [value, meta] (value)}
                    <option {value}>
                      <span
                        class="inline-block size-2 rounded-full"
                        style:background-color={meta.color}
                      ></span>
                      {meta.label}
                    </option>
                  {/each}
                </select>
              </fieldset>
            </div>

            <div class="grid grid-cols-2 gap-4">
              <!-- Due Date -->
              <fieldset class="fieldset">
                <label class="label" for="task-due">Due Date</label>
                <div class="relative w-full">
                  <button
                    bind:this={dueTrigger}
                    id="task-due"
                    type="button"
                    class="input flex w-full items-center text-start pe-16"
                    style="anchor-name:--task-due-cally"
                    {...{ popovertarget: duePopoverId } as any}
                    aria-haspopup="dialog"
                    aria-controls={duePopoverId}
                    aria-expanded={dueCalendarOpen}
                    disabled={!calendarReady || fieldsLocked}
                  >
                    <span
                      class={cn(
                        "min-w-0 flex-1 truncate",
                        !dueDateInput && "text-base-content/60",
                      )}
                    >
                      {dueDateInput || "Select date"}
                    </span>
                  </button>
                  <div
                    class={cn(
                      "swap date-picker-icon-swap pointer-events-none absolute end-3 top-1/2 z-10 size-5 -translate-y-1/2",
                      dueDateInput && !fieldsLocked && "swap-active",
                    )}
                  >
                    <CalendarDaysIcon
                      class="swap-off pointer-events-none size-4 text-base-content/60"
                      aria-hidden="true"
                    />
                    {#if dueDateInput && !fieldsLocked}
                      <button
                        type="button"
                        class="swap-on date-picker-clear pointer-events-auto grid size-8 place-items-center text-base-content/60"
                        aria-label="Clear Date"
                        title="Clear Date"
                        onclick={clearDueDate}
                      >
                        <XIcon class="size-4" aria-hidden="true" />
                      </button>
                    {/if}
                  </div>
                </div>
                <div
                  bind:this={duePopover}
                  id={duePopoverId}
                  class="dropdown date-picker-popover-flip rounded-box border border-base-200 bg-base-100 shadow-xl"
                  style="position-anchor:--task-due-cally"
                  {...{ popover: "auto" } as any}
                  aria-label="Due Date calendar"
                  ontoggle={handleDuePopoverToggle}
                >
                  {#if calendarReady}
                    <calendar-date
                      class="cally"
                      use:listenForCalendarChange
                      value={dueDateInput}
                    >
                      <svg
                        aria-label="Previous Month"
                        {...{ slot: "previous" } as any}
                        class="size-4 fill-current"
                        xmlns="http://www.w3.org/2000/svg"
                        viewBox="0 0 24 24"
                      >
                        <path d="M15.75 19.5 8.25 12l7.5-7.5"></path>
                      </svg>
                      <svg
                        aria-label="Next Month"
                        {...{ slot: "next" } as any}
                        class="size-4 fill-current"
                        xmlns="http://www.w3.org/2000/svg"
                        viewBox="0 0 24 24"
                      >
                        <path d="m8.25 4.5 7.5 7.5-7.5 7.5"></path>
                      </svg>
                      <calendar-month></calendar-month>
                    </calendar-date>
                  {/if}
                </div>
              </fieldset>

              <!-- Assigned To -->
              <fieldset class="fieldset">
                <label class="label" for="task-assignee">Assigned To</label>
                <div class="w-full">
                  <div
                    class="input w-full"
                    style="anchor-name:--task-assignee-anchor"
                  >
                    {#if selectedAssigneeId && assigneeQuery === userName(selectedAssigneeId)}
                      <div class="avatar avatar-placeholder shrink-0">
                        <div
                          class="w-6 rounded-full bg-primary/10 text-[10px] text-primary"
                        >
                          <span>
                            {assigneeInitials(userName(selectedAssigneeId))}
                          </span>
                        </div>
                      </div>
                    {/if}
                    <input
                      id="task-assignee"
                      type="text"
                      role="combobox"
                      aria-autocomplete="list"
                      aria-haspopup="listbox"
                      aria-expanded={assigneeOpen}
                      aria-controls="task-assignee-options"
                      aria-activedescendant={assigneeOpen &&
                      assigneeActiveIndex >= 0
                        ? `task-assignee-option-${assigneeActiveIndex}`
                        : undefined}
                      autocomplete="off"
                      autocorrect="off"
                      autocapitalize="none"
                      spellcheck={false}
                      placeholder={selectedAssigneeId || isNew
                        ? "Search project members..."
                        : "Unassigned"}
                      disabled={assigneeDisabled}
                      bind:value={assigneeQuery}
                      class="min-w-0 grow"
                      oninput={handleAssigneeInput}
                      onclick={() => {
                        if (!assigneeOpen) openAssigneeOptions();
                      }}
                      onkeydown={handleAssigneeKeydown}
                      onblur={() => {
                        setTimeout(() => (assigneeOpen = false), 100);
                      }}
                    />
                    <ChevronDownIcon
                      size={16}
                      class={`pointer-events-none shrink-0 opacity-60 transition-transform duration-150 ${
                        assigneeOpen ? "rotate-180" : ""
                      }`}
                      aria-hidden="true"
                    />
                  </div>
                  <ul
                    bind:this={assigneeListEl}
                    id="task-assignee-options"
                    role="listbox"
                    tabindex="-1"
                    class="assignee-listbox dropdown-content menu max-h-60 flex-nowrap overflow-y-auto rounded-box border border-base-200 bg-base-100 p-1 shadow-xl"
                    style="position-anchor:--task-assignee-anchor"
                    {...{ popover: "manual" } as any}
                  >
                    {#if assigneeSearching && !assigneeOptions.length}
                      <li
                        class="px-3 py-2 text-sm text-base-content/60"
                        role="status"
                        aria-live="polite"
                      >
                        Searching...
                      </li>
                    {:else if assigneeLookupError}
                      <li
                        class="px-3 py-2 text-sm text-error"
                        role="status"
                        aria-live="polite"
                      >
                        Unable to load users.
                      </li>
                    {:else}
                      {#if !assigneeOptions.length}
                        <li
                          class="px-3 py-2 text-sm text-base-content/60"
                          role="status"
                        >
                          No members found.
                        </li>
                      {/if}
                      {#each assigneeOptions as user, index (user.id)}
                        <li>
                          <button
                            id="task-assignee-option-{index}"
                            type="button"
                            tabindex="-1"
                            role="option"
                            aria-selected={selectedAssigneeId === user.id}
                            class="flex w-full items-center gap-3 rounded-md px-3 py-2 text-left text-sm hover:bg-base-200"
                            class:bg-base-200={index === assigneeActiveIndex}
                            onmousedown={(event) => event.preventDefault()}
                            onclick={() => selectAssigneeOption(user)}
                            onmouseenter={() => (assigneeActiveIndex = index)}
                          >
                            <div class="avatar avatar-placeholder">
                              <div
                                class="w-8 rounded-full bg-primary/10 text-xs text-primary"
                              >
                                <span>
                                  {assigneeInitials(
                                    user.full_name ||
                                      user.username ||
                                      user.email,
                                  )}
                                </span>
                              </div>
                            </div>
                            <span class="min-w-0 flex-1">
                              <span class="block truncate font-medium">
                                {user.full_name || user.username || user.email}
                              </span>
                              {#if user.email}
                                <span
                                  class="block truncate text-xs text-base-content/60"
                                >
                                  {user.email}
                                </span>
                              {/if}
                            </span>
                            {#if selectedAssigneeId === user.id}
                              <CheckIcon
                                class="size-4 shrink-0 text-primary"
                                aria-hidden="true"
                              />
                            {/if}
                          </button>
                        </li>
                      {/each}
                    {/if}
                  </ul>
                </div>
              </fieldset>
            </div>
          </div>

          {#if !isNew}
            <section
              class="space-y-2 mt-4"
              aria-labelledby="deliverable-heading"
            >
              <div class="flex items-center justify-between">
                <h3 id="deliverable-heading" class="text-sm font-medium">
                  Deliverable
                </h3>
                {#if activity && activity.revision_count > 0}
                  <span class="badge badge-warning badge-sm align-middle">
                    {activity.revision_count}
                    {activity.revision_count === 1 ? "revision" : "revisions"}
                  </span>
                {/if}
              </div>
              {#if deliverable?.has_deliverable}
                {#if deliverable.deliverable_content}
                  <div
                    class="rounded-lg border border-base-300 bg-base-200/50 px-3 py-2 text-sm whitespace-pre-wrap"
                  >
                    {deliverable.deliverable_content}
                  </div>
                {:else if deliverable.deliverable_url}
                  <a
                    class="flex min-w-0 items-center gap-2 rounded-lg border border-base-300 px-3 py-2 text-sm hover:bg-base-200"
                    href={deliverable.deliverable_url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <ExternalLinkIcon class="size-4 shrink-0" />
                    <span class="min-w-0 flex-1 truncate">
                      {deliverable.deliverable_url}
                    </span>
                  </a>
                {/if}
              {:else}
                <p class="text-sm text-base-content/60">
                  No deliverable has been submitted yet.
                </p>
              {/if}

              {#if canSubmitWork && !submitOpen}
                <div class="pt-1">
                  <button
                    type="button"
                    class="btn btn-primary btn-sm gap-1.5"
                    onclick={openSubmit}
                  >
                    <SendIcon class="size-4" />
                    Submit work
                  </button>
                </div>
              {/if}

              {#if submitOpen}
                <form
                  class="flex min-w-0 flex-col gap-3 rounded-lg border border-base-300 p-3"
                  onsubmit={(event) => {
                    event.preventDefault();
                    handleSubmit();
                  }}
                >
                  {#if submissionMode === "text"}
                    <fieldset class="fieldset">
                      <label class="label" for="submission-content">
                        Content
                      </label>
                      <textarea
                        id="submission-content"
                        class="textarea w-full min-h-[160px]"
                        bind:value={content}
                        placeholder="Paste the completed text (e.g. article, caption)"
                        required></textarea>
                    </fieldset>
                  {:else}
                    <fieldset class="fieldset">
                      <label class="label" for="external-link">
                        External Link
                      </label>
                      <input
                        id="external-link"
                        type="url"
                        class="input w-full"
                        bind:value={externalLink}
                        placeholder="https://drive.google.com/..."
                        required
                      />
                    </fieldset>
                  {/if}
                  <fieldset class="fieldset">
                    <label class="label" for="submit-notes">Notes</label>
                    <textarea
                      id="submit-notes"
                      class="textarea w-full min-h-[80px] resize-none"
                      bind:value={notes}
                      placeholder="Describe what was completed"></textarea>
                  </fieldset>
                  <div class="flex justify-end gap-2">
                    <button
                      type="button"
                      class="btn btn-ghost btn-sm"
                      onclick={() => (submitOpen = false)}
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={submitting}
                      class="btn btn-primary btn-sm gap-1.5"
                    >
                      <SendIcon class="size-4" />
                      {submitting ? "Submitting..." : "Submit for Review"}
                    </button>
                  </div>
                </form>
              {/if}

              {#if canReview && !reviewOpen}
                <div class="pt-1">
                  <button
                    type="button"
                    class="btn btn-primary btn-sm gap-1.5"
                    onclick={() => openReview(reviewableSubmission!)}
                  >
                    <CheckIcon class="size-4" />
                    Review submission
                  </button>
                </div>
              {/if}

              {#if reviewOpen && reviewableSubmission}
                <form
                  class="flex min-w-0 flex-col gap-3 rounded-lg border border-base-300 p-3"
                  onsubmit={(event) => {
                    event.preventDefault();
                    handleReview();
                  }}
                >
                  <fieldset class="fieldset">
                    <span class="label">Decision</span>
                    <div class="filter">
                      <input
                        class="btn btn-sm btn-square"
                        type="button"
                        value="×"
                        aria-label="Reset Decision"
                        onclick={() => (reviewDecision = "")}
                      />
                      {#each Object.entries(decisionLabel) as [value, label] (value)}
                        <input
                          class="btn btn-sm"
                          type="radio"
                          name="review-decision"
                          {value}
                          bind:group={reviewDecision}
                          aria-label={label}
                        />
                      {/each}
                    </div>
                  </fieldset>
                  <fieldset class="fieldset">
                    <label class="label" for="review-remarks">Remarks</label>
                    <textarea
                      id="review-remarks"
                      class="textarea w-full min-h-[100px] resize-none"
                      bind:value={reviewRemarks}
                      placeholder="Feedback for the worker..."></textarea>
                  </fieldset>
                  <div class="flex justify-end gap-2">
                    <button
                      type="button"
                      class="btn btn-outline border-base-300 btn-sm"
                      onclick={() => (reviewOpen = false)}
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={reviewing || !reviewDecision}
                      class="btn btn-primary btn-sm gap-1.5"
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
                    </button>
                  </div>
                </form>
              {/if}
            </section>
          {/if}
        {/if}
      </div>

      {#if !isNew}
        <!-- COMMENTS TAB -->
        <label class="tab gap-2">
          <input
            type="radio"
            name="task-detail-tabs-{modalInstanceId}"
            value="comments"
            bind:group={activeTab}
          />
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 24 24"
            fill="currentColor"
            class="size-4"
          >
            <path
              fill-rule="evenodd"
              d="M4.848 2.771A49.144 49.144 0 0 1 12 2.25c2.43 0 4.817.178 7.152.52 1.978.292 3.348 2.024 3.348 3.97v6.02c0 1.946-1.37 3.678-3.348 3.97a48.901 48.901 0 0 1-3.476.383.39.39 0 0 0-.297.17l-2.755 4.133a.75.75 0 0 1-1.248 0l-2.755-4.133a.39.39 0 0 0-.297-.17 48.9 48.9 0 0 1-3.476-.384c-1.978-.29-3.348-2.024-3.348-3.97V6.741c0-1.946 1.37-3.68 3.348-3.97ZM6.75 8.25a.75.75 0 0 1 .75-.75h9a.75.75 0 0 1 0 1.5h-9a.75.75 0 0 1-.75-.75Zm.75 2.25a.75.75 0 0 0 0 1.5H12a.75.75 0 0 0 0-1.5H7.5Z"
              clip-rule="evenodd"
            />
          </svg>
          Comments
          {#if comments.length}
            <div
              class="badge badge-error rounded-full w-2 text-[0.7rem] badge-xs"
            >
              {comments.length}
            </div>
          {/if}
        </label>
        <div
          class="tab-content space-y-4 bg-base-100 border-t-base-300 rounded-t-none pt-2"
        >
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
                  <li class="flex items-center gap-2 text-sm">
                    {#if EntryIcon}
                      <EntryIcon
                        class="size-4 shrink-0 text-base-content/50"
                        aria-hidden="true"
                      />
                    {/if}
                    <span class="shrink-0 font-medium">{entry.actor_name}</span>
                    <span class="text-base-content/70">
                      {activityActionText(entry)}
                    </span>
                    {#if entry.changed_at}
                      <span
                        class="ml-auto shrink-0 text-xs text-base-content/50"
                      >
                        {activityTimestamp(entry.changed_at)}
                      </span>
                    {/if}
                  </li>
                {/each}
              </ul>
            </section>
          {/if}
        </div>
      {/if}
    </div>
  {/if}
{/snippet}

{#snippet detailFooter()}
  {#if (task || isNew) && !loading && !error && activeTab !== "comments" && isPM}
    <Dialog.Footer class="gap-2 mt-8">
      {#if !isNew}
        <div class="flex-1">
          <button
            type="button"
            class={cn(
              "btn btn-outline border-base-300 btn-sm",
              "text-error hover:text-error hover:bg-error/10",
              deleteConfirm && "bg-error/10",
            )}
            onclick={handleDelete}
            aria-label={deleteConfirm ? "Confirm task deletion" : "Delete task"}
          >
            <Trash2Icon class="size-4" />
            {deleteConfirm ? "Click again to confirm" : ""}
          </button>
        </div>
      {/if}
      <div class="flex gap-2 {isNew ? 'w-full justify-end' : ''}">
        <button
          type="button"
          onclick={() => (open = false)}
          class="btn btn-outline border-base-300 btn-sm"
        >
          Cancel
        </button>
        <button
          type="button"
          onclick={handleSave}
          disabled={saving || (!isNew && isClosed)}
          class="btn btn-primary btn-sm gap-1.5"
        >
          <SaveIcon class="size-4" />
          {saving
            ? isNew
              ? "Creating..."
              : "Saving..."
            : isNew
              ? "Create Task"
              : "Save Changes"}
        </button>
      </div>
    </Dialog.Footer>
  {/if}
{/snippet}

<Dialog.Root bind:open>
  <Dialog.Content class="max-h-[95vh] overflow-y-auto max-w-xl!">
    {@render detailBody()}
    {@render detailFooter()}
  </Dialog.Content>
</Dialog.Root>

<style>
  /* DaisyUI's disabled text dimming only targets real input elements
     (`&:is(input), & :is(input)`), so it never reaches the date trigger,
     which is a button carrying a span. Match the same 40% base-content
     color so the disabled date text reads like every other field. */
  button.input:disabled {
    color: color-mix(in oklab, var(--color-base-content) 40%, transparent);
  }

  /* Assignee listbox: anchor-positioned popover, matches field width,
     flips above the field when the bottom would clip. */
  .assignee-listbox {
    inset: auto;
    margin: 0;
    margin-block-start: 4px;
    width: 20rem;
    z-index: 50;
  }

  /* Author display rules (menu/flex) override the UA's popover hiding,
     so the closed state must be explicit. */
  .assignee-listbox:not(:popover-open) {
    display: none;
  }

  @supports (position-area: block-end) {
    .assignee-listbox {
      position-area: block-end span-inline-end;
      width: anchor-size(width);
      position-try-fallbacks: flip-block;
    }
  }

  /* Calendar: flip above the field when the bottom would clip. */
  @supports (position-area: block-end) {
    .date-picker-popover-flip {
      position-try-fallbacks: flip-block;
    }
  }

  .date-picker-clear {
    appearance: none;
    padding: 0;
    border: 0;
    background: transparent;
    box-shadow: none;
    cursor: pointer;
  }

  .date-picker-clear:hover,
  .date-picker-clear:active {
    background: transparent;
  }

  .date-picker-clear:focus-visible {
    outline: 2px solid currentColor;
    outline-offset: 2px;
  }

  @media (prefers-reduced-motion: reduce) {
    .date-picker-icon-swap :global(.swap-on),
    .date-picker-icon-swap :global(.swap-off) {
      transition: none;
    }
  }
</style>
