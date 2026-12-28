"""Reading and controlling the music player on this computer."""
import subprocess
import sys
from datetime import datetime, timezone

mac_app = "Spotify"


def read_mac():
    global mac_app
    found = None
    for app in ("Spotify", "Music"):
        if subprocess.run(["pgrep", "-x", app], capture_output=True).returncode:
            continue
        extra = " & linefeed & (artwork url of t)" if app == "Spotify" else ""
        script = f"""tell application "{app}"
            if player state is stopped then return ""
            set t to current track
            return (name of t) & linefeed & (artist of t) & linefeed & (album of t) & linefeed & (duration of t) & linefeed & (player position) & linefeed & (player state as text){extra}
        end tell"""
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
        if r.returncode:
            raise RuntimeError(f"Allow Terminal to control {app}: System Settings > Privacy & Security > Automation")
        p = r.stdout.rstrip("\n").split("\n")
        if len(p) < 6:
            continue
        duration = float(p[3].replace(",", "."))
        if app == "Spotify":
            duration /= 1000
        song = dict(title=p[0], artist=p[1], album=p[2], duration=duration,
                    position=float(p[4].replace(",", ".")), playing=p[5] == "playing", art_url=p[6] if len(p) > 6 else "")
        if song["playing"]:
            mac_app = app
            return song
        if not found:
            found, mac_app = song, app
    return found


def control_mac(cmd):
    verb = {"toggle": "playpause", "next": "next track", "previous": "previous track"}[cmd]
    subprocess.run(["osascript", "-e", f'tell application "{mac_app}" to {verb}'], timeout=10)


async def windows_session():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    return (await Manager.request_async()).get_current_session()


def read_windows():
    import asyncio

    async def go():
        session = await windows_session()
        if not session:
            return None
        info = await session.try_get_media_properties_async()
        line = session.get_timeline_properties()
        playing = int(session.get_playback_info().playback_status) == 4
        position = line.position.total_seconds()
        if playing:
            position += max(0, (datetime.now(timezone.utc) - line.last_updated_time).total_seconds())
        return dict(title=info.title, artist=info.artist, album=info.album_title,
                    duration=line.end_time.total_seconds(), position=position, playing=playing)

    return asyncio.run(go())


def control_windows(cmd):
    import asyncio

    async def go():
        s = await windows_session()
        if s:
            await {"toggle": s.try_toggle_play_pause_async, "next": s.try_skip_next_async,
                   "previous": s.try_skip_previous_async}[cmd]()

    asyncio.run(go())


def control(cmd):
    (control_windows if sys.platform == "win32" else control_mac)(cmd)


def _others(own_title, pause):
    """Looks for other players that are playing (not our own song), and can pause them."""
    if sys.platform == "win32":
        import asyncio
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager

        async def go():
            found = False
            for s in (await Manager.request_async()).get_sessions():
                if int(s.get_playback_info().playback_status) != 4:
                    continue
                info = await s.try_get_media_properties_async()
                if info.title in (own_title, "Music Lyrics") or info.artist == "Music Lyrics":
                    continue
                found = True
                if pause:
                    await s.try_pause_async()
            return found

        return asyncio.run(go())
    found = False
    for app in ("Spotify", "Music"):
        if subprocess.run(["pgrep", "-x", app], capture_output=True).returncode:
            continue
        action = "pause" if pause else "return (player state as text)"
        r = subprocess.run(["osascript", "-e", f'tell application "{app}" to {action}'], capture_output=True, text=True, timeout=10)
        found = found or "playing" in r.stdout
    return found


def others_playing(own_title):
    try:
        return _others(own_title, False)
    except Exception as e:
        print(e)
        return False


def pause_others(own_title):
    try:
        _others(own_title, True)
    except Exception as e:
        print(e)


def seek(seconds):
    """Jumps to a point in the song in Spotify or the browser, where the player allows it."""
    if sys.platform == "win32":
        import asyncio

        async def go():
            session = await windows_session()
            if session:
                await session.try_change_playback_position_async(int(seconds * 10_000_000))

        asyncio.run(go())
    else:
        subprocess.run(["osascript", "-e", f'tell application "{mac_app}" to set player position to {seconds:.2f}'], timeout=10)
