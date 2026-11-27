from datetime import date

from five_ch_analysis.scrape_rules import (
    is_fetch_sufficient,
    is_star_thread,
    latest_posted_at,
    should_stop_thread_list,
)


def test_is_star_thread():
    assert is_star_thread("★ お知らせ")
    assert not is_star_thread("競プロスレ")


def test_should_stop_thread_list():
    period_start = date(2026, 11, 28)
    assert should_stop_thread_list("2026/11/27(金) 23:00:00.00", period_start)
    assert not should_stop_thread_list("2026/11/28(土) 01:00:00.00", period_start)


def test_is_fetch_sufficient():
    period_start = date(2026, 11, 27)
    posts = [
        {"number": 1, "posted_at": "2026/11/01(土) 10:00:00.00"},
        {"number": 2, "posted_at": "2026/11/26(木) 23:00:00.00"},
        {"number": 3, "posted_at": "2026/11/27(金) 12:00:00.00"},
    ]
    assert is_fetch_sufficient(posts, period_start)


def test_latest_posted_at():
    posts = [
        {"number": 1, "posted_at": "2026/11/27(金) 10:00:00.00"},
        {"number": 2, "posted_at": "2026/11/27(金) 23:00:00.00"},
    ]
    assert latest_posted_at(posts) == "2026/11/27(金) 23:00:00.00"