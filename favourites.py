# SPDX-License-Identifier: GPL-2.0-or-later
"""Abyss favourites tab. One Kodi panel retains the selection across layouts."""
import library
import scene
from cinema import ROW_MS, format_badges, header
from layout import (LIST_POSTER, WHITE, btn, control, glass, group, img, label, motion, nav, tab_type)

ROWS = "Skin.HasSetting(Abyss.FavouriteLines)"
HAS = "Integer.IsGreater(Container(8550).NumItems,0)"
FOCUS = "Control.HasFocus(51)"
TYPES = (("", 31763, "ListFilter"), ("movie", 342, "CirclePlay"), ("show", 20343, "Tv"),
         ("folder", 31764, "Folder"), ("addon", 24001, "Puzzle"), ("other", 29921, "Ellipsis"))
KIND = "Window(1129).Property(Abyss.Kind)"
# Keep the toolbar at exactly the same coordinates as Movies and TV shows.
ORDER = "Skin.HasSetting(Abyss.FavouriteTitle)"


def rail_urls():
    from abyss.views import EXTRA
    return "".join(
        f'<variable name="AbyssFavouriteRail{kind}"><value condition="{HAS}">'
        f'plugin://skin.abyss/items/?row={kind}&amp;count=$INFO[Container(8550).NumItems]'
        '</value><value></value></variable>' for kind, _ in EXTRA["Favourites"]
    )


def variables():
    choices = "".join(f'<value condition="String.IsEqual({KIND},{key})">$LOCALIZE[{title}]</value>'
                      for key, title, _ in TYPES[1:])
    return rail_urls() + (f'<variable name="AbyssFavouriteKind">{choices}<value>$LOCALIZE[31763]</value></variable>'
            f'<variable name="AbyssFavouriteOrder"><value condition="{ORDER}">$LOCALIZE[369]</value>'
            '<value>$LOCALIZE[31765]</value></variable>'
            f'<variable name="AbyssFavouriteSort"><value condition="{ORDER}">label</value>'
            '<value>none</value></variable>'
            f'<variable name="AbyssFavouriteURL"><value condition="{HAS}">'
            'plugin://skin.abyss/items/?count=$INFO[Container(8550).NumItems]'
            '&amp;rev=$INFO[Window(1129).Property(Abyss.FavRevision)]</value><value></value></variable>')


def tool(cid, text, icon, left, right, action):
    x, y, width = library.VIDEO_TOOLS[cid]
    focused = f"Control.HasFocus({cid})"
    out = library.tool_glass(cid)
    out += img("tab-active", x, y, width, 48, scene.PAPER, focused, border="24,0,24,0")
    out += btn(cid, text, x, y, width, 48, action, nav(left, right, 8101, 51),
               color="00FFFFFF", focus="00FFFFFF")
    for test, color in ((focused, scene.BUTTON_INK), ("!" + focused, "E0FFFFFF")):
        if text:
            out += img(icon, x+17, y+12, 24, 24, color, test)
            out += tab_type(label(text, x+49, y, width-60, 48, 18, color, test=test,
                                  extra="<scroll>true</scroll>" if test == focused else ""), home=True)
        else:
            out += img("Rows3", x+12, y+12, 24, 24, color, f"{test} + !{ROWS}")
            out += img("LayoutGrid", x+12, y+12, 24, 24, color, f"{test} + {ROWS}")
    return out


def toolbar():
    return (tool(8373, "$VAR[AbyssFavouriteKind]", "ListFilter", 8372, 8371, "ActivateWindow(1130)")
            + tool(8371, "$VAR[AbyssFavouriteOrder]", "ArrowDownUp", 8373, 8372,
                   "Skin.ToggleSetting(Abyss.FavouriteTitle)")
            + tool(8372, "", "", 8371, 8373, "Skin.ToggleSetting(Abyss.FavouriteLines)"))


def artwork(item, mode):
    x, y, w, h, mask, size = {
        "poster": (0, 0, 264, 395, "poster", 102),
        "list": (13, 9, 108, 60, "tile", 38),
        "preview": (*LIST_POSTER, "jacket", 146),
    }[mode]
    key = "thumb" if mode == "list" else "poster"
    art = f"{item}.Art({key})"
    video = f"[String.IsEqual({item}.Property(kind),movie) | String.IsEqual({item}.Property(kind),show)]"
    show = f"{video} + !String.IsEmpty({art})"
    out = img(mask, x, y, w, h, "CB1Active")
    out += img("sheet-wash", x, y, w, h, "32FFFFFF", mask=mask)
    out += img(f"$INFO[{art}]", x, y, w, h, test=show, aspect="scale", mask=mask)
    ix, iy = x + (w - size)//2, y + (h - size)//2
    out += img(f"$INFO[{art}]", ix, iy, size, size, test=f"!{video} + !String.IsEmpty({art})",
               aspect="keep", mask="corner")
    for kind, _, icon in TYPES[1:]:
        empty = f"String.IsEmpty({art}) + String.IsEqual({item}.Property(kind),{kind})"
        out += img(icon, ix, iy, size, size, "CB1Text", empty)
    if mode != "preview":
        edge, inset = (22, 4) if mode == "list" else (33, 15)
        for icon, state in (("CirclePlay", "!String.IsEmpty(ListItem.Property(resume))"),
                            ("CircleCheck", "!String.IsEmpty(ListItem.Property(watched))")):
            out += img(icon, x+w-edge-inset, y+inset, edge, edge, WHITE, state)
    return out


def poster(focused):
    out = artwork("ListItem", "poster")
    title = "[B]$INFO[ListItem.Label][/B]"
    if focused:
        out += img("round", 0, 420, 11, 11, WHITE, FOCUS)
        out += label(title, 21, 406, 243, 39, 20, scene.PAPER, test=FOCUS, extra="<scroll>true</scroll>")
    else:
        out += img("poster", 0, 0, 264, 395, "40000000")
    out += label(title, 0, 406, 264, 39, 20, "FFABABB1", test="!" + FOCUS if focused else "")
    return out + label("$INFO[ListItem.Property(typeLabel)]$INFO[ListItem.Property(Year),  ·  ]",
                       0, 445, 264, 32, 18, library.SECONDARY if focused else "FFABABB1")


COLUMNS = ((369, "Label", 146, 452, "left"), (467, "Property(typeLabel)", 609, 174, "center"),
           (345, "Property(Year)", 785, 112, "center"), (180, "Property(Duration)", 901, 150, "center"))


def line(focused):
    out = img("corner", 0, 1, 1059, 78, scene.PAPER, border=16) if focused else ""
    out += artwork("ListItem", "list")
    for _, key, x, w, align in COLUMNS:
        title = key == "Label"
        ink = scene.BUTTON_INK if focused else ("FFD6D5DD" if title else "FFB2B0B5")
        text = f"$INFO[ListItem.{key}]"
        out += label(f"[B]{text}[/B]" if title and focused else text, x, 0, w, 80,
                     23 if title else 20, ink, align, extra="<scroll>true</scroll>" if focused else "")
    return out


def preview():
    item = "Container(51).ListItem"
    out = artwork(item, "preview")
    out += label(f"[B]$INFO[{item}.Label][/B]", 103, 797, 611, 57, 31, scene.PAPER, "center",
                 extra="<scroll>true</scroll>")
    out += control("grouplist", 103, 855, 611, 46, "<orientation>horizontal</orientation>"
                   "<align>center</align><itemgap>12</itemgap>" + format_badges(item, properties=True))
    out += control("textbox", 103, 917, 611, 145, f"<label>$INFO[{item}.Property(Plot)]</label>"
                   "<font>abyss21</font><textcolor>FFD6D5DD</textcolor><align>center</align>")
    out += label(f"$INFO[{item}.Property(typeLabel)]", 103, 850, 611, 50, 22, "CB1Muted", "center",
                 f"String.IsEmpty({item}.Property(Plot)) + String.IsEmpty({item}.Property(VideoResolution))")
    for title, _, x, w, align in COLUMNS:
        out += label(title, 773+x, 205, w, 37, 18, "FFACABB2", align)
    out += img("colors/white.png", 786, 250, 1010, 1, "22FFFFFF")
    return group(out, ROWS + " + Integer.IsGreater(Container(51).NumItems,0)")


def subscription():
    # Keep the favourites:// subscription independent of the filtered projection.
    return control("list", -200, -200, 20, 20, '<enable>false</enable><itemlayout width="20" height="20"/>'
                     '<focusedlayout width="20" height="20"/><content>favourites://</content>', 8550)


def collection():
    native = subscription()
    body = (nav(8373, 8372, 8373, 51) + "<orientation>vertical</orientation>" + motion(2*ROW_MS)
            + f'<animation effect="slide" start="0,0" end="673,48" time="1" condition="{ROWS}">'
              'Conditional</animation>')
    for focused in (False, True):
        kind = "focusedlayout" if focused else "itemlayout"
        row = line(False)
        if focused:
            row = (group(row, "!" + FOCUS, w=1069, h=82)
                   + group(line(True), FOCUS, w=1069, h=82))
        body += f'<{kind} width="1069" height="90" condition="{ROWS}">{row}</{kind}>'
        body += f'<{kind} width="291" height="515" condition="!{ROWS}">{poster(focused)}</{kind}>'
    body += '<content sortby="$VAR[AbyssFavouriteSort]" sortorder="ascending">$VAR[AbyssFavouriteURL]</content>'
    return native + control("panel", 100, 218, 1746, 862, body, 51)


def empty():
    out = img("Heart", 918, 409, 84, 84, "CB1Text")
    out += label("[B]$LOCALIZE[31766][/B]", 150, 516, 1620, 63, 36, WHITE, "center")
    out += label(31767, 110, 579, 1700, 57, 23, "CB1Muted", "center")
    links = ((342, "CirclePlay", "Videos,videodb://movies/titles/,return"),
             (20343, "Tv", "1126"), (744, "Folder", "Videos,sources://video/,return"),
             (24001, "Puzzle", "AddonBrowser"))
    for i, (text, icon, target) in enumerate(links):
        cid = 8375+i
        x = 515 + i*226
        out += img("tab-active", x, 673, 212, 56, "CB1Active", border="24,0,24,0")
        out += img("tab-active", x, 673, 212, 56, scene.PAPER, f"Control.HasFocus({cid})", border="24,0,24,0")
        out += tab_type(btn(cid, text, x, 673, 212, 56, f"ActivateWindow({target})",
                           nav(8375+(i-1)%4, 8375+(i+1)%4, 8101, cid), icon=icon, icon_x=24, offset=62,
                           size=18, focus=scene.BUTTON_INK), home=True)
    return group(out, "!" + HAS + " + !Container(8550).IsUpdating")


def page():
    down = f'<ondown condition="{HAS}">8373</ondown><ondown condition="!{HAS}">8375</ondown>'
    body = library.backdrop() + header(6, 8373).replace("<ondown>8373</ondown>", down)
    body += label("[B]$LOCALIZE[1036][/B]", 100, 130, 1137, 62, 39, library.SECONDARY)
    body += group(toolbar(), HAS) + collection() + preview() + empty()
    return ('<window id="1129"><defaultcontrol>8103</defaultcontrol><menucontrol>8373</menucontrol>'
            '<onload>RunScript(skin.abyss,glass)</onload>'
            f'<controls>{body}</controls></window>')


def menu():
    choices = "<orientation>vertical</orientation>"
    focus = ""
    for i, (key, title, icon) in enumerate(TYPES):
        cid = 8400+i
        chosen = f"String.IsEqual({KIND},{key})" if key else f"String.IsEmpty({KIND})"
        present = f"!String.IsEmpty(Window(1129).Property(Abyss.Has{key}))" if key else ""
        focus += f'<onload condition="{chosen}">SetFocus({cid})</onload>'
        action = f"SetProperty(Abyss.Kind,{key},1129)" if key else "ClearProperty(Abyss.Kind,1129)"
        tile = img("corner", 0, 1, 319, 63, scene.PAPER, f"Control.HasFocus({cid})", border=14)
        tile += btn(cid, title, 0, 0, 319, 65, [action, "Dialog.Close(1130)"],
                    nav(0, 0, 8400+(i-1)%len(TYPES), 8400+(i+1)%len(TYPES)),
                    icon=icon, icon_x=20, offset=63, size=22, focus=scene.BUTTON_INK)
        for test, color in (("", scene.BUTTON_INK), ("!", "CB1Tool")):
            tile += img("Check", 269, 20, 25, 25, color, f"{chosen} + {test}Control.HasFocus({cid})")
        choices += group(tile, present, w=319, h=65)
    body = "".join(glass(1352, 200, 345, 26 + 65*n, f"Integer.IsEqual(Container(8399).NumItems,{n})")
                   for n in range(1, len(TYPES)+1))
    body += control("grouplist", 1365, 213, 319, 390, nav(0, 0, 8400, 8400) + choices, 8399)
    return ('<window type="dialog" id="1130"><defaultcontrol always="true">8400</defaultcontrol>'
            f'{focus}<controls>{body}</controls></window>')


TEXT = {
    "en_gb": ("All types", "Folders", "Custom order", "No favourites yet",
              "Press and hold OK on an item, then choose Add to favourites."),
    "fr_fr": ("Tous", "Dossiers", "Ordre personnel", "Aucun favori",
              "Maintenez OK sur un élément, puis choisissez Ajouter aux favoris."),
    "de_de": ("Alle Typen", "Ordner", "Eigene Reihenfolge", "Noch keine Favoriten",
              "OK auf einem Eintrag gedrückt halten und Zu Favoriten hinzufügen wählen."),
    "es_es": ("Todos", "Carpetas", "Orden personal", "Sin favoritos",
              "Mantén pulsado OK en un elemento y elige Añadir a favoritos."),
    "hu_hu": ("Összes", "Mappák", "Egyéni sorrend", "Még nincs kedvenc",
              "Tartsd nyomva az OK gombot egy elemen, majd válaszd a Hozzáadás a kedvencekhez lehetőséget."),
    "it_it": ("Tutti i tipi", "Cartelle", "Ordine personale", "Nessun preferito",
              "Tieni premuto OK su un elemento e scegli Aggiungi ai preferiti."),
    "nl_nl": ("Alle typen", "Mappen", "Eigen volgorde", "Nog geen favorieten",
              "Houd OK ingedrukt op een item en kies Toevoegen aan favorieten."),
    "pl_pl": ("Wszystkie", "Foldery", "Własna kolejność", "Brak ulubionych",
              "Przytrzymaj OK na wybranym elemencie i wybierz Dodaj do ulubionych."),
    "ru_ru": ("Все типы", "Папки", "Свой порядок", "В избранном пока ничего нет",
              "Удерживайте ОК на нужном элементе и выберите «Добавить в избранное»."),
}
