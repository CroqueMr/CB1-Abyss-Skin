# SPDX-License-Identifier: GPL-2.0-or-later
"""Enrich the current profile's Kodi shortcuts without changing their actions."""
import csv
import os
import re
import sys
import time
from urllib.parse import parse_qs, unquote, unquote_plus

import xbmc
import xbmcgui
import xbmcplugin
import xbmcvfs

from sheets_runtime import rpc, thumbnail
from excerpt import fit

LABELS = {"movie": 20338, "show": 20364, "folder": 19076, "addon": 24000, "other": 29921}


def target(url):
    # Parse a copy for classification only. Kodi keeps the original path, including
    # arguments that Favourites.GetFavourites omits (e.g. RunAddon and return).
    command = unquote_plus(url[len("favourites://"):].rstrip("/"))
    name, _, args = command.partition("(")
    name = name.lower()
    if name in ("runaddon", "runscript"):
        return "addon", ""
    if name not in ("activatewindow", "playmedia") or not args.endswith(")"):
        return "other", ""
    try:
        values = next(csv.reader([args[:-1]], skipinitialspace=True))
        path = values[int(name == "activatewindow")]
    except (csv.Error, IndexError, StopIteration):
        return "other", ""
    if path.lower().startswith(("plugin://", "addons://", "script://")):
        return "addon", ""
    db = re.fullmatch(r"videodb://(movies|tvshows)/titles/([0-9]{1,9})/?(?:\?.*)?", path, re.I)
    if db:
        return ("movie" if db[1].lower() == "movies" else "show"), int(db[2])
    if name == "playmedia":
        episode = re.fullmatch(r"videodb://tvshows/titles/\d+/-?\d+/(\d{1,9})/?(?:\?.*)?",path,re.I)
        if episode:
            return "episode",int(episode[1])
    if name == "activatewindow" and path:
        return "folder", ""
    return "other", path


def sources():
    # The native directory already applies Kodi's profile locks and custom order.
    size = int(xbmc.getInfoLabel("Container(8550).NumItems") or 0)
    for start in range(0, size, 64):
        labels = [[f"Container(8550).ListItemAbsolute({i}).{key}"
                   for key in ("FileNameAndPath", "Label", "Art(thumb)")]
                  for i in range(start, min(size, start + 64))]
        reply = rpc("XBMC.GetInfoLabels", labels=[key for row in labels for key in row])
        for row in labels:
            path, label, icon = (reply.get(key, "") for key in row)
            if path.startswith("favourites://"):
                # FileNameAndPath serializes a URL with an empty filename as
                # host/. Kodi compares the stored favourites://host byte-for-byte.
                yield (path[:-1] if path.endswith("/") else path), label, icon


def details(kind, key):
    # Kodi often saves a film as its actual file. Never guess from a title or
    # browse a network share. Match the complete path in the local library.
    if kind == "other" and key and not key.startswith(("videodb://", "musicdb://")):
        name = key.replace("\\", "/").rsplit("/", 1)[-1]
        if name:
            result = rpc("VideoLibrary.GetMovies", properties=["file"],
                         filter={"field": "filename", "operator": "is", "value": name})
            for movie in result.get("movies", []):
                if movie.get("file") == key:
                    kind, key = "movie", movie["movieid"]
                    break
            if kind == "other":
                result = rpc("VideoLibrary.GetEpisodes", properties=["file"],
                             filter={"field": "filename", "operator": "is", "value": name})
                for episode in result.get("episodes", []):
                    if episode.get("file") == key:
                        kind, key = "episode", episode["episodeid"]
                        break
    if kind == "episode":
        result = rpc("VideoLibrary.GetEpisodeDetails", episodeid=key,
                     properties=["art", "plot", "file", "playcount", "streamdetails", "resume", "runtime", "episode"])
        return kind, result.get("episodedetails", {})
    fields = ["art", "year", "plot", "playcount", "file"]
    if kind == "movie":
        result = rpc("VideoLibrary.GetMovieDetails", movieid=key,
                     properties=fields + ["streamdetails", "runtime", "resume"])
        return kind, result.get("moviedetails", {})
    if kind == "show":
        result = rpc("VideoLibrary.GetTVShowDetails", tvshowid=key, properties=fields)
        return kind, result.get("tvshowdetails", {})
    return kind, {}


def artwork_path(path):
    # JSON-RPC wraps library art in image:// URLs, whereas the native list
    # supplies the same poster as an ordinary path.
    return unquote(path[8:].rstrip("/")) if path.startswith("image://") else path


def entry(path, title, icon):
    kind, info = details(*target(path))
    # Keep display data separate. A VideoInfoTag would add a second set of
    # play/resume actions for the shortcut itself to Kodi's context menu.
    item = xbmcgui.ListItem(title, offscreen=True)
    # Keep episodes in the TV filter, while giving shelves a precise type.
    episode = kind == "episode"
    if episode:
        kind = "show"
        item.setProperty("episode", "1")
    art = info.get("art", {}).copy()
    if info:
        item.setProperty("librarypath",info.get("file",""))
        art["thumb"] = thumbnail(art)
        item.setArt(art)
        resume = info.get("resume") or {}
        seconds = info.get("runtime") or 0
        streams = info.get("streamdetails") or {}
        video = next(iter(streams.get("video") or []), {})
        audio = next(iter(streams.get("audio") or []), {})
        width, height = video.get("width", 0), video.get("height", 0)
        # Match CStreamDetails::COMMON_RESOLUTIONS for the four badges.
        sizes = ((1024, 576, ""), (1280, 962, "720"), (1920, 1440, "1080"),
                 (4096, 3072, "4K"), (8192, 6144, "8K"))
        resolution = next((name for w, h, name in sizes if 0 < width <= w and 0 < height <= h), "")
        item.setProperty("VideoResolution", resolution)
        item.setProperty("HdrType", video.get("hdrtype") or "")
        item.setProperty("AudioCodec", audio.get("codec") or "")
        item.setProperty("Year", str(info.get("year") or ""))
        item.setProperty("Plot", fit("Table", info.get("plot", "")))
        if seconds:
            item.setProperty("Duration", f"{seconds//3600:02}:{seconds//60%60:02}")
        if resume.get("position", 0) > 0:
            item.setProperty("resume", "1")
        elif info.get("playcount"):
            item.setProperty("watched", "1")
    # Local images can go missing, e.g. after an add-on has been removed.
    # Do not probe a network location while populating the favourites.
    if icon and icon.startswith("/") and not icon.startswith("//") and not os.path.isfile(icon):
        icon = ""
    if icon and not icon.startswith("Default"):
        # A custom favourite thumbnail takes precedence over library artwork.
        if artwork_path(icon) not in map(artwork_path, art.values()):
            item.setArt({"poster": icon, "thumb": icon})
        elif not art.get("poster"):
            item.setArt({"poster": icon})
    item.setProperty("kind", kind)
    item.setProperty("typeLabel", xbmc.getLocalizedString(20360 if episode else LABELS[kind]))
    item.setProperty("node.visible", "String.IsEmpty(Window(1129).Property(Abyss.Kind)) | "
                     f"String.IsEqual(Window(1129).Property(Abyss.Kind),{kind})")
    return kind, item


class Changes:
    """Refresh after a native edit, without resetting focus on a cancelled menu."""

    def __init__(self):
        self.before = self.stamp()
        self.closed_at = None
        self.position = None

    @staticmethod
    def stamp():
        try:
            return os.stat(xbmcvfs.translatePath("special://profile/favourites.xml")).st_mtime_ns
        except OSError:
            return None

    def complete(self, closed):
        if not closed:
            self.closed_at = None
            return False
        now = time.monotonic()
        if self.closed_at is None:
            self.closed_at = now
        # The dialog closes before the native action runs. Allow the
        # favourites:// subscriber to catch up, including nested keyboards.
        if now - self.closed_at < .25:
            return False
        if self.position is None:
            if self.before == self.stamp() or not int(xbmc.getInfoLabel("Container(8550).NumItems") or 0):
                return True
            self.position = max(0, int(xbmc.getInfoLabel("Container(51).CurrentItem") or 1) - 1)
            xbmcgui.Window(11129).setProperty("Abyss.FavRevision", str(time.monotonic_ns()))
            return False
        # Changing a directory URL temporarily sends focus to the tab.
        if now - self.closed_at > 3 or xbmc.getInfoLabel("System.CurrentControlID") not in ("8103", "51"):
            return True
        if not xbmc.getCondVisibility("Integer.IsGreater(Container(51).NumItems,0) + !Container(51).IsUpdating"):
            return False
        if xbmc.getInfoLabel("System.CurrentControlID") == "8103":
            xbmc.executebuiltin(f"SetFocus(51,{self.position},absolute)")
        return True


def listing(handle):
    rows = []
    kinds = set()
    args = parse_qs(sys.argv[2].lstrip("?") if len(sys.argv)>2 else "")
    category = args.get("row", [""])[0]
    for path, label, icon in sources():
        if category and category != "All":
            source = target(path)[0]
            if source not in ("other", category) and not (source == "episode" and category == "show"):
                continue
        kind, item = entry(path, label, icon)
        if category and category not in ("All", kind):
            continue
        if category:
            item.setProperty("node.visible", "true")
        kinds.add(kind)
        rows.append((path, item, False))
    if category:
        if category in LABELS and xbmcgui.getCurrentWindowId() == 11143:
            count = args.get("count", [""])[0]
            xbmcgui.Window(11143).setProperty("Abyss.Empty"+category, "" if rows else count)
        xbmcplugin.addDirectoryItems(handle, rows)
        xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
        return
    window = xbmcgui.Window(11129)
    for kind in LABELS:
        window.setProperty("Abyss.Has" + kind, "1" if kind in kinds else "")
    if window.getProperty("Abyss.Kind") not in kinds:
        window.clearProperty("Abyss.Kind")
    # Returning after saving the first item hides the four empty-state links.
    if (rows and xbmcgui.getCurrentWindowId() == 11129
            and xbmc.getInfoLabel("System.CurrentControlID") in ("8375", "8376", "8377", "8378")):
        window.setFocusId(8373)
    xbmcplugin.addDirectoryItems(handle, rows)
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


if __name__ == "__main__":
    if sys.argv[0].rstrip("/").endswith("/shelf"):
        import shelves
        shelves.listing(int(sys.argv[1]), "g:" + parse_qs(sys.argv[2].lstrip("?")).get("id",[""])[0])
    elif sys.argv[0].rstrip("/").endswith("/next"):
        import episodes

        episodes.listing(int(sys.argv[1]))
    else:
        listing(int(sys.argv[1]))
