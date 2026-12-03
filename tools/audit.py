"""Inventory publicly linked front-end pages and files, without sending forms."""
import concurrent.futures
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".audit-deps"))
from bs4 import BeautifulSoup

ORIGIN = "https://institutopirilampos.org.br"
AUDIT = ROOT / "audit"
DOCS = ROOT / "docs"
HOSTS = {"institutopirilampos.org.br", "www.institutopirilampos.org.br"}
STATIC = re.compile(r"\.(?:avif|webp|jpe?g|png|gif|ico|bmp|svg|pdf|docx?|xlsx?|pptx?|ott|odt|csv|zip|rar|woff2?|ttf|otf|eot|mp[34]|webm|ogg|m4a|wav|vtt|css|js|lottie|json)$", re.I)
CSS_URL = re.compile(r"""url\(\s*(['"]?)(.*?)\1\s*\)|@import\s+(['"])(.*?)\3""", re.I)
REF_ATTRS = ("href", "src", "poster", "data-src", "data-lazy-src", "data-original", "data-thumb", "data-thumbnail", "data-background-image")
PUBLIC_PATH = re.compile(r"^/(?:wp-content/|wp-includes/)")
SYSTEM_PATH = re.compile(r"/(?:wp-admin|wp-json|feed)(?:/|$)|^/wp-[^/]+\.php$")
POOL = 5


def absolute(base, value):
    if not value or value.strip().startswith("#"):
        return None
    parts = urlsplit(urljoin(base, value.strip()))
    if parts.scheme not in {"http", "https"}:
        return None
    if parts.hostname in HOSTS:
        parts = parts._replace(scheme="https", netloc=HOSTS_DOMAIN)
    return urlunsplit(parts._replace(fragment=""))


HOSTS_DOMAIN = urlsplit(ORIGIN).hostname


def is_local(url):
    return urlsplit(url).hostname in HOSTS


def is_asset(url):
    path = unquote(urlsplit(url).path)
    return bool(STATIC.search(path) or PUBLIC_PATH.match(path))


def url_file(url, folder):
    name = hashlib.sha256(url.encode()).hexdigest()[:24]
    return AUDIT / folder / name


def fetch(url, folder):
    target = url_file(url, folder)
    metadata = target.with_suffix(".json")
    if metadata.is_file():
        result = json.loads(metadata.read_text(encoding="utf-8"))
        if result["status"] == 200 and target.is_file():
            return result
    target.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["curl.exe" if sys.platform == "win32" else "curl", "--silent", "--show-error",
         "--location", "--max-redirs", "5", "--compressed", "--max-time", "30",
         "--proto", "=http,https", "--output", str(target), "--write-out",
         "%{http_code}\n%{content_type}\n%{url_effective}", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    fields = proc.stdout.splitlines()
    result = {
        "url": url, "status": int(fields[0]) if fields and fields[0].isdigit() else 0,
        "type": fields[1] if len(fields) > 1 else "",
        "final": fields[2] if len(fields) > 2 else url,
        "error": proc.stderr.strip(),
        "bytes": target.stat().st_size if target.is_file() else 0,
    }
    metadata.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


def css_refs(value):
    for match in CSS_URL.finditer(value):
        yield match[2] if match[2] is not None else match[4]


def srcset_urls(value):
    if value.startswith("data:"):
        return
    for entry in value.split(","):
        parts = entry.strip().split()
        if parts:
            yield parts[0]


def sitemap_entries():
    source = AUDIT / "wp-sitemap.xml"
    queues = defaultdict(set)
    with concurrent.futures.ThreadPoolExecutor(max_workers=POOL) as pool:
        indexes = [node.text for node in ET.parse(source).iter() if node.tag.endswith("}loc")]
        for result in pool.map(lambda url: fetch(url, "indexes"), indexes):
            if result["status"] != 200:
                print("Índice indisponível:", result["url"], result["status"], flush=True)
                continue
            tree = ET.parse(url_file(result["url"], "indexes"))
            group = urlsplit(result["url"]).path.removeprefix("/wp-sitemap-").removesuffix("-1.xml")
            queues[group].update(node.text for node in tree.iter() if node.tag.endswith("}loc"))
    return queues


def describe(result, folder="pages"):
    doc = BeautifulSoup(url_file(result["url"], folder).read_bytes(), "html.parser", from_encoding="utf-8")
    content = doc.select_one("main, [role=main], .elementor-location-single, .elementor-location-archive") or doc.body or doc
    base = result["final"]
    assets, links, external = set(), set(), set()

    def record(value, attribute):
        url = absolute(base, value)
        if not url:
            return
        if is_local(url):
            (assets if is_asset(url) else links).add(url)
        else:
            external.add((attribute, url))

    for element in doc.find_all(True):
        for attr in REF_ATTRS:
            if element.get(attr):
                record(element[attr], f"{element.name}:{attr}")
        for attr in ("srcset", "data-srcset", "imagesrcset"):
            for url in srcset_urls(element.get(attr, "")):
                record(url, f"{element.name}:{attr}")
        for attr in ("style", "data-settings"):
            raw = element.get(attr, "")
            for url in css_refs(raw):
                record(url, f"{element.name}:{attr}")
            if attr == "data-settings" and raw:
                for url in re.findall(r"""https?://[^"\s\\]+""", raw.replace(r"\/", "/")):
                    record(url, "data-settings")
        if element.name == "style":
            for url in css_refs(element.get_text()):
                record(url, "style")
        if element.name in {"form", "iframe", "video", "audio"} and element.get("action"):
            record(element["action"], "form:action")

    canonical = doc.select_one("link[rel=canonical]")
    return {
        **result,
        "canonical": canonical.get("href") if canonical else None,
        "title": doc.title.get_text(" ", strip=True) if doc.title else "",
        "headings": [tag.get_text(" ", strip=True) for tag in content.find_all(re.compile(r"^h[1-6]$"))],
        "widgets": dict(Counter(tag["data-widget_type"] for tag in doc.select("[data-widget_type]"))),
        "menus": [[(a.get_text(" ", strip=True), a.get("href")) for a in menu.select("a[href]")]
                  for menu in doc.select("header nav, footer nav")],
        "forms": [{"action": form.get("action"), "method": form.get("method"),
                   "fields": [tag.get("name") for tag in form.select("[name]")]}
                  for form in doc.find_all("form")],
        "metform": [tag.get("data-form-id") or tag.get("id") for tag in doc.select(".metform-form-content")],
        "comments": bool(doc.select_one("#commentform, #comments")),
        "assets": sorted(assets), "links": sorted(links), "external": sorted(external),
    }


def should_visit(url):
    path = urlsplit(url).path
    if SYSTEM_PATH.search(path) or path.endswith((".xml", ".xsl", ".txt")):
        return False
    query = urlsplit(url).query
    return not query or bool(re.fullmatch(r"(?:p|page_id|paged)=[0-9]+", query))


def capture_pages():
    queues = sitemap_entries()
    category_file = AUDIT / "categories.json"
    category_file.write_text(json.dumps({key: sorted(value) for key, value in queues.items()},
                                        indent=2, ensure_ascii=False), encoding="utf-8")
    queue = {ORIGIN + "/"} | set().union(*queues.values())
    found = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=POOL) as pool:
        while queue:
            batch = sorted(queue)
            print(f"Consultando {len(batch)} páginas públicas", flush=True)
            queue.clear()
            for result in pool.map(lambda url: fetch(url, "pages"), batch):
                if result["status"] == 200 and "text/html" in result["type"] and is_local(result["final"]):
                    result = describe(result)
                    queue.update(url for url in result["links"] if should_visit(url))
                found[result["url"]] = result
            queue.difference_update(found)
            (AUDIT / "pages.json").write_text(json.dumps(found, indent=2, ensure_ascii=False), encoding="utf-8")
    return found


def capture_assets(pages):
    pending = {url for page in pages.values() for url in page.get("assets", [])}
    found = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=POOL) as pool:
        while pending:
            batch = sorted(pending)
            print(f"Consultando {len(batch)} recursos públicos", flush=True)
            pending.clear()
            for result in pool.map(lambda url: fetch(url, "assets"), batch):
                found[result["url"]] = result
                if result["status"] != 200:
                    continue
                if "text/css" in result["type"] or urlsplit(result["url"]).path.endswith(".css"):
                    css = url_file(result["url"], "assets").read_text(encoding="utf-8", errors="replace")
                    for value in css_refs(css):
                        url = absolute(result["final"], value)
                        if url and is_local(url):
                            pending.add(url)
            pending.difference_update(found)
            (AUDIT / "assets.json").write_text(json.dumps(found, indent=2, ensure_ascii=False), encoding="utf-8")
    return found


if __name__ == "__main__":
    pages = capture_pages() if "assets" not in sys.argv else json.loads((AUDIT / "pages.json").read_text(encoding="utf-8"))
    if "pages" not in sys.argv:
        capture_assets(pages)
