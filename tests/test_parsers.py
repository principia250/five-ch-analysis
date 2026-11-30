from pathlib import Path

from five_ch_analysis.parsers.kako import parse_kako
from five_ch_analysis.parsers.subback import parse_subback
from five_ch_analysis.parsers.thread import parse_thread
from five_ch_analysis.scrape_rules import is_star_thread

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_kako_snippet():
    html = (FIXTURES / "kako_snippet.html").read_text(encoding="utf-8")
    threads = parse_kako(html)
    assert len(threads) == 2
    assert threads[0]["id"] == "1795270721"
    assert threads[1]["order"] == 2
    assert threads[0]["lines"] == 1002


def test_parse_subback_snippet():
    html = (FIXTURES / "subback_snippet.html").read_text(encoding="utf-8")
    threads = parse_subback(html)
    assert len(threads) == 3
    assert threads[0]["id"] == "9240261121"
    assert threads[1]["order"] == 3


def test_star_detection_from_title():
    html = (FIXTURES / "subback_snippet.html").read_text(encoding="utf-8")
    star = [t for t in parse_subback(html) if is_star_thread(str(t["title"]))]
    assert len(star) == 1


def test_parse_thread_snippet():
    html = (FIXTURES / "thread_l50_snippet.html").read_text(encoding="utf-8")
    posts = parse_thread(html)
    assert len(posts) == 2
    assert posts[0]["number"] == 4
    assert "生成AI" in str(posts[0]["body"])