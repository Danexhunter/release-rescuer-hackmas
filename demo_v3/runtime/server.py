"""Public static demo + bounded read-only, zero-network fixture decision API."""
import argparse
import json
import re
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from engine import SCENARIOS, evaluate, verify_engine
from proofs import historical, proof, read_regular

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8", 262_144),
    "/index.html": ("index.html", "text/html; charset=utf-8", 262_144),
    "/demo-v3.html": ("demo-v3.html", "text/html; charset=utf-8", 262_144),
    "/preview-v2.html": ("preview-v2.html", "text/html; charset=utf-8", 262_144),
    "/blocked.html": ("blocked.html", "text/html; charset=utf-8", 131_072),
    "/ready.html": ("ready.html", "text/html; charset=utf-8", 131_072),
    "/blocked.json": ("blocked.json", "application/json; charset=utf-8", 32_768),
    "/ready.json": ("ready.json", "application/json; charset=utf-8", 32_768),
    "/similar.json": ("similar.json", "application/json; charset=utf-8", 32_768),
    "/source.zip": ("source.zip", "application/zip", 2_097_152),
    "/social.png": ("social.png", "image/png", 1_048_576),
    "/social-v3.png": ("social-v3.png", "image/png", 1_048_576),
    "/icon.svg": ("icon.svg", "image/svg+xml", 32_768),
}
CACHE_BUST = re.compile(r"v=[A-Za-z0-9_.-]{1,32}")
SCENARIO_QUERY = re.compile(r"scenario=(" + "|".join(SCENARIOS) + r")")
REFRESH_RECEIPT = Path(__file__).resolve().parent / "refresh_receipt.json"

class DemoServer(HTTPServer):
    """Single-threaded server; cheap fixed operations and no unbounded worker pool."""
    request_queue_size = 16
    allow_reuse_address = True
    def __init__(self, address, root):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir(): raise ValueError("Static root must be a directory")
        verify_engine()
        # Preflight prevents deployment with missing/corrupt evidence or index.
        historical(self.root)
        read_regular(self.root / "index.html", 262_144)
        super().__init__(address, DemoHandler)
    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(3.0)
        return sock, address

class DemoHandler(BaseHTTPRequestHandler):
    server_version = "ReleaseRescuer"
    sys_version = ""
    protocol_version = "HTTP/1.0"
    def log_message(self, *args):
        # Do not retain public visitor IPs, URLs or query strings.
        return
    def parse_request(self):
        if len(self.raw_requestline) > 2048:
            self.requestline = ""; self.request_version = "HTTP/1.0"; self.command = None
            self.error(414, "Request URI too long")
            return False
        if not super().parse_request(): return False
        # Reject HTTP/0.9 and ambiguous slash aliases before routing. Python's
        # base handler normalizes initial //, so inspect the original token.
        raw_fields = self.requestline.split()
        if len(raw_fields) != 3 or self.request_version == "HTTP/0.9":
            self.request_version = "HTTP/1.0"
            self.error(400, "HTTP/1.x request required")
            return False
        if not raw_fields[1].startswith("/") or raw_fields[1].startswith("//"):
            self.error(400, "Ambiguous request path")
            return False
        if len(str(self.headers)) > 8192:
            self.error(431, "Request headers too large")
            return False
        return True
    def handle_expect_100(self):
        self.error(417, "Request body not supported")
        return False
    def respond(self, code, typ, body, *, cache="no-store, max-age=0", head=False):
        self.close_connection = True
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("Connection", "close")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; "
                         "script-src 'unsafe-inline'; connect-src 'self'; font-src 'self'; "
                         "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        if cache.startswith("no-store"):
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
        self.end_headers()
        if not head: self.wfile.write(body)
    def json(self, code, value, head=False):
        self.respond(code, "application/json; charset=utf-8",
                     json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode(),
                     head=head)
    def error(self, code, message):
        self.json(code, {"error": message}, head=self.command=="HEAD")
    def send_error(self, code, message=None, explain=None):
        # Base handler may see malformed/unusual requests; no echoed user input.
        self.error(code, "Malformed or unsupported request")
    def do_GET(self): self.dispatch(False)
    def do_HEAD(self): self.dispatch(True)
    def dispatch(self, head):
        if self.headers.get("Transfer-Encoding") or any(
            v != "0" for v in self.headers.get_all("Content-Length", [])):
            return self.error(400, "Request body not supported")
        path, sep, query = self.path.partition("?")
        if path == "/api/run":
            if head: return self.error(405, "GET required")
            match = SCENARIO_QUERY.fullmatch(query) if sep else None
            if not match: return self.error(400, "Choose one supported scenario")
            try:
                verify_engine()
                return self.json(200, evaluate(match.group(1)))
            except Exception:
                return self.error(503, "Evaluation unavailable")
        if path == "/api/proof":
            if head: return self.error(405, "GET required")
            if sep: return self.error(400, "Unexpected query")
            try: return self.json(200, proof(self.server.root, REFRESH_RECEIPT))
            except Exception: return self.error(503, "Historical proof unavailable")
        if path not in STATIC: return self.error(404, "Not found")
        if sep and not CACHE_BUST.fullmatch(query):
            return self.error(400, "Unexpected query")
        file, typ, cap = STATIC[path]
        try: body = read_regular(self.server.root / file, cap)
        except (OSError, ValueError): return self.error(404, "Not found")
        # Never honor If-Modified-Since/ETag on HTML; serve fresh bytes.
        cache = "public, max-age=300" if file in ("social.png","social-v3.png","icon.svg") else "no-store, max-age=0"
        self.respond(200, typ, body, cache=cache, head=head)
    def unsupported(self): self.error(405, "Method not allowed")
    do_POST = do_PUT = do_DELETE = do_PATCH = do_OPTIONS = do_CONNECT = do_TRACE = unsupported

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8080, type=int)
    args=parser.parse_args()
    with DemoServer((args.host,args.port),args.root) as app:
        print("Release Rescuer ready; public evaluations have no external connector calls",flush=True)
        try: app.serve_forever()
        except KeyboardInterrupt: pass

if __name__ == "__main__": main()
