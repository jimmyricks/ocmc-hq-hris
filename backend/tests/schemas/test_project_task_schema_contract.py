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

WRITE_MODELS = [
    s.ProjectCreate, s.ProjectUpdate, s.TaskCreate, s.TaskUpdate,
    s.TaskCategoryCreate, s.TaskCategoryUpdate, s.TaskAssignmentCreate,
    s.TaskSubmissionCreate, s.TaskApprovalCreate, s.TaskLinkCreate, s.TaskLinkUpdate,
    s.ProjectMemberCreate, s.ProjectMemberUpdate,
]


@pytest.mark.parametrize("model", WRITE_MODELS, ids=lambda m: m.__name__)
def test_write_models_never_accept_server_controlled_fields(model):
    assert not (set(model.model_fields) & SERVER_CONTROLLED)


@pytest.mark.parametrize("model", WRITE_MODELS, ids=lambda m: m.__name__)
def test_write_models_never_accept_payroll_fields(model):
    assert not (set(model.model_fields) & PAYROLL_FIELDS)


def test_task_list_item_exposes_summary_but_no_pay_fields():
    fields = set(s.TaskListItem.model_fields)
    assert {"assignee_name", "deliverable", "due_date"} <= fields
    assert not (fields & PAYROLL_FIELDS)
    assert not (set(s.TaskDeliverable.model_fields) & PAYROLL_FIELDS)


def test_project_create_rejects_client_workspace_id():
    with pytest.raises(ValidationError):
        s.ProjectCreate(name="Album", manager_id="user-1", workspace_id="ws-other")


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
