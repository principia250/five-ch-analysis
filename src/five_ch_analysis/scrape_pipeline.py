from __future__ import annotations

import sqlite3
import sys
from collections.abc import Callable
from five_ch_analysis.config import (
    FETCH_STEPS,
    KAKO_SNAPSHOT_PATH,
    KAKO_URL,
    SUBBACK_URL,
    thread_url,
)
from five_ch_analysis.db import (
    finish_scrape_run_daily,
    start_scrape_run,
    upsert_post,
    upsert_thread,
)
from five_ch_analysis.http_util import fetch_html, make_session
from five_ch_analysis.kako_snapshot import (
    load_kako_snapshot,
    save_kako_snapshot,
    select_kako_targets,
)
from five_ch_analysis.parsers.kako import parse_kako
from five_ch_analysis.parsers.subback import parse_subback
from five_ch_analysis.parsers.thread import parse_thread
from five_ch_analysis.period import compute_period, posted_date_jst
from five_ch_analysis.scrape_rules import (
    filter_posts_for_save,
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


def run_scrape(
    conn: sqlite3.Connection,
    days: int,
    *,
    kako_initial_limit: int | None = None,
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
    threads_skipped_dup = 0
    http_fetches = 0
    fetched_ids: set[str] = set()

    def save_posts(thread_id: str, title: str, posts: list[dict], *, used_step: str) -> bool:
        nonlocal threads_fetched, threads_skipped_empty
        in_period_posts = filter_posts_for_save(posts, period_start, period_end)
        if not in_period_posts:
            threads_skipped_empty += 1
            emit(f"  skip: no posts in period (fetched via {used_step})")
            return False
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
        return True

    def fetch_and_save(
        thread_id: str,
        title: str,
        *,
        list_pos: int,
        list_total: int | None,
        label: str,
    ) -> bool:
        """Returns True if subback list should stop early."""
        nonlocal threads_skipped_star, threads_skipped_dup, http_fetches
        if thread_id in fetched_ids:
            threads_skipped_dup += 1
            emit(f"  skip: already fetched {thread_id}")
            return False
        if is_star_thread(title):
            threads_skipped_star += 1
            return False

        if list_total is not None:
            emit(f"[{label} {list_pos}/{list_total}] {thread_id} {_short_title(title)}")
        else:
            emit(f"[{label} {list_pos}] {thread_id} {_short_title(title)}")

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

        fetched_ids.add(thread_id)

        if list_total is not None:
            latest = latest_posted_at(all_parsed)
            if latest and should_stop_thread_list(latest, period_start):
                emit(
                    f"scrape: early stop at list #{list_pos} "
                    f"(latest {latest} < period start)"
                )
                return True

        save_posts(thread_id, title, all_parsed, used_step=used_step)
        return False

    for list_pos, item in enumerate(threads, start=1):
        thread_id = str(item["id"])
        title = str(item["title"])
        if fetch_and_save(
            thread_id,
            title,
            list_pos=list_pos,
            list_total=len(threads),
            label="subback",
        ):
            break

    emit("scrape: fetching kako …")
    kako_html = fetch_html(session, KAKO_URL, log=emit)
    http_fetches += 1
    kako_threads = parse_kako(kako_html)
    previous_ids = load_kako_snapshot(KAKO_SNAPSHOT_PATH)
    kako_targets = select_kako_targets(
        kako_threads,
        previous_ids,
        initial_limit=kako_initial_limit,
    )
    if previous_ids is None:
        if kako_initial_limit is not None:
            emit(
                f"scrape: kako {len(kako_threads)} listed "
                f"(initial run, first {kako_initial_limit} threads → {len(kako_targets)})"
            )
        else:
            emit(f"scrape: kako {len(kako_threads)} listed (initial run, all threads)")
    else:
        emit(
            f"scrape: kako {len(kako_threads)} listed, "
            f"{len(kako_targets)} new since snapshot"
        )

    for list_pos, item in enumerate(kako_targets, start=1):
        thread_id = str(item["id"])
        title = str(item["title"])
        fetch_and_save(
            thread_id,
            title,
            list_pos=list_pos,
            list_total=None,
            label="kako",
        )

    save_kako_snapshot(KAKO_SNAPSHOT_PATH, kako_threads)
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
        f"(★ skipped {threads_skipped_star}, empty {threads_skipped_empty}, "
        f"dup {threads_skipped_dup})"
    )