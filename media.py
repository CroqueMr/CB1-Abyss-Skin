# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared media views. Kodi owns the item lists, selection, context menus and view history."""
from xml.etree import ElementTree as ET

import library
import scene
from cinema import ROW_MS, TABS, art, first, header
from layout import WHITE, btn, control, group, img, label, loc, motion, nav, tab_type

BROWSERS = {"MyMusicNav": 5, "MyPics": 12, "MyGames": 13, "MyPrograms": 15}
TITLES = {5: 2, 7: 744, 8: 31722, 11: 31723, 12: 31724, 13: 15016, 15: 10001}
ICONS = {5: "Disc3", 7: "FolderOpen", 8: "LibraryBig", 11: "ListVideo",
         12: "Images", 13: "Gamepad2", 15: "Puzzle"}
# Cell and artwork dimensions in Kodi's reference coordinates.
GRID = {5: (291, 431, 265, 265), 7: (436, 431, 409, 230), 8: (349, 865, 278, 412),
        11: (436, 431, 409, 230), 12: (436, 431, 409, 230),
        13: (291, 431, 242, 332), 15: (291, 431, 249, 249)}
ROOT = {
    5: "String.IsEqual(Container.FolderPath,musicdb://albums/)",
    **library.VIDEO_TABS,
    12: "String.IsEmpty(Container.FolderPath)", 13: "String.IsEmpty(Container.FolderPath)",
    15: "String.IsEqual(Container.FolderPath,addons://sources/executable)",
}
LIST = "Control.IsVisible(50)"
MUTED = "CB1Muted"


def variables():
    title = '<variable name="AbyssBrowseTitle">'
    for key in (7, 8, 11):
        title += f'<value condition="{ROOT[key]}">{loc(TITLES[key])}</value>'
    title += '<value>$VAR[AbyssLibraryTitle]</value></variable>'
    return title + (
        '<variable name="AbyssBrowseFilter">'
        f'<value condition="{library.VIDEO_ROOT}">$LOCALIZE[587]</value>'
        '<value>$LOCALIZE[31737]</value></variable>'
        '<variable name="AbyssMusicNode">'
        '<value condition="Container.Content(albums)">$LOCALIZE[132]</value>'
        '<value condition="Container.Content(artists)">$LOCALIZE[133]</value>'
        '<value condition="Container.Content(songs)">$LOCALIZE[134]</value>'
        '<value condition="Container.Content(genres)">$LOCALIZE[135]</value>'
        '<value>$LOCALIZE[2]</value></variable>'
        '<variable name="AbyssBrowseName">'
        '<value condition="ListItem.IsParentFolder">$LOCALIZE[31783]</value>'
        '<value condition="!String.IsEmpty(ListItem.Title) + String.IsEqual(ListItem.DBType,musicvideo)">$INFO[ListItem.Title]</value>'
        '<value>$INFO[ListItem.Label]</value></variable>'
        '<variable name="AbyssSourceKind">'
        '<value condition="ListItem.IsParentFolder">$LOCALIZE[20094]</value>'
        '<value condition="String.IsEqual(ListItem.FileNameAndPath,add)"></value>'
        '<value condition="String.StartsWith(ListItem.FileNameAndPath,addons://)">$LOCALIZE[24001]</value>'
        '<value condition="ListItem.IsFolder">$LOCALIZE[20334]</value>'
        '<value>$INFO[ListItem.Label2]</value></variable>'
        '<variable name="AbyssSetHint">'
        '<value condition="!String.IsEmpty(ListItem.Property(Total))">'
        '$INFO[ListItem.Property(Total)] $LOCALIZE[342]$INFO[ListItem.Year,   ·   ,]</value>'
        '<value>$INFO[ListItem.Year]</value></variable>')


def detail(key):
    return {5: "$INFO[ListItem.Artist]$INFO[ListItem.Year,   ·   ,]", 7: "$VAR[AbyssSourceKind]",
            8: "$VAR[AbyssSetHint]", 11: "$INFO[ListItem.Artist]", 12: "$VAR[AbyssSourceKind]",
            13: "$INFO[ListItem.Platform]", 15: "$INFO[ListItem.AddonCreator]"}[key]


def artwork(key, x, y, w, h):
    # Scale actual covers, never a stretched stock icon. Kodi may return a
    # Default*.png as both Icon and Art(thumb) for empty sources.
    names = {8: ("poster", "thumb"), 13: ("boxart", "poster", "thumb"),
             11: ("thumb", "landscape", "fanart"), 7: ("landscape", "fanart", "thumb")}
    mask = "poster" if h > w else "tile" if w > h else "round-mask"
    fit = "keep" if key in (13, 15) else "scale"
    size = min(w, h) * 2 // 5
    stock = "[String.StartsWith(ListItem.Icon,Default) | String.IsEmpty(ListItem.Icon)]"
    missing = f"[String.IsEmpty(ListItem.Art(thumb)) | String.StartsWith(ListItem.Art(thumb),Default)] + {stock}"
    for name in names.get(key, ())[:-1]:
        missing += f" + String.IsEmpty(ListItem.Art({name}))"
    fallback = img("corner", x, y, w, h, "CB1Panel", border=12)
    symbol = "Folder" if key in (7, 12) else ICONS[key]
    fallback += img(symbol, x+(w-size)//2, y+(h-size)//2, size, size, MUTED, "!ListItem.IsParentFolder")
    fallback += img("FolderOpen", x+(w-size)//2, y+(h-size)//2, size, size, MUTED, "ListItem.IsParentFolder")
    choices = art("ListItem", *names.get(key, ("thumb",))) + ["ListItem.Icon"]
    artbox = first(choices, lambda t, c: img(t, x, y, w, h, test=c, aspect=fit, mask=mask))
    return group(fallback, missing) + group(artbox, f"![{missing}]")


def card(key, selected):
    width, height, w, h = GRID[key]
    out = ""
    if key == 8:
        for i in (2, 1):
            out += img("poster", i*15, i*10, w, h-i*20, "FF526075" if i == 1 else "FF303B4C")
    out += artwork(key, 0, 0, w, h)
    if key == 11:
        out += img("corner", w-102, h-49, 90, 38, "DA060A10", "!String.IsEmpty(ListItem.Duration)", border=10)
        out += label("$INFO[ListItem.Duration]", w-102, h-49, 90, 38, 18, WHITE, "center")
    if selected:
        out += img("round", 0, h+31, 10, 10, WHITE)
    title = "$VAR[AbyssBrowseName]"
    x = 20 if selected else 0
    out += label("[B]"+title+"[/B]" if selected else title, x, h+13, w-x, 44, 23,
                 WHITE if selected else "FFD6D5DD", extra="<scroll>true</scroll>" if selected else "")
    out += label(detail(key), 0, h+56, w, 37, 19, MUTED)
    return out


def row(key, selected):
    wide = key in (7, 11, 12)
    width = 892 if wide else 1056
    out = img("corner", 0, 0, width, 83, scene.PAPER, border=16) if selected else ""
    ink = scene.BUTTON_INK if selected else WHITE
    muted = ink if selected else MUTED
    out += artwork(key, 15, 11, 102 if wide else 54, 60)
    x = 134 if wide else 92
    out += label("$VAR[AbyssBrowseName]", x, 0, width-x-300, 82, 23, ink,
                 extra="<scroll>true</scroll>" if selected else "")
    last = {11: "$INFO[ListItem.Duration]", 13: "$INFO[ListItem.LastPlayed]", 15: "$INFO[ListItem.AddonVersion]"}
    out += label(last.get(key, detail(key)), width-294, 0, 270, 82, 19, muted, "right")
    return out


def layouts(key, lines, view, test=""):
    w, h = ((906 if key in (7, 11, 12) else 1072), 92) if lines else GRID[key][:2]
    draw = row if lines else card
    normal = draw(key, False)
    active = f"Control.HasFocus({view})"
    focused = group(normal, "!"+active, w=w, h=h) + group(draw(key, True), active, w=w, h=h)
    result = []
    for kind, body in (("itemlayout", normal), ("focusedlayout", focused)):
        attrs = f' condition="{test}"' if test else ""
        result.append(ET.fromstring(f'<{kind} width="{w}" height="{h}"{attrs}>{body}</{kind}>'))
    return result


def preview(key):
    wide = key in (7, 11, 12)
    x, w = (1040, 778) if wide else (102, 616)
    aw, ah = (w, 438) if wide else (338, 507) if key in (8, 13) else (370, 370)
    out = artwork(key, x+(w-aw)//2, 266, aw, ah)
    out += label("[B]$VAR[AbyssBrowseName][/B]", x, 287+ah, w, 54, 29, WHITE, "center",
                 extra="<scroll>true</scroll>")
    out += label(detail(key), x, 344+ah, w, 42, 21, MUTED, "center")
    if key == 15:
        out += control("textbox", x, 415+ah, w, 145, '<label>$INFO[ListItem.AddonSummary]</label>'
                       '<align>center</align><font>abyss21</font><textcolor>CB1Muted</textcolor>')
    if key == 5:
        album = "String.IsEqual(Container(50).ListItem.DBType,album) + Integer.IsGreater(Container(50).ListItem.DBID,0)"
        out += img("corner", 246, 781, 328, 55, "CB1Focus", "Control.HasFocus(8376)", border=12)
        out += btn(8376, 20397, 246, 781, 328, 55, "RunScript(skin.abyss,album,$INFO[Container(50).ListItem.DBID])",
                   nav(9000, 50, 8373, 50), album, icon="Disc3", icon_x=21, offset=62,
                   surface="16FFFFFF", focus="CB1FocusText", size=19)
    out += label(556, 103 if wide else 792, 205, 470, 43, 19, MUTED)
    second = {5: 557, 7: 564, 8: 342, 11: 180, 12: 564, 13: 568, 15: 19114}
    out += label(second[key], (692 if wide else 1470), 205, 310, 43, 19, MUTED, "right")
    return group(out, LIST)


def members():
    # Bind one preview strip to the selected set, not one database query per card.
    out = label("[B]$LOCALIZE[31782][/B]", 100, 771, 1400, 45, 24)
    item = first(art("ListItem", "landscape", "fanart", "thumb", "poster"),
                 lambda t, c: img(t, 0, 0, 311, 171, test=c, aspect="scale", mask="tile"))
    item += label("$INFO[ListItem.Label]", 0, 177, 311, 36, 20)
    rail = ('<enable>false</enable><orientation>horizontal</orientation>'
            + ''.join(f'<{k} width="338" height="218">{item}</{k}>' for k in ("itemlayout", "focusedlayout"))
            + '<content limit="5" sortby="year" browse="never">videodb://movies/sets/'
              '$INFO[Container(51).ListItem.DBID]/</content>')
    out += control("list", 100, 825, 1720, 223, rail, 8391)
    return group(out, f"{ROOT[8]} + Control.IsVisible(51) + !String.IsEmpty(Container(51).ListItem.DBID)")


def empty_test(key):
    # Native roots may contain "..", the add-source command and a link
    # to the matching add-on category, even in a completely fresh profile.
    missing = "!Integer.IsGreater(Container.NumItems,0)"
    if key in (7, 12, 13):
        def shortcut(i):
            path = f"Container.ListItemAbsolute({i}).FileNameAndPath"
            return (f"[String.IsEmpty({path}) | String.IsEqual({path},add) | "
                    f"String.StartsWith({path},addons://sources/) | Container.ListItemAbsolute({i}).IsParentFolder]")
        # A restricted profile may only have an add-ons directory. Leave
        # it navigable rather than offering an unavailable source editor.
        add = " | ".join(f"String.IsEqual(Container.ListItemAbsolute({i}).FileNameAndPath,add)"
                         for i in range(3))
        missing = f"!Integer.IsGreater(Container.NumAllItems,3) + [{add}] + " + " + ".join(
            shortcut(i) for i in range(3))
    return f"[{ROOT[key]} + !Container.Filtered + !Container.IsUpdating + {missing}]"


def empty(key):
    files = "Videos,sources://video/,return"
    actions = {
        5: ((744, "Music,sources://music/,return"), (1038, "AddonBrowser,addons://more/audio/,return")),
        7: ((999, None), (1037, "AddonBrowser,addons://more/video/,return")),
        8: ((342, TABS[1][2]), (744, files)),
        11: ((744, files), (1037, "AddonBrowser,addons://more/video/,return")),
        12: ((997, None), (1039, "AddonBrowser,addons://more/image/,return")),
        13: ((35250, None), (35049, "AddonBrowser,addons://more/game/,return")),
        15: ((1043, "AddonBrowser,addons://more/executable/,return"), (24998, "AddonBrowser,addons://user/,return")),
    }
    out = label("[B]"+loc(TITLES[key])+"[/B]", 100, 130, 1120, 62, 39, library.SECONDARY)
    out += img(ICONS[key], 918, 409, 84, 84, "CB1Text")
    start = 31768 + list(TITLES).index(key)*2
    out += label(f"[B]$LOCALIZE[{start}][/B]", 130, 516, 1660, 63, 36, WHITE, "center")
    out += label(start+1, 100, 579, 1720, 57, 23, MUTED, "center")
    first_id = library.empty_button(key)
    for i, (text, target) in enumerate(actions[key]):
        x, cid, other = 611+i*356, first_id+i, first_id+1-i
        command = "RunScript(skin.abyss,addsource)"
        if target:
            same = target.startswith("Videos,") or target.startswith("Music,")
            command = ("ReplaceWindow" if same else "ActivateWindow") + f"({target})"
        out += img("tab-active", x, 665, 342, 58, "CB1Active", border="24,0,24,0")
        out += img("tab-active", x, 665, 342, 58, scene.PAPER, f"Control.HasFocus({cid})", border="24,0,24,0")
        up = {7: 8701, 8: 8801, 11: 8901}.get(key, 8101)
        out += tab_type(btn(cid, text, x, 665, 342, 58, command, nav(other, other, up, cid),
                            align="center", size=18, focus=scene.BUTTON_INK), home=True)
    return group(out, empty_test(key), cid=first_id+100)


def focus_timer(timers):
    # A database change can turn an open page into an empty state without
    # reloading its window. Never steal focus from the ribbon or a dialog.
    timer = ET.SubElement(timers, "timer")
    ET.SubElement(timer, "name").text = "AbyssEmptyMedia"
    ids = [library.empty_button(k) for k in TITLES]
    choices = " | ".join(f"Control.IsVisible({i+100})" for i in ids)
    start = ("[Window.IsActive(videos) | Window.IsActive(music) | Window.IsActive(pictures) | "
             "Window.IsActive(games) | Window.IsActive(programs)] + !System.HasActiveModalDialog + "
             "String.IsEmpty(Window.Property(Abyss.Adding)) + "
             "[Control.HasFocus(50) | Control.HasFocus(51) | Control.HasFocus(52) | "
             "String.IsEmpty(System.CurrentControlID)] + [" + choices + "]")
    ET.SubElement(timer, "start").text = start
    ET.SubElement(timer, "stop").text = f"![{start}]"
    for cid in ids:
        ET.SubElement(timer, "onstart", condition=f"Control.IsVisible({cid+100})").text = f"SetFocus({cid})"


def initial_item(doc, root, grid):
    # Keep Kodi's parent entry accessible without making it the default selection.
    for view in (50, grid):
        when = (f"{root} + Control.IsVisible({view}) + Container({view}).ListItem.IsParentFolder"
                " + Integer.IsGreater(Container.NumItems,0)")
        ET.SubElement(doc, "onload", condition=when).text = f"SetFocus({view},1,absolute)"


def video(doc):
    # Specialise the two native views without replacing Kodi's directory
    # or changing the poster geometry on Movies, TV shows or plug-in routes.
    lines = doc.find(".//control[@id='50']")
    grid = doc.find(".//control[@id='51']")
    initial_item(doc, library.VIDEO_ROOT, 51)
    grid.find("visible").text += " | " + library.VIDEO_ROOT
    # The poster motion group wraps both views, but the toolbar and empty states stay outside.
    views = doc.find("./controls/control/control[postermotion]/..")
    chrome = views.find(".//control[@id='8370']/..")
    empty_rules = []
    for key in (7, 8, 11):
        for view in (lines, grid):
            for layout in layouts(key, view is lines, view.get("id"), ROOT[key]):
                view.insert(0, layout)
        chrome.append(ET.fromstring(group(preview(key), ROOT[key])))
        empty_rules.append(empty_test(key))
        views.append(ET.fromstring(empty(key)))
    chrome.append(ET.fromstring(members()))
    blank = "["+" | ".join(empty_rules)+"]"
    chrome.find("visible").text = f'[{chrome.findtext("visible")}] + !{blank}'
    for view in (lines, grid):
        for animation in view.findall("animation[@effect='fade']"):
            when = animation.get("condition")
            if when and "Container.HasParent" in when:
                animation.set("condition", when + " + !" + library.VIDEO_ROOT)
        ET.SubElement(view, "animation", effect="fade", start="100", end="0", time="1",
                      condition=blank).text = "Conditional"
    return ET.tostring(doc, encoding="unicode")


def browser(doc, key):
    # Keep Kodi's original drawer, view manager, playback and add-on actions.
    controls = doc.find("controls")
    views = controls.find("control")
    views.remove(views.find("include[.='AbyssNativeView_50_List']"))
    views.remove(views.find("include[.='AbyssNativeView_52_IconWall']"))
    initial_item(doc, ROOT[key], 52)
    if key == 5:
        dock = "Abyss.ReturnToMusicDock"
        remember = "Player.HasAudio + Control.HasFocus(8105) + Window.Next(visualisation)"
        ET.SubElement(doc, "onunload", condition=remember).text = f"SetProperty({dock},1,home)"
        restore = (f"Window.Previous(visualisation) + String.IsEqual(Window(Home).Property({dock}),1)"
                   " + Player.HasAudio + !System.HasActiveModalDialog + Control.IsVisible(8105)")
        ET.SubElement(doc, "onload", condition=restore).text = "SetFocus(8105)"
        ET.SubElement(doc, "onload").text = f"ClearProperty({dock},home)"
    normal = f"[{LIST} | Control.IsVisible(52)]"
    for node in list(views):
        name = node.get("content") or node.text or ""
        if any(word in (ref.get("content") or ref.text or "") for ref in node.findall("include")
               for word in ("ContentPanel", "ListThumbInfo", "MediaFlags")):
            rule = node.find("visible")
            if rule is None:
                rule = ET.SubElement(node, "visible")
            rule.text = (f"[{rule.text}] + " if rule.text else "") + "!"+normal
        if node.tag == "include" and any(word in name for word in ("TopBar", "BottomBar", "CommonScrollbars")):
            wrap = ET.Element("control", type="group")
            ET.SubElement(wrap, "visible").text = "!"+normal
            views.insert(list(views).index(node), wrap)
            views.remove(node)
            wrap.append(node)
    down = f'<ondown condition="{LIST}">50</ondown><ondown condition="!{LIST}">52</ondown>'
    title = label("[B]"+loc(TITLES[key])+"[/B]", 100, 130, 1120, 62, 39, library.SECONDARY, test=ROOT[key])
    title += btn(8370, "[B]$INFO[Container.FolderName][/B]", 90, 130, 1120, 62, "Action(Back)",
                 nav(9000, 8373, 8101, 0)+down, "!"+ROOT[key], icon="ChevronLeft", size=36)
    if key == 5:
        # Keep the music queue and library search one step from the filter.
        for cid, x, icon, left, right, action in (
                (8374, 1236, "ListOrdered", 8370, 8375, "ActivateWindow(musicplaylist)"),
                (8375, 1294, "Search", 8374, 8373, "RunScript(skin.abyss,search)")):
            title += library.header_surface(x, 137, 48)
            title += img("tab-active", x, 137, 48, 48, scene.PAPER,
                         f"Control.HasFocus({cid})", border="24,0,24,0")
            title += btn(cid, "", x, 137, 48, 48, action, nav(left, right, 8101, 0) + down, icon=icon,
                         color="E0FFFFFF", focus=scene.BUTTON_INK)
    choice = "$VAR[AbyssMusicNode]" if key == 5 else 587
    action = "RunScript(skin.abyss,musicnodes)" if key == 5 else "Filter"
    title += library.library_tool(8373, choice, "ListFilter", nav(8375 if key == 5 else 9000, 8371, 8101, 0)+down, action)
    sort = ('<onclick condition="Control.IsEnabled(3)">SendClick(3)</onclick>'
            '<onclick condition="!Control.IsEnabled(3)">SetFocus(9000)</onclick>')
    title += library.library_tool(8371, "$INFO[Container.SortMethod]", "ArrowDownUp",
                                  nav(8373, 8372, 8101, 0)+down, extra=sort)
    title += library.view_button(52, 8101, down) + preview(key)
    blank = empty_test(key)
    bar = header(key, 8373).replace("<ondown>8373</ondown>", library.media_down(key))
    cover = library.backdrop() + group(title, "!"+blank) + empty(key)
    views.insert(0, ET.fromstring(group(cover, normal)))
    for cid, kind in ((50, "list"), (52, "panel")):
        lines = cid == 50
        left = 100 if not lines or key == 12 else 760
        width = 1746 if not lines else (900 if key == 12 else 1072)
        body = (nav(9000, 9000 if lines else cid, 8373, cid)
                + ('<viewtype label="535">list</viewtype>' if lines else '<viewtype label="536">icon</viewtype>')
                + '<orientation>vertical</orientation>' + motion(2*ROW_MS)
                + f'<animation effect="fade" start="100" end="0" time="1" condition="{blank}">Conditional</animation>')
        if key == 5 and lines:
            body = body.replace("<onleft>9000</onleft>", '<onleft condition="Control.IsVisible(8376)">8376</onleft>'
                               '<onleft condition="!Control.IsVisible(8376)">9000</onleft>')
        view = ET.fromstring(control(kind, left, 259 if lines else 218, width, 736 if lines else 862, body, cid))
        view.extend(layouts(key, lines, cid))
        views.insert(1, view)
    controls.append(ET.fromstring(group(bar, f"{normal} + !$EXP[sidebar_visible]", cid=8109)))
    ET.SubElement(doc, "onload").text = "RunScript(skin.abyss,glass)"
    ET.SubElement(doc, "onunload", condition="Window.Next(home) + Control.IsVisible(8109)").text = (
        "SetProperty(Abyss.QuickHome,1,home)")


def alternate_views(variants):
    # A saved WideList must not bypass the ribbon in the new browsers.
    # Preserve the other views in video subfolders and unrelated windows.
    normal = (f"[Window.IsActive(videos) + {library.VIDEO_ROOT}] | Window.IsActive(music) | "
              "Window.IsActive(pictures) | Window.IsActive(games) | Window.IsActive(programs)")
    for name, template in variants.items():
        if not (name.startswith(("AbyssVideoView_", "AbyssNativeView_")) or
                name in ("AbyssShelfList", "AbyssPictureStrip")):
            continue
        for view in template.findall(".//control[viewtype]"):
            if name.startswith("AbyssNative") and view.get("id") in ("50", "52"):
                continue
            rule = view.find("visible")
            if rule is None:
                rule = ET.SubElement(view, "visible")
            rule.text = (f"[{rule.text}] + " if rule.text else "") + f"![{normal}]"


TEXT = {
    "en_gb": ("No music yet", "Add a music folder to start browsing albums and artists.",
              "No video sources yet", "Add a folder from this device or browse your network.",
              "No collections yet", "Open a movie’s context menu and choose Manage to assign it to a collection.",
              "No music videos yet", "Add a video source and set its content to Music videos.",
              "No photos yet", "Choose a picture folder on this device or your network.",
              "No games yet", "Add a folder of games or explore game add-ons.",
              "No programs yet", "Install a program add-on to get started.", "In this collection", "Back"),
    "de_de": ("Noch keine Musik", "Füge einen Musikordner hinzu, um Alben und Interpreten zu durchsuchen.",
              "Keine Videoquellen", "Füge einen Ordner auf diesem Gerät oder im Netzwerk hinzu.",
              "Noch keine Sammlungen",
              "Öffne das Kontextmenü eines Films und ordne ihn über Verwalten einer Sammlung zu.",
              "Noch keine Musikvideos", "Füge eine Videoquelle hinzu und wähle Musikvideos als Inhalt.",
              "Noch keine Fotos", "Wähle einen Bilderordner auf diesem Gerät oder im Netzwerk.",
              "Noch keine Spiele", "Füge einen Spieleordner hinzu oder durchsuche die Spiele-Add-ons.",
              "Noch keine Programme", "Installiere zuerst ein Programm-Add-on.", "In dieser Sammlung", "Zurück"),
    "es_es": ("Sin música", "Añade una carpeta de música para explorar álbumes y artistas.", "Sin fuentes de vídeo",
              "Añade una carpeta local o de red.", "Sin colecciones",
              "Abre el menú contextual de una película y elige Gestionar para añadirla a una colección.",
              "Sin vídeos musicales", "Añade una fuente de vídeo y selecciona Vídeos musicales como contenido.",
              "Sin fotos", "Elige una carpeta de imágenes local o de red.", "Sin juegos",
              "Añade una carpeta de juegos o explora los complementos de juegos.", "Sin programas",
              "Instala un complemento de programa para empezar.", "En esta colección", "Atrás"),
    "fr_fr": ("Aucune musique", "Ajoutez un dossier musical pour parcourir vos albums et vos artistes.",
              "Aucune source vidéo", "Ajoutez un dossier local ou un partage réseau.", "Aucune collection",
              "Ouvrez le menu contextuel d’un film, puis choisissez Gérer pour l’ajouter à une collection.",
              "Aucun clip musical", "Ajoutez une source vidéo et choisissez Clips musicaux comme contenu.",
              "Aucune photo", "Sélectionnez un dossier d’images sur cet appareil ou sur le réseau.", "Aucun jeu",
              "Ajoutez un dossier de jeux ou parcourez les extensions de jeux.", "Aucun programme",
              "Installez une extension de programme pour commencer.", "Dans cette collection", "Retour"),
    "hu_hu": ("Még nincs zene", "Adj hozzá egy zenemappát az albumok és előadók böngészéséhez.",
              "Nincs videóforrás", "Adj hozzá egy helyi vagy hálózati mappát.", "Még nincs gyűjtemény",
              "A film helyi menüjében a Kezelés ponttal adhatod a filmet egy gyűjteményhez.", "Még nincs videoklip",
              "Adj hozzá egy videóforrást, és válaszd a Videoklipek tartalomtípust.", "Még nincs fénykép",
              "Válassz helyi vagy hálózati képmappát.", "Még nincs játék",
              "Adj hozzá egy játékmappát, vagy böngéssz a játékbővítmények között.", "Még nincs program",
              "A kezdéshez telepíts egy programkiegészítőt.", "A gyűjtemény filmjei", "Vissza"),
    "it_it": ("Nessun brano", "Aggiungi una cartella musicale per sfogliare album e artisti.",
              "Nessuna sorgente video", "Aggiungi una cartella locale o di rete.", "Nessuna raccolta",
              "Apri il menu contestuale di un film e scegli Gestisci per aggiungerlo a una raccolta.",
              "Nessun video musicale", "Aggiungi una sorgente video e imposta il contenuto su Video musicali.",
              "Nessuna foto", "Scegli una cartella di immagini locale o di rete.", "Nessun gioco",
              "Aggiungi una cartella di giochi o esplora gli add-on di giochi.", "Nessun programma",
              "Installa un add-on di programmi per iniziare.", "In questa raccolta", "Indietro"),
    "nl_nl": ("Nog geen muziek", "Voeg een muziekmap toe om albums en artiesten te bekijken.", "Geen videobronnen",
              "Voeg een map op dit apparaat of op het netwerk toe.", "Nog geen collecties",
              "Open het contextmenu van een film en kies Beheren om de film aan een collectie toe te voegen.",
              "Nog geen muziekvideo’s", "Voeg een videobron toe en stel het inhoudstype in op Muziekvideo’s.",
              "Nog geen foto’s", "Kies een fotomap op dit apparaat of op het netwerk.", "Nog geen spellen",
              "Voeg een spellenmap toe of bekijk de speladd-ons.", "Nog geen programma’s",
              "Installeer een programma-add-on om te beginnen.", "In deze collectie", "Terug"),
    "pl_pl": ("Brak muzyki", "Dodaj folder z muzyką, aby przeglądać albumy i wykonawców.", "Brak źródeł wideo",
              "Dodaj folder z urządzenia lub sieci.", "Brak kolekcji",
              "Otwórz menu kontekstowe filmu i wybierz Zarządzaj, aby dodać go do kolekcji.", "Brak teledysków",
              "Dodaj źródło wideo i ustaw typ zawartości na Teledyski.", "Brak zdjęć",
              "Wybierz folder ze zdjęciami na urządzeniu lub w sieci.", "Brak gier",
              "Dodaj folder z grami lub przejrzyj dodatki z grami.", "Brak programów",
              "Zainstaluj dodatek z programami, aby rozpocząć.", "W tej kolekcji", "Wstecz"),
    "ru_ru": ("Музыки пока нет", "Добавьте папку с музыкой, чтобы просматривать альбомы и исполнителей.",
              "Нет источников видео", "Добавьте папку с устройства или из сети.", "Коллекций пока нет",
              "Откройте контекстное меню фильма и выберите «Управление», чтобы добавить его в коллекцию.",
              "Нет музыкальных клипов", "Добавьте источник видео и выберите тип содержимого «Музыкальные клипы».",
              "Фотографий пока нет", "Выберите папку с изображениями на устройстве или в сети.", "Игр пока нет",
              "Добавьте папку с играми или откройте игровые дополнения.", "Программ пока нет",
              "Установите программное дополнение.", "В этой коллекции", "Назад"),
}
