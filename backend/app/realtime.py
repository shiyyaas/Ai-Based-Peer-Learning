"""Realtime message fan-out over PostgreSQL LISTEN/NOTIFY.

Supabase Realtime exposes its websocket protocol to browsers holding the anon
key. This project keeps the browser talking to exactly one origin, so the API
relays the same ``pg_notify`` payloads over its own websocket. The trigger in
migration 05 publishes to ``campusbridge_events``; this hub filters by
conversation membership and pushes to the connected students only.

Because LISTEN/NOTIFY is native PostgreSQL, the same code path works against a
local database and against hosted Supabase.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging

import psycopg

log = logging.getLogger("campusbridge.realtime")

CHANNEL = "campusbridge_events"


class RealtimeHub:
    def __init__(self, database_url: str) -> None:
        self._url = database_url
        self._subscribers: dict[str, set[asyncio.Queue]] = {}
        self._task: asyncio.Task | None = None
        self._stopping = asyncio.Event()

    async def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._listen_forever(), name="realtime-listener")

    async def stop(self) -> None:
        self._stopping.set()
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    def subscribe(self, profile_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers.setdefault(profile_id, set()).add(queue)
        return queue

    def unsubscribe(self, profile_id: str, queue: asyncio.Queue) -> None:
        peers = self._subscribers.get(profile_id)
        if peers:
            peers.discard(queue)
            if not peers:
                self._subscribers.pop(profile_id, None)

    def dispatch(self, payload: dict) -> None:
        members = payload.get("members") or []
        if not members:
            return
        event = {k: v for k, v in payload.items() if k != "members"}
        for member in members:
            for queue in list(self._subscribers.get(str(member), ())):
                try:
                    queue.put_nowait(event)
                except asyncio.QueueFull:  # slow consumer: drop rather than block
                    log.warning("dropping realtime event for %s", member)

    def resync(self) -> None:
        """Tell every open stream to refetch.

        Notifications sent while the listener was disconnected are lost, so a
        reconnect pushes a ``resync`` event instead of leaving clients stale.
        """
        for queues in list(self._subscribers.values()):
            for queue in list(queues):
                try:
                    queue.put_nowait({"type": "resync"})
                except asyncio.QueueFull:
                    pass

    async def _listen_forever(self) -> None:
        connected_before = False
        while not self._stopping.is_set():
            try:
                conn = await psycopg.AsyncConnection.connect(self._url, autocommit=True)
                try:
                    await conn.execute(f"listen {CHANNEL}")
                    log.info("realtime listener connected")
                    if connected_before:
                        self.resync()
                    connected_before = True
                    async for notify in conn.notifies():
                        try:
                            self.dispatch(json.loads(notify.payload))
                        except (ValueError, TypeError):
                            log.warning("ignoring malformed notification")
                finally:
                    await conn.close()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # pragma: no cover - network conditions
                log.warning("realtime listener reconnecting after error: %s", exc)
                await asyncio.sleep(2)
