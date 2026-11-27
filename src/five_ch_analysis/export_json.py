from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from five_ch_analysis.config import DATA_JSON_PATH

JST = ZoneInfo("Asia/Tokyo")
TERM_SERIES_LIMIT = 30


def export_data_json(conn: sqlite3.Connection, path: Path = DATA_JSON_PATH) -> None:
    config = conn.execute(
        "SELECT config_id, dict_revision FROM analysis_config ORDER BY config_id DESC LIMIT 1"
    ).fetchone()
    config_id = int(config["config_id"]) if config else 0
    dict_revision = config["dict_revision"] if config else ""

    dates = [
        r["posted_date"]
        for r in conn.execute(
            "SELECT DISTINCT posted_date FROM posts ORDER BY posted_date"
        ).fetchall()
    ]
    period = {"start": dates[0] if dates else "", "end": dates[-1] if dates else ""}

    daily: list[dict] = []
    for posted_date in dates:
        post_count = conn.execute(
            "SELECT COUNT(*) AS c FROM posts WHERE posted_date = ?", (posted_date,)
        ).fetchone()["c"]
        term_rows = conn.execute(
            """
            SELECT w.term, dwc.count
            FROM daily_word_counts dwc
            JOIN words w ON w.word_id = dwc.word_id
            WHERE dwc.posted_date = ?
            ORDER BY dwc.count DESC, w.term
            """,
            (posted_date,),
        ).fetchall()
        daily.append(
            {
                "date": posted_date,
                "post_count": post_count,
                "terms": [{"term": r["term"], "count": r["count"]} for r in term_rows],
            }
        )

    top_terms = conn.execute(
        """
        SELECT w.term, SUM(dwc.count) AS total
        FROM daily_word_counts dwc
        JOIN words w ON w.word_id = dwc.word_id
        GROUP BY w.word_id
        ORDER BY total DESC, w.term
        LIMIT ?
        """,
        (TERM_SERIES_LIMIT,),
    ).fetchall()

    term_series: dict[str, list[dict]] = {}
    for row in top_terms:
        term = row["term"]
        series_rows = conn.execute(
            """
            SELECT dwc.posted_date, dwc.count
            FROM daily_word_counts dwc
            JOIN words w ON w.word_id = dwc.word_id
            WHERE w.term = ?
            ORDER BY dwc.posted_date
            """,
            (term,),
        ).fetchall()
        term_series[term] = [
            {"date": r["posted_date"], "count": r["count"]} for r in series_rows
        ]

    payload = {
        "generated_at": datetime.now(JST).date().isoformat(),
        "board": "prog",
        "period": period,
        "analysis": {"config_id": config_id, "dict_revision": dict_revision},
        "daily": daily,
        "term_series": term_series,
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )