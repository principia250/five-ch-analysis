from pathlib import Path

from five_ch_analysis.kako_snapshot import (
    load_kako_snapshot,
    save_kako_snapshot,
    select_kako_targets,
)


def _threads() -> list[dict[str, object]]:
    return [
        {"order": 1, "id": "111", "title": "A", "lines": 10},
        {"order": 2, "id": "222", "title": "B", "lines": 20},
        {"order": 3, "id": "333", "title": "C", "lines": 30},
    ]


def test_select_kako_targets_initial():
    threads = _threads()
    assert select_kako_targets(threads, None) == threads


def test_select_kako_targets_initial_limit():
    threads = _threads()
    assert [str(t["id"]) for t in select_kako_targets(threads, None, initial_limit=2)] == [
        "111",
        "222",
    ]


def test_select_kako_targets_diff_ignores_initial_limit():
    threads = _threads()
    previous = frozenset({"111", "222"})
    targets = select_kako_targets(threads, previous, initial_limit=1)
    assert [str(t["id"]) for t in targets] == ["333"]


def test_select_kako_targets_diff():
    threads = _threads()
    previous = frozenset({"111", "222"})
    targets = select_kako_targets(threads, previous)
    assert [str(t["id"]) for t in targets] == ["333"]


def test_kako_snapshot_roundtrip(tmp_path: Path):
    path = tmp_path / "kako_snapshot.json"
    threads = _threads()
    save_kako_snapshot(path, threads)
    loaded = load_kako_snapshot(path)
    assert loaded == frozenset({"111", "222", "333"})