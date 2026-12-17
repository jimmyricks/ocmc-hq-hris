import { useCallback, useEffect, useMemo, useState } from "react";
import { Alert, Linking, Pressable, ScrollView, StyleSheet } from "react-native";
import { Stack, useRouter } from "expo-router";
import { Button } from "@/components/ui/button";
import { DatePicker } from "@/components/ui/date-picker";
import { Input } from "@/components/ui/input";
import { Picker } from "@/components/ui/picker";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import {
  Check,
  ChevronDown,
  ChevronLeft,
  ExternalLink,
  Lock,
  Save,
  Send,
  Trash2,
} from "lucide-react-native";
import {
  approveSubmission,
  assignTask,
  createTask,
  deleteTask,
  getTask,
  getTaskActivity,
  getTaskDeliverable,
  getTaskWorkflowProgress,
  listEligibility,
  listProjectMembers,
  listTaskAssignments,
  listTaskSubmissions,
  listTaskTypes,
  submitWork,
  transitionTask,
  updateTask,
  type ApprovalDecision,
  type EligibilityRow,
  type ProjectMember,
  type TaskActivity,
  type TaskAssignment,
  type TaskDeliverable,
  type TaskDetail,
  type TaskSubmission,
  type TaskType,
  type WorkflowNextAction,
} from "@/api/tasks";
import { getProject, listAllProjects, type Project } from "@/api/projects";
import { lookupUsers, type DirectoryUser } from "@/api/users";
import { listTaskComments, type Comment } from "@/api/comments";
import { ApiError } from "@/api/client";
import { absoluteApiUrl } from "@/api/config";
import { useSession } from "@/lib/session";
import { MetaBadge } from "@/components/meta-badge";
import { TaskComments } from "@/components/tasks/task-comments";
import { taskStateMeta, taskStateOf } from "@/lib/display";
import { emitTaskChanged } from "@/lib/task-events";
import { BORDER_RADIUS } from "@/theme/globals";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { ActionSheet } from "@/components/ui/action-sheet";

const PRIORITY_OPTIONS = [
  { label: "Urgent", value: "urgent" },
  { label: "High", value: "high" },
  { label: "Medium", value: "medium" },
  { label: "Low", value: "low" },
] as const;

const SUBMISSION_ACTIONS = new Set(["submit", "submit_for_review", "submit_for_approval"]);

const REVIEW_ACTION_DECISIONS: Record<string, ApprovalDecision> = {
  approve: "approved",
  request_changes: "needs_revision",
  revise: "needs_revision",
  reject: "rejected",
};

const DECISION_LABELS: Record<ApprovalDecision, string> = {
  approved: "Approve",
  rejected: "Reject",
  needs_revision: "Request Revision",
};

function errorMessage(e: unknown, fallback: string): string {
  return e instanceof ApiError ? e.message : fallback;
}

function toDueDateInput(value: string | null | undefined): Date | undefined {
  if (!value) return undefined;
  const d = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  return Number.isNaN(d.getTime()) ? undefined : d;
}

function toDueDateValue(date: Date | undefined): string | undefined {
  if (!date) return undefined;
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}T00:00:00`;
}

function displayName(user: DirectoryUser | undefined, fallback: string): string {
  if (!user) return fallback;
  return user.full_name || user.username || user.email;
}

// Mirrors the web task-detail-modal: details form, workflow transitions,
// submit/review flows, comments, and activity. Used by both the detail
// route (taskId set) and the create route (createMode).
export function TaskDetailView({
  taskId,
  createMode = false,
  defaultProjectId,
}: {
  taskId?: string;
  createMode?: boolean;
  defaultProjectId?: string;
}) {
  const router = useRouter();
  const { user: currentUser } = useSession();

  const [task, setTask] = useState<TaskDetail | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [taskTypes, setTaskTypes] = useState<TaskType[]>([]);
  const [assignments, setAssignments] = useState<TaskAssignment[]>([]);
  const [submissions, setSubmissions] = useState<TaskSubmission[]>([]);
  const [comments, setComments] = useState<Comment[]>([]);
  const [members, setMembers] = useState<ProjectMember[]>([]);
  const [users, setUsers] = useState<DirectoryUser[]>([]);
  const [eligibility, setEligibility] = useState<EligibilityRow[]>([]);
  const [workflowActions, setWorkflowActions] = useState<WorkflowNextAction[]>([]);
  const [currentStateLabel, setCurrentStateLabel] = useState<string | null>(null);
  const [deliverable, setDeliverable] = useState<TaskDeliverable | null>(null);
  const [activity, setActivity] = useState<TaskActivity | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Editable draft
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [projectId, setProjectId] = useState(defaultProjectId ?? "");
  const [taskTypeId, setTaskTypeId] = useState("");
  const [categoryId, setCategoryId] = useState<string>("");
  const [priority, setPriority] = useState<string>("medium");
  const [dueDate, setDueDate] = useState<Date | undefined>(undefined);
  const [selectedAssigneeId, setSelectedAssigneeId] = useState("");

  const [saving, setSaving] = useState(false);
  const [titleError, setTitleError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  // Submit-work form
  const [submitOpen, setSubmitOpen] = useState(false);
  const [externalLink, setExternalLink] = useState("");
  const [content, setContent] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  // Review form
  const [reviewOpen, setReviewOpen] = useState(false);
  const [reviewDecision, setReviewDecision] = useState<ApprovalDecision | "">("approved");
  const [reviewRemarks, setReviewRemarks] = useState("");
  const [reviewing, setReviewing] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [transitionBusy, setTransitionBusy] = useState(false);
  const [stateSheetOpen, setStateSheetOpen] = useState(false);

  const isNew = createMode;
  const mutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  const borderColor = useColor("border");
  const cardColor = useColor("card");
  const primaryColor = useColor("primary");

  const applyTask = useCallback((t: TaskDetail) => {
    setTask(t);
    setTitle(t.title ?? "");
    setDescription(t.description ?? "");
    setProjectId(t.project_id ?? "");
    setTaskTypeId(t.task_type_id ?? "");
    setCategoryId(t.category_id ?? "");
    setPriority(t.priority ?? "medium");
    setDueDate(toDueDateInput(t.due_date));
  }, []);

  const load = useCallback(async () => {
    if (!taskId) return;
    try {
      const t = await getTask(taskId);
      setError(null);
      applyTask(t);
      const results = await Promise.allSettled([
        listTaskAssignments(taskId),
        listTaskSubmissions(taskId),
        listTaskComments(taskId),
        getTaskActivity(taskId),
        getTaskWorkflowProgress(taskId),
        getTaskDeliverable(taskId),
        listTaskTypes(),
        listProjectMembers(t.project_id ?? ""),
        lookupUsers({ projectId: t.project_id ?? undefined }),
        t.project_id ? getProject(t.project_id) : Promise.resolve(null),
      ]);
      const value = <T,>(r: PromiseSettledResult<T>, fallback: T): T =>
        r.status === "fulfilled" ? r.value : fallback;
      const a = value(results[0], [] as TaskAssignment[]);
      setAssignments(a);
      setSelectedAssigneeId(a.find((x) => x.is_active !== false)?.user_id ?? "");
      setSubmissions(value(results[1], [] as TaskSubmission[]));
      setComments(value(results[2], [] as Comment[]));
      setActivity(value(results[3], null));
      const prog = value(results[4], null);
      setWorkflowActions(prog?.node?.next_actions ?? []);
      setCurrentStateLabel(prog?.node?.current_state_label ?? null);
      setDeliverable(value(results[5], null));
      setTaskTypes(value(results[6], [] as TaskType[]));
      setMembers(value(results[7], [] as ProjectMember[]));
      setUsers(value(results[8], [] as DirectoryUser[]));
      const proj = value(results[9], null);
      if (proj) setProjects([proj]);
    } catch (e) {
      setError(errorMessage(e, "Failed to load task"));
    } finally {
      setLoading(false);
    }
  }, [taskId, applyTask]);

  // Initial load: detail mode hits the API; create mode only needs reference data.
  useEffect(() => {
    let cancelled = false;
    if (isNew) {
      Promise.allSettled([
        listTaskTypes(),
        listAllProjects(),
        listEligibility(),
      ]).then((results) => {
        if (cancelled) return;
        const value = <T,>(r: PromiseSettledResult<T>, fallback: T): T =>
          r.status === "fulfilled" ? r.value : fallback;
        setTaskTypes(value(results[0], [] as TaskType[]));
        setProjects(value(results[1], [] as Project[]));
        setEligibility(value(results[2], [] as EligibilityRow[]));
        // Employees can only assign tasks to themselves, so pre-select them.
        if (currentUser?.roles.includes("employee")) {
          setSelectedAssigneeId(currentUser.id);
        }
        setLoading(false);
      });
    } else {
      // Deferred into a microtask so the load's state updates never run
      // synchronously inside the effect body.
      void Promise.resolve().then(() => load());
      listEligibility()
        .then((rows) => {
          if (!cancelled) setEligibility(rows);
        })
        .catch(() => {});
    }
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [taskId, isNew]);

  // Create mode: members and assignable users depend on the picked project.
  useEffect(() => {
    if (!isNew || !projectId) return;
    let cancelled = false;
    Promise.allSettled([
      listProjectMembers(projectId),
      lookupUsers({ projectId }),
    ]).then((results) => {
      if (cancelled) return;
      if (results[0].status === "fulfilled") setMembers(results[0].value);
      if (results[1].status === "fulfilled") setUsers(results[1].value);
    });
    return () => {
      cancelled = true;
    };
  }, [isNew, projectId]);

  // ---- Derived state, mirroring the web modal ----

  const project = useMemo(
    () => projects.find((p) => p.id === (task?.project_id ?? projectId)) ?? null,
    [projects, task, projectId],
  );

  const isAdmin = Boolean(
    currentUser?.is_superuser || currentUser?.roles.includes("administrator"),
  );
  const isPM =
    isAdmin ||
    project?.manager_id === currentUser?.id ||
    members.some(
      (m) => m.user_id === currentUser?.id && m.role === "manager" && m.is_active !== false,
    );

  const myAssignment = assignments.find(
    (a) => a.user_id === currentUser?.id && a.is_active !== false,
  );

  const stateValue = task ? taskStateOf(task) : null;
  const stateMeta = task ? taskStateMeta(task) : null;
  const stateLabel = currentStateLabel ?? stateMeta?.label ?? "";
  const isForReview =
    stateValue === "for_review" || stateValue === "for_approval" || stateValue === "submitted";
  const isClosed = stateValue === "closed" || stateValue === "cancelled";
  const isPayrollLocked = Boolean(task?.payroll_locked);
  // Only supervisors edit task details; employees interact through
  // submissions and comments — same rule as the web modal.
  const fieldsLocked = isForReview || isClosed || isPayrollLocked || (!isNew && !isPM);
  const taskTypeLocked = fieldsLocked || stateValue === "approved";
  const assigneeDisabled = (isNew && !isPM) || (!isNew && (fieldsLocked || !isPM || saving));

  const activeTaskType = taskTypes.find((tt) => tt.id === taskTypeId);
  const submissionMode = activeTaskType?.submission_mode ?? deliverable?.submission_mode ?? "link";

  const reviewableSubmission = submissions.find(
    (s) => s.status === "submitted" || s.status === "under_review",
  );

  const isEligible = useCallback(
    (userId: string, typeId: string) =>
      eligibility.some((row) => row.user_id === userId && row.task_type_id === typeId),
    [eligibility],
  );

  const assignableTaskTypes = useMemo(
    () => (selectedAssigneeId ? taskTypes.filter((tt) => isEligible(selectedAssigneeId, tt.id)) : taskTypes),
    [taskTypes, selectedAssigneeId, isEligible],
  );

  const assigneeOptions = useMemo(() => {
    const eligibleUsers = taskTypeId ? users.filter((u) => isEligible(u.id, taskTypeId)) : users;
    return [
      { label: "Unassigned", value: "" },
      ...eligibleUsers.map((u) => ({
        label: displayName(u, u.id) + (u.is_active === false ? " (inactive)" : ""),
        value: u.id,
        description: u.email,
        avatarUrl: u.avatar_url,
        showAvatar: true,
      })),
    ];
  }, [users, taskTypeId, isEligible]);

  const canSubmitWork =
    Boolean(myAssignment) &&
    workflowActions.some((t) => SUBMISSION_ACTIONS.has(t.action_slug));
  const canReview =
    Boolean(reviewableSubmission) &&
    workflowActions.some((t) => t.action_slug in REVIEW_ACTION_DECISIONS);

  function transitionDisabled(action: WorkflowNextAction): boolean {
    if (SUBMISSION_ACTIONS.has(action.action_slug)) return !myAssignment;
    if (action.action_slug in REVIEW_ACTION_DECISIONS) return !reviewableSubmission;
    return false;
  }

  // ---- Actions ----

  async function reloadQuietly() {
    await load();
  }

  async function handleSave() {
    setTitleError(null);
    setActionError(null);
    if (!title.trim()) {
      setTitleError("Task name is required.");
      return;
    }
    setSaving(true);
    try {
      if (isNew) {
        if (!projectId || !taskTypeId) {
          setActionError(!projectId ? "Choose a project." : "Choose a task type.");
          setSaving(false);
          return;
        }
        const created = await createTask({
          project_id: projectId,
          task_type_id: taskTypeId,
          title: title.trim(),
          category_id: categoryId || undefined,
          priority: (priority || "medium") as "low" | "medium" | "high" | "urgent",
          due_date: toDueDateValue(dueDate),
          description: description || undefined,
        });
        if (selectedAssigneeId) {
          try {
            await assignTask(created.id, selectedAssigneeId);
          } catch {
            // The task exists even if the assignment fails — same tolerance as the web flow.
          }
        }
        emitTaskChanged();
        router.back();
      } else if (task) {
        await updateTask(task.id, {
          title: title.trim(),
          description,
          priority: priority as "low" | "medium" | "high" | "urgent",
          due_date: toDueDateValue(dueDate) ?? null,
          category_id: categoryId || null,
          task_type_id: taskTypeId || null,
        });
        const activeAssigneeId = assignments.find((a) => a.is_active !== false)?.user_id ?? "";
        if (selectedAssigneeId && selectedAssigneeId !== activeAssigneeId) {
          await assignTask(task.id, selectedAssigneeId);
        }
        await reloadQuietly();
        emitTaskChanged();
      }
    } catch (e) {
      setActionError(errorMessage(e, "Failed to save task"));
    } finally {
      setSaving(false);
    }
  }

  async function confirmDelete() {
    if (!task) return;
    setActionError(null);
    try {
      await deleteTask(task.id);
      emitTaskChanged();
      router.back();
    } catch (e) {
      setActionError(errorMessage(e, "Failed to delete task"));
    }
  }

  function handleDelete() {
    if (!task) return;
    Alert.alert(
      "Delete task?",
      "This cannot be undone.",
      [
        { text: "Cancel", style: "cancel" },
        { text: "Delete", style: "destructive", onPress: () => void confirmDelete() },
      ],
    );
  }

  function openSubmit() {
    setExternalLink(deliverable?.deliverable_url ?? "");
    setContent("");
    setNotes("");
    setSubmitError(null);
    setReviewOpen(false);
    setSubmitOpen(true);
  }

  function openReview(decision: ApprovalDecision = "approved") {
    setReviewDecision(decision);
    setReviewRemarks("");
    setReviewError(null);
    setSubmitOpen(false);
    setReviewOpen(true);
  }

  async function handleWorkflowAction(action: WorkflowNextAction) {
    if (!task || transitionDisabled(action)) return;
    const slug = action.action_slug;
    if (SUBMISSION_ACTIONS.has(slug)) {
      openSubmit();
      return;
    }
    if (slug in REVIEW_ACTION_DECISIONS && reviewableSubmission) {
      openReview(REVIEW_ACTION_DECISIONS[slug]);
      return;
    }
    setTransitionBusy(true);
    setActionError(null);
    try {
      await transitionTask(task.id, slug);
      await reloadQuietly();
      emitTaskChanged();
    } catch (e) {
      setActionError(errorMessage(e, "Failed to update task status"));
    } finally {
      setTransitionBusy(false);
    }
  }

  async function handleSubmitWork() {
    if (!myAssignment) return;
    setSubmitError(null);
    if (submissionMode === "text") {
      if (!content.trim()) {
        setSubmitError("Add the completed work before submitting.");
        return;
      }
    } else {
      try {
        const url = new URL(externalLink);
        if (!["http:", "https:"].includes(url.protocol)) throw new Error();
      } catch {
        setSubmitError("Enter a complete HTTP or HTTPS link.");
        return;
      }
    }
    setSubmitting(true);
    try {
      await submitWork({
        task_assignment_id: myAssignment.id,
        notes: notes || undefined,
        external_link: submissionMode === "text" ? undefined : externalLink || undefined,
        content: submissionMode === "text" ? content || undefined : undefined,
      });
      setSubmitOpen(false);
      await reloadQuietly();
      emitTaskChanged();
    } catch (e) {
      setSubmitError(errorMessage(e, "Failed to submit work"));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReview() {
    if (!reviewableSubmission || !reviewDecision) return;
    setReviewError(null);
    if (reviewDecision !== "approved" && !reviewRemarks.trim()) {
      setReviewError("Remarks are required for reject or revision requests.");
      return;
    }
    setReviewing(true);
    try {
      await approveSubmission(reviewableSubmission.id, {
        decision: reviewDecision,
        remarks: reviewRemarks || undefined,
      });
      setReviewOpen(false);
      await reloadQuietly();
      emitTaskChanged();
    } catch (e) {
      setReviewError(errorMessage(e, "Review failed"));
    } finally {
      setReviewing(false);
    }
  }

  // ---- Render ----

  if (loading) {
    return (
      <View style={styles.loadingBody}>
        <Skeleton height={30} style={{ width: "60%", borderRadius: 8 }} />
        <Skeleton height={200} style={{ borderRadius: 12 }} />
        <Skeleton height={120} style={{ borderRadius: 12 }} />
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.center}>
        <Text variant="subtitle">{error}</Text>
        <Text variant="caption" style={{ color: mutedColor, marginTop: 6 }}>
          The task may have been removed.
        </Text>
      </View>
    );
  }

  const priorityOptions = PRIORITY_OPTIONS.map((p) => ({ label: p.label, value: p.value }));
  const showFooter = isPM || isNew;
  const saveDisabled = saving || (!isNew && isClosed);

  return (
    <ScrollView
      style={{ flex: 1 }}
      contentContainerStyle={styles.body}
      keyboardShouldPersistTaps="handled"
    >
      {/* Navigation header: task state (+lock) on the left of the actions,
          delete/save as icon buttons — replaces the in-body status row. */}
      <Stack.Screen
        options={{
          title: "",
          headerBackVisible: false,
          headerLeft: () => (
            <Pressable
              accessibilityLabel="Go back"
              onPress={() => router.back()}
              hitSlop={10}
              style={{ marginLeft: -8, padding: 4 }}
            >
              <ChevronLeft size={24} color={primaryColor} />
            </Pressable>
          ),
          headerRight: () => (
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              {showFooter && !isNew ? (
                <Button
                  label="Delete task"
                  variant="ghost"
                  size="sm"
                  style={styles.headerActionButton}
                  onPress={() => void handleDelete()}
                >
                  <Trash2 size={16} color={errorColor} />
                </Button>
              ) : null}
              {showFooter ? (
                <Button
                  label={isNew ? "Create task" : "Save changes"}
                  size="sm"
                  icon={Save}
                  loading={saving}
                  disabled={saveDisabled}
                  style={styles.headerActionButton}
                  onPress={() => void handleSave()}
                />
              ) : null}
            </View>
          ),
        }}
      />

      {/* Workflow state: the chip is a button — tapping it opens the
          action sheet with the available transitions, like the web dropdown. */}
      {!isNew && task ? (
        <View style={styles.stateRow}>
          <Pressable
            accessibilityLabel={`Task state: ${stateLabel}. Change state`}
            disabled={workflowActions.length === 0}
            onPress={() => setStateSheetOpen(true)}
            style={[
              styles.stateButton,
              { backgroundColor: stateMeta?.bg ?? "#f3f4f6" },
              workflowActions.length === 0 && { opacity: 0.7 },
            ]}
          >
            <Text style={{ color: stateMeta?.fg ?? "#4b5563", fontWeight: "700", fontSize: 14 }}>
              {stateLabel || "Task"}
            </Text>
            {workflowActions.length > 0 ? (
              <ChevronDown size={15} color={stateMeta?.fg ?? "#4b5563"} />
            ) : null}
          </Pressable>
          {fieldsLocked || taskTypeLocked ? (
            <View style={{ flexDirection: "row", alignItems: "center", gap: 4 }}>
              <Lock size={13} color={mutedColor} />
              <Text variant="caption" style={{ color: mutedColor, fontSize: 12 }}>
                {isForReview ? "Locked for review" : "Locked"}
              </Text>
            </View>
          ) : null}
        </View>
      ) : null}

      <ActionSheet
        visible={stateSheetOpen}
        onClose={() => setStateSheetOpen(false)}
        title="Move task"
        options={workflowActions.map((action) => ({
          title: action.to_state_label
            ? `${action.action_label} → ${action.to_state_label}`
            : action.action_label,
          destructive: action.action_slug === "cancel",
          disabled: transitionBusy || transitionDisabled(action),
          onPress: () => void handleWorkflowAction(action),
        }))}
      />

      {actionError ? (
        <Text variant="caption" style={{ color: errorColor }}>
          {actionError}
        </Text>
      ) : null}

      <Tabs defaultValue="details" enableSwipe={false}>
        <TabsList>
          <TabsTrigger value="details">Details</TabsTrigger>
          {!isNew ? (
            <TabsTrigger value="comments">
              {comments.length ? `Comments (${comments.length})` : "Comments"}
            </TabsTrigger>
          ) : null}
        </TabsList>

        <TabsContent value="details" style={{ paddingTop: 16 }}>
          <View style={{ gap: 16 }}>
            {isNew ? (
              <Select
                label="Project"
                placeholder="Select project..."
                options={projects.map((p) => ({ label: p.name ?? "Untitled", value: p.id }))}
                value={projectId}
                onValueChange={(v) => setProjectId(v)}
                variant="outline"
                modalTitle="Project"
                searchable
              />
            ) : null}

            <Input
              label="Task Name"
              placeholder="Task Name"
              value={title}
              onChangeText={(v) => {
                setTitle(v);
                setTitleError(null);
              }}
              editable={!fieldsLocked}
              disabled={fieldsLocked}
              error={titleError ?? undefined}
              maxLength={255}
              variant="outline"
              labelPosition="stacked"
            />

            <Input
              label="Description"
              placeholder="Add details..."
              type="textarea"
              rows={4}
              value={description}
              onChangeText={setDescription}
              variant="outline"
              editable={!fieldsLocked}
              disabled={fieldsLocked}
            />

            <Select
              label="Task Type"
              placeholder="Select..."
              options={assignableTaskTypes.map((tt) => ({ label: tt.name ?? "", value: tt.id }))}
              value={taskTypeId}
              onValueChange={(v) => setTaskTypeId(v)}
              disabled={taskTypeLocked || taskTypes.length === 0}
              variant="outline"
              modalTitle="Task Type"
              searchable
            />

            <View style={styles.formColumns}>
              <View style={styles.formColumn}>
                <Picker
                  label="Priority"
                  options={priorityOptions}
                  value={priority}
                  onValueChange={(v) => setPriority(v)}
                  disabled={fieldsLocked}
                  variant="outline"
                  modalTitle="Priority"
                />
              </View>
              <View style={styles.formColumn}>
                <DatePicker
                  label="Due Date"
                  mode="date"
                  value={dueDate}
                  variant="outline"
                  onChange={(v) => setDueDate(v)}
                  disabled={fieldsLocked}
                />
              </View>
            </View>

            <Select
              label="Assigned To"
              placeholder={selectedAssigneeId || isNew ? "Search project members..." : "Unassigned"}
              options={assigneeOptions}
              value={selectedAssigneeId}
              onValueChange={(v) => setSelectedAssigneeId(v)}
              disabled={assigneeDisabled}
              variant="outline"
              modalTitle="Assigned To"
              searchable
            />

            {selectedAssigneeId ? (
              <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
                <Avatar size={30}>
                  {users.find((u) => u.id === selectedAssigneeId)?.avatar_url ? (
                    <AvatarImage
                      source={{ uri: absoluteApiUrl(users.find((u) => u.id === selectedAssigneeId)!.avatar_url!) }}
                    />
                  ) : null}
                  <AvatarFallback>
                    {displayName(users.find((u) => u.id === selectedAssigneeId), "?")
                      .split(" ")
                      .map((part) => part[0])
                      .filter(Boolean)
                      .slice(0, 2)
                      .join("")
                      .toUpperCase()}
                  </AvatarFallback>
                </Avatar>
                <Text style={{ fontSize: 15 }}>
                  {displayName(users.find((u) => u.id === selectedAssigneeId), "Unknown user")}
                </Text>
              </View>
            ) : null}
          </View>

          {/* Deliverable section */}
          {!isNew ? (
            <View style={styles.deliverable}>
              <View style={styles.deliverableHeader}>
                <Text variant="subtitle">Deliverable</Text>
                {activity && activity.revision_count > 0 ? (
                  <MetaBadge bg="#fef3c7" fg="#b45309">
                    {`${activity.revision_count} ${activity.revision_count === 1 ? "revision" : "revisions"}`}
                  </MetaBadge>
                ) : null}
              </View>

              {deliverable?.has_deliverable ? (
                deliverable.deliverable_content ? (
                  <View style={[styles.deliverableBox, { borderColor, backgroundColor: cardColor }]}>
                    <Text style={{ fontSize: 14 }}>{deliverable.deliverable_content}</Text>
                  </View>
                ) : deliverable.deliverable_url ? (
                  <Pressable
                    style={[styles.deliverableLink, { borderColor }]}
                    onPress={() => void Linking.openURL(deliverable.deliverable_url!)}
                  >
                    <ExternalLink size={15} color={primaryColor} />
                    <Text
                      numberOfLines={1}
                      style={{ flex: 1, color: primaryColor, fontSize: 14 }}
                    >
                      {deliverable.deliverable_url}
                    </Text>
                  </Pressable>
                ) : null
              ) : (
                <Text variant="caption" style={{ color: mutedColor, fontSize: 14 }}>
                  No deliverable has been submitted yet.
                </Text>
              )}

              {canSubmitWork && !submitOpen ? (
                <Button size="sm" icon={Send} onPress={openSubmit} style={{ alignSelf: "flex-start" }}>
                  Submit work
                </Button>
              ) : null}

              {submitOpen ? (
                <View style={[styles.inlineForm, { borderColor }]}>
                  {submissionMode === "text" ? (
                    <Input
                      label="Content"
                      type="textarea"
                      rows={5}
                      value={content}
                      onChangeText={setContent}
                      placeholder="Paste the completed text (e.g. article, caption)"
                      variant="outline"
                    />
                  ) : (
                    <Input
                      label="External Link"
                      value={externalLink}
                      onChangeText={setExternalLink}
                      placeholder="https://drive.google.com/..."
                      autoCapitalize="none"
                      keyboardType="url"
                      variant="outline"
                      labelPosition="stacked"
                    />
                  )}
                  <Input
                    label="Notes"
                    type="textarea"
                    rows={3}
                    value={notes}
                    onChangeText={setNotes}
                    placeholder="Describe what was completed"
                    variant="outline"
                  />
                  {submitError ? (
                    <Text variant="caption" style={{ color: errorColor }}>
                      {submitError}
                    </Text>
                  ) : null}
                  <View style={styles.inlineFormButtons}>
                    <Button size="sm" variant="ghost" onPress={() => setSubmitOpen(false)}>
                      Cancel
                    </Button>
                    <Button
                      size="sm"
                      icon={Send}
                      disabled={submitting}
                      loading={submitting}
                      onPress={() => void handleSubmitWork()}
                    >
                      {submitting ? "Submitting..." : "Submit for Review"}
                    </Button>
                  </View>
                </View>
              ) : null}

              {canReview && !reviewOpen ? (
                <Button
                  size="sm"
                  icon={Check}
                  onPress={() => openReview()}
                  style={{ alignSelf: "flex-start" }}
                >
                  Review submission
                </Button>
              ) : null}

              {reviewOpen && reviewableSubmission ? (
                <View style={[styles.inlineForm, { borderColor }]}>
                  <Text style={{ fontSize: 14, fontWeight: "600" }}>Decision</Text>
                  <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
                    {(Object.keys(DECISION_LABELS) as ApprovalDecision[]).map((value) => {
                      const active = reviewDecision === value;
                      return (
                        <Pressable
                          key={value}
                          onPress={() => setReviewDecision(active ? "" : value)}
                          style={[
                            styles.decisionChip,
                            { borderColor },
                            active && { backgroundColor: primaryColor, borderColor: primaryColor },
                          ]}
                        >
                          <Text
                            variant="caption"
                            style={{ fontWeight: "600", fontSize: 13, color: active ? "#fff" : undefined }}
                          >
                            {DECISION_LABELS[value]}
                          </Text>
                        </Pressable>
                      );
                    })}
                  </View>
                  <Input
                    label="Remarks"
                    type="textarea"
                    rows={3}
                    value={reviewRemarks}
                    onChangeText={setReviewRemarks}
                    placeholder="Feedback for the worker..."
                    variant="outline"
                  />
                  {reviewError ? (
                    <Text variant="caption" style={{ color: errorColor }}>
                      {reviewError}
                    </Text>
                  ) : null}
                  <View style={styles.inlineFormButtons}>
                    <Button size="sm" variant="ghost" onPress={() => setReviewOpen(false)}>
                      Cancel
                    </Button>
                    <Button
                      size="sm"
                      disabled={reviewing || !reviewDecision}
                      loading={reviewing}
                      onPress={() => void handleReview()}
                    >
                      {reviewing
                        ? "Submitting..."
                        : reviewDecision
                          ? DECISION_LABELS[reviewDecision]
                          : "Select a decision"}
                    </Button>
                  </View>
                </View>
              ) : null}
            </View>
          ) : null}

        </TabsContent>

        {!isNew && taskId ? (
          <TabsContent value="comments" style={{ paddingTop: 16 }}>
            <TaskComments
              taskId={taskId}
              comments={comments}
              onCommentsChange={setComments}
              users={users}
              currentUser={currentUser}
              activity={activity}
            />
          </TabsContent>
        ) : null}
      </Tabs>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  loadingBody: {
    padding: 16,
    gap: 14,
  },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
  },
  body: {
    padding: 16,
    paddingBottom: 40,
    gap: 12,
  },
  headerActionButton: {
    height: 32,
    minWidth: 36,
    paddingHorizontal: 9,
    borderRadius: 10,
  },
  formColumns: {
    flexDirection: "row",
    gap: 12,
  },
  formColumn: {
    flex: 1,
    minWidth: 0,
  },
  stateRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  stateButton: {
    flexDirection: "row",
    alignItems: "center",
    gap: 5,
    borderRadius: BORDER_RADIUS,
    paddingHorizontal: 12,
    paddingVertical: 7,
    alignSelf: "flex-start",
  },
  actionsRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  deliverable: {
    marginTop: 20,
    gap: 10,
  },
  deliverableHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  deliverableBox: {
    borderWidth: 1,
    borderRadius: BORDER_RADIUS,
    paddingHorizontal: 12,
    paddingVertical: 10,
  },
  deliverableLink: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderRadius: BORDER_RADIUS,
    paddingHorizontal: 12,
    paddingVertical: 10,
  },
  inlineForm: {
    borderWidth: 1,
    borderRadius: BORDER_RADIUS,
    padding: 12,
    gap: 12,
  },
  inlineFormButtons: {
    flexDirection: "row",
    justifyContent: "flex-end",
    gap: 8,
  },
  decisionChip: {
    borderWidth: 1,
    borderRadius: BORDER_RADIUS,
    paddingHorizontal: 12,
    paddingVertical: 7,
  },
  footer: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    marginTop: 24,
  },
});
