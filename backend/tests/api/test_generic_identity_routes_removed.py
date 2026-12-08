"""The generic entity routes no longer serve the entities that have explicit module routes."""

import pytest

from app.modules.workspaces.services import WorkspaceService


@pytest.mark.asyncio
@pytest.mark.parametrize("entity", ["user", "role", "workspace"])
async def test_generic_routes_do_not_serve_explicit_entities(entity, superuser_client):
    listed = await superuser_client.get(f"/api/entity/{entity}/list")
    detail = await superuser_client.get(f"/api/entity/{entity}/detail/some-record-id")

    assert listed.status_code == 404
    assert detail.status_code == 404


@pytest.mark.asyncio
async def test_generic_routes_do_not_serve_project_tasks(db_session, superuser_client):
    await WorkspaceService.seed_defaults(db_session)
    await db_session.commit()

    assert (await superuser_client.get("/api/entity/project/list")).status_code == 404
    assert (await superuser_client.get("/api/entity/task/list")).status_code == 404
    assert (await superuser_client.get("/api/project-tasks/projects")).status_code == 200
