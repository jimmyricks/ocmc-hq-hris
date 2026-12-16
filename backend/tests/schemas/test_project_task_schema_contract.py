"""Contract checks for project_tasks schemas: writable fields, server fields, and payroll exclusion."""

import pytest
from pydantic import ValidationError

from app.modules.project_tasks import schemas as s

SERVER_CONTROLLED = {
    "id", "workspace_id", "created_by", "last_modified_by", "created_at", "updated_at",
    "approved_by", "approved_at", "payroll_period_id", "payslip_id", "pay_amount",
    "approved_rate", "approved_quantity", "approved_amount", "submitted_by", "submitted_at",
    "assigned_by", "assigned_at", "unassigned_at", "decided_at", "approver_id", "version",
    "idx", "joined_at",
}
PAYROLL_FIELDS = {"pay_amount", "approved_rate", "approved_quantity", "approved_amount", "payroll_period_id", "payslip_id"}
# Read models may expose the payroll period reference; pay amounts and payslip links never appear.
PAYROLL_SECRET_FIELDS = PAYROLL_FIELDS - {"payroll_period_id"}
# Project writes accept workspace_id/team_id/status as *requests*; the route validates them
# against the caller's access before writing. Every other server-controlled field stays forbidden.
PROJECT_WRITE_REQUEST_FIELDS = {"workspace_id", "team_id", "status"}
# TaskRead carries server-computed fields that are not table columns.
TASK_READ_DERIVED_FIELDS = {
    "workflow_state", "payroll_locked", "links", "project_name", "task_type_name", "category_name",
}

WRITE_MODELS = [
    s.ProjectCreate, s.ProjectUpdate, s.TaskCreate, s.TaskUpdate,
    s.TaskCategoryCreate, s.TaskCategoryUpdate, s.TaskAssignmentCreate,
    s.TaskSubmissionCreate, s.TaskApprovalCreate, s.TaskLinkCreate, s.TaskLinkUpdate,
    s.ProjectMemberCreate, s.ProjectMemberUpdate,
]


@pytest.mark.parametrize("model", WRITE_MODELS, ids=lambda m: m.__name__)
def test_write_models_never_accept_server_controlled_fields(model):
    forbidden = SERVER_CONTROLLED - (
        PROJECT_WRITE_REQUEST_FIELDS if model in {s.ProjectCreate, s.ProjectUpdate} else set()
    )
    assert not (set(model.model_fields) & forbidden)


@pytest.mark.parametrize("model", WRITE_MODELS, ids=lambda m: m.__name__)
def test_write_models_never_accept_payroll_fields(model):
    assert not (set(model.model_fields) & PAYROLL_FIELDS)


def test_task_list_item_exposes_summary_but_no_pay_fields():
    fields = set(s.TaskListItem.model_fields)
    assert {"assignee_name", "deliverable", "due_date"} <= fields
    assert not (fields & PAYROLL_SECRET_FIELDS)
    assert not (set(s.TaskDeliverable.model_fields) & PAYROLL_SECRET_FIELDS)


def test_project_write_accepts_workspace_request_but_rejects_server_fields():
    create = s.ProjectCreate(name="Album", manager_id="user-1", workspace_id="ws-other")
    assert create.workspace_id == "ws-other"
    with pytest.raises(ValidationError):
        s.ProjectCreate(name="Album", manager_id="user-1", created_by="user-2")


def test_task_update_rejects_client_workspace_id():
    with pytest.raises(ValidationError):
        s.TaskUpdate(workspace_id="ws-other")


@pytest.mark.parametrize(
    "model",
    [s.ProjectRead, s.TaskRead, s.TaskCategoryRead, s.TaskAssignmentRead, s.TaskSubmissionRead,
     s.TaskApprovalRead, s.TaskLinkRead, s.ProjectMemberRead],
    ids=lambda m: m.__name__,
)
def test_read_models_build_from_attributes(model):
    assert model.model_config.get("from_attributes") is True
