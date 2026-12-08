"""
Catalog emails for workflow state transitions.
"""
import logging
import re

from app.application.email_notifications.catalog import catalog_id_for_routing
from app.infrastructure.email.notification_factory import build_email_notification_dispatcher
from app.core.config import settings

logger = logging.getLogger(__name__)


def _action_url(entity: str, record_id: str | None) -> str | None:
    base = (settings.PUBLIC_APP_URL or "").rstrip("/")
    if not base or not record_id:
        return None
    return f"{base}/{entity}/{record_id}"


async def notify_after_workflow_transition(
    db,
    entity: str,
    doc_dict: dict,
    to_state_slug: str,
) -> None:
    """Email subscribers when a record enters a workflow state (slug from WorkflowDBService)."""
    if not to_state_slug:
        return
    slug = to_state_slug.lower().strip()
    slug = re.sub(r"[^a-z0-9\s_]", "", slug)
    slug = re.sub(r"\s+", "_", slug)
    slug = slug.strip("_")
    if not slug:
        return
    event = f"workflow_state:{slug}"
    cid = catalog_id_for_routing(entity, event)
    if not cid:
        return
    try:
        dispatch = build_email_notification_dispatcher(db)
        url = _action_url(entity, doc_dict.get("id"))
        await dispatch.notify(cid, doc_dict, action_url=url)
    except Exception:
        logger.warning(
            "workflow transition email failed entity=%s event=%s",
            entity,
            event,
            exc_info=True,
        )
