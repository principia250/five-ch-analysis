import json
import sqlite3
from pathlib import Path

from five_ch_analysis.db import SCHEMA, ensure_analysis_config, get_or_create_word_id, init_db, upsert_daily_word_count
from five_ch_analysis.export_json import export_data_json

FIXTURES = Path(__file__).parent / "fixtures"


def test_export_data_json_shape(tmp_path):
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    init_db(conn)
    ensure_analysis_config(conn, "C", "sudachidict-core", "test", "empty")
    wid = get_or_create_word_id(conn, "生成AI")
    upsert_daily_word_count(conn, wid, "2026-11-27", 3)
    conn.commit()

    out = tmp_path / "data.json"
    export_data_json(conn, out)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["board"] == "prog"
    assert "generated_at" in payload
    assert "daily" in payload
    assert "term_series" in payload