import re
from html import unescape

POST_MARKER = re.compile(r'<button type="button" class="postid">(\d+)</button>')
POSTED_AT_RE = re.compile(r'<time class="date"[^>]*>([^<]+)</time>')
POST_CONTENT_OPEN = re.compile(r'<div class="post-content"[^>]*>')


def extract_post_content(html: str) -> str | None:
    m = POST_CONTENT_OPEN.search(html)
    if not m:
        return None
    start = m.end()
    depth = 1
    i = start
    while i < len(html) and depth:
        open_div = html.find("<div", i)
        close_div = html.find("</div>", i)
        if close_div == -1:
            return None
        if open_div != -1 and open_div < close_div:
            depth += 1
            i = open_div + 4
        else:
            depth -= 1
            if depth == 0:
                return html[start:close_div]
            i = close_div + 6
    return None


def html_to_text(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text)
    lines = [line.rstrip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def parse_thread(html: str) -> list[dict[str, object]]:
    markers = list(POST_MARKER.finditer(html))
    posts: list[dict[str, object]] = []
    for index, match in enumerate(markers):
        end = markers[index + 1].start() if index + 1 < len(markers) else len(html)
        chunk = html[match.start() : end]
        time_match = POSTED_AT_RE.search(chunk)
        content_html = extract_post_content(chunk)
        if not time_match or content_html is None:
            continue
        posts.append(
            {
                "number": int(match.group(1)),
                "posted_at": time_match.group(1).strip(),
                "body": html_to_text(content_html),
            }
        )
    return posts