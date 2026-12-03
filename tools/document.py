"""Produce the human-readable audit from the capture inventory."""
import json
import sys
from collections import Counter, defaultdict
from urllib.parse import unquote, urlsplit

from audit import AUDIT, DOCS, ORIGIN, css_refs, absolute, url_file

GROUPS = {
    "posts-page": "Páginas institucionais",
    "posts-post": "Notícias e publicações",
    "posts-galeria-de-fotos": "Galerias individuais",
    "posts-projetos-sociais": "Projetos sociais",
    "posts-eixos-estrategicos": "Eixos de atuação",
    "posts-parceiros": "Parceiros",
    "posts-editais": "Editais",
    "posts-depoimentos": "Depoimentos",
    "posts-slides-mt": "Itens de carrossel",
    "posts-metform-form": "Rota pública do MetForm",
    "taxonomies-category": "Arquivos de categoria",
    "taxonomies-post_tag": "Arquivos de tag",
    "users": "Arquivos de autor",
    "linked": "Rotas adicionais encontradas nos links",
}

ASSET_MANIFESTS = [
    ("assets.json", "assets"),
    ("runtime.json", "runtime"),
    ("extra-assets.json", "extra"),
    ("alternates.json", "alternates"),
]


def read(name):
    return json.loads((AUDIT / name).read_text(encoding="utf-8"))


def asset_records():
    records = {}
    for manifest, folder in ASSET_MANIFESTS:
        if (AUDIT / manifest).exists():
            data = read(manifest)
            for row in data.values() if isinstance(data, dict) else data:
                if row["url"] not in records or records[row["url"]]["status"] != 200:
                    records[row["url"]] = {**row, "folder": folder}
    return records


def cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ").replace("<", "&lt;")


def path(url):
    return url.removeprefix(ORIGIN) or "/"


def link(url, label=None):
    return f"[`{cell(label or unquote(path(url)))}`]({url.replace(' ', '%20').replace('(', '%28').replace(')', '%29')})"


def inventory(pages, assets, groups):
    out = ["# Auditoria do Instituto Pirilampos", "",
           "Captura pública iniciada em 2 de dezembro de 2026. "
           "O mapa combina o sitemap oficial, seus índices e os links de páginas, cabeçalhos, rodapés e arquivos.",
           "", f"- Origem {link(ORIGIN + '/')}", f"- Índice {link(ORIGIN + '/wp-sitemap.xml')}",
           f"- **{len(pages)}** endereços consultados.",
           f"- **{len({row['final'] for row in pages.values() if 'headings' in row})}** páginas distintas com resposta HTML 200.",
           f"- **{len(assets)}** URLs de recursos consultadas.", "",
           "## Navegação", ""]
    home = pages[ORIGIN + "/"]
    if home.get("menus"):
        out.extend(f"- {cell(label)} → {link(url) if url and url.startswith(ORIGIN) else cell(url or '—')}"
                   for label, url in home["menus"][0])
    out += ["", "O menu principal é duplicado pelo Elementor para desktop e telas menores. "
            "O cabeçalho inclui busca e redes sociais. O rodapé oferece atalhos, informações de contato e retorno ao topo.",
            "", "## Identidade visual e comportamento", "",
            "A [análise visual e funcional](observacoes.md) registra estilos, componentes, dependências e limitações observadas.",
            "O kit global usa DM Sans e Merriweather. Seus tokens incluem carvão `#313131`, amarelo `#F3B42C`, "
            "cinza de leitura `#6F6F6`, vermelho `#E33C34`, azul `#4892DA` e branco `#FFFFFF`. "
            "Os modelos internos combinam fotografia de capa, retomada de navegação e corpo editorial. "
            "O menu recolhe em telas menores, e fontes, espaçamentos e imagens respondem aos breakpoints dos estilos capturados.",
            "", "O [inventário de recursos](assets-inventory.md) registra as mídias por arquivo, com exemplos das páginas que as utilizam.",
            "", "## Páginas, conteúdos e seções", "",
            "As tabelas registram títulos e cabeçalhos na ordem da origem. Arquivos e artigos sem cabeçalhos "
            "adicionais aparecem com o título da página. O corpo integral de cada rota acessível acompanha o projeto local.", ""]
    for group, urls in groups.items():
        if not urls:
            continue
        out += [f"### {GROUPS.get(group, group)} ({len(urls)})", "",
                "| Página | Seções em ordem | Diagnóstico |", "| --- | --- | --- |"]
        for url in urls:
            row = pages.get(url, {})
            title = row.get("title", "").split(" – .: Instituto Pirilampos")[0]
            if url == ORIGIN + "/":
                title = "Página Inicial"
            headings = " · ".join(cell(x) for x in dict.fromkeys(row.get("headings", [])) if x)
            status = str(row.get("status", "—"))
            if row.get("final") and row["final"] != url:
                status += f" → {link(row['final'])}"
            if row.get("error"):
                status += f" {cell(row['error'])}"
            if row.get("status") == 200 and "headings" not in row:
                status += f" ({cell(row.get('type', ''))})"
            out += [f"| {link(url)}<br>{cell(title)} | {headings or '—'} | {status} |"]
        out.append("")
    widgets = Counter()
    for row in pages.values():
        widgets.update(row.get("widgets", {}))
    out += ["## Componentes na origem", "",
            "| Widget | Ocorrências em HTML |", "| --- | ---: |"]
    out += [f"| `{cell(name)}` | {count} |" for name, count in sorted(widgets.items())]
    out += ["", "## Integrações externas", ""]
    external = defaultdict(set)
    for row in pages.values():
        for attr, url in row.get("external", []):
            if urlsplit(url).hostname not in {"www.w3.org", "gmpg.org", "api.w.org", "schema.org"}:
                external[(urlsplit(url).hostname, attr)].add(url)
    out += ["| Serviço | Referência em HTML | Destinos distintos |", "| --- | --- | ---: |"]
    out += [f"| {cell(host)} | `{attr}` | {len(urls)} |"
            for (host, attr), urls in sorted(external.items())]
    out += ["", "## Páginas indisponíveis", ""]
    failures = [row for row in pages.values() if row["status"] != 200]
    out += [f"- {link(row['url'])} — HTTP {row['status'] or 'indisponível'}" for row in failures] or ["Nenhuma resposta com erro nesta captura."]
    return "\n".join(out) + "\n"


def media_inventory(pages, assets):
    usage = defaultdict(set)
    css_use = defaultdict(set)
    for url, row in pages.items():
        for asset in row.get("assets", []):
            usage[asset].add(url)
    for url, row in assets.items():
        if row["status"] == 200 and urlsplit(url).path.endswith(".css"):
            css = url_file(url, row.get("folder", "assets")).read_text(encoding="utf-8", errors="replace")
            for value in css_refs(css):
                absolute_url = absolute(row["final"], value)
                if absolute_url in assets:
                    css_use[absolute_url].add(url)
    destinations = defaultdict(list)
    for url, row in sorted(assets.items()):
        mime = row["type"].split(";")[0]
        if mime.startswith("image/"):
            group = "Imagens, logotipos e ícones externos ao HTML"
        elif mime.startswith(("audio/", "video/")):
            group = "Vídeos e áudios"
        elif "font" in mime or urlsplit(url).path.endswith((".woff", ".woff2", ".ttf", ".eot", ".svgz")):
            group = "Fontes e conjuntos de ícones"
        elif urlsplit(url).path.endswith((".css", ".js")):
            group = "Estilos e scripts públicos"
        else:
            group = "Documentos e outros recursos"
        destinations[group].append((url, row, mime))
    out = ["# Inventário de recursos do Instituto Pirilampos", "",
           "As URLs preservam o nome publicado. Variantes responsivas de uma mesma foto aparecem com seus nomes próprios. "
           "O destino local usa o mesmo caminho sem o domínio e mantém a estrutura de diretórios da origem. "
           "Ícones e ilustrações SVG incorporados diretamente ao HTML ficam no componente em que aparecem.",
           "", "Cada linha lista a quantidade de páginas com referência direta e até quatro exemplos. "
           "Recursos descobertos a partir de estilos aparecem com seus arquivos CSS de referência.", ""]
    for category, rows in sorted(destinations.items()):
        out += [f"## {category} ({len(rows)})", "",
                "| Arquivo | HTTP | Bytes | Onde é utilizado |", "| --- | ---: | ---: | --- |"]
        for url, row, mime in rows:
            uses = sorted(usage[url])
            styles = sorted(css_use[url])
            sample = ", ".join(link(ref) for ref in uses[:4])
            if len(uses) > 4:
                sample += f" (+{len(uses) - 4})"
            if styles:
                sample += (" · " if sample else "") + "CSS " + ", ".join(link(ref) for ref in styles)
            if not sample:
                sample = "Dependência observada no navegador"
            out += [f"| {link(url, unquote(urlsplit(url).path.rsplit('/', 1)[-1]))} | {row['status']} | {row['bytes']:,} | {sample} |"]
        out.append("")
    if (AUDIT / "recovered-external.json").exists():
        out += ["## Fotografias recuperadas na publicação do UNICEF", "",
                "Os URLs de imagem usados pelo Instituto retornaram HTTP 404. "
                "A publicação do UNICEF mantém as mesmas fotos com endereços atualizados.",
                "", "| Fotografia | Endereço atual | Uso |", "| --- | --- | --- |"]
        for row in read("recovered-external.json"):
            filename = row["local_path"].rsplit("/", 1)[-1]
            out += [f"| {filename} | [Arquivo original publicado]({row['url']}) | "
                    f"{link(ORIGIN + '/vale-a-pena-lutar-pelo-que-queremos/')} |"]
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    pages, groups = read("pages.json"), read("categories.json")
    if "--provisional" in sys.argv:
        assets = {}
        for file in (AUDIT / "assets").glob("*.json"):
            try:
                row = json.loads(file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            assets[row["url"]] = row
    else:
        assets = asset_records()
    in_sitemap = set().union(*groups.values())
    groups["linked"] = sorted(set(pages) - in_sitemap)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "site-audit.md").write_text(inventory(pages, assets, groups), encoding="utf-8")
    (DOCS / "assets-inventory.md").write_text(media_inventory(pages, assets), encoding="utf-8")
