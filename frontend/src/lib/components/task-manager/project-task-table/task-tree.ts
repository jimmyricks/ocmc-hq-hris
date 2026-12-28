import type { SubtaskRow } from "$lib/api/project-tasks.js";
import type { Task, TaskTreeRow } from "$lib/task-manager/types.js";

export function subtaskToTask(subtask: SubtaskRow): Task {
  const assignees = subtask.assignees ?? [];
  const firstAssignee = assignees[0];
  const assigneeNames = assignees
    .map((assignee) => assignee.name)
    .filter(Boolean)
    .join(", ");

  return {
    ...subtask,
    assignee_user_id: firstAssignee?.user_id ?? null,
    assignee_name: assigneeNames || null,
    assignee_avatar_url: firstAssignee?.avatar_url ?? null,
  } as Task;
}

function createdRank(task: TaskTreeRow) {
  return task.created_at ?? "9999-12-31T23:59:59.999Z";
}

function sortSubRows(node: TaskTreeRow) {
  node.subRows?.sort((a, b) => createdRank(a).localeCompare(createdRank(b)));
  node.subRows?.forEach(sortSubRows);
}

export function buildTaskTree(
  tasks: Task[],
  fetchedSubtasks: Record<string, SubtaskRow[]> = {},
): TaskTreeRow[] {
  const nodes = new Map<string, TaskTreeRow>();
  const insertOrder: string[] = [];

  const addNode = (task: Task) => {
    if (nodes.has(task.id)) return;
    nodes.set(task.id, { ...task, subRows: [] });
    insertOrder.push(task.id);
  };

  tasks.forEach(addNode);
  Object.values(fetchedSubtasks).forEach((subtasks) => {
    subtasks.forEach((subtask) => addNode(subtaskToTask(subtask)));
  });

  const roots: TaskTreeRow[] = [];
  const attached = new Set<string>();

  insertOrder.forEach((taskId) => {
    const node = nodes.get(taskId);
    if (!node || attached.has(taskId)) return;

    const parent = node.parent_task_id
      ? nodes.get(node.parent_task_id)
      : undefined;
    if (parent && parent.id !== node.id) {
      parent.subRows ??= [];
      parent.subRows.push(node);
    } else {
      roots.push(node);
    }
    attached.add(taskId);
  });

  roots.forEach(sortSubRows);
  return roots;
}
