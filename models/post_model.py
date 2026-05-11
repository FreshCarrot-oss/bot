from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class SchedulerSettings:
    min_delay_minutes: int = 5
    max_delay_minutes: int = 17
    max_posts_per_day: int = 20
    night_pause: bool = True
    night_pause_start_hour: int = 2
    night_pause_end_hour: int = 9
    long_pause_chance: float = 0.2
    long_pause_min_minutes: int = 30
    long_pause_max_minutes: int = 120

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SchedulerSettings":
        settings = cls(
            min_delay_minutes=int(payload.get("min_delay_minutes", 5)),
            max_delay_minutes=int(payload.get("max_delay_minutes", 17)),
            max_posts_per_day=int(payload.get("max_posts_per_day", 20)),
            night_pause=bool(payload.get("night_pause", True)),
        )
        if settings.min_delay_minutes < 1:
            raise ValueError("min_delay_minutes must be >= 1")
        if settings.max_delay_minutes < settings.min_delay_minutes:
            raise ValueError("max_delay_minutes must be >= min_delay_minutes")
        if settings.max_posts_per_day < 1:
            raise ValueError("max_posts_per_day must be >= 1")
        return settings


@dataclass(slots=True)
class Post:
    text: str
    media: str | None = None

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Post":
        text = str(payload.get("text", "")).strip()
        if not text:
            raise ValueError("Post text is required")
        media = payload.get("media")
        media_value = str(media).strip() if media is not None else None
        return cls(text=text, media=media_value or None)


@dataclass(slots=True)
class UploadJob:
    settings: SchedulerSettings
    posts: list[Post]
    source_file: Path
    uploaded_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))

    @classmethod
    def from_payload(cls, payload: dict[str, Any], source_file: Path) -> "UploadJob":
        settings = SchedulerSettings.from_dict(payload.get("settings", {}))
        post_items = payload.get("posts")
        if not isinstance(post_items, list) or not post_items:
            raise ValueError("JSON must contain a non-empty 'posts' array")
        posts = [Post.from_dict(item) for item in post_items]
        return cls(settings=settings, posts=posts, source_file=source_file)
