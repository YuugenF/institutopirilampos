"""Capture browser-discovered front-end resources and special page templates."""
import concurrent.futures
import json
import re
import sys
from urllib.parse import urljoin, urlsplit

from audit import AUDIT, ORIGIN, ROOT, absolute, describe, fetch, is_asset, url_file


def observed_assets():
    for name in ("inspection.json", "interaction.json"):
        path = ROOT / ".qa" / "reference" / name
        if path.exists():
            for observation in json.loads(path.read_text(encoding="utf-8")).values():
                for raw in observation.get("resources", []):
                    if (url := absolute(ORIGIN, raw)) and is_asset(url):
                        yield url


def capture(urls, folder, manifest):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda url: fetch(url, folder), sorted(urls)))
    (AUDIT / manifest).write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"{len(rows)} URLs em {manifest}", flush=True)


if "--extra" in sys.argv:
    pages_file = AUDIT / "pages.json"
    pages = json.loads(pages_file.read_text(encoding="utf-8"))
    baselines = {url for row in pages.values() for url in row.get("assets", [])}
    fresh = {url: describe(row) if "headings" in row else row for url, row in pages.items()}
    discovered = {url for row in fresh.values() for url in row.get("assets", [])}
    for name in ("?s=Pirilampos", "sitemap_index.xml"):
        template = json.loads(url_file(ORIGIN + "/" + name, "templates").with_suffix(".json").read_text(encoding="utf-8"))
        discovered.update(describe(template, "templates")["assets"])
    widgets = {widget.split(".")[0] for row in fresh.values() for widget in row.get("widgets", {})}
    runtime_files = {url for url in baselines if "/webpack" in url and ".runtime." in url}
    for url in runtime_files:
        bundle = url_file(url, "assets")
        if bundle.is_file():
            source = bundle.read_text(encoding="utf-8", errors="replace")
            for filename in re.findall(r'"([a-z0-9.-]+\.bundle\.min\.js)"', source):
                if filename.split(".")[0] in widgets or filename.startswith(("lightbox.", "load-more.")):
                    discovered.add(urljoin(url, filename))
    runtime = {row["url"] for row in json.loads((AUDIT / "runtime.json").read_text(encoding="utf-8"))}
    capture((discovered | set(observed_assets())) - baselines - runtime, "extra", "extra-assets.json")
    pages_file.write_text(json.dumps(fresh, indent=2, ensure_ascii=False), encoding="utf-8")
else:
    capture({url for url in observed_assets() if urlsplit(url).path.endswith(".bundle.min.js")},
            "runtime", "runtime.json")
    for url in (ORIGIN + "/?s=Pirilampos", ORIGIN + "/sitemap_index.xml"):
        result = fetch(url, "templates")
        print(result["status"], url, flush=True)
