"""Compare captured and rebuilt copy and check all local HTTP destinations."""
import concurrent.futures
import json
import sys
from collections import defaultdict
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from audit import AUDIT, BeautifulSoup, ORIGIN, ROOT, url_file
from compile import PRIMARY, route
from document import read

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765").rstrip("/")
CONTENT = ROOT / "src" / "content"


def load(filename):
    return json.loads((CONTENT / filename).read_text(encoding="utf-8"))


def get_http(path, method="GET"):
    try:
        with urlopen(Request(BASE + path, method=method), timeout=12) as response:
            return response.status, response.geturl().removeprefix(BASE), response.read()
    except HTTPError as error:
        return error.code, error.geturl().removeprefix(BASE), b""


def clean_text(doc):
    return " ".join((doc.select_one(PRIMARY) or doc.body).get_text(" ", strip=True).split())


def validate_page(item):
    path, model = item
    status, final, body = get_http(path)
    doc = BeautifulSoup(body, "html.parser", from_encoding="utf-8")
    source = BeautifulSoup(url_file(model["source"], "pages").read_bytes(), "html.parser", from_encoding="utf-8")
    unsupported = set()
    endpoints = set()
    for link in doc.select("a[href], form[action]"):
        attr = "href" if link.name == "a" else "action"
        href = link.get(attr)
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        if href.startswith("/cdn-cgi/l/email-protection") and (link.get("data-cfemail") or link.select_one("[data-cfemail]")):
            continue
        parts = urlsplit(href)
        if parts.hostname or parts.scheme:
            if href.startswith(ORIGIN):
                unsupported.add(href)
            continue
        endpoints.add(route(href))
    return path, {
        "status": status, "final": final, "title": doc.title.get_text(" ", strip=True) if doc.title else "",
        "copy_matches": bool(doc.body and clean_text(doc) == clean_text(source)),
        "html_links": sorted(endpoints), "origin_links": sorted(unsupported),
    }


def validate_url(path):
    status, final, _ = get_http(path, "HEAD")
    return path, {"status": status, "final": final}


if __name__ == "__main__":
    routes = load("routes.json")
    assets = load("assets.json")
    origins = defaultdict(set)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        pages = dict(pool.map(validate_page, routes["pages"].items()))
        for path, row in pages.items():
            for destination in row["html_links"]:
                origins[destination].add(path)
        destinations = set(origins) | set(routes["aliases"]) | set(assets["published"]) | set(assets["unavailable"])
        checks = dict(pool.map(validate_url, sorted(destinations)))
    pages_failed = [path for path, result in pages.items()
                    if result["status"] != 200 or result["title"] != routes["pages"][path]["title"] or not result["copy_matches"]]
    redirects_failed = [path for path, target in routes["aliases"].items()
                        if checks[path]["status"] != 200 or checks[path]["final"] != target]
    unreachable = {path: {**result, "source_pages": sorted(origins[path])}
                   for path, result in checks.items() if result["status"] != 200}
    output = {
        "pages": len(pages), "aliases": len(routes["aliases"]), "published_assets": len(assets["published"]),
        "html_link_destinations": len(origins), "checked_destinations": len(checks), "pages_failed": pages_failed,
        "redirects_failed": redirects_failed, "unreachable": unreachable,
    }
    directory = ROOT / ".qa" / "local"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "http.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({**output, "unreachable": len(unreachable)}, ensure_ascii=False, indent=2))
