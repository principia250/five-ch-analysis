import sqlite3

from five_ch_analysis.analyze import aggregate_words, extract_terms
from five_ch_analysis.analyze import _build_tokenizer
from five_ch_analysis.db import SCHEMA, init_db, upsert_post, upsert_thread
from five_ch_analysis.stop_terms import load_stop_terms


def test_load_stop_terms_skips_comments(tmp_path, monkeypatch):
    path = tmp_path / "stop_terms.txt"
    path.write_text("# comment\n死ね\n\nカス\n", encoding="utf-8")
    monkeypatch.setattr(
        "five_ch_analysis.stop_terms.STOP_TERMS_PATH",
        path,
    )
    assert load_stop_terms(path) == frozenset({"死ね", "カス"})


def test_stop_terms_excluded_from_aggregate(tmp_path, monkeypatch):
    stop_path = tmp_path / "stop_terms.txt"
    stop_path.write_text("プログラマ\n", encoding="utf-8")
    monkeypatch.setattr("five_ch_analysis.stop_terms.STOP_TERMS_PATH", stop_path)
    monkeypatch.setattr("five_ch_analysis.config.STOP_TERMS_PATH", stop_path)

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
        "プログラマは楽しい",
    )
    conn.commit()
    aggregate_words(conn)
    row = conn.execute("SELECT term FROM words").fetchall()
    terms = {r["term"] for r in row}
    assert "プログラマ" not in terms
    tok = _build_tokenizer()
    assert "プログラマ" in extract_terms("プログラマは楽しい", tok)