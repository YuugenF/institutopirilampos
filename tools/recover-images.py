"""Look for published alternates of missing WordPress image sizes."""
import concurrent.futures
import json
import re
from urllib.parse import urlsplit

from audit import AUDIT, fetch

SIZE = re.compile(r"-\d+x\d+(?=\.(?:jpe?g|png|gif|webp|avif)$)", re.I)


def missing_images():
    rows = {}
    for name in ("assets.json", "extra-assets.json"):
        file = AUDIT / name
        if file.exists():
            data = json.loads(file.read_text(encoding="utf-8"))
            rows.update(data if isinstance(data, dict) else {row["url"]: row for row in data})
    return {url: SIZE.sub("", url) for url, row in rows.items()
            if row["status"] == 404 and SIZE.search(urlsplit(url).path)}, rows


if __name__ == "__main__":
    candidates, assets = missing_images()
    targets = set(candidates.values()) - assets.keys()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        alternates = list(pool.map(lambda url: fetch(url, "alternates"), sorted(targets)))
    assets.update({row["url"]: row for row in alternates})
    recovered = {missing: original for missing, original in candidates.items()
                 if assets[original]["status"] == 200 and assets[original]["type"].startswith("image/")}
    (AUDIT / "alternates.json").write_text(json.dumps(alternates, indent=2), encoding="utf-8")
    (AUDIT / "recovered-images.json").write_text(json.dumps(recovered, indent=2), encoding="utf-8")
    print(f"{len(recovered)} imagens recuperadas de {len(candidates)} variantes indisponíveis", flush=True)
