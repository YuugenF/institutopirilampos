"""Run the Instituto Pirilampos reconstruction on loopback."""
import argparse
import json
import mimetypes
import re
import shutil
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from src.render import Search, manifest, render

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
ROUTES = manifest("routes.json")
ASSETS = manifest("assets.json")
SEARCH = Search(manifest("search.json"))
LOCAL_FILES = {
    "/local/responsivo.css": {"file": "local/responsivo.css", "type": "text/css"},
}
SEARCH_PATH = re.compile(r"^/(?:page/([1-9][0-9]{0,5})/)?$")
CSP = "; ".join((
    "default-src 'self' data: blob:",
    "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://www.youtube.com https://s.ytimg.com https://player.vimeo.com",
    "worker-src 'self' blob:",
    "style-src 'self' 'unsafe-inline' https:",
    "img-src 'self' data: blob: https:",
    "font-src 'self' data: https:",
    "media-src 'self' blob: https:",
    "frame-src 'self' https:",
    "connect-src 'self'",
    "form-action 'self'",
    "base-uri 'self'",
    "object-src 'none'",
))


def encoded_path(path):
    return quote(unquote(path), safe="/%:@!$&'()*+,;=-._~")


class Website(BaseHTTPRequestHandler):
    def do_GET(self):
        self.dispatch()

    def do_HEAD(self):
        self.dispatch()

    def do_POST(self):
        path = urlsplit(self.path).path
        if path == "/wp-json/metform/v1/forms/views/16091":
            self.respond(204, "text/plain; charset=utf-8", b"")
            return
        if path == "/wp-json/metform/v1/entries/insert/16091":
            response = {
                "status": False,
                "error": ["O envio de candidaturas está indisponível nesta versão local."],
                "data": {},
            }
            self.respond(503, "application/json; charset=utf-8", json.dumps(response).encode())
            return
        self.respond(503, "text/plain; charset=utf-8", "Envio indisponível na versão local.".encode())

    def respond(self, status, content_type, body, extra=()):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        for key, value in extra:
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def page(self, content, status=200):
        headers = (("Content-Security-Policy", CSP), ("Referrer-Policy", "strict-origin-when-cross-origin"))
        self.respond(status, "text/html; charset=utf-8", content.encode(), headers)

    def fixed_file(self, asset):
        relative = asset["file"]
        target = (PUBLIC / relative).resolve()
        if not target.is_relative_to(PUBLIC.resolve()) or not target.is_file():
            self.respond(404, "text/plain; charset=utf-8", b"Arquivo indisponivel.")
            return
        self.send_response(200)
        content_type = asset["type"] or mimetypes.guess_type(relative)[0] or "application/octet-stream"
        if target.suffix == ".js":
            content_type = "text/javascript"
        elif target.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(target.stat().st_size))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "public, max-age=1800")
        self.end_headers()
        if self.command != "HEAD":
            with target.open("rb") as handle:
                shutil.copyfileobj(handle, self.wfile)

    def dispatch(self):
        url = urlsplit(self.path)
        path = encoded_path(url.path)
        try:
            query = parse_qs(url.query, keep_blank_values=True, max_num_fields=100)
        except ValueError:
            self.respond(400, "text/plain; charset=utf-8", "Consulta inválida.".encode())
            return
        full = path + ("?" + url.query if url.query else "")
        if alias := ROUTES["aliases"].get(full):
            self.respond(301, "text/plain; charset=utf-8", b"", (("Location", alias),))
            return
        if match := SEARCH_PATH.fullmatch(path):
            if "s" in query:
                content = SEARCH.render(ROUTES["templates"]["search"], query["s"][0][:300], int(match[1] or 1))
                self.page(content)
                return
        if route := ROUTES["pages"].get(path):
            self.page(render(route))
            return
        if asset := LOCAL_FILES.get(path) or ASSETS["published"].get(path):
            self.fixed_file(asset)
            return
        if path + "/" in ROUTES["pages"]:
            self.respond(301, "text/plain; charset=utf-8", b"", (("Location", path + "/"),))
            return
        if path in ASSETS["unavailable"] or path.startswith(("/wp-content/", "/wp-includes/", "/wp-json/", "/wp-admin/")):
            self.respond(404, "text/plain; charset=utf-8", b"Arquivo indisponivel.")
            return
        self.page(render(ROUTES["templates"]["not_found"]), 404)

    def log_message(self, format, *args):
        if len(args) > 1 and str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)


class LocalServer(ThreadingHTTPServer):
    request_queue_size = 64

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    arguments = parser.parse_args()
    with LocalServer(("127.0.0.1", arguments.port), Website) as server:
        print(f"Instância local em http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
