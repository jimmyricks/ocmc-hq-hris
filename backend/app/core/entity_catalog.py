"""Sidebar and navigation metadata for every entity, owned by code.

Replaces the registry as the source for `/api/meta` and login navigation.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class CatalogEntity:
    name: str
    label: str
    module: str
    group: Optional[str]
    icon: Optional[str]
    in_sidebar: bool
    is_child_table: Optional[bool]


ENTITY_CATALOG: tuple[CatalogEntity, ...] = (
    CatalogEntity(name='workflow', label='Workflow', module='core', group='Workflow', icon='git-branch', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='module_order', label='Module Order', module='core', group='System', icon='layers', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='workflow_action', label='Workflow Action', module='core', group='Workflow', icon='play', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='role', label='Role', module='core', group='Authentication', icon='shield', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='workflow_transition', label='Workflow Transition', module='core', group='Workflow', icon='arrow-right', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='entity_order', label='Entity Order', module='core', group='System', icon='list-ordered', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='user', label='User', module='core', group='Authentication', icon='users', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='entity_permission', label='Entity Permission', module='core', group='Authentication', icon='key', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='audit_log', label='Audit Log', module='core', group='System', icon='clipboard-list', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='workflow_state', label='Workflow State', module='core', group='Workflow', icon='circle-dot', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='error_log', label='Error Log', module='core', group='System', icon='alert-circle', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='workflow_state_link', label='Workflow State Link', module='core', group='Workflow', icon='link', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='workspace', label='Workspace', module='workspaces', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='workspace_team', label='Workspace Team', module='workspaces', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='department', label='Department', module='identity_hr', group='HR', icon='building', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='ledger', label='Ledger', module='collaboration_audit', group='Audit', icon='book-open', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='notification', label='Notification', module='collaboration_audit', group='Collaboration', icon='bell', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='oc_audit_log', label='Audit Log', module='collaboration_audit', group='Audit', icon='clipboard-list', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='oc_comment', label='Comment', module='collaboration_audit', group='Collaboration', icon='message-square', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='qr_code', label='QR Code', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='short_link', label='Short Link', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='short_link_click', label='Short Link Click', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=True),
    CatalogEntity(name='invoice', label='Invoice', module='payroll', group='Payroll', icon='receipt', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='payroll_entry', label='Payroll Entry', module='payroll', group='Payroll', icon='wallet', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='payroll_line_item', label='Payroll Line Item', module='payroll', group='Payroll', icon='list', in_sidebar=False, is_child_table=True),
    CatalogEntity(name='payroll_period', label='Payroll Period', module='payroll', group='Payroll', icon='calendar', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='payroll_settings', label='Payroll Settings', module='payroll', group='Payroll', icon='settings', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='user_task_rate', label='Employee Task Rate', module='payroll', group='Payroll', icon='badge-dollar-sign', in_sidebar=False, is_child_table=False),
    CatalogEntity(name='project', label='Project', module='project_tasks', group='Projects', icon='folder', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='task', label='Task', module='project_tasks', group='Projects', icon='clipboard-list', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='project_member', label='Project Member', module='project_tasks', group='Projects', icon='users', in_sidebar=False, is_child_table=True),
    CatalogEntity(name='task_approval', label='Task Approval', module='project_tasks', group='Projects', icon='check-circle', in_sidebar=False, is_child_table=True),
    CatalogEntity(name='task_assignment', label='Task Assignment', module='project_tasks', group='Projects', icon='user-check', in_sidebar=False, is_child_table=True),
    CatalogEntity(name='task_category', label='Task Category', module='project_tasks', group='Projects', icon='tags', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='task_link', label='Task Link', module='project_tasks', group='Projects', icon='link', in_sidebar=False, is_child_table=True),
    CatalogEntity(name='task_type', label='Task Type', module='project_tasks', group='Projects', icon='tags', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='task_submission', label='Task Submission', module='project_tasks', group='Projects', icon='send', in_sidebar=True, is_child_table=False),
    CatalogEntity(name='api_key', label='API Keys', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='entity_definition', label='Entity Definitions', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='model', label='Models', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='model_definition', label='Model Definitions', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='user_session', label='User Sessions', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='planner_event', label='Planner Events', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='resource_booking', label='Resource Bookings', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='schedule_occurrence', label='Schedule Occurrences', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='schedule_series', label='Schedule Series', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    CatalogEntity(name='workspace_resource', label='Workspace Resources', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
)
