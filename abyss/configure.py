# SPDX-License-Identifier: GPL-2.0-or-later
"""Profile-local draft for the Kodi layout editor. No writes during previews."""

from copy import deepcopy

import xbmc
import xbmcgui
from sheets_runtime import THEMES, apply_theme, current_theme, rpc
from views import ART, EXTRA, MODES, PAGES, ROWS, WEEKS, base_mode, label_age, pages_of, setting


def get(key):
    return xbmc.getLocalizedString(key) if isinstance(key, int) else key


def text(key):
    return xbmc.getInfoLabel("Skin.String(" + key + ")")


def has(key):
    return xbmc.getCondVisibility("Skin.HasSetting(" + key + ")")


def setflag(key, value):
    if has(key) != value:
        xbmc.executebuiltin("Skin." + ("SetBool" if value else "Reset") + "(" + key + ")", True)


def sound(key, fallback):
    return rpc("Settings.GetSettingValue", setting=key).get("value", fallback)


def options(read):
    mode = {p: text(setting(p, "View")) or base_mode(p) for p in PAGES}
    for p in PAGES:
        if mode[p] not in MODES:
            mode[p] = base_mode(p)
    mode["Home"] = "Scroller" if has("Abyss.Scroller") else "Carousel"
    if mode["Favourites"] in MODES[:2]:
        mode["Favourites"] = "List" if has("Abyss.FavouriteLines") else "Grid"
    art = {p: text(setting(p, "Artwork")) or "6" for p in PAGES}
    for p in PAGES:
        if art[p] not in ART:
            art[p] = "6"
    tabs = read("Tab")
    main = text("Abyss.Start") or "Home"
    if main not in PAGES[:4]:
        main = "Home"
    rows = {"Home": read("Row")}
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
        "background": has("Abyss.Background"),
        "audio": sound("audiooutput.guisoundmode", 0),
        "palette": current_theme(),
        "pack": sound("lookandfeel.soundskin", ""),
    }


SOUNDS = (34123, 34121, 34122)
PACKS = {"resource.uisounds.ink": "Ink", "resource.uisounds.kodi": "Kodi"}
ICONS = {"Home": "House", "Movies": "ed-movie", "Shows": "Tv", "Favourites": "Heart", "Sets": "ed-collection"}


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


def preview_tab(key, title):
    from excerpt import advance

    if advance(title, 15) > 74 and key in PREVIEW_ICONS:
        return "", f"abyss/{PREVIEW_ICONS[key]}.png"
    return title, ""


class Editor(xbmcgui.WindowXMLDialog):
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
        self.page = 0
        self.section = "Home"
        self.positions = [0] * 5
        self.choice = None
        self.column = 0
        self.rows = self.getControl(90)
        self.sections = self.getControl(91)
        self.names = {k: n for k, n, _ in self.data["tabs"]}
        self.show_page(0)

    def layout(self):
        d = self.data
        yield ("main", get(31805), "House", self.names[d["main"]])
        yield ("home", get(31806), "Rows3", "", "", self.shown("Home"))
        for p in PAGES:
            mode = d["view"][p]
            art = get(31811 + ART.index(d["art"][p])) if mode in MODES[2:] else ""
            yield (p, self.names[p], ICONS[p], get(31807 + MODES.index(mode)), art)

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
            for value, name in self.choice:
                yield (value, name)
        elif self.page == 0:
            yield from self.layout()
        elif self.page in (1, 2):
            if self.page == 2:
                if not self.scopes():
                    yield ("empty", get(31819), "Rows3")
                    return
                yield ("scope", get(31845), "Rows3", self.names[self.section])
            for k, name, on in self.current():
                yield (k, name, "", "", "", on)
        elif self.page == 3:
            palette = d["palette"]
            yield ("palette", get(31751), "Palette", "Slate" if palette == "Vert" else palette)
            yield ("name", get(31815), "Users", "", "", d["name"])
            yield ("audio", get(31861), "AudioWaveform", get(31862 if d["audio"] == 1 else SOUNDS[d["audio"]]))
            if xbmc.getCondVisibility("System.HasAddon(resource.uisounds.ink)"):
                yield ("pack", get(31816), "AudioWaveform", PACKS.get(d["pack"], d["pack"]))
        else:
            yield ("weeks", get(31818), "Clock3", label_age(d["weeks"], get))
            yield ("background", get(31817), "Monitor", "", "", d["background"])
            yield ("reset", get(31711), "RotateCcw")

    def fill(self, item, idx):
        k, title, icon, value, art, toggle = (*self.entries[idx], "", "", "", None)[:6]
        item.setLabel(title)
        moving = not self.choice and self.page in (1, 2) and k not in ("scope", "empty")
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
            "Up": moving and idx > 1,
            "Down": moving and not fixed and idx + 1 < len(self.entries),
            "age": label_age(self.data["weeks"], get) if moving and k == "Resume" else "",
        }
        for name, val in props.items():
            item.setProperty(name, ("1" if val else "") if isinstance(val, bool) else val)

    def position(self):
        if self.getFocusId() == 91:
            return 2 + self.sections.getSelectedPosition()
        return self.rows.getSelectedPosition()

    def render(self, pos, *, reload=True, previous=None):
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
        if reload or self.getFocusId() != cid:
            self.setFocusId(cid)
        self.preview(pos)

    def show_page(self, page):
        self.page = page
        self.column = 0
        self.choice = None
        if self.section not in self.scopes():
            self.section = next(iter(self.scopes()), "Home")
        self.setProperty("page", str(page))
        self.render(self.positions[page])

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
            elif src in PAGES:
                if self.column:
                    art = key
                else:
                    view = key
            elif src == "palette":
                palette = key
        mode = {"Carousel": art, "Scroller": "scroll" + art, "Grid": "grid", "List": "list"}[view]
        tour = self.page == 0 and src in PAGES and view in MODES[2:]
        if self.page == 2:
            mode = "rows" + art
        elif self.page == 3:
            mode = "paint"
        elif src == "background":
            mode = "play"
        elif self.page == 1 or src == "home":
            mode = "6"
        self.put("column", self.column)
        self.put("palette", palette)
        self.put("library", self.names[p])
        if self.properties.get("preview") != mode:
            self.put("tour", 0)
        self.put("preview", mode)
        self.put("tour", int(tour))
        self.put("playDemo", int(mode == "play"))
        self.put("playing", int(d["background"]))
        self.put("dark", int(mode in ("grid", "list") or self.page == 2))
        self.put("scroll", int(mode.startswith("scroll")))
        self.put("tall", int(mode in ("7", "scroll7")))
        self.put("wide", int(mode in ("5", "6")))
        self.put("name", int(d["name"]))

        tabs = [k for k, n, on in d["tabs"] if on]
        if self.choice and src in ("home", "main") and key != "back":
            tabs = [p] + [t for t in tabs if t != p and not (src == "home" and t == "Home")]
        count = min(len(tabs), 3 if d["name"] else 5)
        selected = src if self.page == 1 else p
        at = tabs.index(selected) if selected in tabs else 0
        start = max(0, min(len(tabs) - count, at - count // 2))
        shown = tabs[start : start + count]
        self.put("nTabs", count)
        self.put("tabMargin", 5 - count)
        self.put("highlight", at - start)
        for k, slot in self.bind("nav", shown, tabs[at]).items():
            caption, icon = preview_tab(k, self.names[k])
            self.put(f"nav{slot}", caption)
            self.put(f"nav{slot}Icon", icon)

        status = self.names[p]
        if self.page == 0 and src in PAGES:
            status = get(31807 + MODES.index(view))
        elif self.page == 1:
            status = f"{len(tabs)} / {len(d['tabs'])}"
        elif self.page == 2:
            catalog = d["rows"][p] if self.scopes() else []
            enabled = [(k, n) for k, n, on in catalog if on]
            selected = next((i for i, (k, n) in enumerate(enabled) if k == src), None)
            at = selected if selected is not None else sum(1 for k, n, on in catalog[: max(0, pos - 1)] if on)
            length = 2 if art == "7" else 3
            start = max(0, min(len(enabled) - length, at - (length == 3)))
            visible = dict(enabled[start : start + length])
            self.put("empty", int(not bool(enabled)))
            for k, slot in self.bind("line", visible, src).items():
                tag = "line" + str(slot)
                self.put(tag, visible[k])
                strip_id = self.art_id[p][k] % len(self.strips)
                if self.artwork.get(slot) != strip_id:
                    self.artwork[slot] = strip_id
                    for i, scene in enumerate(self.strips[strip_id]):
                        self.put(tag + "Art" + str(i), "abyss/films/" + scene + ".png")
            status = f"{len(enabled)} / {len(catalog)}"
        elif src == "palette":
            status = palette
        elif src == "background":
            status = get(31864 if d["background"] else 31865)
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
            "background": 41,
            "audio": 42,
            "reset": 51,
            "weeks": 39,
            "scope": 50,
            "palette": 52,
        }.get(src, 38)
        if self.page == 0 and src in PAGES:
            hint = 44 if self.column else {"Grid": 35, "List": 36, "Carousel": 33, "Scroller": 34}[view]
        elif self.page == 1:
            hint = 48 if pos == 0 else 37
        elif self.page == 2 and src == "Resume":
            hint = 39
        elif self.page == 2 and not self.scopes():
            hint = 67
        heading = self.pending_title if self.choice else title
        self.put("summary", heading)
        self.put("hint", get(31800 + hint))
        self.put("status", "" if status == heading else status)
        movable = self.page in (1, 2) and key not in ("scope", "empty") and not self.choice
        locked = movable and self.page == 1 and pos == 0
        self.put("ok", "" if locked or key == "empty" else get(31847 if movable and key != "Resume" else 31825))
        self.put(
            "arrows",
            get(31826)
            if movable and not locked
            else get(31846)
            if not self.choice and len(extra) > 2 and extra[2]
            else "",
        )

    def pick(self, key, title, choices, current):
        self.origin = key
        self.pending_title = title
        self.choice = list(choices)
        self.selected = current
        self.render(next((i + 1 for i, (k, n) in enumerate(self.choice) if k == current), 1))

    def back(self):
        if self.choice:
            self.choice = None
            self.render(self.positions[self.page])
        elif self.data == self.original or xbmcgui.Dialog().yesno(get(31705), get(31719)):
            self.close()

    def accept(self, value):
        k, d = self.origin, self.data
        if k in ("main", "home"):
            d["main"] = value
            d["tabs"] = pages_of(d["tabs"], value)
            if k == "home":
                next(row for row in d["tabs"] if row[0] == "Home")[2] = False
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

    def activate(self):
        pos = self.position()
        if not 0 <= pos < len(self.entries):
            return
        k, title, *_rest = self.entries[pos]
        d = self.data
        if self.choice:
            if k == "back":
                self.back()
            else:
                self.accept(k)
        elif k == "empty":
            return
        elif self.page in (1, 2) and k not in ("scope", "Resume"):
            if self.page == 1 and not pos:
                return
            row = self.current()[pos - (self.page == 2)]
            if k.startswith("g") and not row[2]:
                from genres import SLOTS

                if sum(t.startswith("g") and on for t, n, on in self.current()) >= SLOTS:
                    xbmcgui.Dialog().notification(get(31705), get(31742))
                    return
            row[2] = not row[2]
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
                    k, title + " · " + get(31814), [(a, get(31811 + i)) for i, a in enumerate(ART)], d["art"][k]
                )
            else:
                self.pick(
                    k,
                    title,
                    [(m, get(31807 + i)) for i, m in enumerate(MODES) if i >= 2 or k != "Home"],
                    d["view"][k],
                )
        elif k in ("weeks", "Resume"):
            choices = [(w, label_age(w, get)) for w in WEEKS]
            if k == "Resume":
                choices.insert(0, ("toggle", get(31847)))
            self.pick(k, title, choices, d["weeks"])
        elif k == "palette":
            self.pick(k, title, [(name, name) for name in THEMES.values()], d[k])
        elif k in ("background", "name"):
            d[k] = not d[k]
            self.render(pos, reload=False)
        elif k == "audio":
            self.pick(k, title, [(i, get(t)) for i, t in enumerate(SOUNDS)], d[k])
        elif k == "pack":
            self.pick(k, title, PACKS.items(), d[k])
        elif k == "reset" and xbmcgui.Dialog().yesno(get(31705), get(31712)):
            self.reset = True
            self.close()

    def onClick(self, cid):
        if 81 <= cid <= 85:
            self.show_page(cid - 81)
        elif cid in (90, 91):
            self.activate()
        elif cid == 93:
            self.back()
        elif cid == 94:
            if self.choice:
                self.activate()
                return
            self.commit = True
            self.close()

    def onFocus(self, cid):
        if getattr(self, "started", False) and cid in (90, 91) and hasattr(self, "entries"):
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
                if self.page in (1, 2) and self.entries[pos][0] != "empty":
                    rows = self.current()
                    start = pos - int(self.page == 2)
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
        elif focus == 81 and code == 3 and self.page:
            self.setFocusId(81 + self.page)


def open_editor(read, save, store, root):
    dlg = Editor("InkConfigure.xml", str(root), "Default", "1080i")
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
    reset_requested, commit = dlg.reset, dlg.commit
    d, old = dlg.data, dlg.original
    del dlg
    if reset_requested:
        xbmc.executebuiltin("RunScript(skin.abyss,reset)")
        return
    if not commit or d == old:
        return
    palette_changed = d["palette"] != old["palette"]
    zones = {}
    if d["tabs"] != old["tabs"]:
        zones["Tab"] = d["tabs"]
    if d["rows"]["Home"] != old["rows"]["Home"]:
        zones["Row"] = d["rows"]["Home"]
    if any(d[k] != old[k] for k in d if k != "palette"):
        for p in PAGES:
            store(setting(p, "Artwork"), d["art"][p] if d["art"][p] != "6" else "")
            if p != "Home":
                store(setting(p, "View"), d["view"][p] if d["view"][p] != "Grid" else "")
                for i, (k, n, on) in enumerate(d["rows"][p]):
                    store(setting(p, "RowOrder" + str(i)), k if k != EXTRA[p][i][0] else "")
                    setflag(setting(p, "Row" + k), not on)
        setflag("Abyss.Scroller", d["view"]["Home"] == "Scroller")
        setflag("Abyss.FavouriteLines", d["view"]["Favourites"] == "List")
        setflag("Abyss.Background", d["background"])
        if d["name"] != old["name"]:
            store("Abyss.ProfileName", "yes" if d["name"] else "no")
        store("Abyss.Weeks", str(d["weeks"]) if d["weeks"] != 12 else "")
        store("Abyss.Start", d["main"] if d["main"] != "Home" else "")
        for key, pref in (("pack", "lookandfeel.soundskin"), ("audio", "audiooutput.guisoundmode")):
            if old[key] != d[key]:
                rpc("Settings.SetSettingValue", setting=pref, value=d[key])
        save(zones, refresh_now=False)
        if any(d[k] != old[k] for k in ("name", "view", "art", "main", "weeks", "rows", "tabs")):
            home = xbmcgui.Window(10000)
            home.setProperty("Abyss.RefreshGenres", "1")
            home.setProperty("Abyss.Reflow", "1")
            xbmc.executebuiltin("ActivateWindow(Home)", True)
            # Both Kodi colour settings trigger a full reload on their own.
            if not palette_changed:
                xbmc.executebuiltin("ReloadSkin()", True)
    if palette_changed:
        apply_theme(d["palette"])


def reset(store):
    for p in PAGES:
        for key in ("Artwork", "View"):
            store(setting(p, key), "")
        for i, (name, _) in enumerate(EXTRA.get(p, ())):
            store(setting(p, "RowOrder" + str(i)), "")
            setflag(setting(p, "Row" + name), False)
    for key in ("Abyss.Start", "Abyss.Weeks", "Abyss.ProfileName"):
        store(key, "")
    for key in ("Abyss.FavouriteLines", "Abyss.Background"):
        setflag(key, False)
