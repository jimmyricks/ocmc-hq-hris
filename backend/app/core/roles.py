"""Stable role codes used by permissions, seeds, and access checks.

Role codes are snake_case identifiers. Display names live in `core_roles.name`
and are free to change without touching code or stored permission rules.
"""

import re
from enum import StrEnum


class RoleCode(StrEnum):
    ADMINISTRATOR = "administrator"
    PROJECT_MANAGER = "project_manager"
    HR = "hr"
    EMPLOYEE = "employee"
    TECHNICIAN = "technician"
    VIEWER = "viewer"


def role_code_from_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:50]
