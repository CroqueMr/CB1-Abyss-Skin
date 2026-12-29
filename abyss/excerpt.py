# SPDX-License-Identifier: GPL-2.0-or-later
"""Size a preview with the same font and reference coordinates as the skin."""
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata

# Width, available height, font size, whole lines in a 1080p reference window.
BOXES = {"Home": (936, 52, 19, 2), "Table": (611, 145, 21, 5), "Video": (764, 242, 22, 8),
         "Film": (1070, 312, 22, 10), "Story": (1070, 93, 22, 3), "Episode": (1070, 93, 22, 3)}
END = re.compile(r'(?:[.!?…]+(?: ?»|[”’"\')\]])*(?=\s|$)|[。！？]+[」』】”]*)')
ABBR = re.compile(r'(?:^|\s)(?:[A-Z]|Mlle|Mme|Mr|Mrs|Ms|Dr|Prof|St|Sr|Jr|e\.g|i\.e)\.$')


@lru_cache(maxsize=4)
def font(size):
    try:
        from PIL import ImageFont
        return ImageFont.truetype(str(Path(__file__).parent / "fonts/NotoSans-Regular.ttf"), size*2)
    except (ImportError, OSError):
        return None


@lru_cache(maxsize=4096)
def advance(word, size):
    face = font(size)
    if face is not None and hasattr(face, "getlength"):
        return face.getlength(word) / 2
    return sum(size if unicodedata.east_asian_width(c) in "WF" else size*.60 for c in word)


@lru_cache(maxsize=96)
def fit(view, source, tagline=""):
    text = " ".join(source.replace("[CR]", " ").split())
    if not text:
        return ""
    width, _, size, lines = BOXES[view]
    # Leave room for font hinting, fractional scaling and the last glyph.
    width *= .955
    if tagline and view in ("Film", "Story"):
        lines -= 1
    gap = advance(" ", size)
    used = 0
    end = 0
    for part in re.finditer(r'\S+', text):
        word = part.group()
        extent = advance(word, size) if len(word) < 128 else width+1
        if used and used + gap + extent > width:
            lines -= 1
            used = 0
        if not lines:
            break
        if extent > width:
            # Scripts without space separators and single overlong words.
            for i, char in enumerate(word):
                step = advance(char, size)
                if used + step > width:
                    lines -= 1
                    if not lines:
                        break
                    used = 0
                used += step
                end = part.start()+i+1
            if not lines:
                break
        else:
            used += extent + (gap if used else 0)
            end = part.end()
    if end == len(text):
        return text
    # Inspect the original string so a clipped decimal isn't a false ending.
    stop = 0
    for match in END.finditer(text):
        if match.end() > end:
            break
        if not ABBR.search(text[max(0, match.end()-10):match.end()]):
            stop = match.end()
    return text[:stop or end].rstrip()


def publish(home, view, source, tagline=""):
    key = "Abyss." + view
    if home.getProperty(key + "Source") == source and home.getProperty(key + "Tag") == tagline:
        return
    snippet = fit(view, source, tagline)
    if tagline:
        snippet = "[B][I]" + tagline + "[/I][/B][CR]" + snippet
    home.setProperty(key + "Text", snippet)
    home.setProperty(key + "Tag", tagline)
    home.setProperty(key + "Source", source)


@lru_cache(maxsize=32)
def episode_cast(episode):
    # Kodi omits actors from its lightweight episode directory listings.
    import xbmc
    request = {"jsonrpc": "2.0", "id": 1, "method": "VideoLibrary.GetEpisodeDetails",
               "params": {"episodeid": int(episode), "properties": ["cast"]}}
    data = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
    cast = data.get("result", {}).get("episodedetails", {}).get("cast", [])
    return ", ".join(dict.fromkeys(actor["name"] for actor in cast if actor.get("name")))
