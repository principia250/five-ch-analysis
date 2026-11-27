from __future__ import annotations

from datetime import datetime

from five_ch_analysis.period import parse_posted_at, period_start_datetime


def is_star_thread(title: str) -> bool:
    return title.startswith("★")


def should_stop_thread_list(latest_posted_at: str, period_start) -> bool:
    latest = parse_posted_at(latest_posted_at)
    return latest < period_start_datetime(period_start)


def is_fetch_sufficient(
    posts: list[dict],
    period_start,
) -> bool:
    """True when oldest post (excluding res #1) is before period start 0:00 JST."""
    threshold = period_start_datetime(period_start)
    candidates: list[datetime] = []
    for post in posts:
        if post.get("number") == 1:
            continue
        candidates.append(parse_posted_at(post["posted_at"]))
    if not candidates:
        return False
    oldest = min(candidates)
    return oldest < threshold


def latest_posted_at(posts: list[dict]) -> str | None:
    if not posts:
        return None
    return max(posts, key=lambda p: parse_posted_at(p["posted_at"]))["posted_at"]