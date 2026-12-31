# SPDX-License-Identifier: GPL-2.0-or-later
"""Profile-local draft for the Kodi layout editor. No writes during previews."""

import xbmc
import xbmcgui
from copy import deepcopy
from views import PAGES, EXTRA, MODES, ART, WEEKS, setting, pages_of, base_mode, label_age
from sheets_runtime import rpc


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
    return dict(
        view=mode,
        art=art,
        main=main,
        tabs=pages_of(tabs, main),
        rows=rows,
        name=name,
        weeks=weeks,
        background=has("Abyss.Background"),
        audio=sound("audiooutput.guisoundmode", 0),
        pack=sound("lookandfeel.soundskin", ""),
    )


SOUNDS = (34123, 34121, 34122)
PACKS = {"resource.uisounds.ink": "Ink", "resource.uisounds.kodi": "Kodi"}
ICONS = dict(Home="LayoutGrid", Movies="ListVideo", Shows="Tv", Favourites="Heart", Sets="Grid3X3")


class Editor(xbmcgui.WindowXMLDialog):
    def onInit(self):
        if getattr(self, "started", False):
            return
        self.started = True
        self.commit = False
        self.theme = False
        self.reset = False
        self.page = 0
        self.section = "Home"
        self.positions = [0] * 5
        self.choice = None
        self.column = 0
        self.rows = self.getControl(90)
        self.names = dict((k, n) for k, n, _ in self.data["tabs"])
        self.show_page(0)

    def layout(self):
        d = self.data
        yield ("main", get(31805), "LayoutGrid", self.names[d["main"]])
        yield ("home", get(31806), "Rows3", "", "", self.shown("Home"))
        for p in PAGES:
            mode = d["view"][p]
            art = get(31811 + ART.index(d["art"][p])) if mode in MODES[2:] else ""
            yield (p, self.names[p], ICONS[p], get(31807 + MODES.index(mode)), art)

    def shown(self, p):
        return next(v for k, n, v in self.data["tabs"] if k == p)

    def scopes(self):
        return [p for p in PAGES if self.data["view"][p] in MODES[2:] and self.shown(p)] or ["Home"]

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
                yield ("scope", get(31845), "Rows3", self.names[self.section])
            for k, name, on in self.current():
                yield (k, name, "", "", "", on)
        elif self.page == 3:
            from sheets_runtime import current_theme

            palette = current_theme()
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
        moving = not self.choice and self.page in (1, 2) and k != "scope"
        fixed = moving and self.page == 1 and idx == 0
        props = {
            "symbol": "abyss/" + icon + ".png" if icon else "",
            "value": value or "",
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

    def render(self, pos, *, reload=True):
        self.entries = list(self.items())
        pos = max(0, min(pos, len(self.entries) - 1))
        if reload:
            self.rows.reset()
            items = [xbmcgui.ListItem() for row in self.entries]
            for i, item in enumerate(items):
                self.fill(item, i)
            self.rows.addItems(items)
        else:
            for i in range(len(self.entries)):
                self.fill(self.rows.getListItem(i), i)
        self.rows.selectItem(pos)
        self.setFocusId(90)
        self.preview(pos)

    def show_page(self, page):
        self.page = page
        self.column = 0
        self.choice = None
        if self.section not in self.scopes():
            self.section = self.scopes()[0]
        self.setProperty("page", str(page))
        self.render(self.positions[page])

    def preview(self, pos=None):
        pos = self.rows.getSelectedPosition() if pos is None else pos
        if not 0 <= pos < len(self.entries):
            return
        key, label, *extra = self.entries[pos]
        d = self.data
        if not self.choice:
            self.positions[self.page] = pos
            if len(extra) < 3 or not extra[2]:
                self.column = 0
        src = self.origin if self.choice else key
        p = src if self.page == 0 and src in PAGES else self.section if self.page == 2 else d["main"]
        view, art = d["view"][p], d["art"][p]
        if self.choice and key != "back":
            if src == "main" or src == "scope":
                p = key
                view, art = d["view"][p], d["art"][p]
            elif src in PAGES:
                if self.column:
                    art = key
                else:
                    view = key
        mode = {"Carousel": art, "Scroller": "scroll" + art, "Grid": "grid", "List": "list"}[view]
        if self.page == 2:
            mode = "rows"
        self.setProperty("column", str(self.column))
        self.setProperty("preview", mode)
        self.setProperty("dark", "1" if mode not in ART else "")
        name = d["name"]
        self.setProperty("name", "1" if name else "")
        tabs = [k for k, n, on in d["tabs"] if on]
        count = 3 if name else 5
        selected = src if self.page == 1 else p
        at = tabs.index(selected) if selected in tabs else 0
        start = max(0, min(len(tabs) - count, at - count // 2))
        self.setProperty("highlight", str(at - start))
        for i in range(count):
            self.setProperty("tab" + str(i), self.names[tabs[start + i]] if start + i < len(tabs) else "")
        rows = [n for k, n, on in d["rows"][p] if on]
        idx = rows.index(label) if label in rows else 0
        start = max(0, min(len(rows) - 3, idx - 1))
        for i in range(3):
            title = rows[start + i] if start + i < len(rows) else ""
            if self.getProperty("row" + str(i)) != title:
                self.setProperty("row" + str(i), title)
                self.setProperty("pulse" + str(i), "0" if self.getProperty("pulse" + str(i)) == "1" else "1")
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
        self.setProperty("summary", self.pending_title if self.choice else label)
        self.setProperty("hint", get(31800 + hint))
        self.setProperty(
            "status", self.names[p] if self.page != 0 or src not in PAGES else get(31807 + MODES.index(view))
        )
        hintkey = 31825
        if not self.choice and self.page in (1, 2) and key != "scope":
            hintkey = 31847
        legend = "OK   " + get(hintkey)
        if hintkey == 31847 or (not self.choice and len(extra) > 2 and extra[2]):
            legend += "       ←   →   " + get(31826 if hintkey == 31847 else 31846)
        self.setProperty("legend", legend + "       ·       " + get(31824))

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
        pos = self.rows.getSelectedPosition()
        if not 0 <= pos < len(self.entries):
            return
        k, title, *rest = self.entries[pos]
        d = self.data
        if self.choice:
            if k == "back":
                self.back()
            else:
                self.accept(k)
        elif self.page in (1, 2) and k != "scope" and k != "Resume":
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
            self.theme = True
            self.close()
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
        elif cid == 90:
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
        if getattr(self, "started", False) and cid == 90 and hasattr(self, "entries"):
            self.preview()

    def onAction(self, action):
        code = action.getId()
        if code in (10, 92, 110):
            self.back()
            return
        focus = self.getFocusId()
        if focus == 90:
            pos = self.rows.getSelectedPosition()
            if not 0 <= pos < len(self.entries):
                return
            if code in (1, 2) and not self.choice:
                if self.page in (1, 2):
                    rows = self.current()
                    start = pos - int(self.page == 2)
                    end = start + (-1 if code == 1 else 1)
                    if min(start, end) >= int(self.page == 1) and max(start, end) < len(rows):
                        rows[start], rows[end] = rows[end], rows[start]
                        self.render(pos + end - start, reload=False)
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
    if dlg.reset:
        xbmc.executebuiltin("RunScript(skin.abyss,reset)")
        return
    if not (dlg.commit or dlg.theme):
        return
    d, old = dlg.data, dlg.original
    zones = {}
    if d["tabs"] != old["tabs"]:
        zones["Tab"] = d["tabs"]
    if d["rows"]["Home"] != old["rows"]["Home"]:
        zones["Row"] = d["rows"]["Home"]
    if d != old:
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
            xbmc.executebuiltin("ReloadSkin()", True)
    if dlg.theme:
        xbmc.executebuiltin("RunScript(skin.abyss,palette)")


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
