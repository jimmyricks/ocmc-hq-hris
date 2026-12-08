"""Entity declarations owned by code. The loader reads these instead of the matching entity JSON."""

from pathlib import Path

from app.modules.collaboration_audit import catalog as collaboration_audit_catalog
from app.modules.identity_hr import catalog as identity_hr_catalog
from app.modules.payroll import catalog as payroll_catalog
from app.modules.project_tasks import catalog as project_tasks_catalog
from app.modules.utils import catalog as utils_catalog
from app.modules.workspaces import catalog as workspaces_catalog

CODE_DECLARATIONS: list[tuple[str, dict, Path]] = [
    *(("workspaces", decl, Path(workspaces_catalog.__file__)) for decl in workspaces_catalog.DECLARATIONS),
    *(("identity_hr", decl, Path(identity_hr_catalog.__file__)) for decl in identity_hr_catalog.DECLARATIONS),
    *(("collaboration_audit", decl, Path(collaboration_audit_catalog.__file__)) for decl in collaboration_audit_catalog.DECLARATIONS),
    *(("utils", decl, Path(utils_catalog.__file__)) for decl in utils_catalog.DECLARATIONS),
    *(("payroll", decl, Path(payroll_catalog.__file__)) for decl in payroll_catalog.DECLARATIONS),
    *(("project_tasks", decl, Path(project_tasks_catalog.__file__)) for decl in project_tasks_catalog.DECLARATIONS),
]

CODE_ENTITY_NAMES: frozenset[str] = frozenset(decl["name"] for _, decl, _ in CODE_DECLARATIONS)
