from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from five_ch_analysis.period import compute_period, in_period, parse_posted_at, posted_date_jst

JST = ZoneInfo("Asia/Tokyo")


def test_compute_period_days_one():
    now = datetime(2026, 11, 28, 12, 0, tzinfo=JST)
    start, end = compute_period(1, now=now)
    assert start.isoformat() == "2026-11-27"
    assert end.isoformat() == "2026-11-27"


def test_compute_period_days_three():
    now = datetime(2026, 11, 28, 12, 0, tzinfo=JST)
    start, end = compute_period(3, now=now)
    assert start.isoformat() == "2026-11-25"
    assert end.isoformat() == "2026-11-27"


def test_posted_date_jst():
    assert posted_date_jst("2026/11/27(金) 23:50:50.23") == "2026-11-27"


def test_in_period_boundary():
    dt = parse_posted_at("2026/11/27(金) 00:00:00.00")
    from datetime import date

    assert in_period(dt, date(2026, 11, 27), date(2026, 11, 27))
    assert not in_period(dt, date(2026, 11, 28), date(2026, 11, 28))


def test_days_must_be_positive():
    with pytest.raises(ValueError):
        compute_period(0)