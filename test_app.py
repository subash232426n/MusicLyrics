"""Quick checks, no internet needed. Run:  py test_app.py"""
import json
import tempfile
from pathlib import Path

from core import matching, online, state, store

tmp = Path(tempfile.mkdtemp())
store.LOVED, store.DATA = tmp / "Loved", tmp / "data"
row = lambda t, a: dict(trackName=t, artistName=a, duration=200, syncedLyrics="[00:01.00]hi")

assert matching.clean("Song (feat. X) - Remastered 2011") == "Song"
online.fetch = lambda url: json.dumps([row("Love Story", "Me")]).encode()
assert online.find_lyrics(dict(title="Love", artist="Me", duration=200)) == ""
online.fetch = lambda url: json.dumps([row("Love", "Me, Other")]).encode()
online.player_cover = online.itunes_cover = lambda song: b"picture"

song = dict(title="Love", artist="Me", duration=200)
assert state.get_extras(song)[:2] == (b"picture", "[00:01.00]hi")


def no_internet(*args):
    raise AssertionError("Offline mode used the internet")


online.fetch = online.player_cover = online.itunes_cover = no_internet
state.now["offline"] = True
assert state.get_extras(song)[:2] == (b"picture", "[00:01.00]hi")
state.local_song = None
(store.LOVED).mkdir(parents=True, exist_ok=True)
(store.LOVED / "Me - Love.mp3").write_bytes(b"x")
(store.LOVED / "Me - Love.lrc").write_text("[00:01.00] <00:01.00> synced", encoding="utf-8")
assert "synced" in state.get_extras(song)[1]  # offline uses your synced file
state.now["offline"] = False
online.fetch = lambda url: json.dumps([row("Love", "Me")]).encode()
assert state.get_extras(song)[1] == "[00:01.00]hi"  # online does not
state.now["offline"] = True
assert state.pick(lambda: dict(playing=True)) is None  # offline ignores other players
try:
    from mutagen.id3 import APIC, ID3
except ImportError:
    pass
else:
    mp3 = store.LOVED / "Me - Art.mp3"
    mp3.write_bytes(b"")
    tags = ID3()
    tags.add(APIC(encoding=3, mime="image/jpeg", type=3, desc="", data=b"inside"))
    tags.save(mp3)
    assert store.load(dict(title="Art", artist="Me"), ".jpg") == b"inside"
    print("cover from MP3 ok")
print("all checks passed")
