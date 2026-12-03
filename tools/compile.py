"""Build the local editable corpus from the previously audited public capture."""
import base64
import hashlib
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlsplit

from audit import (
    AUDIT, HOSTS, ORIGIN, REF_ATTRS, ROOT, SYSTEM_PATH, BeautifulSoup,
    absolute, is_asset, url_file,
)
from document import asset_records, read

CONTENT = ROOT / "src" / "content"
PUBLIC = ROOT / "public"
PRIMARY = "main, [role=main], .elementor-location-single, .elementor-location-archive, .mf-form-wrapper"
ORIGIN_PATTERN = re.compile(r"""https?://(?:www\.)?institutopirilampos\.org\.br(?=/|["'\s]|$)""", re.I)
ESCAPED_ORIGIN_PATTERN = re.compile(r"""https?:\\/\\/(?:www\.)?institutopirilampos\.org\.br(?=\\/|["'\s]|$)""", re.I)
INVALID_FILENAME = re.compile(r'[<>:"\\|?*\x00-\x1f]')
SAFE_ATTRS = {"href", "src", "action", "poster", "srcset", "imagesrcset", "content", *REF_ATTRS}
RECOVERED_FILE = AUDIT / "recovered-external.json"
RECOVERED_EXTERNAL = read(RECOVERED_FILE.name) if RECOVERED_FILE.exists() else []
RECOVERED_URLS = {row["original"]: row["local_path"] for row in RECOVERED_EXTERNAL}


def route(url):
    parsed = urlsplit(url)
    address = quote(unquote(parsed.path or "/"), safe="/%:@!$&'()*+,;=-._~")
    return address + ("?" + parsed.query if parsed.query else "")


def inline_urls(value):
    return ESCAPED_ORIGIN_PATTERN.sub("", ORIGIN_PATTERN.sub("", value))


def public_ref(base, value, link=False):
    url = absolute(base, value)
    if url in RECOVERED_URLS:
        return RECOVERED_URLS[url]
    if not url or urlsplit(url).hostname not in HOSTS:
        return value
    parts = urlsplit(value)
    urlparts = urlsplit(url)
    if link and SYSTEM_PATH.search(urlparts.path):
        return value
    return route(url) + ("#" + parts.fragment if parts.fragment else "")


def localize_action(base, value):
    raw = unquote(value).removeprefix("#")
    if not raw.startswith("elementor-action:"):
        return value
    action, _, args = raw.partition(":")
    try:
        pairs = parse_qs(args)
        settings = pairs["settings"][0]
        data = json.loads(base64.b64decode(settings + "=" * (-len(settings) % 4)))
        if not isinstance(data.get("url"), str):
            return value
        local = public_ref(base, data["url"])
        if local == data["url"]:
            return value
        data["url"] = local
        pairs["settings"] = [base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()]
        encoded = urlencode(pairs, doseq=True).replace("%3D", "=")
        return "#" + quote(action + ":" + encoded, safe="")
    except (KeyError, ValueError, AttributeError):
        return value


def localize(doc, base):
    for wrapper in doc.select('.mf-form-wrapper[data-form-id="16091"]'):
        wrapper["data-stop-vertical-effect"] = "true"
    for tag in doc.select("link"):
        rel = tag.get("rel", [])
        if rel in (["shortlink"], ["https://api.w.org/"], ["EditURI"]):
            tag.decompose()
        elif tag.get("type") in {"application/json", "text/xml+oembed"} and "alternate" in rel:
            tag.decompose()
    for tag in doc.select("script[type=speculationrules]"):
        tag.decompose()
    for tag in doc.find_all(True):
        for attr in SAFE_ATTRS.intersection(tag.attrs):
            value = tag[attr]
            if not isinstance(value, str) or value.startswith("data:"):
                continue
            if attr in {"srcset", "imagesrcset"}:
                entries = []
                for variant in value.split(","):
                    value_and_size = variant.strip().split(maxsplit=1)
                    if value_and_size:
                        entries.append(" ".join([public_ref(base, value_and_size[0]), *value_and_size[1:]]))
                tag[attr] = ", ".join(entries)
            elif attr != "content" or value.startswith(("https://", "http://")):
                tag[attr] = public_ref(base, value, link=tag.name in {"a", "link"})
        for attr, value in list(tag.attrs.items()):
            if attr == "data-e-action-hash":
                tag[attr] = localize_action(base, value)
            elif isinstance(value, str) and attr.startswith("data-") and attr not in SAFE_ATTRS:
                tag[attr] = inline_urls(value)
        if tag.name == "a" and tag.get("href", "").startswith("#elementor-action"):
            tag["href"] = localize_action(base, tag["href"])
        if tag.has_attr("style"):
            tag["style"] = inline_urls(tag["style"])
        if tag.name in {"script", "style"} and tag.string:
            tag.string.replace_with(inline_urls(str(tag.string)))


def write_fragment(folder, content):
    filename = hashlib.sha256(content.encode()).hexdigest()[:20] + ".html"
    dest = CONTENT / folder / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
    return f"{folder}/{filename}"


def write_page(path, group, content):
    slug = path.strip("/").replace("/", "--") or "inicio"
    slug = re.sub(r"[^a-zA-Z0-9_.%-]", "-", slug)
    if len(slug) > 105:
        digest = hashlib.sha256(path.encode()).hexdigest()[:12]
        slug = f"{slug[:92]}-{digest}"
    relative = f"pages/{group}/{slug}.html"
    target = CONTENT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return relative


def body_attrs(body):
    return " ".join(
        f'{name}="{html.escape(" ".join(value) if isinstance(value, list) else str(value), quote=True)}"'
        for name, value in body.attrs.items()
    )


def release_page(doc, path, title, group, source):
    body = doc.body
    header = body.find("header", recursive=False)
    footer = body.find("footer", recursive=False)
    top, main, bottom = [], [], []
    bucket = top if header else main
    for node in body.children:
        if node is header:
            bucket = main
        elif node is footer:
            bucket = bottom
        else:
            bucket.append(str(node))
    head = doc.head.decode_contents()
    head = re.sub(r"<title>.*?</title>", "", head, count=1, flags=re.S | re.I)
    primary = doc.select_one(PRIMARY)
    if primary:
        text = primary.get_text(" ", strip=True)
    else:
        text = BeautifulSoup("".join(main), "html.parser").get_text(" ", strip=True)
    if path is None:
        path = source
    meta_image = doc.select_one('meta[property="og:image"]')
    cover = meta_image.get("content") if meta_image else None
    if not cover and primary:
        image = primary.select_one("img.wp-post-image, img.attachment-large, img")
        cover = image.get("src") if image else None
    return {
        "title": title, "path": path, "group": group, "source": source,
        "lang": doc.html.get("lang", "pt-BR"), "body_attrs": body_attrs(body),
        "head": write_fragment("components/head", head),
        "top": write_fragment("components/before-header", "".join(top)),
        "header": write_fragment("components/header", str(header) if header else ""),
        "main": write_page(path, group, "".join(main)),
        "footer": write_fragment("components/footer", str(footer) if footer else ""),
        "bottom": write_fragment("components/scripts", "".join(bottom)),
        "cover": cover, "copy": text,
    }


def template(name, original):
    src = url_file(original, "templates")
    doc = BeautifulSoup(src.read_bytes(), "html.parser", from_encoding="utf-8")
    localize(doc, original)
    title = doc.title.get_text(" ", strip=True)
    if name == "search":
        doc.select_one("main .page-header h1 span").string = "{{search_term}}"
        doc.select_one("main .page-content").clear()
        doc.select_one("main .page-content").append("{{search_results}}")
        pagination = doc.select_one("main .pagination")
        if pagination:
            pagination.replace_with("{{search_pagination}}")
        for field in doc.select('input[name="s"]'):
            if field.get("value"):
                field["value"] = "{{search_term}}"
        title = title.replace("Pirilampos”", "{{search_term}}”", 1)
    return release_page(doc, None, title, "template", name)


def search_metadata():
    metadata = {}
    for kind in ("posts", "pages"):
        file = AUDIT / f"search-{kind}.json"
        if not file.is_file():
            continue
        for item in json.loads(file.read_text(encoding="utf-8")):
            media = item.get("_embedded", {}).get("wp:featuredmedia", [{}])[0]
            media_url = media.get("source_url")
            excerpt = BeautifulSoup(item["excerpt"]["rendered"], "html.parser").get_text(" ", strip=True)
            metadata[route(item["link"])] = {
                "date": item["date"],
                "excerpt": excerpt,
                "cover": public_ref(item["link"], media_url) if media_url else None,
            }
    return metadata


def public_files():
    published = {}
    missing = {}
    dest_by_path = {}
    for url, row in asset_records().items():
        path = route(url).split("?")[0]
        original = url_file(url, row["folder"])
        if row["status"] != 200 or "text/html" in row["type"]:
            if path not in published and row["folder"] != "alternates":
                missing[path] = row["status"]
            continue
        decoded = unquote(path).lstrip("/")
        parts = Path(decoded).parts
        if any(part in (".", "..") or INVALID_FILENAME.search(part) or part.endswith((".", " ")) for part in parts):
            decoded = f"files/{hashlib.sha256(path.encode()).hexdigest()[:20]}-{INVALID_FILENAME.sub('_', parts[-1])}"
        target = PUBLIC / decoded
        if not target.resolve().is_relative_to(PUBLIC.resolve()):
            raise ValueError(f"Caminho inválido de recurso: {path}")
        if (previous := dest_by_path.get(decoded.casefold())) and previous != path:
            decoded = f"files/{hashlib.sha256(path.encode()).hexdigest()[:20]}-{target.name}"
            target = PUBLIC / decoded
        if path not in published:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.suffix.lower() == ".css":
                target.write_text(inline_urls(original.read_text(encoding="utf-8", errors="replace")), encoding="utf-8")
            else:
                shutil.copyfile(original, target)
            dest_by_path[decoded.casefold()] = path
            published[path] = {"file": decoded.replace("\\", "/"), "type": row["type"]}
            missing.pop(path, None)
    for missing_url, alternate_url in read("recovered-images.json").items():
        old, replacement = route(missing_url), route(alternate_url)
        if replacement in published:
            published[old] = published[replacement]
            missing.pop(old, None)
    for row in RECOVERED_EXTERNAL:
        path = row["local_path"]
        relative = path.lstrip("/")
        target = PUBLIC / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(url_file(row["url"], "external"), target)
        published[path] = {"file": relative, "type": row["type"], "source": row["url"]}
    return published, missing


def main():
    raw = read("pages.json")
    canonical = {row["final"]: row for row in raw.values() if "headings" in row}
    buckets = {url: group for group, urls in read("categories.json").items() for url in urls}
    metadata = search_metadata()
    pages, aliases, search = {}, {}, []
    for url, row in sorted(canonical.items()):
        row = raw.get(url, row)
        doc = BeautifulSoup(url_file(row["url"], "pages").read_bytes(), "html.parser", from_encoding="utf-8")
        localize(doc, url)
        path = route(url)
        group = buckets.get(url, "linked")
        model = release_page(doc, path, row["title"], group, row["url"])
        raw_copy = model.pop("copy")
        if group in {"posts-post", "posts-page"}:
            label = model["title"].split(" – .: Instituto Pirilampos")[0]
            search.append({
                "path": path, "title": label if path != "/" else "Página Inicial",
                "text": raw_copy, "excerpt": " ".join(raw_copy.split()[:55]), "cover": None,
                **metadata.get(path, {}),
            })
        pages[path] = model
    for url, row in raw.items():
        if url != row["final"] and row["final"] in canonical:
            aliases[route(url)] = route(row["final"])
    assets, unavailable = public_files()
    templates = {
        "search": template("search", ORIGIN + "/?s=Pirilampos"),
        "not_found": template("not_found", ORIGIN + "/sitemap_index.xml"),
    }
    for model in templates.values():
        model.pop("copy")
    manifests = {
        "routes.json": {"pages": pages, "aliases": aliases, "templates": templates},
        "assets.json": {"published": assets, "unavailable": unavailable},
        "search.json": search,
    }
    for name, data in manifests.items():
        (CONTENT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(pages)} páginas, {len(aliases)} aliases, {len(assets)} arquivos, {len(unavailable)} recursos indisponíveis")


if __name__ == "__main__":
    main()
