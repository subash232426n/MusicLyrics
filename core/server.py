"""The small local server that connects the window to Python. Only this computer can reach it."""
import json
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import players, state, store, syncer

PORT = 8737
WEB = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "web"
PAGES = {"/": "index.html", "/style.css": "style.css", "/app.js": "app.js", "/effects.js": "effects.js"}
KINDS = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}
window = None
last_seen = 0


class Handler(BaseHTTPRequestHandler):
    def local(self):
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def reply(self, body, kind="text/plain"):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        global last_seen
        if not self.local():
            return self.send_error(403)
        url = urlsplit(self.path)
        if url.path in PAGES:
            file = WEB / PAGES[url.path]
            self.reply(file.read_bytes(), KINDS[file.suffix] + "; charset=utf-8")
        elif url.path == "/now":
            last_seen = time.monotonic()
            with state.lock:
                d = dict(state.now, native=bool(window))
                if d["playing"]:
                    d["position"] += time.monotonic() - state.read_at
            if parse_qs(url.query).get("rev") == [str(d["rev"])]:
                d["lrc"] = None  # the window already has these lyrics
            self.reply(json.dumps(d).encode(), "application/json")
        elif url.path == "/songs":
            self.reply(json.dumps([p.name for p in store.loved()]).encode(), "application/json")
        elif url.path.startswith("/file/"):
            self.send_song(unquote(url.path[6:]))
        elif url.path == "/cover":
            self.reply(state.cover_bytes, "image/jpeg")
        else:
            self.send_error(404)

    def send_song(self, name):
        path = next((p for p in store.loved() if p.name == name), None)
        if not path:
            return self.send_error(404)
        size = path.stat().st_size
        m = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        start = int(m[1]) if m else 0
        end = min(int(m[2]), size - 1) if m and m[2] else size - 1
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", store.TYPES[path.suffix.lower()])
        self.send_header("Accept-Ranges", "bytes")
        if m:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0 and (chunk := f.read(min(65536, left))):
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except ConnectionError:
            pass

    def do_POST(self):
        # the custom header stops other websites from controlling your player
        if not self.local() or self.headers.get("X-App") != "1":
            return self.send_error(403)
        if self.path == "/local":
            was_playing = bool(state.local_song and state.local_song["playing"])
            state.local_song = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            state.local_at = time.monotonic()
            if state.local_song["playing"] and not was_playing:  # your song starts: pause the rest
                players.pause_others(state.local_song["title"])
            return self.reply(b"ok")
        if self.path == "/seek":
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            self.reply(b"ok")
            if not state.now["offline"]:
                try:
                    players.seek(max(0.0, float(d["position"])))
                except Exception as e:
                    print(e)
            return
        cmd = self.path.removeprefix("/cmd/")
        if cmd == "fullscreen" and not window:
            return self.reply(b"browser")
        self.reply(b"ok")
        if cmd == "mode":
            with state.lock:
                offline = not state.now["offline"]
                state.now.update(offline=offline, id="", playing=False)
                state.local_song = None
            if offline:  # going offline also pauses Spotify and the browser
                players.pause_others("")
        elif cmd == "sync":
            threading.Thread(target=syncer.run, daemon=True).start()
        elif cmd in ("fullscreen", "minimize", "close") and window:
            {"fullscreen": window.toggle_fullscreen, "minimize": window.minimize, "close": window.destroy}[cmd]()
            if cmd == "fullscreen":
                with state.lock:
                    state.now["full"] = not state.now["full"]
        elif cmd in ("toggle", "next", "previous") and not state.now["offline"]:
            try:
                players.control(cmd)
            except Exception as e:
                print(e)

    def log_message(self, *args):
        pass
