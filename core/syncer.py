"""The Sync words button: runs align.py with the Python installed on this computer."""
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from . import state, store

SOURCE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
running = threading.Lock()


def say(text, busy):
    with state.lock:
        state.now.update(sync=text[:140], syncing=busy)


def run():
    if not running.acquire(blocking=False):
        return
    try:
        python = shutil.which("py") or shutil.which("python") or shutil.which("python3")
        if not python:
            return say("Python was not found on this computer", False)
        # a clean copy, so the installed Python does not pick up the app's own bundled files
        tools = store.DATA / "tools"
        (tools / "core").mkdir(parents=True, exist_ok=True)
        shutil.copy(SOURCE / "align.py", tools / "align.py")
        for file in (SOURCE / "core").glob("*.py"):
            shutil.copy(file, tools / "core" / file.name)
        say("Sync words: starting...", True)
        done = failed = 0
        last = ""
        process = subprocess.Popen(
            [python, "-u", str(tools / "align.py"), "--all"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            last = line
            done += line.startswith("Saved:")
            failed += line.startswith(("Failed:", "No lyrics"))
            if line.startswith(("Listening", "Saved", "Failed", "No lyrics")):
                say(line, True)
        if process.wait():
            say("Sync words stopped: " + last, False)
        else:
            say(f"Sync words finished: {done} new, {failed} not done", False)
        with state.lock:
            state.now["id"] = ""  # load the new timings
    except Exception as e:
        say(f"Sync words failed: {e}", False)
    finally:
        running.release()
