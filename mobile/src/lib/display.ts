// Display metadata mirroring frontend/src/lib/task-manager/utils.ts and
// project-types.ts so mobile labels/colors match the web app.

export const PROJECT_TYPE_LABELS: Record<string, string> = {
  album_ep: "Album / EP",
  event: "Event",
  general: "General",
};

export function projectTypeLabel(value: string | null | undefined): string | null {
  if (!value) return null;
  return PROJECT_TYPE_LABELS[value] ?? value;
}

export const PROJECT_STATUS_META: Record<string, StateMeta> = {
  active: { label: "Active", bg: "#dcfce7", fg: "#166534" },
  closed: { label: "Closed", bg: "#f3f4f6", fg: "#4b5563" },
  archived: { label: "Archived", bg: "#fef3c7", fg: "#b45309" },
};

export function projectStatusMeta(status: string | null | undefined): StateMeta {
  const slug = (status ?? "active").toLowerCase();
  return (
    PROJECT_STATUS_META[slug] ?? {
      label: slug.charAt(0).toUpperCase() + slug.slice(1),
      bg: "#f3f4f6",
      fg: "#4b5563",
    }
  );
}

const LEGACY_STATE_ALIASES: Record<string, string> = {
  draft: "to_do",
  draft_assigned: "to_do",
  pending: "in_progress",
  for_approval: "for_review",
  submitted: "for_review",
  needs_revision: "in_progress",
  done: "closed",
};

// Mirrors taskState() in task-manager/utils.ts: workflow_state wins, then
// legacy status, with "submitted" folding into "for_review".
export function taskStateOf(task: {
  workflow_state?: string | null;
  status?: string | null;
}): string {
  const state = task.workflow_state ?? task.status ?? "to_do";
  const slug = String(state).toLowerCase().trim().replace(/\s+/g, "_");
  const aliased = slug === "submitted" ? "for_review" : (LEGACY_STATE_ALIASES[slug] ?? slug);
  return aliased;
}

export interface StateMeta {
  label: string;
  bg: string;
  fg: string;
}

export const TASK_STATE_META: Record<string, StateMeta> = {
  to_do: { label: "To Do", bg: "#f3f4f6", fg: "#4b5563" },
  in_progress: { label: "In Progress", bg: "#dbeafe", fg: "#1d4ed8" },
  for_review: { label: "For Review", bg: "#fef3c7", fg: "#b45309" },
  approved: { label: "Approved", bg: "#dcfce7", fg: "#166534" },
  closed: { label: "Closed", bg: "#dcfce7", fg: "#166534" },
  cancelled: { label: "Cancelled", bg: "#f3f4f6", fg: "#4b5563" },
};

export function taskStateMeta(task: {
  workflow_state?: string | null;
  status?: string | null;
}): StateMeta {
  const slug = taskStateOf(task);
  return (
    TASK_STATE_META[slug] ?? {
      label: slug
        .split("_")
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
        .join(" "),
      bg: "#f3f4f6",
      fg: "#4b5563",
    }
  );
}

// Column order matches the web page's STATUS_FILTERS.
export const TASK_STATE_COLUMNS = [
  "to_do",
  "in_progress",
  "for_review",
  "approved",
  "closed",
] as const;

export const PRIORITY_META: Record<string, { label: string; bg: string; fg: string }> = {
  urgent: { label: "Urgent", bg: "#fee2e2", fg: "#b91c1c" },
  high: { label: "High", bg: "#fef3c7", fg: "#b45309" },
  medium: { label: "Medium", bg: "#dbeafe", fg: "#1d4ed8" },
  low: { label: "Low", bg: "#f3f4f6", fg: "#4b5563" },
};

export function priorityMeta(value: string | null | undefined) {
  return PRIORITY_META[value ?? "medium"] ?? PRIORITY_META.medium;
}

export function formatDate(value: string | null | undefined): string | null {
  if (!value) return null;
  const d = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

export function isOverdue(task: { due_date?: string | null; workflow_state?: string | null; status?: string | null }): boolean {
  if (!task.due_date) return false;
  const state = taskStateOf(task);
  if (state === "approved" || state === "closed" || state === "cancelled") return false;
  const due = new Date(task.due_date.length === 10 ? `${task.due_date}T23:59:59` : task.due_date);
  return !Number.isNaN(due.getTime()) && due.getTime() < Date.now();
}

// Relative timestamp for comments and activity — mirrors timeAgo() in
// frontend/src/lib/task-manager/utils.ts.
export function timeAgo(value: string | null | undefined): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}
