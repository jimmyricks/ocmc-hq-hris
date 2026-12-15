"""Authenticated realtime notification fanout.

PostgreSQL NOTIFY carries only the recipient id. Durable notification rows remain
the source of truth, and clients refetch after each invalidation signal.
"""

import asyncio
import json
import logging
from collections import defaultdict

import asyncpg

from app.core.config import settings

logger = logging.getLogger(__name__)

CHANNEL = "oc_notifications"


def _asyncpg_dsn() -> str:
    return settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://", 1)


class NotificationRealtimeBroker:
    """Fan out database invalidation signals to streams in this backend process."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[str]]] = defaultdict(set)
        self._lock = asyncio.Lock()
        self._task: asyncio.Task | None = None
        self._stopping = False

    async def subscribe(self, user_id: str) -> asyncio.Queue[str]:
        queue: asyncio.Queue[str] = asyncio.Queue(maxsize=8)
        async with self._lock:
            self._subscribers[user_id].add(queue)
            if self._task is None or self._task.done():
                self._stopping = False
                self._task = asyncio.create_task(self._listen_loop())
        return queue

    async def unsubscribe(self, user_id: str, queue: asyncio.Queue[str]) -> None:
        async with self._lock:
            queues = self._subscribers.get(user_id)
            if not queues:
                return
            queues.discard(queue)
            if not queues:
                self._subscribers.pop(user_id, None)

    async def shutdown(self) -> None:
        self._stopping = True
        task = self._task
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    @staticmethod
    def _offer_invalidate(queue: asyncio.Queue[str], entity: str = "") -> None:
        try:
            queue.put_nowait(entity)
        except asyncio.QueueFull:
            # Invalidations are coalesced; one pending signal is enough.
            pass

    @staticmethod
    def _parse_payload(payload: str) -> tuple[str, str]:
        """Return (user_id, entity). Legacy plain-user_id payloads still work."""
        try:
            data = json.loads(payload)
        except (TypeError, ValueError):
            return payload, ""
        if isinstance(data, dict) and data.get("u"):
            return str(data["u"]), str(data.get("e") or "")
        return payload, ""

    def _notify(self, _connection, _pid, _channel, payload: str) -> None:
        user_id, entity = self._parse_payload(payload)
        for queue in tuple(self._subscribers.get(user_id, ())):
            self._offer_invalidate(queue, entity)

    def _reconcile_after_listener_connect(self) -> None:
        """Make clients reload after any listener outage could have dropped NOTIFY rows."""
        for queues in tuple(self._subscribers.values()):
            for queue in tuple(queues):
                self._offer_invalidate(queue)

    async def _listen_loop(self) -> None:
        while not self._stopping:
            connection = None
            try:
                connection = await asyncpg.connect(_asyncpg_dsn())
                await connection.add_listener(CHANNEL, self._notify)
                self._reconcile_after_listener_connect()
                logger.info("Notification realtime listener connected")
                while not self._stopping:
                    await asyncio.sleep(5)
                    await connection.execute("SELECT 1")
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Notification realtime listener interrupted; reconnecting")
                await asyncio.sleep(1)
            finally:
                if connection is not None:
                    try:
                        await connection.close()
                    except Exception:
                        pass


notification_realtime_broker = NotificationRealtimeBroker()
