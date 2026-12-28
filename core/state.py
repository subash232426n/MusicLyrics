"""What is playing now, and the background threads that keep it up to date."""
import threading
import time

from . import online, players, store

lock = threading.Lock()
now = dict(id="", title="", artist="", album="", duration=0, position=0, playing=False,
           lrc="", rev=0, cover=False, offline=False, sync="", syncing=False, stop=0, full=False, status="Play something in your music app")
read_at = time.monotonic()
cover_bytes = b""
local_song, local_at = None, 0


def get_extras(song):
    """Saved copy first. The internet is used only in Online mode, and the result is kept."""
    cover = store.load(song, ".jpg")
    # Online always asks the lyrics service; your synced .lrc files are only used Offline
    lrc = store.load(song, ".lrc").decode("utf-8-sig", "replace") if now["offline"] else ""
    failed = False
    if not now["offline"]:
        if not cover:
            for source in (online.player_cover, online.itunes_cover):
                try:
                    cover = source(song)
                except Exception as e:
                    print("Cover:", e)
                if cover:
                    store.save(song, ".jpg", cover)
                    break
        if not lrc:
            try:
                lrc = online.find_lyrics(song)
                if lrc:
                    store.save(song, ".lrc", lrc.encode())
            except Exception as e:
                print("Lyrics:", e)
                failed = True
    return cover, lrc, failed


def load_extras(song_id, song):
    global cover_bytes
    cover, lrc, failed = get_extras(song)
    if lrc:
        status = ""
    elif now["offline"]:
        status = "Offline: nothing saved for this song yet"
    else:
        status = "Could not reach the lyrics service" if failed else "No matching timed lyrics found"
    with lock:
        if now["id"] == song_id:
            cover_bytes = cover
            now.update(lrc=lrc, rev=now["rev"] + 1, cover=bool(cover), status=status)


def auto_save():
    """In Online mode, quietly saves lyrics and covers for new songs in the Loved folder."""
    tried = set()
    while True:
        try:
            for path in store.loved():
                if now["offline"]:
                    break
                song = store.from_name(path)
                if path in tried or (store.cached(song, ".lrc") and store.load(song, ".jpg")):
                    continue
                if not song["duration"]:
                    continue  # without the length we could save lyrics for a different version
                failed = get_extras(song)[2]
                if not failed:
                    tried.add(path)
                time.sleep(.5)  # be polite to the free services
        except Exception as e:
            print("Save:", e)
        time.sleep(30)


def fetch_cover(song):
    """Downloads and keeps a missing cover. Returns False if there is none yet."""
    if store.load(song, ".jpg"):
        return True
    try:
        cover = online.itunes_cover(song)
    except Exception:
        return False  # probably no internet; tried again later
    if cover:
        store.save(song, ".jpg", cover)
    return bool(cover)


def auto_covers():
    """Gets covers for new songs as soon as there is internet, in either mode."""
    retry_at = {}
    while True:
        try:
            for path in store.loved():
                if time.monotonic() < retry_at.get(path, 0):
                    continue
                song = store.from_name(path)
                if store.load(song, ".jpg"):
                    continue
                if fetch_cover(song):
                    with lock:  # show it straight away if this song is on screen
                        if now["id"] == song["title"] + "|" + song["artist"]:
                            now["id"] = ""
                else:
                    retry_at[path] = time.monotonic() + 600
                time.sleep(1)  # be polite to the free service
        except Exception as e:
            print("Cover:", e)
        time.sleep(15)


def pick(read):
    """Your own MP3 wins while it plays; otherwise whichever player is playing."""
    mine = local_song if local_song and time.monotonic() - local_at < 3 else None
    if mine and mine["playing"]:
        return mine
    if now["offline"]:
        return mine
    other = read()
    return other if other and (other["playing"] or not mine) else mine


def watch(read):
    global read_at
    others_were = None
    while True:
        song = None
        try:
            before = time.monotonic()
            song = pick(read)
            if song and song is local_song and song["playing"]:
                others = players.others_playing(song["title"])
                if others and others_were is False:  # Spotify or a browser just started
                    with lock:
                        now["stop"] += 1
                others_were = others
            else:
                others_were = None
            with lock:
                if song and song["title"]:
                    song_id = song["title"] + "|" + song["artist"]
                    if song_id != now["id"]:
                        now.update(id=song_id, lrc="", rev=now["rev"] + 1, cover=False, status="Looking for lyrics")
                        threading.Thread(target=load_extras, args=(song_id, song), daemon=True).start()
                    now.update({k: v for k, v in song.items() if k in now})
                    read_at = local_at if song is local_song else (before + time.monotonic()) / 2
                else:
                    now.update(id="", title="", artist="", lrc="", cover=False, playing=False,
                               status="Play something in your music app")
        except Exception as e:
            print(e)
            with lock:
                now.update(status=str(e)[:140], playing=False)
        # check less often when nothing is playing
        time.sleep(.5 if song and song["playing"] else 1.5)
