#!/usr/bin/env python3
"""AI対局を手元で遊ぶためのサーバー。`python3 serve.py` を実行し、表示された URL を開く。
エンジン(WASM)がスレッドを使うので、COOP/COEP ヘッダーが要る(index.html を直接開くと AI 対局は使えない)。"""
import functools, http.server, sys, webbrowser
from pathlib import Path


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *args):
        pass


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=Path(__file__).parent / "web"))
url = f"http://127.0.0.1:{port}/"
print(url, "(終了は Ctrl+C)")
if "--no-open" not in sys.argv:
    webbrowser.open(url)
server.serve_forever()
