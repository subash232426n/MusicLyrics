"""Everything that needs the internet: lyrics and covers."""
import json
import re
import ssl
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import players
from .matching import alike, candidates, clean

try:
    import certifi
    tls = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    tls = None


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "MusicLyrics/2.0"}), timeout=10, context=tls) as r:
        return r.read()


def find_lyrics(s):
    """Only accept a result whose title, artist and length all agree with the playing song."""
    pairs = candidates(s["title"], s["artist"])
    queries = [dict(track_name=t, artist_name=a) for t, a in pairs]
    queries.append(dict(q=f"{pairs[-1][1]} {pairs[-1][0]}"))
    for q in queries:
        rows = json.loads(fetch("https://lrclib.net/api/search?" + urlencode(q)))
        good = []
        for r in rows:
            if not r.get("syncedLyrics"):
                continue
            off = abs((r.get("duration") or 0) - s["duration"]) if s["duration"] else 0
            title = max(alike(clean(r.get("trackName") or ""), t) for t, _ in pairs)
            names = [r.get("artistName") or ""] + re.split(r",|&| feat\.| ft\. ", r.get("artistName") or "")
            who = max(alike(n, a) for n in names for _, a in pairs)
            if off <= 3 and title >= .85 and (who >= .6 or (not s['artist'] and s['duration'] and off <= 1.5)):
                good.append((off - title - who, r["syncedLyrics"]))
        if good:
            return min(good)[1]
    return ""


def itunes_cover(s):
    for country in ("US", "IN"):  # many Indian songs are only in the Indian store
        for title, artist in candidates(s["title"], s["artist"]):
            q = urlencode(dict(term=(artist + " " + title).strip(), entity="song", limit=8, country=country))
            for r in json.loads(fetch("https://itunes.apple.com/search?" + q))["results"]:
                if alike(clean(r.get("trackName", "")), clean(title)) < .8:
                    continue
                # a file named without an artist must match the song length instead
                same_length = s.get("duration") and abs(r.get("trackTimeMillis", 0) / 1000 - s["duration"]) <= 2
                if alike(r.get("artistName", ""), artist) >= .6 or (not artist and same_length):
                    return fetch(r["artworkUrl100"].replace("100x100", "600x600"))
    return b""

def player_cover(s):
    """The picture your own player shows, when it offers one."""
    if s.get("art_url", "").startswith("https://"):
        return fetch(s["art_url"])
    if sys.platform == "win32":
        import asyncio
        from winrt.windows.storage.streams import Buffer, InputStreamOptions

        async def go():
            session = await players.windows_session()
            info = await session.try_get_media_properties_async()
            if info.title != s["title"] or not info.thumbnail:
                return b""
            stream = await info.thumbnail.open_read_async()
            buf = Buffer(stream.size)
            await stream.read_async(buf, buf.capacity, InputStreamOptions.READ_AHEAD)
            return bytes(memoryview(buf))[:buf.length]

        return asyncio.run(go())
    return b""
