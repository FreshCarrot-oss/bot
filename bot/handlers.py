from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from telegram import Update
from telegram.ext import ContextTypes

from core.planner import generate_schedule
from core.scheduler import ScheduleService
from models.post_model import UploadJob

logger = logging.getLogger(__name__)


class UploadHandler:
    def __init__(self, upload_dir: Path, processed_dir: Path, schedule_service: ScheduleService, timezone_name: str) -> None:
        self.upload_dir = upload_dir
        self.processed_dir = processed_dir
        self.schedule_service = schedule_service
        self.timezone_name = timezone_name
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await update.message.reply_text("Пришлите JSON-файл с постами.")

    async def handle_document(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.message is None or update.message.document is None:
            return
        document = update.message.document
        if not (document.file_name or "").lower().endswith(".json"):
            await update.message.reply_text("❌ Нужен файл формата .json")
            return

        file_obj = await document.get_file()
        target_path = self.upload_dir / f"{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{document.file_name}"
        await file_obj.download_to_drive(str(target_path))

        try:
            payload = json.loads(target_path.read_text(encoding="utf-8"))
            job = UploadJob.from_payload(payload, target_path)
        except (json.JSONDecodeError, ValueError) as error:
            logger.exception("Invalid JSON upload")
            await update.message.reply_text(f"❌ Ошибка JSON: {error}")
            return

        planned = generate_schedule(job.posts, job.settings, self.timezone_name)
        scheduled_count, fallback_count, used_fallback = await self.schedule_service.schedule_posts(planned)
        self.schedule_service.db.add_upload(target_path.name)

        target_processed = self.processed_dir / target_path.name
        target_path.rename(target_processed)

        first = planned[0].scheduled_at.strftime("%d.%m.%Y %H:%M")
        last = planned[-1].scheduled_at.strftime("%d.%m.%Y %H:%M")
        fallback_line = "\n⚠️ Включен fallback APScheduler для части сообщений" if used_fallback else ""
        await update.message.reply_text(
            "\n".join(
                [
                    "✅ JSON получен",
                    f"📦 Постов: {len(job.posts)}",
                    f"📅 Scheduled messages созданы: {scheduled_count}",
                    f"🔁 Fallback задач: {fallback_count}",
                    f"🕒 Первая публикация: {first}",
                    f"🕒 Последняя публикация: {last}",
                ]
            )
            + fallback_line
        )
