# SPDX-License-Identifier: GPL-2.0-or-later
"""Profile-local draft for the Kodi layout editor. No writes during previews."""

from copy import deepcopy
from math import cos, pi
from pathlib import Path
from time import monotonic
from weakref import proxy

import xbmc
import xbmcgui
from sheets_runtime import THEMES, apply_theme, current_theme, rpc
from views import ADVANCE, TRANSPARENCY, mixed_height
from views import row_style, shape_for, type_rules, tile_width, kinds, SIZES, SHAPES
from views import ART_LABELS, FOLDERS, FORMATS, chapter_id, default_art, folders, unpack, pack
from views import ART, CHAPTERS, EXTRA, MODES, PAGES, ROWS, WEEKS, base_mode, label_age, pages_of, setting


def get(key):
    return xbmc.getLocalizedString(key) if isinstance(key, int) else key


def text(key):
    return xbmc.getInfoLabel("Skin.String(" + key + ")")


def has(key):
    return xbmc.getCondVisibility("Skin.HasSetting(" + key + ")")


def setflag(key, value):
    if has(key) != value:
        xbmc.executebuiltin("Skin." + ("SetBool" if value else "Reset") + "(" + key + ")", True)


BORDER_LABELS = {0: 106, 2: 107, 1: 44376}
APP_NAMES = {"kodi": "Kodi", "studio": "CB1 Studio", "media": "CB1 Remote"}
APP_KEYS = {scope + field: "cb1." + scope + setting
            for scope in ("studio", "media")
            for field, setting in (("Palette", "palette"), ("Borders", "windowborders"))}


def sound(key, fallback):
    return rpc("Settings.GetSettingValue", setting=key).get("value", fallback)


def activate_sounds(pack):
    # The bundle may be installed but still disabled on a fresh profile.
    # Only enable a pack the user has explicitly selected and applied.
    if pack not in PACKS:
        return False
    details = rpc("Addons.GetAddonDetails", addonid=pack, properties=["enabled"])
    if not details.get("addon", {}).get("enabled"):
        if rpc("Addons.SetAddonEnabled", addonid=pack, enabled=True) != "OK":
            return False
    return (rpc("Settings.SetSettingValue", setting="lookandfeel.soundskin", value=pack) is True and
            sound("lookandfeel.soundskin", "") == pack)


FINISHES = {"glass": "Glass", "theme": 31889, "grey": 31890}


def finish(part):
    if not has("Abyss.Flat" + part):
        return "glass"
    return "grey" if has("Abyss.Grey" + part) else "theme"


def options(read):
    mode = {p: text(setting(p, "View")) or base_mode(p) for p in PAGES}
    for p in PAGES:
        if mode[p] not in MODES:
            mode[p] = base_mode(p)
    mode["Home"] = "Scroller" if has("Abyss.Scroller") else "Carousel"
    if mode["Favourites"] in MODES[:2]:
        mode["Favourites"] = "List" if has("Abyss.FavouriteLines") else "Grid"
    art = {p: text(setting(p, "Artwork")) or default_art(p) for p in PAGES}
    for p in PAGES:
        if art[p] not in ART:
            art[p] = default_art(p)
    tabs = read("Tab")
    main = text("Abyss.Start") or "Home"
    if main not in PAGES[:4]:
        main = "Home"
    rows = {"Home": read("Row")}
    custom = {}
    if text("Abyss.UserRows"):
        from shelves import decode
        custom = decode(text("Abyss.UserRows"))
    for p, names in EXTRA.items():
        data = {k: [k, get(title), not has(setting(p, "Row" + k))] for k, title in names}
        keys = [text(setting(p, "RowOrder" + str(i))) for i in range(len(data))]
        order = [key or name for key, name in zip(keys, data)]
        rows[p] = [data[k] for k in dict.fromkeys(order + list(data)) if k in data]
    weeks = text("Abyss.Weeks")
    weeks = int(weeks) if weeks in map(str, WEEKS) else 12
    profile = text("Abyss.ProfileName")
    name = profile == "yes" or (
        not profile
        and xbmc.getCondVisibility("System.HasLoginScreen | Integer.IsGreater(System.ProfileCount,1)")
    )
    return {
        "view": mode,
        "art": art,
        "main": main,
        "tabs": pages_of(tabs, main),
        "rows": rows,
        "name": name,
        "weeks": weeks,
        "background": not has("Abyss.PauseOnExit"),
        "musicPill": not has("Abyss.HideMusicPill"),
        "musicArt": "none" if has("Abyss.NoAlbum") else "album",
        "mini": text("Abyss.Thumbnail") if text("Abyss.Thumbnail") in ("poster", "none") else "video",
        "advance": "page" if has("Abyss.PageScroll") else "item",
        "freeRows": set(unpack(text("Abyss.FreeRows"))),
        **{"alpha" + part: value if value in TRANSPARENCY else "low"
           for part in ("Bar", "Buttons") for value in (text("Abyss.Alpha" + part),)},
        "flatBar": finish("Bar"),
        "flatButtons": finish("Buttons"),
        "folders": folders(text("Abyss.Folders")),
        "userRows": custom,
        "typeArt": type_rules(text("Abyss.TypeArt")),
        "sizes": {k:v for k,v in unpack(text("Abyss.Sizes")).items() if v in ART},
        "hidden": set(unpack(text("Abyss.Hidden"))),
        "exclude": {k:v for k,v in unpack(text("Abyss.Exclude")).items()
                    if isinstance(v,list) and all(isinstance(s,str) and s for s in v)},
        "rowArt": {k: v for k,v in unpack(text("Abyss.RowArt")).items() if v in ART},
        "audio": sound("audiooutput.guisoundmode", 0),
        "palette": current_theme(),
        "borders": sound("cb1.windowborders", None),
        **{key: sound(setting, -1) for key, setting in APP_KEYS.items()},
        "pack": sound("lookandfeel.soundskin", ""),
    }


MINI = {"video": 31875, "poster": 31876, "none": 31877}
MUSIC_ART = {"album": 31921, "none": 31877}
SOUNDS = (34123, 34121, 34122)
PACKS = {"resource.uisounds.ink": "Ink", "resource.uisounds.kodi": "Kodi"}
ICONS = {
    "Home": "House",
    "Movies": "ed-movie",
    "Shows": "ed-series",
    "Favourites": "Heart",
    "Sets": "ed-collection",
}


# Only the small illustration has fixed tab widths. Keep the actual list
# labels intact and use the matching skin icon when a preview name won't fit.
PREVIEW_ICONS = {
    **ICONS,
    "Music": "AudioWaveform",
    "Files": "Folder",
    "Guide": "BookOpen",
    "Radio": "AudioWaveform",
    "Clips": "ListVideo",
    "Pictures": "Images",
    "Games": "Gamepad2",
    "Addons": "Puzzle",
    "Programs": "LayoutGrid",
}


def text_metrics():
    # Match the browser's fractional advances with the same bundled face.
    # Measure once per dialog, never while a strip is moving.
    from excerpt import advance

    lang = xbmc.getLanguage(xbmc.ISO_639_1)
    if lang in ("en", "fr", "es", "de", "nl", "it", "pt"):
        try:
            from PIL import ImageFont

            path = str(Path(__file__).parent / "fonts/AbyssTabs.ttf")
            # FreeType BASIC rounds each glyph on LibreELEC. Oversample
            # advances only, keeping the view independent of output DPI.
            scale = 16
            main = ImageFont.truetype(path, 23 * scale)
            mini = ImageFont.truetype(path, int(13.5 * scale))
            tracking = 0.25 if main.layout_engine == 0 else 0.2
            return (
                lambda s: main.getlength(s) / scale - tracking * len(s),
                lambda s: mini.getlength(s) / scale,
            )
        except (ImportError, OSError):
            pass
    if lang in ("zh", "ja", "ko"):
        return (lambda s: len(s) * 24, lambda s: len(s) * 15)
    return (lambda s: advance(s, 23) * 1.08, lambda s: advance(s, 14) * 1.08)


def preview_tabs(shown, names, profile, widths):
    """Match the mockup's 13.5px type, 13px insets and centred 3px glass rim."""
    tabs = {}
    for key in shown:
        if key == "addFolder":
            tabs[key] = ("", "abyss/Folder.png", 44)
        else:
            tabs[key] = (names[key], "", widths[key])
    limit = 282 if profile else 496
    # Compact only the actual overflow. The clock and the optional account
    # always retain their own space, even with long translated labels.
    for key in sorted(tabs, key=lambda k: -tabs[k][2]):
        width = tabs[key][2]
        if width <= 190 and sum(t[2] for t in tabs.values()) <= limit:
            break
        if key in FOLDERS:
            tabs[key] = ("", "abyss/Folder.png", 44)
        elif key in PREVIEW_ICONS and width > 44:
            tabs[key] = ("", f"abyss/{PREVIEW_ICONS[key]}.png", 44)
    return tabs


class Ribbon:
    """Issue a single native transition per changed edge, never poll the GUI."""

    def __init__(self, window):
        self.window = proxy(window)
        self.targets = {}
        self.layers = {}
        self.reduced = has("Abyss.Reduce")
        main, mini = text_metrics()
        self.widths = {k: max(42, round(mini(s)) + 26) for k, s in window.names.items()}
        self.chapters = []
        left = 0.0
        for i in CHAPTERS:
            right = left + main(get(chapter_id(i))) + 32
            span = round(right) - round(left)
            window.getControl(81 + i).setWidth(span)
            self.chapters.append((round(left), span))
            left = right + 18

    def move(self, cid, end, ms=287, *, stretch=False, fresh=False, layer=None, now=None):
        if now is None:
            now = monotonic()
        old = self.targets.get(cid)
        if old and old[1] == end and not fresh and layer is None:
            return
        start = end
        if old and not fresh and not self.reduced:
            origin, dest, began, duration = old
            elapsed = min(1.0, (now - began) * 1000 / duration)
            start = dest + (origin - dest) * (1 + cos(pi * elapsed)) / 2
        self.targets[cid] = (start, end, now, ms)
        effect, y = ("zoom", 100) if stretch else ("slide", 0)
        attrs = (
            f"effect={effect} start={start:.2f},{y} end={end},{y} center=0,0 "
            f"time={ms if start != end else 1} tween=sine easing=inout condition=true"
        )
        target = cid if layer is None else cid + 100 * layer
        self.window.getControl(target).setAnimations([("Conditional", attrs)])

    def pill(self, cid, left, span, ends, ms=287):
        width = span - ends
        if cid in self.layers and self.targets[cid][1] == left and self.targets[cid + 1][1] == width:
            return
        layer = 1 - self.layers.get(cid, 1)
        now = monotonic()
        self.move(cid, left, ms, layer=layer, now=now)
        self.move(cid + 1, width, ms, stretch=True, layer=layer, now=now)
        self.move(cid + 2, width, ms, layer=layer, now=now)
        self.layers[cid] = layer
        self.window.setProperty(f"strip{cid}", str(layer))

    def chapter(self, page):
        left, span = self.chapters[CHAPTERS.index(page)]
        self.pill(202, left, span, 22, 220)

    def draw(self, shown, selected, profile):
        dlg = self.window
        tabs = preview_tabs(shown, dlg.names, profile, self.widths)
        width = sum(t[2] for t in tabs.values())
        x = 356 - width // 2
        self.pill(210, x - 3, width + 6, 36)
        new = set(shown).difference(dlg.owners["nav"])
        slots = dlg.bind("nav", shown, selected)
        for k, (title, icon, size) in tabs.items():
            slot = slots[k]
            if k == selected:
                self.pill(214, x, size, 30)
            self.move(220 + slot, x + size // 2 - 87, fresh=k in new)
            dlg.put(f"nav{slot}", title)
            dlg.put(f"nav{slot}Icon", icon)
            x += size


class Editor(xbmcgui.WindowXMLDialog):
    welcome = False
    deferred = False

    def onInit(self):
        if getattr(self, "started", False):
            return
        self.started = True
        self.commit = False
        self.properties = {}
        self.last_preview = None
        self.owners = {"line": {}, "nav": {}}
        self.strips = ROWS
        self.artwork = {}
        self.art_id = {
            p: {key: i for i, (key, _, _) in enumerate(rows)} for p, rows in self.data["rows"].items()
        }
        self.reset = False
        if self.welcome:
            self.setProperty("welcome", "1")
        self.page = CHAPTERS[0]
        self.section = "Home"
        self.appearance = "kodi"
        self.positions = [0] * len(CHAPTERS)
        self.choice = None
        self.submenu = None
        self.column = 0
        self.rows = self.getControl(90)
        self.sections = self.getControl(91)
        self.names = {k: n for k, n, _ in self.data["tabs"]}
        self.ribbon = Ribbon(self)
        self.show_page(self.page)

    def layout(self):
        d = self.data
        yield ("main", get(31805), "House", self.names[d["main"]])
        yield ("home", get(31806), "ed-sidebar", "", "", self.shown("Home"))
        for p in PAGES:
            mode = d["view"][p]
            art = get(ART_LABELS[d["art"][p]]) if mode in MODES[2:] else ""
            label = 31939 if p == "Home" and mode == "Scroller" else 31807 + MODES.index(mode)
            yield (p, self.names[p], ICONS[p], get(label), art)
        yield ("advance", get(31931), "Rows3", get(ADVANCE[d["advance"]]))

    def shown(self, p):
        return next(v for k, n, v in self.data["tabs"] if k == p)

    def scopes(self):
        return [p for p in PAGES if self.data["view"][p] in MODES[2:] and self.shown(p)]

    def current(self):
        return self.data["tabs"] if self.page == 1 else self.data["rows"][self.section]

    def items(self):
        d = self.data
        if self.choice:
            yield ("back", self.pending_title, "ArrowLeft")
            yield from self.choice
        elif self.page == 0:
            yield from self.layout()
        elif self.page in (1, 2):
            if self.page == 2:
                if not self.scopes():
                    yield ("empty", get(31819), "Rows3")
                    return
                yield ("scope", get(31845), "Rows3", self.names[self.section])
                if self.section == "Home":
                    yield ("types", get(31898), "Images")
            for k, name, on in self.current():
                yield (k, name, "", "", "", on)
            if self.page == 1 and len(d["folders"]) < len(FOLDERS):
                yield ("addFolder", get(31878), "Folder", f'{len(d["folders"])} / {len(FOLDERS)}')
        elif self.page == 3:
            palette = d["palette"]
            yield ("palette", get(31751), "Palette", "Slate" if palette == "Vert" else palette)
            yield ("name", get(31815), "Users", "", "", d["name"])
            yield ("flatBar", get(31872), "ed-sidebar", get(FINISHES[d["flatBar"]]))
            if d["flatBar"] != "glass":
                yield ("alphaBar", get(31926), "SlidersHorizontal", get(TRANSPARENCY[d["alphaBar"]]))
            yield ("flatButtons", get(31873), "LayoutGrid", get(FINISHES[d["flatButtons"]]))
            if d["flatButtons"] != "glass":
                yield ("alphaButtons", get(31927), "SlidersHorizontal", get(TRANSPARENCY[d["alphaButtons"]]))
            yield ("audio", get(31861), "AudioWaveform", get(31862 if d["audio"] == 1 else SOUNDS[d["audio"]]))
            if xbmc.getCondVisibility("System.HasAddon(resource.uisounds.ink)"):
                yield ("pack", get(31816), "AudioWaveform", PACKS.get(d["pack"], d["pack"]))
        elif self.page == 5:
            yield ("background", get(31817), "Monitor", "", "", d["background"])
            if d["background"]:
                yield ("mini", get(31918), "Images", get(MINI[d["mini"]]))
            yield ("musicPill", get(31919), "AudioWaveform", "", "", d["musicPill"])
            if d["musicPill"]:
                yield ("musicArt", get(31920), "Disc3", get(MUSIC_ART[d["musicArt"]]))
        else:
            if d["borders"] in BORDER_LABELS:
                app = self.appearance
                local = app == "kodi"
                colour = d["palette"] if local else THEMES.get(d[app + "Palette"], get(44384))
                edge = d["borders"] if local else d[app + "Borders"]
                yield ("target", get(44383), "Monitor", APP_NAMES[app])
                yield ("appTheme", get(44385), "Palette", colour)
                yield ("appBorders", get(44374), "LayoutGrid", get(BORDER_LABELS.get(edge,44384)))
            yield ("custom", get(31899), "ListPlus", str(len(d["userRows"])))
            yield ("weeks", get(31818), "Clock3", label_age(d["weeks"], get))
            if not self.welcome:
                yield ("reset", get(31711), "RotateCcw")

    def fill(self, item, idx):
        k, title, icon, value, art, toggle = (*self.entries[idx], "", "", "", None)[:6]
        item.setLabel(title)
        moving = not self.choice and self.page in (1, 2) and k not in ("scope", "types", "empty", "addFolder")
        fixed = moving and self.page == 1 and idx == 0
        props = {
            "symbol": "abyss/" + icon + ".png" if icon else "",
            "value": value or "",
            "move": moving,
            "palette": k if self.choice and self.origin == "palette" else value if k == "palette" else "",
            "art": art or "",
            "fixed": fixed,
            "picked": bool(self.choice and k == self.selected),
            "toggle": ("on" if toggle else "off") if isinstance(toggle, bool) and not fixed else "",
            "Up": moving and idx > 1 + int(self.page == 2 and self.section == "Home"),
            "Down": moving and not fixed and idx + 1 < len(self.entries) and self.entries[idx+1][0] != "addFolder",
            "age": self.row_note(k) if moving else "",
        }
        for name, val in props.items():
            item.setProperty(name, ("1" if val else "") if isinstance(val, bool) else val)

    def row_note(self, key):
        if self.page == 1:
            return get(31888) if key in FOLDERS else ""
        if self.section == "Home" and row_style(self.data,key)[1]:
            return get(31894 if len(kinds(key))==1 else 31907)
        if self.section == "Home" and key in self.data["rowArt"]:
            return get(ART_LABELS[self.data["rowArt"][key]])
        return label_age(self.data["weeks"], get) if key == "Resume" else ""

    def position(self):
        if self.getFocusId() == 91:
            return 2 + self.sections.getSelectedPosition()
        return self.rows.getSelectedPosition()

    def render(self, pos, *, reload=True, previous=None, enter=True):
        self.last_preview = None
        self.entries = list(self.items())
        pos = max(0, min(pos, len(self.entries) - 1))
        split = self.page == 0 and not self.choice
        lower = split and pos >= 2
        target = self.sections if lower else self.rows
        local = pos - 2 if lower else pos
        cid = 91 if lower else 90
        if reload:
            self.put("split", int(split))
            self.rows.setHeight(138 if split else 553)
            items = [xbmcgui.ListItem() for row in self.entries]
            for i, item in enumerate(items):
                self.fill(item, i)
            # A native list loses focus while empty. Queue reset, bind,
            # selection and focus in order, after all items are ready.
            self.rows.reset()
            self.rows.addItems(items[:2] if split else items)
            if split:
                self.sections.reset()
                self.sections.addItems(items[2:])
                if lower:
                    self.rows.selectItem(1)
        else:
            # Rebind just the changed row, or the two neighbours on reorder.
            for i in (pos,) if previous is None else (previous, pos):
                self.fill(self.rows.getListItem(i), i)
        if reload or target.getSelectedPosition() != local:
            target.selectItem(local)
        if enter and (reload or self.getFocusId() != cid):
            self.setFocusId(cid)
        self.preview(pos)

    def show_page(self, page, enter=True):
        self.page = page
        self.submenu = None
        self.column = 0
        self.choice = None
        if self.section not in self.scopes():
            self.section = next(iter(self.scopes()), "Home")
        self.setProperty("page", str(page))
        self.ribbon.chapter(page)
        self.render(self.positions[page], enter=enter)

    def put(self, name, value):
        # Crossing the Python / GUI boundary takes Kodi's graphics lock.
        # Avoid issuing the same command again on mouse motion or key repeat.
        value = str(value)
        if self.properties.get(name) != value:
            self.properties[name] = value
            self.setProperty(name, value)

    def bind(self, name, keys, selected):
        # Keep the same native controls as the items swap positions. The
        # extra slot lets one item leave as its replacement slides in.
        capacity = 6 if name == "nav" else 4
        owners = self.owners[name]
        visible = set(keys)
        free = [i for i in range(capacity) if i not in owners.values()]
        for key in list(owners):
            if key not in visible:
                slot = owners.pop(key)
                self.put(f"{name}{slot}On", 0)
                free.append(slot)
        for pos, k in enumerate(keys):
            if k not in owners:
                owners[k] = free.pop(0)
            prefix = name + str(owners[k])
            if name == "line":
                self.put(prefix + "Pos", pos)
            self.put(prefix + "On", 1)
        self.put("selected" if name == "nav" else "rowSelected", owners.get(selected, -1))
        return owners

    def preview(self, pos=None):
        pos = self.position() if pos is None else pos
        if not 0 <= pos < len(self.entries):
            return
        key, title, *extra = self.entries[pos]
        d = self.data
        if not self.choice:
            self.positions[self.page] = pos
            if len(extra) < 3 or not extra[2]:
                self.column = 0
        marker = pos, self.column
        if marker == self.last_preview:
            return
        self.last_preview = marker
        src = self.origin if self.choice else key
        p = src if self.page == 0 and src in PAGES else self.section if self.page == 2 else d["main"]
        view, art = d["view"][p], d["art"][p]
        palette = d["palette"]
        if self.choice and key != "back":
            if src in ("main", "home", "scope"):
                p = key
                view, art = d["view"][p], d["art"][p]
            elif self.page == 0 and src in PAGES:
                if self.column:
                    art = key
                else:
                    view = key
            elif src == "palette":
                palette = key
        row_preview = src in ("custom","types","_shelf")
        if row_preview:
            p = "Home"
        mode = {"Carousel": art, "Scroller": "scroll" + art, "Grid": "grid", "List": "list"}[view]
        tour = self.page == 0 and src in PAGES and view in MODES[2:]
        if self.page == 2 or row_preview:
            mode = "rows"
            if row_preview:
                from shelves import apply_choice
                stage,src,arg,_ = self.submenu.stack[-1] if self.submenu else ("", "*" if key=="types" else "", "", "")
                if stage=="manage" and key in d["userRows"]:
                    src=key
                if stage in ("layout","type") and key!="back":
                    d = {**d, "typeArt":deepcopy(d["typeArt"]), "sizes":d["sizes"].copy(),
                         "rowArt":d["rowArt"].copy()}
                    apply_choice(d,stage,src,arg,key)
        elif self.page == 3:
            mode = "finish" if src in ("flatBar", "flatButtons", "alphaBar", "alphaButtons") else "paint"
        elif self.page == 5:
            mode = "play"
        elif self.page == 1 or src == "home":
            mode = "6"
        if src == "advance":
            mode = "advance"
            self.put("paged", int((key if key in ADVANCE else d[src]) == "page"))
        self.put("column", self.column)
        self.put("palette", palette)
        if src in ("target", "appTheme", "appBorders"):
            mode = "paint"
            app = key if src == "target" and self.choice and key in APP_NAMES else self.appearance
            tint = d.get(app + "Palette", -1)
            edge = d.get(app + "Borders", -1)
            if self.choice and key != "back":
                if src == "appTheme":
                    tint = key
                if src == "appBorders":
                    edge = key
            palette = THEMES.get(tint, d["palette"])
            self.put("palette", palette)
            self.put("borders", edge if edge != -1 else d["borders"])
        else:
            self.put("borders", d["borders"])
        self.put("library", self.names[p])
        if self.properties.get("preview") != mode:
            self.put("tour", 0)
        self.put("preview", mode)
        self.put("tour", int(tour))
        self.put("playDemo", int(mode == "play"))
        self.put("paging", int(mode == "advance"))
        music = src in ("musicPill", "musicArt")
        self.put("musicDemo", int(music))
        self.put("playing", int(d["musicPill" if music else "background"]))
        option, choices = ("musicArt", MUSIC_ART) if music else ("mini", MINI)
        self.put("mini", key if src == option and key in choices else d[option])
        for surface in ("flatBar", "flatButtons"):
            self.put(surface, key if src == surface and key in FINISHES else d[surface])
        for name in ("alphaBar", "alphaButtons"):
            self.put(name, key if src == name and key in TRANSPARENCY else d[name])
        self.put("dark", int(mode in ("grid", "list","rows")))
        self.put("scroll", int(mode.startswith("scroll")))
        self.put("tall", int(mode in ("7", "8", "scroll7", "scroll8")))
        self.put("wide", int(mode in ("5", "6", "17")))
        self.put("name", int(d["name"]))

        tabs = [k for k, n, on in d["tabs"] if on]
        if self.choice and src in ("home", "main") and key != "back":
            tabs = [p] + [t for t in tabs if t != p and not (src == "home" and t == "Home")]
        if self.page == 1 and src == "addFolder":
            tabs.append(src)
        count = min(len(tabs), 3 if d["name"] else 5)
        selected = src if self.page == 1 else p
        # When hiding a tab keep the viewport centred at their
        # insertion point rather than jumping back to Home.
        if self.page == 1 and selected not in tabs:
            at = sum(on for key, _, on in d["tabs"][:pos])
        else:
            at = tabs.index(selected) if selected in tabs else 0
        start = max(0, min(len(tabs) - count, at - count // 2))
        shown = tabs[start : start + count]
        self.put("nTabs", count)
        self.ribbon.draw(shown, tabs[min(at, len(tabs) - 1)], d["name"])

        status = self.names[p]
        if self.page == 0 and src in PAGES:
            status = get(31807 + MODES.index(view))
        elif self.page == 1:
            status = (f"{len(d['folders'])} / {len(FOLDERS)}" if src == "addFolder"
                      else f"{len(tabs)} / {len(d['tabs'])}")
        elif self.page == 2 or row_preview:
            catalog = d["rows"][p] if self.scopes() else []
            enabled = [(k, n) for k, n, on in catalog if on or (row_preview and k==src)]
            if row_preview and src=="*":
                enabled = [("*",get(31898)),("Movies",get(342)),("Shows",get(20343))]
            elif row_preview and not src:
                enabled = [(k,r["name"]) for k,r in d["userRows"].items()] or [("*",get(31899))]
            selected = next((i for i, (k, n) in enumerate(enabled) if k == src), None)
            at = selected if selected is not None else sum(1 for k, n, on in catalog[: max(0, pos - 1)] if on)
            shapes = {k:row_style(d,k) if p=="Home" else (art,"") for k,_ in enabled}
            sizes = {k:v[0] for k,v in shapes.items()}
            start = max(0, min(len(enabled) - 3, at - 1))
            length = 2 if any(sizes[k] in ("7","8") for k, _ in enabled[start:start+3]) else 3
            start = max(0, min(len(enabled) - length, at - 1))
            visible = dict(enabled[start:start+length])
            self.put("empty", int(not bool(enabled)))
            for k, slot in self.bind("line", visible, src).items():
                tag = "line" + str(slot)
                self.put(tag, visible[k])
                above = [sizes[n] for n in list(visible)[:list(visible).index(k)]]
                self.put(tag + "Size", sizes[k])
                self.put(tag + "Wide", above.count("5"))
                self.put(tag + "Tall", above.count("7"))
                self.put(tag + "Dense", above.count("17"))
                self.put(tag + "Eight", above.count("8"))
                size,mask = shapes[k]
                self.put(tag+"Mix", int(bool(mask)))
                if mask:
                    height = {"5":68,"6":56,"7":122}[size]
                    entries = d["userRows"].get(k,{}).get("items",[])
                    sequence = [item[0] if item[0] in ("movie","show","episode") else "other" for item in entries]
                    if not sequence or len(set(sequence))==1:
                        sequence = list(kinds(k))
                    x = 0
                    for i in range(10):
                        cell = tag+"Cell"+str(i)
                        shape = shape_for(mask,sequence[i%len(sequence)])
                        free = "u" in mask and shape != "poster"
                        size = mixed_height(height, shape, free)
                        width = tile_width(size,shape)
                        if free:
                            shape += "Free"
                        self.put(cell,shape if x+width <= 639 else "")
                        self.ribbon.move(700+10*slot+i,x,211)
                        x += width+8
                strip_id = self.art_id[p].get(k,0) % len(self.strips)
                if self.artwork.get(slot) != strip_id:
                    self.artwork[slot] = strip_id
                    for i, scene in enumerate(self.strips[strip_id]):
                        self.put(tag + "Art" + str(i), "abyss/films/" + scene + ".png")
            status = f"{len(enabled)} / {len(catalog)}"
        elif src == "palette":
            status = palette
        elif src in ("target", "appTheme", "appBorders"):
            status = APP_NAMES[app]
        elif src == "background":
            status = get(31864 if d["background"] else 31865)
        elif src == "musicPill":
            status = ""
        elif src == "musicArt":
            status = get(MUSIC_ART.get(key, MUSIC_ART[d["musicArt"]]))
        elif src == "mini":
            status = get(MINI.get(key, MINI[d["mini"]]))
        elif src in ("flatBar", "flatButtons"):
            status = get(FINISHES.get(key, FINISHES[d[src]]))
        elif src in ("alphaBar", "alphaButtons"):
            status = get(TRANSPARENCY.get(key, TRANSPARENCY[d[src]]))
        elif src == "advance":
            status = get(ADVANCE.get(key, ADVANCE[d[src]]))
        elif src == "weeks":
            status = label_age(key if isinstance(key, int) else d["weeks"], get)
        elif src == "pack":
            status = PACKS.get(key, PACKS.get(d["pack"], ""))
        elif src == "name":
            status = xbmc.getInfoLabel("System.ProfileName") if d["name"] else ""
        elif src == "audio":
            status = ""

        hint = {
            "main": 31,
            "home": 32,
            "name": 40,
            "pack": 43,
            "background": 83,
            "mini": 84,
            "musicPill": 122,
            "musicArt": 123,
            "advance": 136,
            "alphaBar": 135,
            "alphaButtons": 138,
            "flatBar": 85,
            "flatButtons": 85,
            "audio": 42,
            "reset": 51,
            "weeks": 39,
            "scope": 50,
            "palette": 52,
        }.get(src, 38)
        if self.page == 0 and src in PAGES:
            hint = 44 if self.column else {"Grid": 35, "List": 36, "Carousel": 33, "Scroller": 34}[view]
        elif self.page == 1:
            hint = 86 if src in FOLDERS or src == "addFolder" else 48 if pos == 0 else 37
        elif self.page == 2 and self.section == "Home" and src not in ("empty", "scope"):
            hint = 87
        elif self.page == 2 and src == "Resume":
            hint = 39
        elif self.page == 2 and not self.scopes():
            hint = 67
        if row_preview:
            hint = 108 if src=="*" else 110 if src and row_style(d,src)[1] else 109
            if not src:
                status = str(len(d["userRows"]))
            if src and src in shapes:
                size,mask = shapes[src]
                status = get(SIZES[size]) if mask else get(ART_LABELS[size])
            if stage == "layout" or (stage == "row" and key == "layout"):
                hint = 110 if row_style(d,src)[1] else 115
            elif stage == "type" or (stage == "row" and key.startswith("type.")):
                hint = 108
            elif stage == "folders" or (stage == "row" and key == "folders"):
                hint, status = 117, str(len(d["exclude"].get(src,[])))
            elif stage == "row" and key == "match":
                hint, status = 137, ""
            elif stage == "row" and key == "seen":
                hint, status = 116, ""
            elif stage == "age" or (stage == "row" and key == "age"):
                hint = 39
            if stage == "type" and key in SHAPES:
                status = get(SHAPES[key])
            elif stage == "row" and key.startswith("type."):
                rule = d["typeArt"].get(src,{}).get(key.split(".")[1],"inherit")
                status = get(SHAPES[rule])
            elif stage == "age":
                status = label_age(key,get) if key in WEEKS else ""
        heading = self.pending_title if self.choice else title
        self.put("summary", heading)
        self.put("hint", get(44375 if src == "appBorders" else 44387 if src in ("target", "appTheme") else 31800 + hint))
        self.put("status", "" if status == heading else status)
        movable = self.page in (1, 2) and key not in ("scope", "types", "empty", "addFolder") and not self.choice
        locked = movable and self.page == 1 and pos == 0
        self.put("ok", "" if locked or key == "empty" else get(31847 if movable and key != "Resume" and key not in FOLDERS and self.page != 2 else 31825))
        self.put(
            "arrows",
            get(31826)
            if movable and not locked
            else get(31846)
            if not self.choice and len(extra) > 2 and extra[2]
            else "",
        )

    def pick(self, key, title, choices, current, focus=""):
        self.origin = key
        self.pending_title = title
        self.choice = list(choices)
        self.selected = current
        self.render(next((i + 1 for i, v in enumerate(self.choice) if v[0] == (focus or current)), 1))

    def back(self, *, leave=False):
        if self.choice and not leave:
            if self.origin=="_shelf":
                self.submenu.pop()
                return
            self.choice = None
            self.render(self.positions[self.page])
        elif self.data == self.original or xbmcgui.Dialog().yesno(get(31705), get(31719)):
            self.deferred = True
            self.close()

    def accept(self, value):
        k, d = self.origin, self.data
        if k == "target":
            self.appearance = value
        elif k in ("appTheme", "appBorders"):
            if self.appearance == "kodi":
                if k == "appTheme":
                    d["palette"] = THEMES[value]
                else:
                    d["borders"] = value
            else:
                d[self.appearance + ("Palette" if k == "appTheme" else "Borders")] = value
        elif k in ("main", "home"):
            d["main"] = value
            d["tabs"] = pages_of(d["tabs"], value)
            if k == "home":
                next(row for row in d["tabs"] if row[0] == "Home")[2] = False
        elif self.page == 2 and self.section == "Home" and k != "scope":
            if value == "toggle":
                if not self.toggle(k):
                    return
            elif value == "inherit":
                d["rowArt"].pop(k, None)
            elif value in ART:
                d["rowArt"][k] = value
            else:
                d["weeks"] = value
        elif k in FOLDERS:
            if value == "remove":
                del d["folders"][k]
                d["tabs"] = [t for t in d["tabs"] if t[0] != k]
            elif value == "toggle":
                self.toggle(k)
            elif not self.folder(k, rename=value == "rename"):
                return
        elif k in PAGES:
            d["art" if self.column else "view"][k] = value
        elif k == "scope":
            self.section = value
        elif k == "Resume":
            if value == "toggle":
                next(row for row in self.current() if row[0] == "Resume")[2] ^= True
            else:
                d["weeks"] = value
        else:
            d[k] = value
        self.choice = None
        self.render(self.positions[self.page])

    def toggle(self, key):
        row = next(r for r in self.current() if r[0] == key)
        if key.startswith("g") and not row[2]:
            from genres import SLOTS
            if sum(k.startswith("g") and on for k, _, on in self.current()) >= SLOTS:
                xbmcgui.Dialog().notification(get(31705), get(31742))
                return False
        row[2] = not row[2]
        return True

    def folder(self, key, *, rename=False):
        from urllib.parse import unquote
        data = self.data
        label, path = data["folders"].get(key, ("", ""))
        if not rename:
            selected = xbmcgui.Dialog().browseSingle(0, get(31878), "video", "", False, False, path)
            if not selected or selected == path:
                return False
            path = selected
            label = unquote(path.rstrip("/\\").split("/")[-1].split("\\")[-1])
            if "@" in label or not label:
                label = get(31888)
        if rename:
            label = xbmcgui.Dialog().input(get(31880), label).strip()
            if not label:
                return False
        label = " ".join(label.replace("[", "(").replace("]", ")").replace("$", "").split())[:64]
        if not label:
            return False
        if key not in data["folders"]:
            data["tabs"].append([key, label, True])
        else:
            next(row for row in data["tabs"] if row[0] == key)[1] = label
        data["folders"][key] = [label, path]
        self.names[key] = label
        self.ribbon.widths[key] = max(42, round(text_metrics()[1](label)) + 26)
        return True

    def activate(self):
        pos = self.position()
        if not 0 <= pos < len(self.entries):
            return
        k, title, *_rest = self.entries[pos]
        d = self.data
        if self.choice:
            if k == "back":
                self.back()
            elif self.origin=="_shelf":
                self.submenu.choose(k)
            else:
                self.accept(k)
        elif k == "empty":
            return
        elif k == "addFolder":
            slot = next((f for f in FOLDERS if f not in d["folders"]), None)
            if slot and self.folder(slot):
                self.render(pos)
        elif k in FOLDERS:
            self.pick(k, title, [("toggle", get(31847)), ("rename", get(31880)),
                                 ("change", get(31879)), ("remove", get(31881))], "toggle")
        elif k=="custom" or (self.page==2 and self.section=="Home" and k!="scope"):
            from shelves import ShelfMenu
            self.submenu = ShelfMenu(self)
            if k=="custom":
                self.submenu.open("manage")
            else:
                self.submenu.open("row","*" if k=="types" else k)
        elif self.page in (1, 2) and k not in ("scope", "Resume"):
            if self.page == 1 and not pos:
                return
            if self.toggle(k):
                self.render(pos, reload=False)
        elif k == "scope":
            self.pick(k, title, [(p, self.names[p]) for p in self.scopes()], self.section)
        elif k == "home" and d["main"] != "Home":
            row = next(row for row in d["tabs"] if row[0] == "Home")
            row[2] = not row[2]
            self.render(pos, reload=False)
        elif k in ("main", "home"):
            self.pick(k, get(31805), [(p, self.names[p]) for p in PAGES[int(k == "home") : 4]], d["main"])
        elif k in PAGES:
            if self.column:
                self.pick(
                    k, title + " · " + get(31814), [(a, get(label)) for a,label in ART_LABELS.items()], d["art"][k]
                )
            else:
                self.pick(
                    k,
                    title,
                    [(m, get(31939 if k == "Home" and m == "Scroller" else 31807 + i)) for i, m in enumerate(MODES) if i >= 2 or k != "Home"],
                    d["view"][k],
                )
        elif k in ("weeks", "Resume"):
            choices = [(w, label_age(w, get)) for w in WEEKS]
            if k == "Resume":
                choices.insert(0, ("toggle", get(31847)))
            self.pick(k, title, choices, d["weeks"])
        elif k == "target":
            self.pick(k, title, APP_NAMES.items(), self.appearance)
        elif k in ("appTheme", "appBorders"):
            colour = k == "appTheme"
            choices = list(THEMES.items()) if colour else [(v, get(text)) for v, text in BORDER_LABELS.items()]
            if self.appearance == "kodi":
                selected = next((v for v, label in THEMES.items() if label == d["palette"]), 1) if colour else d["borders"]
            else:
                choices.insert(0, (-1, get(44384)))
                selected = d[self.appearance + ("Palette" if colour else "Borders")]
            self.pick(k, title, choices, selected)
        elif k == "palette":
            self.pick(k, title, [(name, name) for name in THEMES.values()], d[k])
        elif k in ("alphaBar", "alphaButtons", "advance"):
            options = ADVANCE if k == "advance" else TRANSPARENCY
            self.pick(k, title, [(mode, get(name)) for mode, name in options.items()], d[k])
        elif k in ("flatBar", "flatButtons"):
            self.pick(k, title, [(mode, get(name)) for mode, name in FINISHES.items()], d[k])
        elif k in ("mini", "musicArt"):
            choices = MINI if k == "mini" else MUSIC_ART
            self.pick(k, title, [(key, get(label)) for key,label in choices.items()], d[k])
        elif k in ("background", "musicPill", "name"):
            d[k] = not d[k]
            self.render(pos, reload=k != "name")
        elif k == "audio":
            self.pick(k, title, [(i, get(t)) for i, t in enumerate(SOUNDS)], d[k])
        elif k == "pack":
            self.pick(k, title, PACKS.items(), d[k])
        elif k == "reset" and xbmcgui.Dialog().yesno(get(31705), get(31712)):
            self.reset = True
            self.close()

    def onClick(self, cid):
        if 81 <= cid < 81 + len(CHAPTERS):
            if self.page != cid - 81 or self.choice:
                self.show_page(cid - 81)
            else:
                self.setFocusId(91 if self.page == 0 and self.positions[0] >= 2 else 90)
        elif cid in (90, 91):
            self.activate()
        elif cid == 93:
            self.back(leave=self.welcome)
        elif cid == 94:
            if self.choice and self.origin!="_shelf":
                self.activate()
                return
            if self.choice:
                stage,k,arg,_ = self.submenu.stack[-1]
                if stage in ("layout","type","age") and self.entries[self.position()][0]!="back":
                    self.activate()
            self.commit = True
            self.close()

    def onFocus(self, cid):
        if not hasattr(self, "entries"):
            return
        if 81 <= cid < 81 + len(CHAPTERS) and self.page != cid - 81:
            self.show_page(cid - 81, enter=False)
        elif cid in (90, 91):
            self.preview()

    def onAction(self, action):
        code = action.getId()
        if code in (10, 92, 110):
            self.back()
            return
        focus = self.getFocusId()
        if focus in (90, 91):
            if code not in (1, 2, 3, 4, 5, 6, 104, 105, 107, 159, 160):
                return
            pos = self.position()
            if not 0 <= pos < len(self.entries):
                return
            if code in (1, 2) and not self.choice:
                if self.page in (1, 2) and self.entries[pos][0] not in ("empty", "scope", "types", "addFolder"):
                    rows = self.current()
                    start = pos - (1 + int(self.section == "Home") if self.page==2 else 0)
                    end = start + (-1 if code == 1 else 1)
                    if min(start, end) >= int(self.page == 1) and max(start, end) < len(rows):
                        rows[start], rows[end] = rows[end], rows[start]
                        # selectItem queues a Kodi message. Re-reading the position
                        # here would render the previous selection over the new one.
                        self.render(pos + end - start, reload=False, previous=pos)
                        return
                elif self.page == 0 and len(self.entries[pos]) == 5:
                    self.column = code - 1
            self.preview()


def save_rows(d, store):
    # XML conditionally instantiates only one native list for each provider.
    # Pin a genre preference to its stable name, never to its temporary slot.
    rows = d["rows"]["Home"]
    overrides = d["rowArt"]
    store("Abyss.RowArt", pack(overrides))
    from urllib.parse import quote
    for field in ("sizes","typeArt","userRows","exclude"):
        store("Abyss."+field[0].upper()+field[1:],pack(d.get(field,{})))
    store("Abyss.FreeRows", pack(dict.fromkeys(sorted(d.get("freeRows", ())), 1)))
    hidden = d.get("hidden",set())
    store("Abyss.Hidden",pack(dict.fromkeys(sorted(hidden),1)))
    base = d["art"]["Home"]
    visible = set()
    index = 0
    for key, _, enabled in rows:
        kind = key
        if key.startswith("g"):
            if not enabled:
                continue
            kind = f"Genre{index}"
            index += 1
        value,mask = row_style(d,key)
        store("Abyss.Rail" + kind, value if value!=base or key in overrides else "")
        if kind.startswith("Genre"):
            store("Abyss.User" + kind,"1" if key.startswith("g:") else "")
        store("Abyss.Mix" + kind,mask)
        store("Abyss.Seen" + kind,"1" if key in hidden else "")
        store("Abyss.Skip" + kind,"|".join(quote(path,safe="") for path in d.get("exclude",{}).get(key,[])))
        if enabled:
            visible.add(value or base)
    from genres import SLOTS
    for i in range(index, SLOTS):
        for field in ("Rail","Mix","Seen","Skip","User"):
            store(f"Abyss.{field}Genre{i}", "")
    visible.add(base)
    stride = max(visible, key=lambda n: FORMATS[int(n)][1], default=base)
    store("Abyss.Stride", stride if len(visible)>1 or stride != base else "")


def open_editor(read, save, store, root, *, welcome=False):
    dlg = Editor("InkConfigure.xml", str(root), "Default", "1080i")
    dlg.welcome = welcome
    dlg.data = options(read)
    dlg.original = deepcopy(dlg.data)
    dlg.doModal()
    # doModal returns when close starts. IsActive is already false during
    # the closing animation, but the window manager still owns this dialog.
    # Let Kodi remove it before a palette, reset or layout reload destroys it.
    monitor = xbmc.Monitor()
    while xbmc.getCondVisibility("Window.IsVisible(InkConfigure.xml)"):
        if monitor.waitForAbort(0.016):
            return
    reset_requested, commit, deferred = dlg.reset, dlg.commit, dlg.deferred
    d, old = dlg.data, dlg.original
    del dlg
    if reset_requested:
        xbmc.executebuiltin("RunScript(skin.abyss,reset)")
        return
    if not commit or d == old:
        return commit or deferred
    if d.get("pack") != old.get("pack") and not activate_sounds(d["pack"]):
        xbmcgui.Dialog().ok(get(257), get(31816) + " · " + PACKS.get(d["pack"], ""))
        return False
    palette_changed = d["palette"] != old["palette"]
    zones = {}
    if d["tabs"] != old["tabs"]:
        zones["Tab"] = d["tabs"]
    if d["rows"]["Home"] != old["rows"]["Home"]:
        zones["Row"] = d["rows"]["Home"]
    if any(d[k] != old[k] for k in d if k != "palette"):
        for p in PAGES:
            store(setting(p, "Artwork"), d["art"][p] if d["art"][p] != default_art(p) else "")
            if p != "Home":
                store(setting(p, "View"), d["view"][p] if d["view"][p] != "Grid" else "")
                for i, (k, n, on) in enumerate(d["rows"][p]):
                    store(setting(p, "RowOrder" + str(i)), k if k != EXTRA[p][i][0] else "")
                    setflag(setting(p, "Row" + k), not on)
        setflag("Abyss.PageScroll", d["advance"] == "page")
        setflag("Abyss.Scroller", d["view"]["Home"] == "Scroller")
        setflag("Abyss.FavouriteLines", d["view"]["Favourites"] == "List")
        setflag("Abyss.PauseOnExit", not d["background"])
        setflag("Abyss.HideMusicPill", not d["musicPill"])
        setflag("Abyss.NoAlbum", d["musicArt"] == "none")
        for part in ("Bar", "Buttons"):
            alpha = d["alpha" + part]
            store("Abyss.Alpha" + part, "" if alpha == "low" else alpha)
            mode = d["flat" + part]
            setflag("Abyss.Grey" + part, mode == "grey")
            setflag("Abyss.Flat" + part, mode != "glass")
        store("Abyss.Thumbnail", "" if d["mini"] == "video" else d["mini"])
        if d["mini"] != old["mini"] or d["background"] != old["background"]:
            xbmcgui.Window(10000).setProperty("Abyss.InsetChanged", "1")
        if d["folders"] != old["folders"]:
            store("Abyss.Folders", pack(d["folders"]))
        if any(d[k] != old[k] for k in ("rowArt","typeArt","sizes","userRows","hidden","exclude","rows","art","freeRows")):
            save_rows(d, store)
        if d["name"] != old["name"]:
            store("Abyss.ProfileName", "yes" if d["name"] else "no")
        store("Abyss.Weeks", str(d["weeks"]) if d["weeks"] != 12 else "")
        store("Abyss.Start", d["main"] if d["main"] != "Home" else "")
        if old["audio"] != d["audio"]:
            rpc("Settings.SetSettingValue", setting="audiooutput.guisoundmode", value=d["audio"])
        save(zones, refresh_now=False)
        if any(d[k] != old[k] for k in ("flatBar", "flatButtons", "alphaBar", "alphaButtons")):
            xbmcgui.Window(10000).setProperty("Abyss.FinishChanged", "1")
        if any(d[k] != old[k] for k in ("name", "view", "art", "main", "weeks", "rows", "tabs", "folders","rowArt","typeArt","sizes","userRows","hidden","exclude","freeRows","advance")):
            home = xbmcgui.Window(10000)
            home.setProperty("Abyss.RefreshGenres", "1")
            home.setProperty("Abyss.Reflow", "1")
            xbmc.executebuiltin("ActivateWindow(Home)", True)
            # Both Kodi colour settings trigger a full reload on their own.
            if not palette_changed:
                xbmc.executebuiltin("ReloadSkin()", True)
    for key, setting_id in APP_KEYS.items():
        if d[key] != old[key]:
            rpc("Settings.SetSettingValue", setting=setting_id, value=d[key])
    if d["borders"] != old["borders"]:
        rpc("Settings.SetSettingValue", setting="cb1.windowborders", value=d["borders"])
    if palette_changed:
        return apply_theme(d["palette"])
    return True


def reset(store):
    if sound("cb1.windowborders", None) is not None:
        for field, app_id in APP_KEYS.items():
            value = 2 if field in ("studioBorders", "mediaBorders") else -1
            rpc("Settings.SetSettingValue", setting=app_id, value=value)
        rpc("Settings.SetSettingValue", setting="cb1.windowborders", value=2)
    for p in PAGES:
        for key in ("Artwork", "View"):
            store(setting(p, key), "")
        for i, (name, _) in enumerate(EXTRA.get(p, ())):
            store(setting(p, "RowOrder" + str(i)), "")
            setflag(setting(p, "Row" + name), False)
    for key in ("Abyss.Start", "Abyss.Weeks", "Abyss.ProfileName"):
        store(key, "")
    from genres import SLOTS
    for key in ("AlphaBar","AlphaButtons","FreeRows","RowArt","Stride","Thumbnail","Folders","UserRows","Sizes","TypeArt","Hidden","Exclude"):
        store("Abyss." + key, "")
    for key in (*("Genre" + str(i) for i in range(SLOTS)), "Movies", "Resume", "Episodes", "Shows",
                "TV", "DVR", "Music", "Favourites"):
        for field in ("Rail","Mix","Seen","Skip","User"):
            store("Abyss."+field+key, "")
    for key in ("Abyss.PageScroll", "Abyss.FavouriteLines", "Abyss.Background", "Abyss.PauseOnExit",
                "Abyss.HideMusicPill", "Abyss.NoAlbum",
                "Abyss.FlatBar", "Abyss.FlatButtons", "Abyss.GreyBar", "Abyss.GreyButtons"):
        setflag(key, False)
