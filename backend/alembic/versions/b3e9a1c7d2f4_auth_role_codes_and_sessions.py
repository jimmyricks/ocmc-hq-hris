"""Role codes, SystemManager removal, login lockout, and refresh-bound sessions

Revision ID: b3e9a1c7d2f4
Revises: 0aca5dfea056
Create Date: 2026-12-07 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'b3e9a1c7d2f4'
down_revision: Union[str, None] = '0aca5dfea056'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('core_roles', sa.Column('code', sa.String(length=50), nullable=True))
    op.execute(
        """
        INSERT INTO core_roles (id, code, name, description, is_active, created_at)
        SELECT gen_random_uuid()::text, 'administrator', 'Administrator',
               'System administrator with full platform access.', true, now()
        WHERE NOT EXISTS (SELECT 1 FROM core_roles WHERE name = 'Administrator')
        """
    )
    op.execute(
        """
        UPDATE core_roles SET code = CASE name
            WHEN 'Administrator' THEN 'administrator'
            WHEN 'ProjectManager' THEN 'project_manager'
            WHEN 'HR' THEN 'hr'
            WHEN 'Employee' THEN 'employee'
            WHEN 'Technician' THEN 'technician'
            WHEN 'Viewer' THEN 'viewer'
            ELSE lower(regexp_replace(coalesce(name, id), '[^A-Za-z0-9]+', '_', 'g'))
        END
        """
    )
    op.execute(
        """
        INSERT INTO core_user_roles (user_id, role_id)
        SELECT ur.user_id, admin.id
        FROM core_user_roles ur
        JOIN core_roles legacy ON legacy.id = ur.role_id AND legacy.name = 'SystemManager'
        JOIN core_roles admin ON admin.code = 'administrator'
        ON CONFLICT DO NOTHING
        """
    )
    op.execute(
        """
        DELETE FROM core_entity_permissions
        WHERE role_id IN (SELECT id FROM core_roles WHERE name = 'SystemManager')
        """
    )
    op.execute("DELETE FROM core_user_roles WHERE role_id IN (SELECT id FROM core_roles WHERE name = 'SystemManager')")
    op.execute("DELETE FROM core_roles WHERE name = 'SystemManager'")
    op.execute(
        """
        UPDATE core_users SET is_superuser = true
        WHERE id IN (
            SELECT ur.user_id FROM core_user_roles ur
            JOIN core_roles r ON r.id = ur.role_id
            WHERE r.code = 'administrator'
        )
        """
    )
    op.alter_column('core_roles', 'code', existing_type=sa.String(length=50), nullable=False)
    op.alter_column('core_roles', 'name', existing_type=sa.String(length=100), nullable=False)
    op.create_unique_constraint('uq_core_roles_code', 'core_roles', ['code'])

    op.add_column('core_users', sa.Column('failed_login_count', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('core_users', sa.Column('locked_until', sa.DateTime(), nullable=True))
    op.add_column('core_users', sa.Column('password_changed_at', sa.DateTime(), nullable=True))

    op.alter_column('core_user_sessions', 'jti', new_column_name='refresh_jti')
    op.execute('ALTER INDEX ix_core_user_sessions_jti RENAME TO ix_core_user_sessions_refresh_jti')


def downgrade() -> None:
    op.execute('ALTER INDEX ix_core_user_sessions_refresh_jti RENAME TO ix_core_user_sessions_jti')
    op.alter_column('core_user_sessions', 'refresh_jti', new_column_name='jti')

    op.drop_column('core_users', 'password_changed_at')
    op.drop_column('core_users', 'locked_until')
    op.drop_column('core_users', 'failed_login_count')

    op.drop_constraint('uq_core_roles_code', 'core_roles', type_='unique')
    op.alter_column('core_roles', 'name', existing_type=sa.String(length=100), nullable=True)
    op.alter_column('core_roles', 'code', existing_type=sa.String(length=50), nullable=True)
    op.drop_column('core_roles', 'code')
