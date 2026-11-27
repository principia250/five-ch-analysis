from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")

POSTED_AT_RE = re.compile(
    r"(\d{4})/(\d{2})/(\d{2})\([^)]+\)\s+(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?"
)


def compute_period(days: int, *, now: datetime | None = None) -> tuple[date, date]:
    if days < 1:
        raise ValueError("days must be a positive integer")
    now = now.astimezone(JST) if now else datetime.now(JST)
    yesterday = now.date() - timedelta(days=1)
    start = yesterday - timedelta(days=days - 1)
    return start, yesterday


def period_start_datetime(period_start: date) -> datetime:
    return datetime.combine(period_start, time.min, tzinfo=JST)


def period_end_datetime(period_end: date) -> datetime:
    return datetime.combine(period_end, time.max, tzinfo=JST)


def parse_posted_at(text: str) -> datetime:
    match = POSTED_AT_RE.search(text)
    if not match:
        raise ValueError(f"unparseable posted_at: {text!r}")
    y, mo, d, h, mi, s, frac = match.groups()
    micro = int((frac or "0").ljust(6, "0")[:6])
    return datetime(int(y), int(mo), int(d), int(h), int(mi), int(s), micro, tzinfo=JST)


def posted_date_jst(text: str) -> str:
    return parse_posted_at(text).date().isoformat()


def in_period(dt: datetime, period_start: date, period_end: date) -> bool:
    d = dt.astimezone(JST).date()
    return period_start <= d <= period_end