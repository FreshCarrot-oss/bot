from __future__ import annotations

import asyncio
import logging
import os
import signal
from pathlib import Path

from dotenv import load_dotenv

from bot.handlers import UploadHandler
from bot.telegram_bot import build_application
from core.database import Database
from core.scheduler import ScheduleService
from core.telethon_client import TelethonPublisher
from utils.logger import configure_logging


async def run() -> None:
    load_dotenv()
    base_dir = Path(__file__).resolve().parent

    configure_logging(base_dir / "data" / "app.log", level=os.getenv("LOG_LEVEL", "INFO"))
    logger = logging.getLogger(__name__)

    db = Database(base_dir / "data" / "database.db")
    db.init()

    publisher = TelethonPublisher(
        api_id=int(os.environ["TELEGRAM_API_ID"]),
        api_hash=os.environ["TELEGRAM_API_HASH"],
        session_dir=base_dir / "data" / "sessions",
        session_name=os.getenv("TELETHON_SESSION_NAME", "user_session"),
    )
    await publisher.start(phone=os.environ["TELEGRAM_PHONE"])

    service = ScheduleService(
        db=db,
        publisher=publisher,
        target=os.getenv("TARGET_USERNAME", "@TARGET_BOT"),
        media_root=base_dir / "data" / "uploads",
    )

    upload_handler = UploadHandler(
        upload_dir=base_dir / "data" / "uploads",
        processed_dir=base_dir / "data" / "processed",
        schedule_service=service,
        timezone_name=os.getenv("SCHEDULE_TIMEZONE", "UTC"),
    )

    app = build_application(os.environ["BOT_TOKEN"], upload_handler)

    stop_event = asyncio.Event()

    def _stop(*_: object) -> None:
        logger.info("Shutdown signal received")
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, _stop)

    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    logger.info("Bot started")

    await stop_event.wait()

    await app.updater.stop()
    await app.stop()
    await app.shutdown()
    await publisher.close()


if __name__ == "__main__":
    asyncio.run(run())
