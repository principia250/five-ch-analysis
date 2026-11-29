from __future__ import annotations

import sqlite3

from sudachipy import dictionary, tokenizer

from five_ch_analysis.config import CONFIG_DIR
from five_ch_analysis.db import (
    clear_word_aggregates,
    ensure_analysis_config,
    get_or_create_word_id,
    upsert_daily_word_count,
)
from five_ch_analysis.normalize import normalize_body, normalize_revision_hash, normalize_term
from five_ch_analysis.stop_generic import generic_revision_hash, load_stop_generic
from five_ch_analysis.stop_terms import load_stop_terms, stop_revision_hash

NOUN_LIKE = {
    "名詞",
}

# Sudachi 統合品詞の三つ目（名詞・普通名詞・*）
NOUN_DETAIL_EXCLUDED = frozenset({"副詞可能", "サ変可能"})

MODE = tokenizer.Tokenizer.SplitMode.C


def _build_tokenizer():
    compiled = CONFIG_DIR / "user_dict.dic"
    if compiled.is_file():
        from sudachipy import config as sudachi_config

        cfg = sudachi_config.Config()
        cfg.user = [str(compiled)]
        return dictionary.Dictionary(config=cfg).tokenizer()
    return dictionary.Dictionary().tokenizer()


def extract_terms(text: str, tok: tokenizer.Tokenizer) -> set[str]:
    normalized = normalize_body(text)
    if not normalized:
        return set()
    terms: set[str] = set()
    for m in tok.tokenize(normalized, MODE):
        pos = m.part_of_speech()
        if pos[0] not in NOUN_LIKE:
            continue
        if pos[1] in ("数詞", "非自立", "代名詞"):
            continue
        if len(pos) > 2 and pos[2] in NOUN_DETAIL_EXCLUDED:
            continue
        surface = m.surface()
        if len(surface) < 2 and not surface.isascii():
            continue
        if surface.isascii() and len(surface) < 2:
            continue
        terms.add(normalize_term(surface))
    return terms


def aggregate_words(conn: sqlite3.Connection) -> int:
    clear_word_aggregates(conn)
    excluded = load_stop_terms() | load_stop_generic()
    config_id = ensure_analysis_config(
        conn,
        sudachi_mode="C",
        dict_revision="sudachidict-core",
        normalize_revision=normalize_revision_hash(),
        stop_revision=f"{stop_revision_hash()}|{generic_revision_hash()}",
    )
    tok = _build_tokenizer()
    rows = conn.execute(
        "SELECT posted_date, body FROM posts ORDER BY posted_date, thread_id, res_no"
    ).fetchall()
    for row in rows:
        terms = extract_terms(row["body"], tok) - excluded
        for term in terms:
            word_id = get_or_create_word_id(conn, term)
            upsert_daily_word_count(conn, word_id, row["posted_date"], 1)
    conn.commit()
    return config_id