from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from telethon import TelegramClient
from telethon.errors import FloodWaitError, ScheduleBotNotAllowedError


logger = logging.getLogger(__name__)


@dataclass(slots=True)
class SendResult:
    message_id: int | None
    used_schedule: bool


class TelethonPublisher:
    def __init__(self, api_id: int, api_hash: str, session_dir: Path, session_name: str) -> None:
        session_dir.mkdir(parents=True, exist_ok=True)
        self._client = TelegramClient(str(session_dir / session_name), api_id, api_hash)

    async def start(self, phone: str) -> None:
        await self._client.start(phone=phone)
        logger.info("Telethon client connected")

    async def close(self) -> None:
        await self._client.disconnect()

    async def send_text(self, target: str, text: str, when: datetime) -> SendResult:
        return await self._send_with_retry("message", target, text=text, when=when)

    async def send_media(self, target: str, media_path: Path, caption: str, when: datetime) -> SendResult:
        return await self._send_with_retry("file", target, media=media_path, text=caption, when=when)

    async def _send_with_retry(self, kind: str, target: str, *, text: str, when: datetime, media: Path | None = None) -> SendResult:
        attempts = 3
        for attempt in range(1, attempts + 1):
            try:
                if kind == "file" and media is not None:
                    msg = await self._client.send_file(entity=target, file=str(media), caption=text, schedule=when)
                else:
                    msg = await self._client.send_message(entity=target, message=text, schedule=when)
                return SendResult(message_id=getattr(msg, "id", None), used_schedule=True)
            except ScheduleBotNotAllowedError:
                logger.warning("Schedule not allowed for '%s', fallback to immediate send", target)
                if kind == "file" and media is not None:
                    msg = await self._client.send_file(entity=target, file=str(media), caption=text)
                else:
                    msg = await self._client.send_message(entity=target, message=text)
                return SendResult(message_id=getattr(msg, "id", None), used_schedule=False)
            except FloodWaitError as error:
                wait_for = int(error.seconds) + 1
                logger.warning("FloodWait %s sec", wait_for)
                await asyncio.sleep(wait_for)
            except Exception:
                logger.exception("Send attempt %s/%s failed", attempt, attempts)
                if attempt == attempts:
                    raise
                await asyncio.sleep(2 * attempt)
        raise RuntimeError("Unreachable")
