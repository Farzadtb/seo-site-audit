"""Serve the demo website on this computer only."""

import threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from build_demo import ROOT, build


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/old-shop.html":
            self.send_response(301)
            self.send_header("Location", "/shop.html")
            self.end_headers()
        else:
            super().do_GET()

    def log_message(self, *args):
        pass


@contextmanager
def demo_site(port: int = 0, root=ROOT):
    """Start the site and give its address. Port 0 picks a free port."""
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=root))
    base = f"http://127.0.0.1:{server.server_port}"
    build(base, root)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
