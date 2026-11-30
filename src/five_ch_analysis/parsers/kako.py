from __future__ import annotations

import re
from html import unescape

ENTRY_RE = re.compile(
    r'<p class="main_(?:odd|even)">(\d+)'
    r'<span class="filename">(\d+)\.dat</span>'
    r'<span class="title"><a href="/test/read.cgi/prog/\2/">(.*?)</a></span>'
    r'<span class="lines">(\d+)</span></p>',
    re.DOTALL,
)


def parse_kako(html: str) -> list[dict[str, object]]:
    threads: list[dict[str, object]] = []
    for order, thread_id, title, lines in ENTRY_RE.findall(html):
        threads.append(
            {
                "order": int(order),
                "id": thread_id,
                "title": unescape(re.sub(r"\s+", " ", title).strip()),
                "lines": int(lines),
            }
        )
    return threads