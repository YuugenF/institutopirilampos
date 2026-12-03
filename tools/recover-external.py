"""Recover two credited photos from the publisher's current public URLs."""
import json
from urllib.parse import urljoin

from audit import AUDIT, BeautifulSoup, fetch, srcset_urls, url_file

ARTICLE = "https://www.unicef.org/brazil/historias/vale-a-pena-lutar-pelo-que-queremos"
images = {
    "flipper-nunez_cmaps_josiele-oliveira.jpg": "7Hbjq7Ar",
    "flipper-nunez_cmaps_marco-prates2.jpg": "lWkO6Ubq",
}
result = fetch(ARTICLE, "external")
if result["status"] != 200:
    raise SystemExit(f"Publicação UNICEF indisponível: {result['status']}")
doc = BeautifulSoup(url_file(ARTICLE, "external").read_bytes(), "html.parser")
recovered = []
for filename, token in images.items():
    candidates = {source for tag in doc.select("img[src], [srcset]")
                  for source in [tag.get("src", ""), *srcset_urls(tag.get("srcset", ""))]}
    for source in sorted(url for url in candidates if f"{filename}.webp" in url and "/media_large_image/" in url):
        photo = fetch(urljoin(ARTICLE, source), "external")
        if photo["status"] == 200 and photo["type"].startswith("image/"):
            recovered.append({
                **photo,
                "original": f"https://www.unicef.org/brazil/sites/unicef.org.brazil/files/styles/media_large_image/public/{filename}?itok={token}",
                "local_path": f"/external/unicef/{filename}.webp",
                "article": ARTICLE,
            })
            break
(AUDIT / "recovered-external.json").write_text(json.dumps(recovered, indent=2), encoding="utf-8")
print(f"{len(recovered)} fotografias originais recuperadas no UNICEF")
