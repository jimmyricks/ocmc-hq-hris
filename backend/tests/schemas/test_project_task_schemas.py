"""Schema contract for project_tasks: server-controlled fields and enums are enforced."""

from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.modules.project_tasks import schemas as s

SERVER_FIELDS = ["id", "workspace_id", "created_by", "created_at", "updated_at", "approved_by", "approved_at"]


@pytest.mark.parametrize("field", SERVER_FIELDS)
def test_task_create_and_update_reject_server_fields(field):
    base = {"project_id": "p1", "task_type_id": "t1", "title": "Task"}
    with pytest.raises(ValidationError):
        s.TaskCreate(**base, **{field: "x"})
    with pytest.raises(ValidationError):
        s.TaskUpdate(**{field: "x"})


def test_task_status_is_not_writable_through_create_or_update():
    with pytest.raises(ValidationError):
        s.TaskCreate(project_id="p1", task_type_id="t1", title="Task", status="done")
    with pytest.raises(ValidationError):
        s.TaskUpdate(status="done")


def test_task_priority_and_project_type_are_enumerations():
    with pytest.raises(ValidationError):
        s.TaskUpdate(priority="critical")
    with pytest.raises(ValidationError):
        s.ProjectCreate(name="P", manager_id="m1", project_type="retainer")


def test_project_create_requires_manager_and_accepts_workspace_request():
    with pytest.raises(ValidationError):
        s.ProjectCreate(name="P")
    create = s.ProjectCreate(name="P", manager_id="m1", workspace_id="w1")
    assert create.workspace_id == "w1"


def test_approval_decision_is_limited_to_known_values():
    assert s.TaskApprovalCreate(decision="approved").decision == "approved"
    with pytest.raises(ValidationError):
        s.TaskApprovalCreate(decision="maybe")


def test_action_driven_entities_have_no_update_schema():
    for name in ["TaskAssignment", "TaskSubmission", "TaskApproval"]:
        assert not hasattr(s, f"{name}Update")


def test_read_schemas_build_from_orm_style_objects_without_internals():
    row = SimpleNamespace(id="t1", title="Task", status="draft", priority="medium", project_id="p1",
                          task_type_id="tt1", category_id=None, workspace_id="w1", description=None,
                          due_date=None, updated_at=None, pay_amount=99, approved_rate=12)

    read = s.TaskRead.model_validate(row).model_dump()

    assert read["title"] == "Task"
    assert "pay_amount" not in read and "approved_rate" not in read


def test_task_list_item_carries_assignee_and_deliverable_summary():
    fields = set(s.TaskListItem.model_fields)

    assert {"assignee_user_id", "assignee_name", "deliverable", "due_date", "status"} <= fields
