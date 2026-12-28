import {
  createColumnHelper,
  renderComponent,
} from "@tanstack/svelte-table";
import type { Task, TaskTreeRow, TaskType } from "$lib/task-manager/types.js";
import type { ProjectTaskTableFeatures } from "./project-task-table-features.js";
import TaskAssigneeCell from "./task-assignee-cell.svelte";
import TaskDueCell from "./task-due-cell.svelte";
import TaskLinkCell from "./task-link-cell.svelte";
import TaskOpenCell from "./task-open-cell.svelte";
import TaskOpenHeader from "./task-open-header.svelte";
import TaskPriorityCell from "./task-priority-cell.svelte";
import TaskSelectCheckbox from "./task-select-checkbox.svelte";
import TaskStateCell from "./task-state-cell.svelte";
import TaskTableHeader from "./task-table-header.svelte";
import TaskTitleCell from "./task-title-cell.svelte";
import TaskTypeCell from "./task-type-cell.svelte";

const columnHelper = createColumnHelper<ProjectTaskTableFeatures, TaskTreeRow>();

function header(title: string) {
  return () => renderComponent(TaskTableHeader, { title });
}

export function createProjectTaskColumns(
  taskTypes: TaskType[],
  onOpen: (task: Task) => void,
  onExpandTask: (task: TaskTreeRow) => void,
) {
  return columnHelper.columns([
    columnHelper.display({
      id: "select",
      header: ({ table }) =>
        renderComponent(TaskSelectCheckbox, {
          checked: table.getIsAllPageRowsSelected(),
          indeterminate:
            table.getIsSomePageRowsSelected() &&
            !table.getIsAllPageRowsSelected(),
          onCheckedChange: (value: boolean) =>
            table.toggleAllPageRowsSelected(!!value),
          "aria-label": "Select all tasks on this page",
        }),
      cell: ({ row }) =>
        renderComponent(TaskSelectCheckbox, {
          checked: row.getIsSelected(),
          onCheckedChange: (value: boolean) => row.toggleSelected(!!value),
          "aria-label": `Select task: ${row.original.title ?? "Untitled task"}`,
        }),
      enableHiding: false,
    }),
    columnHelper.accessor("title", {
      id: "task",
      header: header("Task"),
      cell: ({ row }) => {
        const taskType = taskTypes.find(
          (type) => type.id === row.original.task_type_id,
        );
        const expandable = (row.original.subtask_count ?? 0) > 0;
        return renderComponent(TaskTitleCell, {
          task: row.original,
          typeName: row.original.task_type_name ?? taskType?.name,
          depth: row.depth,
          expandable,
          expanded: row.getIsExpanded(),
          onToggleExpand: () => {
            const expanding = !row.getIsExpanded();
            row.toggleExpanded();
            if (expanding) onExpandTask(row.original);
          },
          onOpen,
        });
      },
      enableHiding: false,
    }),
    columnHelper.accessor((task) => task.task_type_id, {
      id: "type",
      header: header("Type"),
      cell: ({ row }) => {
        const taskType = taskTypes.find(
          (type) => type.id === row.original.task_type_id,
        );
        return renderComponent(TaskTypeCell, {
          name: row.original.task_type_name ?? taskType?.name,
        });
      },
    }),
    columnHelper.accessor("assignee_name", {
      id: "assignee",
      header: header("Assignee"),
      cell: ({ row }) =>
        renderComponent(TaskAssigneeCell, {
          name: row.original.assignee_name,
          userId: row.original.assignee_user_id,
        }),
    }),
    columnHelper.accessor("priority", {
      id: "priority",
      header: header("Priority"),
      cell: ({ row }) =>
        renderComponent(TaskPriorityCell, {
          priority: row.original.priority,
        }),
    }),
    columnHelper.accessor((task) => task.workflow_state ?? task.status, {
      id: "state",
      header: header("State"),
      cell: ({ row }) =>
        renderComponent(TaskStateCell, {
          workflowState: row.original.workflow_state,
          status: row.original.status,
        }),
    }),
    columnHelper.accessor("due_date", {
      id: "due",
      header: header("Due"),
      cell: ({ row }) =>
        renderComponent(TaskDueCell, { dueDate: row.original.due_date }),
    }),
    columnHelper.display({
      id: "link",
      header: header("Link"),
      cell: ({ row }) => renderComponent(TaskLinkCell, { task: row.original }),
    }),
    columnHelper.display({
      id: "details",
      header: () => renderComponent(TaskOpenHeader),
      cell: () => renderComponent(TaskOpenCell),
      enableHiding: false,
    }),
  ]);
}
