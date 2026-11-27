from __future__ import annotations

import time
from collections.abc import Callable

import requests

from five_ch_analysis.config import REQUEST_DELAY_SEC, USER_AGENT


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    return session


def fetch_html(
    session: requests.Session,
    url: str,
    *,
    delay: float = REQUEST_DELAY_SEC,
    log: Callable[[str], None] | None = None,
) -> str:
    if log:
        log(f"  wait {delay:g}s …")
    time.sleep(delay)
    if log:
        log(f"  GET {url}")
    response = session.get(url, timeout=60)
    response.raise_for_status()
    encoding = response.encoding or response.apparent_encoding or "cp932"
    text = response.content.decode(encoding, errors="replace")
    if encoding.lower().replace("-", "") in ("shiftsjis", "cp932", "shift_jis"):
        text = text.replace("charset=Shift_JIS", "charset=UTF-8")
        text = text.replace("charset=shift_jis", "charset=UTF-8")
    if log:
        log(f"  OK ({len(text):,} bytes)")
    return text