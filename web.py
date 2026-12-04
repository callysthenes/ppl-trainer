#!/usr/bin/env python3
"""Launch the web version of the PPL Trainer.

Serves the repository folder on localhost (needed so the browser can load
the question banks, including your private ones) and opens the app.

Usage:  python3 web.py [port]     (default port 8615, --no-open to skip browser)
"""

import http.server
import os
import sys
import threading
import webbrowser
from socketserver import ThreadingTCPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8615


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    ThreadingTCPServer.allow_reuse_address = True
    with ThreadingTCPServer(("127.0.0.1", PORT), Handler) as httpd:
        url = f"http://127.0.0.1:{PORT}/web/index.html"
        print(f"🎓 PPL Trainer (web) running at {url}")
        print("   Works fully offline. Ctrl-C to stop.")
        if "--no-open" not in sys.argv:
            threading.Timer(0.6, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nClosed.")


if __name__ == "__main__":
    main()
