"""Music Lyrics. Run:  py main.py"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import ThreadingHTTPServer

from core import players, server, state


def open_app_window(url):
    """Edge or Chrome can show a page as its own window, without tabs or an address bar."""
    if sys.platform == "win32":
        roots = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
        apps = [r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"]
        paths = [os.path.join(r, a) for a in apps for r in roots if r]
    else:
        paths = [f"/Applications/{n}.app/Contents/MacOS/{n}" for n in ("Google Chrome", "Microsoft Edge", "Brave Browser")]
    for path in paths:
        if os.path.exists(path):
            subprocess.Popen([path, "--app=" + url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("Opened Music Lyrics in its own window.")
            return True
    return False


def main():
    url = f"http://127.0.0.1:{server.PORT}/"
    try:  # already running: just show another window (a short wait keeps start-up quick)
        socket.create_connection(("127.0.0.1", server.PORT), timeout=.15).close()
        open_app_window(url) or webbrowser.open(url)
        return
    except OSError:
        pass
    read = players.read_windows if sys.platform == "win32" else players.read_mac
    httpd = ThreadingHTTPServer(("127.0.0.1", server.PORT), server.Handler)
    threading.Thread(target=state.watch, args=(read,), daemon=True).start()
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    threading.Thread(target=state.auto_save, daemon=True).start()
    threading.Thread(target=state.auto_covers, daemon=True).start()
    try:
        import webview
        server.window = webview.create_window("Music Lyrics", url, width=1200, height=760,
                                              background_color="#050305", frameless=True, easy_drag=False)
        webview.start(private_mode=False)
        return
    except Exception as e:
        server.window = None
        print("Could not use pywebview:", e)
    open_app_window(url) or webbrowser.open(url)
    # quit once the window has been closed (it stops asking for the song)
    while not server.last_seen or time.monotonic() - server.last_seen < 90:
        time.sleep(1)


if __name__ == "__main__":
    main()
