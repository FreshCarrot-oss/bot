from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from models.post_model import Post, SchedulerSettings
from utils.randomizer import jittered_minutes, long_pause_minutes, should_take_long_pause


@dataclass(slots=True)
class PlannedPost:
    post: Post
    scheduled_at: datetime


def _apply_night_pause(candidate: datetime, settings: SchedulerSettings) -> datetime:
    if not settings.night_pause:
        return candidate
    day = candidate.date()
    start = datetime.combine(day, time(settings.night_pause_start_hour, 0), tzinfo=candidate.tzinfo)
    end = datetime.combine(day, time(settings.night_pause_end_hour, 0), tzinfo=candidate.tzinfo)
    if settings.night_pause_start_hour <= candidate.hour < settings.night_pause_end_hour:
        return end
    if candidate >= start and settings.night_pause_start_hour > settings.night_pause_end_hour:
        return end + timedelta(days=1)
    return candidate


def generate_schedule(
    posts: list[Post],
    settings: SchedulerSettings,
    timezone_name: str,
    start_at: datetime | None = None,
) -> list[PlannedPost]:
    tz = ZoneInfo(timezone_name)
    now = start_at.astimezone(tz) if start_at else datetime.now(tz=tz)
    planned: list[PlannedPost] = []
    current = _apply_night_pause(now + timedelta(minutes=1), settings)
    posts_today = 0

    for post in posts:
        delay_minutes = jittered_minutes(settings.min_delay_minutes, settings.max_delay_minutes)
        if should_take_long_pause(settings.long_pause_chance):
            delay_minutes += long_pause_minutes(settings.long_pause_min_minutes, settings.long_pause_max_minutes)

        current = current + timedelta(minutes=delay_minutes)
        current = _apply_night_pause(current, settings)

        if posts_today >= settings.max_posts_per_day:
            next_day = (current + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
            current = _apply_night_pause(next_day, settings)
            posts_today = 0

        planned.append(PlannedPost(post=post, scheduled_at=current))
        posts_today += 1

    return planned
