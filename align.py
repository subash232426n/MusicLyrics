"""Times every word of your own songs by listening to them. Run once per song.

  py align.py "Artist - Title"     one song (try this first)
  py align.py --all                every song that is not done yet
The language is chosen for each song. --lang ta (or hi, es ...) forces one, --redo does a song again.
"""
import argparse
import os
import re
import shutil
from pathlib import Path

from core import online, store


def plain_lines(lrc):
    """The words only, one lyric line each, without any times."""
    lines = (re.sub(r"\[[^\]]*\]|<[^>]*>", " ", l) for l in lrc.splitlines())
    return [" ".join(l.split()) for l in lines if l.split()]


def stamp(seconds):
    m, s = divmod(round(max(0, seconds) * 100), 6000)
    return f"{m:02d}:{s / 100:05.2f}"


def to_lrc(result):
    out = []
    for segment in result.segments:
        words = [w for w in segment.words if w.word.strip()]
        if words:
            tagged = " ".join(f"<{stamp(w.start)}> {w.word.strip()}" for w in words)
            out.append(f"[{stamp(words[0].start)}] {tagged}")
    return "\n".join(out) + "\n"


# languages that have their own script can be told apart from the lyrics themselves
SCRIPTS = {"ta": "\u0b80-\u0bff", "te": "\u0c00-\u0c7f", "kn": "\u0c80-\u0cff", "ml": "\u0d00-\u0d7f",
           "bn": "\u0980-\u09ff", "gu": "\u0a80-\u0aff", "pa": "\u0a00-\u0a7f", "si": "\u0d80-\u0dff",
           "th": "\u0e00-\u0e7f", "ko": "\uac00-\ud7af", "ja": "\u3040-\u30ff", "he": "\u0590-\u05ff",
           "el": "\u0370-\u03ff"}


def language_from_text(lines):
    text = "".join(lines)
    letters = sum(c.isalpha() for c in text) or 1
    for code, chars in SCRIPTS.items():
        if len(re.findall(f"[{chars}]", text)) > letters * .2:
            return code
    return None


def language_from_audio(model, path):
    """Listens to 30 seconds from the middle of the song, where there is usually singing."""
    import whisper
    audio = whisper.load_audio(str(path))
    start = max(0, min(len(audio) // 3, len(audio) - 30 * 16000))
    mel = whisper.log_mel_spectrogram(whisper.pad_or_trim(audio[start:]), n_mels=model.dims.n_mels)
    _, chances = model.detect_language(mel.to(model.device))
    return max(chances, key=chances.get)


def lyrics_for(path):
    """A .lrc you already have, then the app's saved copy, then the internet."""
    song = store.from_name(path)
    text = store.load(song, ".lrc").decode("utf-8-sig", "replace")
    if not text:
        if not song["duration"]:
            raise RuntimeError("could not read the song length (is mutagen installed?)")
        text = online.find_lyrics(song)
    return plain_lines(text)


def fetch_cover(path):
    song = store.from_name(path)
    if store.load(song, ".jpg"):
        return
    try:
        picture = online.itunes_cover(song)
        if picture:
            store.save(song, ".jpg", picture)
            print("Cover saved:", path.stem)
        else:
            print("No cover found:", path.stem)
    except Exception as e:
        print("Cover failed:", path.stem, "-", e)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--redo", action="store_true")
    parser.add_argument("--lang", default=None, help="only needed if the automatic choice is wrong")
    args = parser.parse_args()
    songs = [p for p in store.loved() if args.all or (args.name and args.name.lower() in p.stem.lower())]
    if not songs or (not args.all and len(songs) > 1):
        print("Give the name of one song, or --all. Songs found:")
        print("\n".join("  " + p.stem for p in (songs or store.loved())))
        return
    if not shutil.which("ffmpeg"):  # installed by winget but not on the Path yet
        found = next(Path(os.environ.get("LOCALAPPDATA", ".")).glob("Microsoft/WinGet/**/ffmpeg.exe"), None)
        if found:
            os.environ["PATH"] += os.pathsep + str(found.parent)
    for path in songs:
        fetch_cover(path)
    import stable_whisper
    model = stable_whisper.load_model("small")  # downloaded once
    for path in songs:
        target = path.with_suffix(".lrc")
        if not args.redo and target.exists() and "<" in target.read_text(encoding="utf-8-sig", errors="replace"):
            print("Already done:", path.stem)
            continue
        try:
            lines = lyrics_for(path)
            if not lines:
                print("No lyrics found:", path.stem)
                continue
            language = args.lang or language_from_text(lines) or language_from_audio(model, path)
            print(f"Listening to: {path.stem} ({language})")
            result = model.align(str(path), "\n".join(lines), language=language, original_split=True)
            if target.exists() and not target.with_suffix(".lrc.bak").exists():
                shutil.copy(target, target.with_suffix(".lrc.bak"))
            target.write_text(to_lrc(result), encoding="utf-8")
            print("Saved:", target.name)
        except Exception as e:
            print("Failed:", path.stem, "-", e)


if __name__ == "__main__":
    main()
