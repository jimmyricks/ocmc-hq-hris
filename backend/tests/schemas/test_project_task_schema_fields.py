"""Every field on a project_tasks response schema must exist on its SQLAlchemy model."""

import pytest

from app.modules.project_tasks import models as m
from app.modules.project_tasks import schemas as s

PAIRS = [
    (s.ProjectRead, m.Project),
    (s.TaskRead, m.Task),
    (s.TaskCategoryRead, m.TaskCategory),
    (s.TaskAssignmentRead, m.TaskAssignment),
    (s.TaskSubmissionRead, m.TaskSubmission),
    (s.TaskApprovalRead, m.TaskApproval),
    (s.TaskLinkRead, m.TaskLink),
    (s.ProjectMemberRead, m.ProjectMember),
]


@pytest.mark.parametrize("schema, model", PAIRS, ids=lambda item: item.__name__)
def test_schema_fields_exist_on_model(schema, model):
    columns = set(model.__table__.columns.keys())
    derived = {
        "workflow_state",
        "payroll_locked",
        "links",
        "project_name",
        "task_type_name",
        "category_name",
        "subtask_count",
    } if schema is s.TaskRead else set()
    assert set(schema.model_fields) - derived <= columns
