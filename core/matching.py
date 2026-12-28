"""Cleaning song names and deciding whether a search result is really the same song."""
import re
from difflib import SequenceMatcher

JUNK = r"feat\.?|ft\.|official|video|lyrics?|audio|visuali[sz]er|remaster(ed)?|from |\bhd\b|\b4k\b"


def clean(title):
    """Remove extras that stop a match, but keep words like Remix or Acoustic."""
    t = re.sub(r"\s*[\(\[][^\)\]]*(" + JUNK + r")[^\)\]]*[\)\]]", "", title, flags=re.I)
    t = re.sub(r"\s+-\s+[^-]*(remaster|from |radio edit|single version|official)[^-]*$", "", t, flags=re.I)
    t = re.sub(r"\s*\|.*$|\s+(feat\.|ft\.)\s.*$", "", t, flags=re.I)
    return t.strip() or title


def candidates(title, artist):
    artist = re.sub(r"\s*-\s*Topic$|VEVO$", "", artist).strip()
    first = re.split(r",|&| feat\.| ft\.| x ", artist)[0].strip()
    pairs = [(title, artist), (clean(title), artist), (clean(title), first)]
    if " - " in clean(title):  # web videos are often "Artist - Song"
        a, t = clean(title).split(" - ", 1)
        pairs.append((t, a))
    return list(dict.fromkeys(pairs))


def alike(a, b):
    norm = lambda v: re.sub(r"[\s\-_.,'\"!?()\[\]{}&:;/|~*]+", " ", v.lower()).strip()
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0
    if a == b:
        return 1
    return SequenceMatcher(None, a, b).ratio()
