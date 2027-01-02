# SPDX-License-Identifier: GPL-2.0-or-later
"""Discover the local Kodi genres. Kodi owns the titles, artwork and selection."""
import json
import time
import unicodedata
from urllib.parse import quote

# Physical controls are allocated with the skin. This bounds concurrent rows,
# not the number of titles in each. Only bind a directory as the user approaches it.
SLOTS = 32
PREFERENCE = "Abyss.GenreOrder"
ANIMATION = {"animation", "anime", "animé", "animés", "dessin animé", "dessins animés",
             "cartoon", "cartoons", "animation japonaise"}


def _name(title):
    return unicodedata.normalize("NFC", title.strip()).casefold()


def _playlist(kind, tags, *, exclude):
    # Separate negative rules are essential. A single multi-value rule would
    # match a title missing just one of the animation tags.
    rules = [{"field": "genre", "operator": "isnot" if exclude else "is", "value": [tag]}
             for tag in tags]
    query = {"type": kind, "rules": {"and" if exclude else "or": rules}}
    if exclude:
        # Kodi filters before grouping, so genres with no titles left disappear.
        query["group"] = {"type": "genres", "mixed": False}
    return "?xsp=" + quote(json.dumps(query, separators=(",", ":"), ensure_ascii=False), safe="")


def _combine(paths):
    if not paths:
        return ""
    if len(paths) == 1:
        return paths[0]
    return "multipath://" + "".join(quote(p, safe="") + "/" for p in paths)


def catalogue(directory, animation_title):
    rows = {}
    for kind in ("movies", "tvshows"):
        root = f"videodb://{kind}/genres/"
        entries = directory(root)
        tags = sorted({item["label"] for item in entries if _name(item.get("label", "")) in ANIMATION})
        if tags:
            # One union per media type keeps dual-tagged titles unique.
            _, paths = rows.setdefault("ganimation", (animation_title, []))
            paths.append(f"videodb://{kind}/titles/" + _playlist(kind, tags, exclude=False))
            entries = directory(root + _playlist(kind, tags, exclude=True))
        for entry in entries:
            title = entry.get("label", "").strip()
            path = entry.get("file", "")
            if not title or _name(title) in ANIMATION or not path.startswith(root):
                continue
            # Keep choices across a library rebuild even if database IDs change.
            key = "g" + quote(_name(title), safe="")
            _, paths = rows.setdefault(key, (title, []))
            if path not in paths:
                paths.append(path)
    result = {}
    for key, (title, paths) in sorted(rows.items(), key=lambda row: row[1][0].casefold()):
        # One provider sorts the union. Two <content> nodes would concatenate
        # two separate lists and put all films before the first series.
        result[key] = (title, _combine(paths))
    return result


def _query(method, **params):
    import xbmc

    request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    response = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
    if "result" not in response:
        raise ValueError(method + " failed")
    return response["result"]


def discover():
    import xbmc

    def directory(path):
        return _query("Files.GetDirectory", directory=path, media="video").get("files") or []

    result = catalogue(directory, xbmc.getLocalizedString(31743) or "Animation")
    token = xbmc.getInfoLabel("Skin.String(Abyss.UserRows)")
    if token:
        from shelves import decode
        for key, row in decode(token).items():
            result[key] = (row["name"], "plugin://skin.abyss/shelf/?id=" + key[2:])
    return result


def order(rows, genres, preference):
    items = {entry[0]: entry for entry in rows}
    items.update({key: [key, title, True] for key, (title, _) in genres.items()})
    result = []
    for token in preference.split("|"):
        key = token.lstrip("!")
        if key in items:
            entry = items.pop(key)
            if key in genres:
                entry[2] = not token.startswith("!")
            result.append(entry)
    result.extend(items.values())
    remaining = SLOTS
    for entry in result:
        if entry[0] in genres and entry[2]:
            entry[2] = remaining > 0
            remaining = max(0, remaining - 1)
    return result


def encode(entries, previous):
    seen = {key for key, _, _ in entries}
    values = [("!" if key.startswith("g") and not checked else "") + key
              for key, _, checked in entries]
    # Keep preferences for temporarily absent genres during a scan.
    values += [token for token in previous.split("|")
               if token.startswith(("g", "!g")) and not token.lstrip("!").startswith("g:") and token.lstrip("!") not in seen]
    return "|".join(values)


def physical(entries):
    index = 0
    for key, label, checked in entries:
        if not key.startswith("g"):
            yield key, label, checked
        elif checked:
            yield f"Genre{index}", label, True
            index += 1


def bindings(choices, preference):
    # If a genre disappears during a scan, keep its position vacant so a
    # different genre cannot jump in front of an interleaved standard row.
    enabled = [key for key, _, checked in order([], choices, preference) if checked]
    available = SLOTS - len(enabled)
    tokens = preference.split("|")
    last = max((i for i, t in enumerate(tokens) if t and not t.startswith(("g", "!"))), default=-1)
    rows = []
    for token in tokens[:last]:
        if token in enabled:
            rows.append(choices[token])
            enabled.remove(token)
        elif available and token.startswith("g") and token not in choices:
            rows.append(None)
            available -= 1
    return rows + [choices[key] for key in enabled]


class Shelves:
    # Control IDs are local to the visible window. The same IDs in a
    # favourites shelf must never be treated as Home's episode containers.
    PAGES = {10000: "", 11141: "Movies", 11142: "Shows"}
    ROWS = {"": ((5100, "Resume", ("Movies", "Episodes")), (5101, "Episodes", ("TVShows", "Episodes"))),
            "Movies": ((5100, "Resume", ("Movies",)),),
            "Shows": ((5100, "Resume", ("Episodes",)), (5101, "Episodes", ("TVShows", "Episodes")))}

    def __init__(self, home):
        self.home = home
        self.invalidate()
        self.selected = None
        self.rows = []
        self.ready = 0
        self.pending = {}
        self.page = ""
        for page, rows in self.ROWS.items():
            for _, row, _ in rows:
                key = f"Abyss.{page}{row}Reload"
                if home.getProperty(key):
                    home.clearProperty(key)

    def invalidate(self, when=0):
        self.refresh = when
        self.refresh_pages = {"Movies": when, "Shows": when}

    def refill(self):
        import xbmc

        # Empty Kodi directory providers no longer subscribe to video library
        # changes. Rearm only an empty, enabled row after an external sync.
        found = {}

        def in_progress(kind):
            if kind not in found:
                result = _query("VideoLibrary.Get" + kind, limits={"end": 1},
                                filter={"field": "inprogress", "operator": "true", "value": "true"})
                found[kind] = bool(result.get(kind.lower()))
            return found[kind]

        for cid, row, kinds in self.ROWS[self.page]:
            hidden = f"Skin.HasSetting(Abyss.{self.page}Row{row})"
            if xbmc.getCondVisibility(f"{hidden} | Control.IsVisible({cid + 300})"
                                      f" | Container({cid}).IsUpdating | Integer.IsGreater(Container({cid}).NumItems,0)"):
                continue
            if any(in_progress(kind) for kind in kinds):
                key = f"Abyss.{self.page}{row}Reload"
                self.home.setProperty(key, "detach")
                self.pending[key] = (cid, hidden)

    def reconnect(self):
        import xbmc

        for key, (cid, hidden) in list(self.pending.items()):
            if self.home.getProperty(key) == "detach" and not xbmc.getCondVisibility(hidden):
                if xbmc.getCondVisibility(f"Control.IsVisible({cid + 300})"):
                    self.home.setProperty(key, "attach")
            else:
                self.home.clearProperty(key)
                del self.pending[key]

    def reload(self):
        import xbmc

        prefs = xbmc.getInfoLabel(f"Skin.String({PREFERENCE})")
        try:
            self.refill()
            choices = discover()
        except (ValueError, RuntimeError):
            self.refresh = time.monotonic() + 5
            return
        self.rows = bindings(choices, prefs)
        # Re-evaluate the *contents* of linked shelves on library events even
        # when neither the name nor the chosen sources changed.
        stamp = str(time.monotonic_ns())
        self.rows = [(v[0], v[1] + "&rev=" + stamp) if v and v[1].startswith("plugin://skin.abyss/shelf/") else v
                     for v in self.rows]
        self.ready = 0
        for i in range(SLOTS):
            field = f"Abyss.Genre{i}"
            entry = self.rows[i] if i < len(self.rows) else None
            previous = self.home.getProperty(field + "Path")
            if entry and i == self.ready and previous.partition("&rev=")[0] == entry[1].partition("&rev=")[0]:
                # Reattach in place. Clearing the label in between would
                # collapse this shelf for a frame when playback finishes.
                if previous != entry[1]:
                    self.home.setProperty(field + "Path",entry[1])
                self.home.setProperty(field, entry[0])
                self.ready = i + 1
            elif self.home.getProperty(field):
                self.home.clearProperty(field)
                self.home.clearProperty(field + "Path")
        self.selected = None
        self.refresh = float("inf")

    def update(self, first, window=10000):
        page = self.PAGES.get(window)
        if page != self.page:
            for key in self.pending:
                self.home.clearProperty(key)
            if self.pending and self.page is not None:
                if self.page:
                    self.refresh_pages[self.page] = 0
                else:
                    self.refresh = 0
            self.pending.clear()
            self.page = page
        if page is None:
            return
        if self.pending:
            self.reconnect()
        if page:
            if time.monotonic() >= self.refresh_pages[page]:
                try:
                    self.refill()
                    self.refresh_pages[page] = float("inf")
                except (ValueError, RuntimeError):
                    self.refresh_pages[page] = time.monotonic() + 5
            return
        if time.monotonic() >= self.refresh:
            self.reload()
        selected = self.home.getProperty("Abyss.Row")
        if self.selected == selected:
            return
        self.selected = selected
        rank = int(selected) - first if selected.isdigit() else -1
        lookahead = 2
        for i, entry in enumerate(self.rows):
            if not entry:
                continue
            if i > rank:
                if lookahead == 0:
                    break
                lookahead -= 1
            if i < self.ready:
                continue
            title, path = entry
            self.home.setProperty(f"Abyss.Genre{i}Path", path)
            self.home.setProperty(f"Abyss.Genre{i}", title)
            self.ready = i + 1
