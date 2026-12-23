"""Local HTTPS sandbox. Run python demo.py --test for both SDKs."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parent
BOOK = "/api/plugins/external-site/reservations"
ORDER = "/api/public/order"


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/swagger":
            return self.send(200, (ROOT/"docs/swagger.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/":
            return self.send(200, (ROOT/"docs/index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/openapi.json":
            return self.send(200, (ROOT/"docs/openapi.json").read_bytes())
        if url.path == "/api/public/menu/demo" and not self.headers.get("X-API-Key"):
            return self.send(200, {"items": [{"product_id": "rice", "name": "Rice bowl"}]})
        if url.path == BOOK + "/availability":
            if self.headers.get("X-API-Key") != "sandbox":
                return self.send(401, {"error": "Use sandbox"})
            if not {"date", "guests"} <= parse_qs(url.query).keys():
                return self.send(400, {"error": "date and guests required"})
            return self.send(200, {"slots": ["20:00"]})
        self.send(404, {"error": "Use demo"})

    def do_POST(self):
        if self.path not in (BOOK, ORDER):
            return self.send(404, {})
        booking = self.path == BOOK
        if self.headers.get("X-API-Key") != ("sandbox" if booking else None):
            return self.send(401, {})
        token = self.headers.get("Idempotency-Key" if booking else "X-Idempotency-Key")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
        except ValueError:
            return self.send(400, {})
        fields = {"date", "time", "guests"} if booking else {"restaurant_id", "items"}
        if (not token or not isinstance(data, dict) or not fields <= data.keys()
                or (booking and data.get("policy_accepted") is not True)):
            return self.send(422, {"error": "Check body and operation ID"})
        key = (self.path, token)
        if key in self.server.records:
            previous, result = self.server.records[key]
            return self.send(200, result) if previous == data else self.send(409, {"error": "ID conflict"})
        result = {"demo": True, "id": len(self.server.records)+1}
        self.server.records[key] = data, result
        self.send(201 if booking else 200, result)


def run():
    with tempfile.TemporaryDirectory() as tmp:
        cert, key = [str(Path(tmp)/name) for name in ("cert.pem", "key.pem")]
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                        "-days", "1", "-subj", "/CN=localhost", "-addext",
                        "subjectAltName=DNS:localhost", "-out", cert, "-keyout", key],
                       check=True, stderr=subprocess.PIPE)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            server.records = {}
            server.socket = context.wrap_socket(server.socket, server_side=True)
            origin = f"https://localhost:{server.server_port}"
            env = dict(os.environ, KAISO_ORIGIN=origin, KAISO_KEY="sandbox",
                       SSL_CERT_FILE=cert, NODE_EXTRA_CA_CERTS=cert, PYTHONPATH=str(ROOT))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                for command in [[sys.executable, "examples/checkout.py"], ["node", "examples/checkout.mjs"]]:
                    subprocess.run(command, cwd=ROOT, env=env, check=True, timeout=30)
                if len(server.records) != 4:
                    raise RuntimeError("Missing writes")
                from kaiso import Kaiso
                os.environ["SSL_CERT_FILE"] = cert
                api = Kaiso(origin)
                cart, expected = server.records[(ORDER, "demo-py-cart")]
                if api.order(cart, "demo-py-cart") != expected:
                    raise RuntimeError("Replay mismatch")
                try:
                    api.order(dict(cart, customer_name="Changed"), "demo-py-cart")
                except RuntimeError as err:
                    if "409" not in str(err):
                        raise
                else:
                    raise RuntimeError("Missing conflict")
                print("PASS: 8 SDK calls, replay and conflict", flush=True)
                if "--test" not in sys.argv:
                    with HTTPServer(("127.0.0.1", 0), Handler) as ui:
                        ui.records = {}
                        print(f"http://127.0.0.1:{ui.server_port}", flush=True)
                        ui.serve_forever()
            finally:
                server.shutdown()


if __name__ == "__main__":
    run()
