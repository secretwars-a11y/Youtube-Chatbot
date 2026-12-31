"""Run on your own machine: python run_local.py, then open http://127.0.0.1:8000"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from web import ApiHandler

HOST, PORT = "127.0.0.1", 8000
PUBLIC = Path(__file__).parent / "public"


class Handler(ApiHandler, SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Only the public folder is served, so .env and the source stay private
        super().__init__(*args, directory=PUBLIC, **kwargs)

    def parse_request(self):
        if not super().parse_request():
            return False
        # Reject requests addressed to any other host name (DNS rebinding)
        if self.headers.get("Host") not in (f"{HOST}:{PORT}", f"localhost:{PORT}"):
            self.send_error(403)
            return False
        return True


if __name__ == "__main__":
    print(f"Open http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        pass
