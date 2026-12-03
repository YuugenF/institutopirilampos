"""Render pages and shared components from the local corpus."""
import html
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

CONTENT = Path(__file__).resolve().parent / "content"
LAYOUT = (CONTENT.parent / "layout.html").read_text(encoding="utf-8")
PAGE_SIZE = 10


def manifest(filename):
    return json.loads((CONTENT / filename).read_text(encoding="utf-8"))


@lru_cache(maxsize=512)
def fragment(name):
    return (CONTENT / name).read_text(encoding="utf-8")


def render(page, parts=None):
    fields = {
        "title": html.escape(page["title"]),
        "lang": html.escape(page["lang"], quote=True),
        "body_attrs": page["body_attrs"],
    }
    for slot in ("head", "top", "header", "main", "footer", "bottom"):
        fields[slot] = fragment(page[slot])
    result = LAYOUT.format_map(fields)
    if parts:
        markers = {f"{{{{{name}}}}}": value for name, value in parts.items()}
        result = re.sub(r"\{\{search_(?:term|results|pagination)\}\}", lambda match: markers[match[0]], result)
    return result


def normalize(text):
    return "".join(
        char for char in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(char)
    )


class Search:
    def __init__(self, entries):
        self.entries = [
            (normalize(entry["title"]), normalize(entry["text"]), entry)
            for entry in entries
        ]

    def matches(self, term):
        expression = normalize(term.strip())
        words = expression.split()
        if not words:
            return []
        scored = []
        for title, text, entry in self.entries:
            if all(word in title or word in text for word in words):
                score = (expression in title, sum(word in title for word in words),
                         expression in text, entry.get("date", ""))
                scored.append((score, entry))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [entry for _, entry in scored]

    @staticmethod
    def card(entry):
        title = html.escape(entry["title"])
        path = html.escape(entry["path"], quote=True)
        image = ""
        if entry["cover"]:
            cover = html.escape(entry["cover"], quote=True)
            image = f'<a href="{path}"><img class="attachment-large size-large wp-post-image" src="{cover}" loading="lazy" alt=""></a>'
        excerpt = html.escape(entry["excerpt"])
        return f'<article class="post"><h2 class="entry-title"><a href="{path}">{title}</a></h2>{image}<p>{excerpt}</p></article>'

    @staticmethod
    def pagination(term, page, count):
        def href(number):
            path = "/" if number == 1 else f"/page/{number}/"
            return html.escape(path + "?" + urlencode({"s": term}), quote=True)

        previous = f'<a href="{href(page - 1)}"><span class="meta-nav">←</span> Anterior</a>' if page > 1 else ""
        following = f'<a href="{href(page + 1)}">Próximo <span class="meta-nav">→</span></a>' if page < count else ""
        return f'<nav class="pagination"><div class="nav-previous">{previous}</div><div class="nav-next">{following}</div></nav>'

    def render(self, template, term, page):
        results = self.matches(term)
        page_count = max(1, math.ceil(len(results) / PAGE_SIZE))
        first = (page - 1) * PAGE_SIZE
        cards = "".join(self.card(entry) for entry in results[first:first + PAGE_SIZE])
        return render(template, {
            "search_term": html.escape(term),
            "search_results": cards or "<p>Nenhum resultado encontrado.</p>",
            "search_pagination": self.pagination(term, page, page_count) if page_count > 1 else "",
        })
