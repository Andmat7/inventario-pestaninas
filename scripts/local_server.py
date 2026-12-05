"""Local server: the web pages, /api (same handlers as the Lambda), /photos and /s3 (uploads relayed to moto)

Usage: python scripts/local_server.py   →   http://localhost:8000   (prod copy if downloaded; --seed for test data)
"""
import argparse
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

from local_environment import TEST_PINS, LocalEnvironment  # noqa: E402
from production_snapshot import ProductionSnapshot  # noqa: E402


class LocalRequestHandler(SimpleHTTPRequestHandler):
    """Static files from the project folder, plus the three routes AWS would serve through CloudFront"""

    environment: LocalEnvironment
    services = None
    serving_page_file = False

    def do_GET(self):
        self.serving_page_file = False
        self._route() or self._send_page_file()

    def do_POST(self):
        self._route() or self.send_error(404)

    def do_DELETE(self):
        self._route() or self.send_error(404)

    def log_message(self, format, *args):
        pass

    # no-cache: the browser asks every time (a cheap 304 when nothing changed), so a change shows with a normal reload
    def _send_page_file(self) -> None:
        self.serving_page_file = True
        super().do_GET()

    def end_headers(self):
        if self.serving_page_file:
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def _route(self) -> bool:
        path = urlsplit(self.path).path
        if path == "/":
            return self._redirect("/entrar.html")
        if path.startswith("/api/"):
            return self._send_api()
        if path.startswith("/photos/") and self.command == "GET":
            return self._send_photo(path.removeprefix("/photos/"))
        if path.startswith("/s3/") and self.command == "POST":
            return self._relay_upload(path.removeprefix("/s3"))
        return False

    def _send_api(self) -> bool:
        from app import handle
        from errors import ApiError
        from handlers.http import Request, json_response

        parts = urlsplit(self.path)
        event = {"requestContext": {"http": {"method": self.command}}, "rawPath": parts.path,
                 "queryStringParameters": dict(parse_qsl(parts.query)), "headers": dict(self.headers), "body": self._read_body().decode()}
        try:
            response = handle(Request.from_event(event), self.services)
        except ApiError as error:
            response = json_response(error.status, error.to_json())
        except Exception as error:  # Lambda would answer 500 too; locally the reason is shown to speed up fixing it
            response = json_response(500, {"error": "server_error", "message": f"Error interno: {error!r}"})
        return self._send(response["statusCode"], response["headers"], response["body"].encode())

    def _send_photo(self, photo_key: str) -> bool:
        from errors import UploadNotFound

        try:
            content, content_type = self.services.photo_bucket.read_photo(photo_key)
        except UploadNotFound:
            return self._send(404, {"content-type": "text/plain"}, b"not found")
        return self._send(200, {"content-type": content_type, "cache-control": "max-age=3600"}, content)

    def _relay_upload(self, bucket_path: str) -> bool:
        import requests

        reply = requests.post(self.environment.moto_url + bucket_path, data=self._read_body(),
                              headers={"Content-Type": self.headers["Content-Type"]}, timeout=30)
        return self._send(reply.status_code, {"content-type": reply.headers.get("content-type", "text/plain")}, reply.content)

    def _read_body(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def _redirect(self, location: str) -> bool:
        self.send_response(302)
        self.send_header("Location", location)
        self.end_headers()
        return True

    def _send(self, status: int, headers: dict, body: bytes) -> bool:
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        return True


class BusyHttpServer(ThreadingHTTPServer):
    # The default queue holds 5 waiting connections and Windows refuses the rest, so phones opening at once lost their scripts
    request_queue_size = 128


class LocalServer:
    def __init__(self, environment: LocalEnvironment, web_port: int = 8000):
        self.environment = environment
        self.web_port = web_port
        self.http_server = None

    def start(self) -> "LocalServer":
        handler_class = type("BoundHandler", (LocalRequestHandler,), {"environment": self.environment, "services": self.environment.services()})
        self.http_server = BusyHttpServer(("127.0.0.1", self.web_port), partial(handler_class, directory=str(ROOT)))
        threading.Thread(target=self.http_server.serve_forever, daemon=True).start()
        return self

    def stop(self) -> None:
        if self.http_server:
            self.http_server.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor local con DynamoDB y S3 falsos")
    parser.add_argument("--seed", action="store_true", help="usar el catálogo de prueba aunque exista la copia de producción")
    use_seed = parser.parse_args().seed
    environment = LocalEnvironment().start()
    if not use_seed and ProductionSnapshot().exists():
        print(f"Datos de la copia de producción: {environment.load_production_snapshot()}")
    server = LocalServer(environment).start()
    print(f"Servidor local en {environment.web_url}  (Ctrl+C para salir)")
    print("PINs de prueba: " + ", ".join(f"{store} {pin}" for store, pin in TEST_PINS.items()) + " (San Mateo vencido)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        server.stop()
        environment.stop()


if __name__ == "__main__":
    main()
