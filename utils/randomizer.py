from __future__ import annotations

import random


def jittered_minutes(min_minutes: int, max_minutes: int) -> int:
    return random.randint(min_minutes, max_minutes)


def should_take_long_pause(chance: float) -> bool:
    return random.random() < chance


def long_pause_minutes(min_minutes: int, max_minutes: int) -> int:
    return random.randint(min_minutes, max_minutes)
