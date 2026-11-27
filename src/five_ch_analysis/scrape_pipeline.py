from __future__ import annotations

import sqlite3
import sys
from collections.abc import Callable
from datetime import date

from five_ch_analysis.config import FETCH_STEPS, SUBBACK_URL, thread_url
from five_ch_analysis.db import (
    finish_scrape_run_daily,
    start_scrape_run,
    upsert_post,
    upsert_thread,
)
from five_ch_analysis.http_util import fetch_html, make_session
from five_ch_analysis.parsers.subback import parse_subback
from five_ch_analysis.parsers.thread import parse_thread
from five_ch_analysis.period import compute_period, in_period, parse_posted_at, posted_date_jst
from five_ch_analysis.scrape_rules import (
    is_fetch_sufficient,
    is_star_thread,
    latest_posted_at,
    should_stop_thread_list,
)


def _stderr_log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _short_title(title: str, max_len: int = 40) -> str:
    title = title.replace("\n", " ").strip()
    if len(title) <= max_len:
        return title
    return title[: max_len - 1] + "…"


def _filter_posts_in_period(posts: list[dict], period_start: date, period_end: date) -> list[dict]:
    result: list[dict] = []
    for post in posts:
        dt = parse_posted_at(post["posted_at"])
        if in_period(dt, period_start, period_end):
            result.append(post)
    return result


def run_scrape(
    conn: sqlite3.Connection,
    days: int,
    *,
    log: Callable[[str], None] | None = _stderr_log,
) -> None:
    emit = log or (lambda _msg: None)
    period_start, period_end = compute_period(days)
    emit(f"scrape: period {period_start} … {period_end} (days={days})")
    run = start_scrape_run(
        conn,
        days,
        period_start.isoformat(),
        period_end.isoformat(),
    )
    session = make_session()

    emit("scrape: fetching subback …")
    subback_html = fetch_html(session, SUBBACK_URL, log=emit)
    threads = parse_subback(subback_html)
    emit(f"scrape: {len(threads)} threads on subback")

    run_stats: dict[str, dict[str, set[str] | int]] = {}
    threads_fetched = 0
    threads_skipped_star = 0
    threads_skipped_empty = 0
    http_fetches = 0

    for list_pos, item in enumerate(threads, start=1):
        title = str(item["title"])
        thread_id = str(item["id"])
        if is_star_thread(title):
            threads_skipped_star += 1
            continue

        emit(f"[{list_pos}/{len(threads)}] {thread_id} {_short_title(title)}")
        all_parsed: list[dict] = []
        used_step = ""
        for step in FETCH_STEPS:
            step_label = step or "all"
            emit(f"  fetch {step_label}")
            html = fetch_html(session, thread_url(thread_id, step), log=emit)
            http_fetches += 1
            chunk = parse_thread(html)
            all_parsed = chunk
            used_step = step_label
            if is_fetch_sufficient(chunk, period_start):
                emit(f"  sufficient at {step_label} ({len(chunk)} posts parsed)")
                break

        latest = latest_posted_at(all_parsed)
        if latest and should_stop_thread_list(latest, period_start):
            emit(f"scrape: early stop at list #{list_pos} (latest {latest} < period start)")
            break

        in_period_posts = _filter_posts_in_period(all_parsed, period_start, period_end)
        if not in_period_posts:
            threads_skipped_empty += 1
            emit(f"  skip: no posts in period (fetched via {used_step})")
            continue

        threads_fetched += 1
        emit(f"  save: {len(in_period_posts)} posts")
        upsert_thread(conn, thread_id, title)
        for post in in_period_posts:
            posted_date = posted_date_jst(post["posted_at"])
            upsert_post(
                conn,
                thread_id,
                int(post["number"]),
                str(post["posted_at"]),
                posted_date,
                str(post["body"]),
            )
            bucket = run_stats.setdefault(
                posted_date,
                {"thread_ids": set(), "post_count": 0},
            )
            bucket["thread_ids"].add(thread_id)
            bucket["post_count"] = int(bucket["post_count"]) + 1

    conn.commit()

    daily_out: dict[str, dict[str, int]] = {}
    for posted_date, stats in run_stats.items():
        daily_out[posted_date] = {
            "thread_count": len(stats["thread_ids"]),
            "post_count": int(stats["post_count"]),
        }
    finish_scrape_run_daily(conn, run.run_id, daily_out)
    total_posts = sum(int(s["post_count"]) for s in run_stats.values())
    emit(
        "scrape: done — "
        f"saved {threads_fetched} threads, {total_posts} posts, "
        f"{http_fetches + 1} HTTP requests "
        f"(★ skipped {threads_skipped_star}, empty {threads_skipped_empty})"
    )