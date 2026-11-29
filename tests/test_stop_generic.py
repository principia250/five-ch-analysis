import sqlite3

from five_ch_analysis.analyze import aggregate_words, extract_terms
from five_ch_analysis.analyze import _build_tokenizer
from five_ch_analysis.db import SCHEMA, init_db, upsert_post, upsert_thread
from five_ch_analysis.stop_generic import load_stop_generic


def test_load_stop_generic_skips_comments(tmp_path):
    path = tmp_path / "stop_generic.txt"
    path.write_text("# comment\nこと\n\nはず\n", encoding="utf-8")
    assert load_stop_generic(path) == frozenset({"こと", "はず"})


def test_stop_generic_excluded_from_aggregate(tmp_path, monkeypatch):
    generic_path = tmp_path / "stop_generic.txt"
    generic_path.write_text("関数\n", encoding="utf-8")
    monkeypatch.setattr("five_ch_analysis.stop_generic.STOP_GENERIC_PATH", generic_path)
    monkeypatch.setattr("five_ch_analysis.config.STOP_GENERIC_PATH", generic_path)

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    init_db(conn)
    upsert_thread(conn, "t1", "title")
    upsert_post(
        conn,
        "t1",
        1,
        "2026/11/27(金) 12:00:00.00",
        "2026-11-27",
        "関数と変数",
    )
    conn.commit()
    aggregate_words(conn)
    terms = {r["term"] for r in conn.execute("SELECT term FROM words").fetchall()}
    assert "関数" not in terms
    assert "変数" in terms
    tok = _build_tokenizer()
    assert "関数" in extract_terms("関数と変数", tok)