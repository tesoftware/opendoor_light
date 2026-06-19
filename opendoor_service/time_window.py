from __future__ import annotations

from datetime import datetime, time


def parse_hhmm(value: str) -> time:
    hour_text, minute_text = value.strip().split(":", 1)
    hour = int(hour_text)
    minute = int(minute_text)
    if not 0 <= hour <= 23:
        raise ValueError(f"hour out of range: {value}")
    if not 0 <= minute <= 59:
        raise ValueError(f"minute out of range: {value}")
    return time(hour=hour, minute=minute)


def is_in_time_window(
    now: datetime,
    start_text: str = "17:00",
    end_text: str = "20:00",
) -> bool:
    start = parse_hhmm(start_text)
    end = parse_hhmm(end_text)
    current = now.time()

    if start <= end:
        return start <= current <= end
    return current >= start or current <= end

