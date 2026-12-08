"""
Seed: Entity Permissions
========================
Projects the code-defined access map (app.core.permissions.ROLE_ACCESS) into
the EntityPermission table. Idempotent. Rows for managed roles that are no
longer in the map are removed; roles created outside the map are left alone.
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants.permissions import ROW_SCOPE_ALL
from app.core.framework.models.auth import EntityPermission, Role
from app.core.permissions import ROLE_ACCESS
from app.core.seeds import SeedResult


async def seed_entity_permissions(db: AsyncSession) -> SeedResult:
    result = SeedResult(entity="EntityPermission")

    roles = {role.code: role for role in (await db.scalars(select(Role))).all()}
    existing = {
        (perm.role_id, perm.entity_name): perm
        for perm in (await db.scalars(select(EntityPermission))).all()
    }
    managed_role_ids = {roles[name].id for name in ROLE_ACCESS if name in roles}
    desired: set[tuple[str, str]] = set()

    for role_name, entities in ROLE_ACCESS.items():
        role = roles.get(role_name)
        if role is None:
            continue
        for entity_name, access in entities.items():
            key = (role.id, entity_name)
            desired.add(key)
            values = dict(
                can_read=access.read,
                can_select=access.read,
                can_export=access.read,
                can_create=access.create,
                can_update=access.update,
                can_delete=access.delete,
                can_import=access.import_,
                in_sidebar=access.in_sidebar,
                row_scope=ROW_SCOPE_ALL,
            )
            perm = existing.get(key)
            if perm is None:
                db.add(EntityPermission(role_id=role.id, entity_name=entity_name, **values))
                result.created += 1
            elif any(getattr(perm, field) != value for field, value in values.items()):
                for field, value in values.items():
                    setattr(perm, field, value)
                result.updated += 1
            else:
                result.skipped += 1

    for key, perm in existing.items():
        if key[0] in managed_role_ids and key not in desired:
            await db.delete(perm)
            result.updated += 1

    await db.commit()
    return result
