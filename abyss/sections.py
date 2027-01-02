# SPDX-License-Identifier: GPL-2.0-or-later
"""Remote editor, loaded only when opening the section preferences."""
import json
from pathlib import Path
import sys

import xbmc
import xbmcgui
import xbmcaddon

ROOT = Path(__file__).parent
CONFIG = json.loads((ROOT / "sections.json").read_text(encoding="utf-8"))


def shortcuts():
    from views import folders
    return folders(xbmc.getInfoLabel("Skin.String(Abyss.Folders)"))


def open_folder(key):
    from sheets_runtime import rpc
    item = shortcuts().get(key)
    if item:
        rpc("GUI.ActivateWindow", window="videos", parameters=[item[1], "return"])


def slots(zone):
    from genres import SLOTS
    size = len(CONFIG[zone]) + (SLOTS if zone == "Row" else 0)
    return [f"Abyss.{zone}Order{i}" for i in range(size)]


def read(zone):
    names = list(CONFIG[zone])
    stored = [xbmc.getInfoLabel(f"Skin.String({slot})") for slot in slots(zone)]
    if zone == "Tab":
        # save() leaves unchanged slots empty. Respect their position just
        # like the conditional includes that build the Kodi grouplist.
        stored = [key or default for key, default in zip(stored, names)]
    ordered = [key for key in stored if key in names]
    ordered = list(dict.fromkeys(ordered + names))
    result = []
    folders = shortcuts() if zone == "Tab" else {}
    for key in ordered:
        title, default = CONFIG[zone][key]
        if zone == "Tab" and key.startswith("Folder"):
            if key not in folders:
                continue
            title = folders[key][0]
        if isinstance(title, int):
            title = xbmc.getLocalizedString(title)
        changed = xbmc.getCondVisibility(f"Skin.HasSetting(Abyss.{zone}{key})")
        result.append([key, title, default != changed])
    if zone == "Row":
        from genres import PREFERENCE, discover, order
        try:
            return order(result, discover(), xbmc.getInfoLabel(f"Skin.String({PREFERENCE})"))
        except (ValueError, RuntimeError):
            xbmc.log("CB1 Abyss: video genres unavailable", xbmc.LOGWARNING)
    return result


def tab_order():
    names = list(CONFIG["Tab"])
    home = xbmcgui.Window(10000)
    saved = shortcuts()
    for key in names:
        if key.startswith("Folder"):
            home.setProperty("Abyss." + key, saved[key][0] if key in saved else "")
    return [names.index(name) for name, _, enabled in read("Tab") if enabled]


def store_string(key, value):
    if xbmc.getInfoLabel(f"Skin.String({key})") == value:
        return False
    command = f"Skin.SetString({key},{value})" if value else f"Skin.Reset({key})"
    xbmc.executebuiltin(command, True)
    return True


def refresh(reordered):
    xbmcgui.Window(10000).setProperty("Abyss.RefreshGenres", "1")
    # Drawer dialogs leave the current window loaded. Its conditional XML
    # includes must see the same order as the live up/down actions.
    if reordered and xbmcgui.getCurrentWindowId() in (10000, 10025, 10702, 11126, 11129):
        xbmc.executebuiltin("ReloadSkin()")


def save(draft, *, refresh_now=True):
    from genres import PREFERENCE, encode, physical
    reordered = False
    for zone, entries in draft.items():
        if zone == "Tab":
            present = {key for key, _, _ in entries}
            entries = list(entries) + [(k, "", False) for k in CONFIG[zone] if k not in present]
        if zone == "Row":
            previous = xbmc.getInfoLabel(f"Skin.String({PREFERENCE})")
            store_string(PREFERENCE, encode(entries, previous))
            entries = list(physical(entries))
        names = list(CONFIG[zone])
        for i, slot in enumerate(slots(zone)):
            default = names[i] if i < len(names) else f"Genre{i-len(names)}"
            key = entries[i][0] if i < len(entries) else default
            reordered |= store_string(slot, "" if key == default else key)
        for key, _, checked in entries:
            if key not in CONFIG[zone]:
                continue
            flag = f"Abyss.{zone}{key}"
            hidden = checked != CONFIG[zone][key][1]
            if xbmc.getCondVisibility(f"Skin.HasSetting({flag})") != hidden:
                op = "SetBool" if hidden else "Reset"
                xbmc.executebuiltin(f"Skin.{op}({flag})", True)
    if refresh_now:
        refresh(reordered)


class Sections(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.zone = "Tab"
        self.draft = {zone: read(zone) for zone in ("Tab", "Row")}
        self.initial = {z: [row[:] for row in rows] for z, rows in self.draft.items()}
        self.positions = {"Tab": 1, "Row": 0}
        self.apply = False
        self.refresh(1)
        self.setFocusId(91)

    def refresh(self, pos):
        listing = self.getControl(90)
        listing.reset()
        items = [xbmcgui.ListItem() for row in self.draft[self.zone]]
        for i, item in enumerate(items):
            self.fill(item, i)
        listing.addItems(items)
        listing.selectItem(pos)
        self.setProperty("zone", self.zone)

    def fill(self, item, i):
        rows = self.draft[self.zone]
        key, title, checked = rows[i]
        item.setLabel(title)
        item.setProperty("mark", "CircleCheck" if checked else "Circle")
        item.setProperty("fixed", "1" if key == "Home" else "")
        item.setProperty("up", "1" if i > int(self.zone == "Tab") else "")
        item.setProperty("down", "1" if key != "Home" and i < len(rows)-1 else "")

    def cancel(self):
        if self.draft != self.initial:
            prompt = xbmcaddon.Addon().getLocalizedString(31719)
            if not xbmcgui.Dialog().yesno("CB1 Abyss", prompt):
                return
        self.close()

    def onClick(self, cid):
        if cid in (91, 92):
            zone = "Tab" if cid == 91 else "Row"
            if self.zone != zone:
                pos = self.getControl(90).getSelectedPosition()
                if pos >= 0:
                    self.positions[self.zone] = pos
                self.zone = zone
                self.refresh(self.positions[zone])
            self.setFocusId(90)
        elif cid in (93, 95):
            self.cancel()
        elif cid == 94:
            self.apply = True
            self.close()
        elif cid == 90:
            listing = self.getControl(90)
            pos = listing.getSelectedPosition()
            if not 0 <= pos < len(self.draft[self.zone]):
                return
            row = self.draft[self.zone][pos]
            if row[0].startswith("g") and not row[2]:
                from genres import SLOTS
                if sum(k.startswith("g") and enabled for k, _, enabled in self.draft["Row"]) >= SLOTS:
                    addon = xbmcaddon.Addon()
                    xbmcgui.Dialog().notification("CB1 Abyss", addon.getLocalizedString(31742))
                    return
            if row[0] != "Home":
                row[2] = not row[2]
                self.fill(listing.getListItem(pos), pos)

    def onAction(self, action):
        code = action.getId()
        if code in (10, 92):
            self.cancel()
        elif code in (1, 2) and self.getFocusId() == 90:
            listing = self.getControl(90)
            start = listing.getSelectedPosition()
            end = start + (-1 if code == 1 else 1)
            rows = self.draft[self.zone]
            if int(self.zone == "Tab") <= min(start, end) and max(start, end) < len(rows):
                rows[start], rows[end] = rows[end], rows[start]
                # Resetting a focused list gives Kodi a frame with no focusable item.
                for pos in (start, end):
                    self.fill(listing.getListItem(pos), pos)
                listing.selectItem(end)


# @library_hooks
class Library:
    """Track native navigation before the info dialog takes the container context."""

    def __init__(self):
        self.window = xbmcgui.Window(10025)
        self.pending = None
        self.folder_path = None

    def update(self, focused):
        path = xbmc.getInfoLabel("Container.FolderPath")
        if (path != self.folder_path and xbmcgui.getCurrentWindowId() == 10025 and
                xbmc.getInfoLabel("Skin.String(Abyss.Folders)")):
            self.folder_path = path
            from views import selected_folder
            visible = {k: v for k, v in shortcuts().items()
                       if not xbmc.getCondVisibility(f"Skin.HasSetting(Abyss.Tab{k})")}
            self.window.setProperty("Abyss.OpenShortcut", selected_folder(path, visible))
        if path and self.pending != path and xbmc.getInfoLabel("Container.NumItems"):
            self.pending = path
            # @list_ready
        if focused == "51":
            rows = xbmcgui.getCurrentWindowId() == 11126 and xbmc.getCondVisibility(
                "String.IsEqual(Window.Property(Abyss.Rows),1)")
            slot = "list" if rows else xbmc.getInfoLabel("Container(51).Position")
            if (rows or slot.isdigit()) and self.window.getProperty("Abyss.PosterSlot") != slot:
                self.window.setProperty("Abyss.PosterSlot", slot)


def music_nodes():
    from xbmcgui import Dialog
    nodes = [(132, "musicdb://albums/"), (133, "musicdb://artists/"), (134, "musicdb://songs/"),
             (359, "musicdb://recentlyaddedalbums/"), (517, "musicdb://recentlyplayedalbums/"),
             (135, "musicdb://genres/"), (136, "special://musicplaylists/"),
             (13350, None), (744, "sources://music/")]
    index = Dialog().select(xbmc.getLocalizedString(2), [xbmc.getLocalizedString(i) for i, _ in nodes])
    if index >= 0:
        location = nodes[index][1]
        xbmc.executebuiltin(f"ReplaceWindow(Music,{location},return)" if location else
                            "ActivateWindow(musicplaylist)")


def add_source():
    # Keep Kodi's source editor, permissions and content settings. Never
    # click a different entry if the source list changes during dispatch.
    for view in (50, 51, 52):
        if not xbmc.getCondVisibility(f"Control.IsVisible({view})"):
            continue
        for i in range(3):
            if xbmc.getInfoLabel(f"Container({view}).ListItemAbsolute({i}).FileNameAndPath") == "add":
                window = xbmcgui.Window(xbmcgui.getCurrentWindowId())
                window.setProperty("Abyss.Adding", "1")
                try:
                    xbmc.executebuiltin(f"SetFocus({view},{i},absolute)", True)
                    if (xbmc.getCondVisibility(f"Control.HasFocus({view})")
                            and xbmc.getInfoLabel(f"Container({view}).ListItem.FileNameAndPath") == "add"):
                        xbmc.executebuiltin("Action(Select)", True)
                finally:
                    window.clearProperty("Abyss.Adding")
                return


def details(toggle):
    if not xbmc.getCondVisibility("Window.IsActive(movieinformation)"):
        return
    window = xbmcgui.Window(xbmcgui.getCurrentWindowDialogId())
    kind = xbmc.getInfoLabel("ListItem.DBType")
    path = xbmc.getInfoLabel("ListItem.FileNameAndPath")
    show = kind in ("tvshow", "season")
    if show:
        series = xbmc.getInfoLabel("ListItem.TVShowDBID" if kind == "season" else "ListItem.DBID")
        if not series.isdigit():
            return
        path = f"videodb://tvshows/titles/{series}/"
    if not path:
        return
    if not toggle and kind in ("movie","episode"):
        from feature import inspect
        inspect("initial")
    if toggle:
        args = {"title": xbmc.getInfoLabel("ListItem.Title"), "thumbnail": xbmc.getInfoLabel("ListItem.Art(poster)")}
        if show:
            args.update(type="window", window="videos", windowparameter=path)
        else:
            args.update(type="media", path=path)
        xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "Favourites.AddFavourite", "params": args}))
    query = {"jsonrpc": "2.0", "id": 1, "method": "Favourites.GetFavourites",
             "params": {"properties": ["path", "windowparameter"]}}
    saved = json.loads(xbmc.executeJSONRPC(json.dumps(query))).get("result", {}).get("favourites") or []
    window.setProperty("Abyss.Star", "yes" if any(path in (f.get("path"), f.get("windowparameter"))
                                                  for f in saved) else "")


if __name__ == "__main__" and xbmc.getSkinDir() == "skin.abyss":
    if len(sys.argv) > 1 and sys.argv[1] in ("search", "album", "versions", "cast", "collection"):
        from sheets_runtime import open_sheet
        open_sheet(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
    # @system_info
    elif len(sys.argv) == 3 and sys.argv[1] == "folder":
        open_folder(sys.argv[2])
    elif sys.argv[1:] == ["musicnodes"]:
        music_nodes()
    elif sys.argv[1:] == ["location"]:
        count = xbmc.getInfoLabel("Weather.Data(Locations)")
        locations = [xbmc.getInfoLabel(f"Weather.Data(Location{i+1})")
                     for i in range(int(count) if count.isdecimal() else 0)]
        if len(locations) > 1:
            selected = xbmcgui.Dialog().select(xbmc.getLocalizedString(396), locations)
            if selected >= 0:
                xbmc.executebuiltin(f"Weather.LocationSet({selected+1})")
        else:
            xbmc.executebuiltin("ActivateWindow(servicesettings,weather)")
    elif sys.argv[1:] == ["addsource"]:
        add_source()
    elif sys.argv[1:] == ["palette"]:
        from sheets_runtime import choose_theme
        choose_theme()
    elif sys.argv[1:] == ["sounds"]:
        from sheets_runtime import choose_sounds
        choose_sounds()
    elif sys.argv[1:] == ["glass"]:
        # @initial_action
        import glass
        glass.run(Library, 5100 + len(CONFIG["Row"]), tab_order)
    elif len(sys.argv)==2 and sys.argv[1] in ("audio","subtitle","director","source","plot","resume","start"):
        from feature import inspect,play
        if sys.argv[1] in ("resume","start"):
            play(sys.argv[1]=="resume")
        else:
            inspect(sys.argv[1])
    elif len(sys.argv) == 3 and sys.argv[1] in ("seriesplay", "seriesplot", "serieswatched"):
        from series import command
        command(*sys.argv[1:])
    elif sys.argv[1:] in (["details"], ["favourite"]):
        details(sys.argv[1] == "favourite")
    elif sys.argv[1:] in (["configure"], ["configure", "welcome"]):
        from configure import open_editor
        welcome = sys.argv[1:] == ["configure", "welcome"]
        finished = open_editor(read, save, store_string, ROOT, welcome=welcome)
        if welcome:
            xbmcgui.Window(10000).setProperty("CB1.EditorResult", "done" if finished else "interrupted")
    elif sys.argv[1:] == ["reset"]:
        from configure import reset
        reset(store_string)
        from genres import PREFERENCE
        store_string(PREFERENCE, "")
        for zone in ("Tab", "Row"):
            for key in slots(zone):
                store_string(key, "")
            for name in CONFIG[zone]:
                xbmc.executebuiltin(f"Skin.Reset(Abyss.{zone}{name})", True)
        for key in ("Abyss.Scroller", "Abyss.Reduce", "no_slide_animations", "autoscroll", "touchmode", "show_weatherinfo",
                    "hide_mediaflags", "circle_userrating", "circle_rating", "circle_none", "show_profilename",
                    "show_profileavatar", "show_none", "OriginalTitleFormat_Default", "OriginalTitleFormat_Only",
                    "OriginalTitleFormat_1st", "OriginalTitleFormat_2nd", "no_fanart", "OSDAutoClose", "OSDAutoCloseTime"):
            xbmc.executebuiltin(f"Skin.Reset({key})", True)
        xbmc.executebuiltin("ActivateWindow(Home)", True)
        xbmc.executebuiltin("ReloadSkin()", True)
    else:
        dialog = Sections("AbyssSections.xml", str(ROOT), "Default", "1080i")
        dialog.doModal()
        if dialog.apply:
            save({z: rows for z, rows in dialog.draft.items() if rows != dialog.initial[z]})
        del dialog
