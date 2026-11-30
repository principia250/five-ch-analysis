from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))


def load_kako_snapshot(path: Path) -> frozenset[str] | None:
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if "thread_ids" in data:
        return frozenset(str(x) for x in data["thread_ids"])
    threads = data.get("threads")
    if not isinstance(threads, list):
        return frozenset()
    return frozenset(str(t["id"]) for t in threads)


def save_kako_snapshot(path: Path, threads: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "saved_at": datetime.now(JST).isoformat(timespec="seconds"),
        "threads": [
            {
                "id": str(t["id"]),
                "title": str(t["title"]),
                "order": int(t["order"]),
            }
            for t in threads
        ],
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def select_kako_targets(
    threads: list[dict[str, object]],
    previous_ids: frozenset[str] | None,
    *,
    initial_limit: int | None = None,
) -> list[dict[str, object]]:
    """初回（previous_ids is None）: initial_limit 未指定なら一覧全件。"""
    if previous_ids is None:
        if initial_limit is None:
            return list(threads)
        return list(threads[:initial_limit])
    return [t for t in threads if str(t["id"]) not in previous_ids]