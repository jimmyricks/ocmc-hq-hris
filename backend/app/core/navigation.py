"""Sidebar navigation: which entities appear, under which module, group, and icon.

Hand-maintained. `/api/meta` filters these entries by the signed-in user's effective
permissions (built-in roles from code, custom roles from the database).
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class NavItem:
    name: str
    label: str
    module: str
    group: Optional[str]
    icon: Optional[str]
    in_sidebar: bool
    is_child_table: Optional[bool]


NAV_ITEMS: tuple[NavItem, ...] = (
    NavItem(name='workflow', label='Workflow', module='core', group='Workflow', icon='git-branch', in_sidebar=False, is_child_table=False),
    NavItem(name='module_order', label='Module Order', module='core', group='System', icon='layers', in_sidebar=False, is_child_table=False),
    NavItem(name='workflow_action', label='Workflow Action', module='core', group='Workflow', icon='play', in_sidebar=False, is_child_table=False),
    NavItem(name='role', label='Role', module='core', group='Authentication', icon='shield', in_sidebar=True, is_child_table=False),
    NavItem(name='workflow_transition', label='Workflow Transition', module='core', group='Workflow', icon='arrow-right', in_sidebar=False, is_child_table=False),
    NavItem(name='entity_order', label='Entity Order', module='core', group='System', icon='list-ordered', in_sidebar=False, is_child_table=False),
    NavItem(name='user', label='User', module='core', group='Authentication', icon='users', in_sidebar=True, is_child_table=False),
    NavItem(name='entity_permission', label='Entity Permission', module='core', group='Authentication', icon='key', in_sidebar=False, is_child_table=False),
    NavItem(name='audit_log', label='Audit Log', module='core', group='System', icon='clipboard-list', in_sidebar=False, is_child_table=False),
    NavItem(name='workflow_state', label='Workflow State', module='core', group='Workflow', icon='circle-dot', in_sidebar=False, is_child_table=False),
    NavItem(name='error_log', label='Error Log', module='core', group='System', icon='alert-circle', in_sidebar=True, is_child_table=False),
    NavItem(name='workflow_state_link', label='Workflow State Link', module='core', group='Workflow', icon='link', in_sidebar=False, is_child_table=False),
    NavItem(name='workspace', label='Workspace', module='workspaces', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='workspace_team', label='Workspace Team', module='workspaces', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='department', label='Department', module='identity_hr', group='HR', icon='building', in_sidebar=True, is_child_table=False),
    NavItem(name='ledger', label='Ledger', module='collaboration_audit', group='Audit', icon='book-open', in_sidebar=True, is_child_table=False),
    NavItem(name='notification', label='Notification', module='collaboration_audit', group='Collaboration', icon='bell', in_sidebar=True, is_child_table=False),
    NavItem(name='oc_audit_log', label='Audit Log', module='collaboration_audit', group='Audit', icon='clipboard-list', in_sidebar=True, is_child_table=False),
    NavItem(name='oc_comment', label='Comment', module='collaboration_audit', group='Collaboration', icon='message-square', in_sidebar=True, is_child_table=False),
    NavItem(name='qr_code', label='QR Code', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='short_link', label='Short Link', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='short_link_click', label='Short Link Click', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=True),
    NavItem(name='invoice', label='Invoice', module='payroll', group='Payroll', icon='receipt', in_sidebar=True, is_child_table=False),
    NavItem(name='payroll_entry', label='Payroll Entry', module='payroll', group='Payroll', icon='wallet', in_sidebar=True, is_child_table=False),
    NavItem(name='payroll_line_item', label='Payroll Line Item', module='payroll', group='Payroll', icon='list', in_sidebar=False, is_child_table=True),
    NavItem(name='payroll_period', label='Payroll Period', module='payroll', group='Payroll', icon='calendar', in_sidebar=True, is_child_table=False),
    NavItem(name='payroll_settings', label='Payroll Settings', module='payroll', group='Payroll', icon='settings', in_sidebar=False, is_child_table=False),
    NavItem(name='project', label='Project', module='project_tasks', group='Projects', icon='folder', in_sidebar=True, is_child_table=False),
    NavItem(name='task', label='Task', module='project_tasks', group='Projects', icon='clipboard-list', in_sidebar=True, is_child_table=False),
    NavItem(name='project_member', label='Project Member', module='project_tasks', group='Projects', icon='users', in_sidebar=False, is_child_table=True),
    NavItem(name='task_approval', label='Task Approval', module='project_tasks', group='Projects', icon='check-circle', in_sidebar=False, is_child_table=True),
    NavItem(name='task_assignment', label='Task Assignment', module='project_tasks', group='Projects', icon='user-check', in_sidebar=False, is_child_table=True),
    NavItem(name='task_category', label='Task Category', module='project_tasks', group='Projects', icon='tags', in_sidebar=True, is_child_table=False),
    NavItem(name='task_link', label='Task Link', module='project_tasks', group='Projects', icon='link', in_sidebar=False, is_child_table=True),
    NavItem(name='task_type', label='Task Type', module='project_tasks', group='Projects', icon='tags', in_sidebar=True, is_child_table=False),
    NavItem(name='task_submission', label='Task Submission', module='project_tasks', group='Projects', icon='send', in_sidebar=True, is_child_table=False),
    NavItem(name='api_key', label='API Keys', module='utils', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='entity_definition', label='Entity Definitions', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='model', label='Models', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='model_definition', label='Model Definitions', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='user_session', label='User Sessions', module='framework', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='planner_event', label='Planner Events', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='resource_booking', label='Resource Bookings', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='schedule_occurrence', label='Schedule Occurrences', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='schedule_series', label='Schedule Series', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
    NavItem(name='workspace_resource', label='Workspace Resources', module='planner', group=None, icon=None, in_sidebar=False, is_child_table=False),
)
