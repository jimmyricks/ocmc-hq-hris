"""Role-to-entity access map. Code is the source of truth; the seed projects it into the database.
"""

from dataclasses import dataclass

from app.core.roles import RoleCode


@dataclass(frozen=True)
class Access:
    read: bool = False
    create: bool = False
    update: bool = False
    delete: bool = False
    import_: bool = False
    in_sidebar: bool = False


FULL = Access(True, True, True, True, True, True)
CRUD = Access(True, True, True, False, False, True)
CRUD_DELETE = Access(True, True, True, True, False, True)
READ_CREATE = Access(True, True, False, False, False, True)
READ = Access(True, False, False, False, False, True)
READ_HIDDEN = Access(True, False, False, False, False, False)


ROLE_ACCESS: dict[RoleCode, dict[str, Access]] = {
    RoleCode.ADMINISTRATOR: {
        "api_key": FULL,
        "audit_log": FULL,
        "department": Access(True, True, True, False, False, False),
        "entity_definition": FULL,
        "entity_order": FULL,
        "entity_permission": FULL,
        "error_log": FULL,
        "invoice": Access(True, True, True, False, True, True),
        "ledger": Access(True, False, False, False, True, True),
        "model": FULL,
        "model_definition": FULL,
        "module_order": FULL,
        "notification": Access(True, True, True, True, False, False),
        "oc_audit_log": Access(True, False, False, False, True, True),
        "oc_comment": Access(True, True, True, True, False, False),
        "payroll_entry": Access(True, True, True, False, True, True),
        "payroll_line_item": Access(True, True, True, False, True, True),
        "payroll_period": Access(True, True, True, False, True, True),
        "payroll_settings": Access(True, True, True, False, True, True),
        "planner_event": FULL,
        "project": FULL,
        "project_member": FULL,
        "qr_code": Access(True, True, True, False, False, False),
        "resource_booking": FULL,
        "role": FULL,
        "schedule_occurrence": FULL,
        "schedule_series": FULL,
        "short_link": Access(True, True, True, False, False, False),
        "short_link_click": READ_HIDDEN,
        "task": FULL,
        "task_approval": FULL,
        "task_assignment": FULL,
        "task_category": FULL,
        "task_link": FULL,
        "task_submission": FULL,
        "task_type": FULL,
        "user": FULL,
        "user_session": FULL,
        "user_task_rate": Access(True, False, False, False, True, True),
        "workflow": FULL,
        "workflow_action": FULL,
        "workflow_state": FULL,
        "workflow_state_link": FULL,
        "workflow_transition": FULL,
        "workspace": READ_HIDDEN,
        "workspace_resource": FULL,
        "workspace_team": Access(True, False, False, False, True, True),
    },
    RoleCode.PROJECT_MANAGER: {
        "oc_comment": Access(True, True, True, False, False, False),
        "planner_event": CRUD,
        "project": CRUD,
        "project_member": CRUD_DELETE,
        "resource_booking": CRUD,
        "schedule_occurrence": CRUD,
        "schedule_series": CRUD,
        "task": CRUD,
        "task_approval": CRUD,
        "task_assignment": CRUD,
        "task_category": CRUD,
        "task_link": CRUD_DELETE,
        "task_submission": CRUD,
        "task_type": READ,
        "workspace_resource": CRUD,
        "workspace_team": CRUD,
    },
    RoleCode.TECHNICIAN: {
        "planner_event": CRUD,
        "project": CRUD,
        "project_member": CRUD,
        "resource_booking": CRUD,
        "schedule_occurrence": CRUD,
        "schedule_series": CRUD,
        "task": CRUD,
        "task_approval": CRUD,
        "task_assignment": CRUD,
        "task_category": CRUD,
        "task_link": CRUD,
        "task_submission": CRUD,
        "task_type": READ,
        "workspace_resource": CRUD,
        "workspace_team": CRUD,
    },
    RoleCode.EMPLOYEE: {
        "planner_event": READ_HIDDEN,
        "project": READ,
        "project_member": READ_HIDDEN,
        "resource_booking": READ_HIDDEN,
        "schedule_occurrence": READ_HIDDEN,
        "schedule_series": READ_HIDDEN,
        "task": READ_CREATE,
        "task_approval": READ_HIDDEN,
        "task_assignment": READ_HIDDEN,
        "task_category": READ_HIDDEN,
        "task_link": READ_HIDDEN,
        "task_submission": READ_CREATE,
        "task_type": READ_HIDDEN,
        "workspace_resource": READ_HIDDEN,
        "workspace_team": READ_HIDDEN,
    },
    RoleCode.VIEWER: {
        "planner_event": READ,
        "project": READ,
        "project_member": READ,
        "resource_booking": READ,
        "schedule_occurrence": READ,
        "schedule_series": READ,
        "task": READ,
        "task_approval": READ,
        "task_assignment": READ,
        "task_category": READ,
        "task_link": READ,
        "task_submission": READ,
        "task_type": READ,
        "workspace_resource": READ,
        "workspace_team": READ,
    },
    RoleCode.HR: {
        "invoice": CRUD,
        "ledger": READ,
        "payroll_entry": CRUD,
        "payroll_line_item": CRUD,
        "payroll_period": CRUD,
        "payroll_settings": CRUD,
        "user_task_rate": READ_HIDDEN,
    },
}


PAYLOAD_FLAGS = ("can_read", "can_create", "can_update", "can_delete", "can_select", "can_export", "can_import", "in_sidebar")


def entity_permissions_for(role_codes) -> dict[str, dict]:
    """Login permission payload for a set of role codes, read from the code map.

    Flags use the same mapping as the seed: read grants read, select, and export;
    import grants import. Roles combine with logical OR.
    """
    payload: dict[str, dict] = {}
    for code in role_codes:
        for entity, access in ROLE_ACCESS.get(code, {}).items():
            entry = payload.setdefault(
                entity, {**{flag: False for flag in PAYLOAD_FLAGS}, "row_scope": ["all"]}
            )
            granted = {
                "can_read": access.read,
                "can_select": access.read,
                "can_export": access.read,
                "can_create": access.create,
                "can_update": access.update,
                "can_delete": access.delete,
                "can_import": access.import_,
                "in_sidebar": access.in_sidebar,
            }
            for flag, value in granted.items():
                entry[flag] = entry[flag] or value
    return payload
