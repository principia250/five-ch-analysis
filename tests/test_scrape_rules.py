from datetime import date

from five_ch_analysis.scrape_rules import (
    filter_posts_for_save,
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


def test_filter_posts_for_save_excludes_res_1001_and_period():
    period_start = date(2026, 11, 27)
    period_end = date(2026, 11, 27)
    posts = [
        {"number": 1000, "posted_at": "2026/11/27(金) 10:00:00.00"},
        {"number": 1001, "posted_at": "2026/11/27(金) 10:00:00.00"},
        {"number": 5, "posted_at": "2026/11/26(木) 10:00:00.00"},
        {"number": 6, "posted_at": "2026/11/28(土) 10:00:00.00"},
    ]
    saved = filter_posts_for_save(posts, period_start, period_end)
    assert [p["number"] for p in saved] == [1000]


def test_latest_posted_at():
    posts = [
        {"number": 1, "posted_at": "2026/11/27(金) 10:00:00.00"},
        {"number": 2, "posted_at": "2026/11/27(金) 23:00:00.00"},
    ]
    assert latest_posted_at(posts) == "2026/11/27(金) 23:00:00.00"