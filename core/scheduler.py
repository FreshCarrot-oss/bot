from __future__ import annotations

import logging
from datetime import timezone
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from core.database import Database
from core.planner import PlannedPost
from core.telethon_client import TelethonPublisher

logger = logging.getLogger(__name__)


class ScheduleService:
    def __init__(self, db: Database, publisher: TelethonPublisher, target: str, media_root: Path) -> None:
        self.db = db
        self.publisher = publisher
        self.target = target
        self.media_root = media_root
        self.fallback_scheduler = AsyncIOScheduler(timezone=timezone.utc)

    async def schedule_posts(self, planned_posts: list[PlannedPost]) -> tuple[int, int, bool]:
        scheduled_count = 0
        immediate_count = 0
        used_fallback = False

        for planned in planned_posts:
            media_path = str((self.media_root / planned.post.media).resolve()) if planned.post.media else None
            post_id = self.db.add_post(planned.post.text, media_path, planned.scheduled_at, status="pending")

            if planned.post.media:
                result = await self.publisher.send_media(
                    self.target,
                    Path(media_path),
                    planned.post.text,
                    planned.scheduled_at,
                )
            else:
                result = await self.publisher.send_text(self.target, planned.post.text, planned.scheduled_at)

            if result.used_schedule:
                scheduled_count += 1
                self.db.update_post_status(post_id, "scheduled", result.message_id)
            else:
                immediate_count += 1
                used_fallback = True
                self.db.update_post_status(post_id, "queued_fallback", result.message_id)
                self._enqueue_fallback(planned, post_id)

        if used_fallback:
            self.fallback_scheduler.start()
            logger.warning("Fallback APScheduler started for unsupported target")

        return scheduled_count, immediate_count, used_fallback

    def _enqueue_fallback(self, planned: PlannedPost, post_id: int) -> None:
        run_date = planned.scheduled_at.astimezone(timezone.utc)

        async def _job() -> None:
            if planned.post.media:
                await self.publisher.send_media(
                    self.target,
                    self.media_root / str(planned.post.media),
                    planned.post.text,
                    run_date,
                )
            else:
                await self.publisher.send_text(self.target, planned.post.text, run_date)
            self.db.update_post_status(post_id, "sent")

        self.fallback_scheduler.add_job(_job, "date", run_date=run_date)
