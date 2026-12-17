"""Recipient-scoped in-app notification inbox API tests."""

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.database import Base
from app.core.framework.models.auth import User
from app.modules.collaboration_audit.models import Notification
from app.modules.collaboration_audit.services import NotificationService
from app.modules.utils.models import ShortLink


async def _make_user(db_session, prefix: str) -> User:
    user = User(
        id=f"{prefix}-{uuid4().hex[:10]}",
        username=f"{prefix}-{uuid4().hex[:8]}",
        email=f"{prefix}-{uuid4().hex[:8]}@example.com",
        full_name=f"{prefix.title()} User",
        hashed_password="not-used",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.flush()
    return user


@pytest_asyncio.fixture(autouse=True)
async def _create_tables(db_engine):
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


async def _notify(db_session, user_id: str, message: str, **overrides):
    return await NotificationService.create_notification(
        db_session,
        user_id=user_id,
        reference_entity=overrides.pop("reference_entity", "task"),
        reference_id=overrides.pop("reference_id", str(uuid4())),
        type=overrides.pop("type", "task_assigned"),
        message=message,
        actor_id=overrides.pop("actor_id", "test"),
        **overrides,
    )


@pytest.mark.asyncio
async def test_inbox_is_scoped_to_the_current_user_and_read_state_is_owner_only(
    authenticated_client,
    authenticated_user,
    db_session,
):
    own = await _notify(db_session, authenticated_user.id, "Own notification")
    other_user = await _make_user(db_session, "other")
    other = await _notify(db_session, other_user.id, "Other notification")
    await db_session.commit()

    response = await authenticated_client.get("/api/notifications/me")
    assert response.status_code == 200, response.text
    payload = response.json()["data"]
    assert [item["id"] for item in payload["items"]] == [own.id]
    assert payload["items"][0]["message"] == "Own notification"
    assert payload["items"][0]["is_read"] is False
    assert payload["unread_count"] == 1

    response = await authenticated_client.post(
        "/api/notifications/me/mark-read",
        json={"ids": [own.id, other.id]},
    )
    assert response.status_code == 200, response.text
    result = response.json()["data"]
    assert result["updated_count"] == 1
    assert result["unread_count"] == 0

    await db_session.refresh(own)
    await db_session.refresh(other)
    assert own.is_read is True
    assert other.is_read is False

    response = await authenticated_client.post(
        "/api/notifications/me/mark-unread",
        json={"ids": [own.id, other.id]},
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["updated_count"] == 1
    await db_session.refresh(own)
    await db_session.refresh(other)
    assert own.is_read is False
    assert other.is_read is False


@pytest.mark.asyncio
async def test_inbox_items_include_category_reference_and_actor_details(
    authenticated_client,
    authenticated_user,
    db_session,
):
    actor = await _make_user(db_session, "actor")
    actor.full_name = "Roxanne Manager"
    actor.avatar_path = "avatars/actor/profile.jpg"
    reference_id = str(uuid4())
    row = await _notify(
        db_session,
        authenticated_user.id,
        "Roxanne assigned you to a launch task",
        reference_id=reference_id,
        actor_id=actor.id,
    )
    await db_session.commit()

    response = await authenticated_client.get("/api/notifications/me")
    assert response.status_code == 200, response.text
    item = response.json()["data"]["items"][0]
    assert item["id"] == row.id
    assert item["reference_id"] == reference_id
    assert item["category"] == "task"
    assert item["actor_id"] == actor.id
    assert item["actor_name"] == "Roxanne Manager"
    assert item["actor_avatar_url"] == "/uploads/avatars/actor/profile.jpg"


@pytest.mark.asyncio
async def test_inbox_category_filter_uses_notification_groups(
    authenticated_client,
    authenticated_user,
    db_session,
):
    await _notify(db_session, authenticated_user.id, "Task notification")
    await _notify(
        db_session,
        authenticated_user.id,
        "Payroll notification",
        reference_entity="payroll_period",
        type="payroll_review",
    )
    await _notify(
        db_session,
        authenticated_user.id,
        "Project notification",
        reference_entity="project",
        type="project_updated",
    )
    await _notify(
        db_session,
        authenticated_user.id,
        "Planner notification",
        reference_entity="planner_event",
        type="planner_event_updated",
    )
    await _notify(
        db_session,
        authenticated_user.id,
        "General notification",
        reference_entity="short_link",
        type="link_blocked",
    )
    await db_session.commit()

    for category, expected_message in [
        ("task", "Task notification"),
        ("payroll", "Payroll notification"),
        ("project", "Project notification"),
        ("activity", "Planner notification"),
    ]:
        response = await authenticated_client.get(
            "/api/notifications/me", params={"category": category}
        )
        assert response.status_code == 200, response.text
        items = response.json()["data"]["items"]
        assert [item["message"] for item in items] == [expected_message]
        assert {item["category"] for item in items} == {category}

    general = await authenticated_client.get(
        "/api/notifications/me", params={"category": "general"}
    )
    assert general.status_code == 200, general.text
    general_items = general.json()["data"]["items"]
    assert [item["message"] for item in general_items] == ["General notification"]
    assert general_items[0]["category"] == "general"

    everything = await authenticated_client.get("/api/notifications/me")
    assert everything.status_code == 200, everything.text
    categories = {item["category"] for item in everything.json()["data"]["items"]}
    assert categories == {"task", "payroll", "project", "activity", "general"}

    invalid = await authenticated_client.get(
        "/api/notifications/me", params={"category": "not-a-category"}
    )
    assert invalid.status_code == 400


@pytest.mark.asyncio
async def test_inbox_uses_stable_cursor_pagination(
    authenticated_client,
    authenticated_user,
    db_session,
):
    rows = [
        await _notify(db_session, authenticated_user.id, f"Notification {index}")
        for index in range(5)
    ]
    await db_session.commit()

    first = await authenticated_client.get("/api/notifications/me?limit=2")
    assert first.status_code == 200, first.text
    first_payload = first.json()["data"]
    assert len(first_payload["items"]) == 2
    assert first_payload["next_cursor"]

    second = await authenticated_client.get(
        "/api/notifications/me",
        params={"limit": 2, "cursor": first_payload["next_cursor"]},
    )
    assert second.status_code == 200, second.text
    second_payload = second.json()["data"]
    assert len(second_payload["items"]) == 2
    assert not {row["id"] for row in first_payload["items"]}.intersection(
        {row["id"] for row in second_payload["items"]}
    )
    assert {row["id"] for row in first_payload["items"] + second_payload["items"]}.issubset(
        {row.id for row in rows}
    )

    invalid = await authenticated_client.get(
        "/api/notifications/me",
        params={"cursor": "not-a-valid-cursor"},
    )
    assert invalid.status_code == 400


@pytest.mark.asyncio
async def test_legacy_task_messages_are_displayed_without_raw_ids(
    authenticated_client,
    authenticated_user,
    db_session,
):
    task_id = "4f4aa816-c1f2-479e-adb6-4a47cfddd9f8"
    await _notify(
        db_session,
        authenticated_user.id,
        f"You have been assigned to task {task_id}: Kanban move test",
    )
    await _notify(
        db_session,
        authenticated_user.id,
        f"Your submission for task {task_id}: Kanban move test was needs_revision. Remarks: Change this.",
    )
    await db_session.commit()

    response = await authenticated_client.get("/api/notifications/me")
    assert response.status_code == 200, response.text
    messages = [item["message"] for item in response.json()["data"]["items"]]
    assert "Your submission for “Kanban move test” was sent back for revision. Remarks: Change this." in messages
    assert "You have been assigned to “Kanban move test”." in messages
    assert all(task_id not in message for message in messages)


@pytest.mark.asyncio
async def test_legacy_null_read_state_counts_as_unread_without_noop_updates(
    authenticated_client,
    authenticated_user,
    db_session,
):
    legacy = Notification(
        id=f"NOT-legacy-{uuid4().hex[:8]}",
        user_id=authenticated_user.id,
        reference_entity="task",
        reference_id=str(uuid4()),
        type="task_assigned",
        message="Legacy unread notification",
        is_read=None,
        created_by="test",
        last_modified_by="test",
    )
    db_session.add(legacy)
    await db_session.commit()

    response = await authenticated_client.get("/api/notifications/me/unread-count")
    assert response.status_code == 200, response.text
    assert response.json()["data"]["unread_count"] == 1

    noop = await authenticated_client.post(
        "/api/notifications/me/mark-unread",
        json={"ids": [legacy.id]},
    )
    assert noop.status_code == 200, noop.text
    assert noop.json()["data"]["updated_count"] == 0

    changed = await authenticated_client.post(
        "/api/notifications/me/mark-read",
        json={"ids": [legacy.id]},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["data"]["updated_count"] == 1
    assert changed.json()["data"]["unread_count"] == 0


@pytest.mark.asyncio
async def test_notification_target_does_not_cross_ownership(
    authenticated_client,
    authenticated_user,
    db_session,
):
    link = ShortLink(
        id=f"link-{uuid4().hex[:10]}",
        slug=f"slug-{uuid4().hex[:8]}",
        destination_url="https://example.com",
        is_active=True,
        created_by=authenticated_user.id,
        last_modified_by=authenticated_user.id,
    )
    authenticated_user.is_superuser = False
    db_session.add(link)
    await db_session.flush()
    notification = await _notify(
        db_session,
        authenticated_user.id,
        "Your link was reviewed",
        reference_entity="short_link",
        reference_id=link.id,
        type="link_blocked",
    )
    await db_session.commit()

    response = await authenticated_client.get(f"/api/notifications/{notification.id}/target")
    assert response.status_code == 200, response.text
    assert response.json()["data"]["path"] == "/utils/links"

    foreign_link = ShortLink(
        id=f"link-{uuid4().hex[:10]}",
        slug=f"slug-{uuid4().hex[:8]}",
        destination_url="https://example.com",
        is_active=True,
        created_by=f"someone-{uuid4().hex[:6]}",
        last_modified_by=f"someone-{uuid4().hex[:6]}",
    )
    db_session.add(foreign_link)
    await db_session.flush()
    foreign_notification = await _notify(
        db_session,
        authenticated_user.id,
        "A copied notification reference",
        reference_entity="short_link",
        reference_id=foreign_link.id,
        type="link_blocked",
    )
    await db_session.commit()
    denied = await authenticated_client.get(
        f"/api/notifications/{foreign_notification.id}/target"
    )
    assert denied.status_code == 404

    foreign_row = await authenticated_client.get(
        f"/api/notifications/{uuid4().hex}/target"
    )
    assert foreign_row.status_code == 404

    stored = await db_session.scalar(select(Notification).where(Notification.id == notification.id))
    assert stored is not None
