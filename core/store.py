"""Your songs, and the lyrics and covers saved on this computer for offline use."""
import hashlib
import os
import sys
from pathlib import Path

LOVED = Path.home() / "Music" / "Loved"
if sys.platform == "win32":
    DATA = Path(os.environ.get("APPDATA", Path.home())) / "MusicLyrics"
else:
    DATA = Path.home() / "Library" / "Application Support" / "MusicLyrics"
TYPES = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".flac": "audio/flac", ".ogg": "audio/ogg"}


def loved():
    LOVED.mkdir(parents=True, exist_ok=True)
    return sorted((p for p in LOVED.iterdir() if p.suffix.lower() in TYPES), key=lambda p: p.name.lower())


def from_name(path):
    """'Artist - Title.mp3' gives the artist and title."""
    artist, dash, title = path.stem.partition(" - ")
    return dict(title=title if dash else artist, artist=artist if dash else "", duration=length(path))


def length(path):
    """Song length in seconds, used to pick lyrics for the right version."""
    try:
        import mutagen
        return mutagen.File(path).info.length
    except Exception:
        return 0


def embedded_cover(path):
    """The picture stored inside the MP3, M4A or FLAC file itself."""
    try:
        kind = path.suffix.lower()
        if kind == ".mp3":
            from mutagen.id3 import ID3
            pictures = ID3(path).getall("APIC")
            return pictures[0].data if pictures else b""
        if kind == ".m4a":
            from mutagen.mp4 import MP4
            return bytes((MP4(path).tags or {}).get("covr", [b""])[0])
        if kind == ".flac":
            from mutagen.flac import FLAC
            pictures = FLAC(path).pictures
            return pictures[0].data if pictures else b""
    except Exception:
        pass
    return b""


def _own_file(song, ext):
    """A .lrc or .jpg you placed next to the MP3 yourself. It always wins."""
    for p in loved():
        info = from_name(p)
        if (info["title"], info["artist"]) == (song["title"], song["artist"]) and p.with_suffix(ext).exists():
            return p.with_suffix(ext)


def _saved(song, ext):
    key = f'{song["artist"]}|{song["title"]}'.lower()
    return DATA / (hashlib.sha1(key.encode()).hexdigest()[:20] + ".v2" + ext)


def load(song, ext):
    path = _own_file(song, ext)
    if not path and ext == ".jpg":
        for p in loved():
            info = from_name(p)
            if (info["title"], info["artist"]) == (song["title"], song["artist"]):
                picture = embedded_cover(p)
                if picture:
                    return picture
    path = path or _saved(song, ext)
    return path.read_bytes() if path.exists() else b""


def save(song, ext, data):
    DATA.mkdir(parents=True, exist_ok=True)
    _saved(song, ext).write_bytes(data)


def cached(song, ext):
    """Only the copy the app downloaded itself, never your synced files."""
    path = _saved(song, ext)
    return path.read_bytes() if path.exists() else b""
