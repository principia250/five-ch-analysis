import re
from html import unescape

ENTRY_RE = re.compile(
    r'<a\s+href="(\d+)/l50">\s*(\d+):\s*(.+?)\s+\(\d+\)\s*</a>',
    re.DOTALL,
)


def parse_subback(html: str) -> list[dict[str, object]]:
    threads: list[dict[str, object]] = []
    for thread_id, order, title in ENTRY_RE.findall(html):
        threads.append(
            {
                "order": int(order),
                "id": thread_id,
                "title": unescape(title.strip()),
            }
        )
    return threads