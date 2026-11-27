from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from five_ch_analysis.config import NORMALIZE_RULES_PATH

_URL_RE = re.compile(r"https?://\S+")
_ANCHOR_RE = re.compile(r">>\d+")
_WS_RE = re.compile(r"\s+")


def load_replacements(path: Path = NORMALIZE_RULES_PATH) -> list[tuple[str, str]]:
    if not path.is_file():
        return []
    rules: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 2:
            continue
        rules.append((parts[0], parts[1]))
    return rules


def normalize_term(term: str) -> str:
    """Post-morphological key: fold ASCII surface forms for aggregation."""
    if term.isascii():
        return term.casefold()
    return term


def normalize_body(text: str, rules: list[tuple[str, str]] | None = None) -> str:
    rules = rules if rules is not None else load_replacements()
    text = _URL_RE.sub(" ", text)
    text = _ANCHOR_RE.sub(" ", text)
    text = unicodedata.normalize("NFKC", text)
    for src, dst in rules:
        text = text.replace(src, dst)
    text = _WS_RE.sub(" ", text).strip()
    return text


def normalize_revision_hash() -> str:
    path = NORMALIZE_RULES_PATH
    if not path.is_file():
        return "empty"
    return str(path.stat().st_mtime_ns)