from __future__ import annotations

from pathlib import Path

from five_ch_analysis.config import STOP_TERMS_PATH
from five_ch_analysis.normalize import normalize_term


def load_stop_terms(path: Path | None = None) -> frozenset[str]:
    path = path if path is not None else STOP_TERMS_PATH
    if not path.is_file():
        return frozenset()
    terms: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        terms.add(normalize_term(line))
    return frozenset(terms)


def stop_revision_hash(path: Path | None = None) -> str:
    path = path if path is not None else STOP_TERMS_PATH
    if not path.is_file():
        return "empty"
    return str(path.stat().st_mtime_ns)