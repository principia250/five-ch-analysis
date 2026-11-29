import json
import sqlite3

from five_ch_analysis.analyze import aggregate_words, extract_terms
from five_ch_analysis.analyze import _build_tokenizer
from five_ch_analysis.db import SCHEMA, get_or_create_word_id, init_db, upsert_post, upsert_thread
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


def test_extract_terms_once_per_surface():
    tok = _build_tokenizer()
    terms = extract_terms("生成AIを勉強するために生成AIを使う", tok)
    assert "生成AI" in terms
    assert "ため" not in terms


def test_extract_terms_excludes_fukushikanou_and_sahen_nouns():
    tok = _build_tokenizer()
    terms = extract_terms("すべての人のためにものをところどころに置く", tok)
    assert "すべて" not in terms
    assert "ため" not in terms
    assert "もの" not in terms
    assert "ところ" not in terms


def test_extract_terms_excludes_numeric_nouns():
    tok = _build_tokenizer()
    terms = extract_terms("2026年に10万円と100万と11", tok)
    assert "2026" not in terms
    assert "10万" not in terms
    assert "100万" not in terms
    assert "11" not in terms


def test_extract_terms_keeps_general_nouns():
    tok = _build_tokenizer()
    terms = extract_terms("関数と変数のことはAPI", tok)
    assert "こと" in terms
    assert "関数" in terms
    assert "変数" in terms
    assert "api" in terms


def test_aggregate_words_excludes_default_stop_generic(tmp_path, monkeypatch):
    """repo の config/stop_generic.txt（こと 等）が analyze で効く。"""
    monkeypatch.setattr(
        "five_ch_analysis.stop_terms.load_stop_terms",
        lambda path=None: frozenset(),
    )
    generic_path = tmp_path / "stop_generic.txt"
    generic_path.write_text("こと\n", encoding="utf-8")
    monkeypatch.setattr("five_ch_analysis.config.STOP_GENERIC_PATH", generic_path)
    monkeypatch.setattr("five_ch_analysis.stop_generic.STOP_GENERIC_PATH", generic_path)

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
        "APIのこと",
    )
    conn.commit()
    aggregate_words(conn)
    terms = {r["term"] for r in conn.execute("SELECT term FROM words").fetchall()}
    assert "こと" not in terms
    assert "api" in terms


def test_aggregate_words_per_response_count():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    init_db(conn)
    upsert_thread(conn, "t1", "title")
    samples = json.loads((FIXTURES / "posts_sample.json").read_text(encoding="utf-8"))
    for row in samples:
        upsert_post(
            conn,
            row["thread_id"],
            row["res_no"],
            row["posted_at"],
            row["posted_date"],
            row["body"],
        )
    conn.commit()
    aggregate_words(conn)
    wid = get_or_create_word_id(conn, "生成AI")
    count = conn.execute(
        "SELECT count FROM daily_word_counts WHERE word_id = ? AND posted_date = ?",
        (wid, "2026-11-27"),
    ).fetchone()["count"]
    assert count == 1
    wid2 = get_or_create_word_id(conn, "python")
    count2 = conn.execute(
        "SELECT count FROM daily_word_counts WHERE word_id = ? AND posted_date = ?",
        (wid2, "2026-11-27"),
    ).fetchone()["count"]
    assert count2 == 1
    count3 = conn.execute(
        "SELECT count FROM daily_word_counts WHERE word_id = ? AND posted_date = ?",
        (wid, "2026-11-28"),
    ).fetchone()["count"]
    assert count3 == 1