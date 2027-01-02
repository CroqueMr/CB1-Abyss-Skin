# SPDX-License-Identifier: GPL-2.0-or-later
"""Retain the native video navigation window, its side menu and metadata actions."""
from xml.etree import ElementTree as ET

import scene
import series_view
import feature_view
import variant
from abyss.header_metrics import LUEUR_GAIN, SHOW_TOOLS, VIDEO_TOOLS
from cinema import FOLDER_TABS, HEADER_IDS, ROW_MS, art, first, format_badges, glass_source, header
from layout import (LIST_POSTER, MUTED, WHITE, btn, control, divider, glass, glass_control, group, header_button,
                    header_surface, img, label, motion, nav, synopsis, tab_type, tag, visible)

VIDEO_TABS = {
    7: "String.IsEqual(Container.FolderPath,sources://video/)",
    8: "String.IsEqual(Container.FolderPath,videodb://movies/sets/)",
    11: "String.IsEqual(Container.FolderPath,videodb://musicvideos/titles/)",
}
VIDEO_ROOT = "[" + " | ".join(VIDEO_TABS.values()) + "]"
MOVIES = "[Container.Content(movies) | Container.Content(tvshows)]"
FILM_LIST = "Control.IsVisible(50) + " + MOVIES
SECONDARY = "FFCACAD0"
# The native parent entry can be hidden even deep inside the library.
TAB_ROOT = " | ".join(["String.IsEmpty(Container.FolderPath)"] + [
    f"String.IsEqual(Container.FolderPath,{path})" for path in
    ("videodb://", "videodb://movies/titles/", "videodb://tvshows/titles/",
     "videodb://movies/sets/", "videodb://musicvideos/titles/", "sources://video/")
])


def title_variable():
    return ('<variable name="AbyssLibraryTitle">'
            '<value condition="Container.Content(movies)">$LOCALIZE[342]</value>'
            '<value condition="Container.Content(tvshows)">$LOCALIZE[31735]</value>'
            '<value condition="!String.IsEmpty(Container.FolderName)">$INFO[Container.FolderName]</value>'
            '<value>$LOCALIZE[3]</value></variable>'
            '<variable name="AbyssAddonTitle">'
            '<value condition="!String.IsEmpty(Container.FolderName)">$INFO[Container.FolderName]</value>'
            '<value>$LOCALIZE[24001]</value></variable>'
            '<variable name="AbyssVideoTitleInk">'
            f'<value condition="Control.HasFocus(8374)">{WHITE}</value><value>FFCECED1</value></variable>')


# Keep the focusable container alive while Kodi discards the parent item.
# A slow or unavailable script must never leave the library hidden.
PENDING_PARENT = ('<animation effect="fade" start="100" end="0" time="1" '
                  'condition="Container.HasParent + !Integer.IsGreaterOrEqual('
                  'Skin.TimerElapsedSecs(abysslibraryparent),1)">Conditional</animation>') if variant.HIDE_PENDING_PARENT else ""


def video_view(view):
    # Only the video window gets this route. Music and file dialogs share the templates.
    for control_node in view.iter("control"):
        if control_node.find("viewtype") is not None:
            for route in control_node.findall("onup"):
                route.text = "8374"
            if PENDING_PARENT:
                control_node.append(ET.fromstring(PENDING_PARENT))
    if view.get("name") == "MediaMenuCommon":
        # The sidebar already slides on sidebar_visible. A second window
        # animation delays navigation even when the sidebar is off screen.
        motion = view.find("include[.='AbyssNativeOpenClose_Left']")
        if motion is not None:
            view.remove(motion)


def browser_title(title, up, down):
    # The native views start at y=100. Keep their folder and position in the
    # free space between Search and the ribbon, outside the scrolling content.
    arrow = header_button(8374, "ChevronLeft", 162, "Action(Back)", "<onleft>9000</onleft>" + up + down)
    return (arrow + label(title, 225, 15, 292, 36, 20, "$VAR[AbyssVideoTitleInk]",
                          extra="<scroll>true</scroll>")
            + label("$INFO[Container.SortMethod,,   ]$INFO[Container.CurrentItem,, / ]$INFO[Container.NumItems]",
                    225, 49, 292, 28, 17, MUTED, test="Integer.IsGreater(Container.CurrentItem,0)"))


def browser_header(doc, active):
    base = HEADER_IDS[active]
    if active == 14:
        doc.find("views").text = "50,52"
    controls = doc.find("controls")
    views = controls.find("control")
    views.remove(views.find("include[@content='AbyssNativeTopBar']"))
    down = "".join(f'<ondown condition="Control.IsVisible({cid})">{cid}</ondown>'
                   for cid in doc.findtext("views").split(","))
    title = "$VAR[AbyssAddonTitle]" if active == 14 else "$LOCALIZE[1036]"
    bar = img("fadeup", 0, 0, 1920, 100, "80FFFFFF")
    bar += header(active, 50).replace("<ondown>50</ondown>", down)
    bar += browser_title(title, tag("onup", base+1) + tag("onright", base+1), down)
    # Outside the item group so an empty favourites library still has tabs.
    controls.append(ET.fromstring(group(bar, "!$EXP[sidebar_visible]", cid=base+9)))
    ET.SubElement(doc, "onload").text = "RunScript(skin.abyss,glass)"


def backdrop():
    return img(variant.LUEUR, 0, 0, 1920, 1080, "FF" + f"{LUEUR_GAIN:02X}"*3)


def tool_glass(cid, tools=VIDEO_TOOLS):
    x, y, width = tools[cid]
    prop = glass_source("Shows" if tools is SHOW_TOOLS else 1)
    return (header_surface(x, y, width, f"String.IsEmpty({prop})")
            + img(f"$INFO[{prop},,.{cid}.png]", x-15, y-15, width+30, 80, test=f"!String.IsEmpty({prop})"))


def library_tool(cid, text, icon, links, action="", test="", extra="", tools=VIDEO_TOOLS, **options):
    x, y, width = tools[cid]
    button = glass_control(cid, icon, x, y, width, action, links, text=text, extra=extra, **options)
    return group(tool_glass(cid, tools) + button, test)


def view_button(grid_id, up, down):
    # Resolve both commands against the old state before Kodi changes its view.
    links = nav(8371, 8373, up, 0) + down
    actions = (f'<onclick condition="Control.IsVisible({grid_id})">Container.SetViewMode(50)</onclick>'
               f'<onclick condition="Control.IsVisible(50)">Container.SetViewMode({grid_id})</onclick>')
    return library_tool(8372, "", "Rows3", links, extra=actions,
                        selected="Control.IsVisible(50)", selected_icon="LayoutGrid")


def empty_button(key):
    return 9400 + 2 * key


def media_down(key, fallback=""):
    # The title at a tab root is a label, not a focusable breadcrumb.
    button = empty_button(key)
    blank = f"Control.IsVisible({button+100})"
    return (f'<ondown condition="{blank}">{button}</ondown>'
            f'<ondown condition="!{blank} + Control.IsVisible(8373)">8373</ondown>' + fallback)


def gallery(base):
    doc = ET.parse(base / "MyVideoNav.xml")
    ET.SubElement(doc.getroot(), "onload").text = "RunScript(skin.abyss,glass)"
    for section, path in (("Movies","titles"), ("Sets","sets")):
        folder=f"String.IsEqual(Container.FolderPath,videodb://movies/{path}/)"
        for prefix, mode in (("",50), ("!",51)):
            check=folder+f" + {prefix}String.IsEqual(Skin.String(Abyss.{section}View),List)"
            ET.SubElement(doc.getroot(), "onload",condition=check).text=f"Container.SetViewMode({mode})"
    controls = doc.find("controls")
    views = controls.find("control")
    # The poster and list views already supply a full-screen background.
    # Do not keep invisible native layers animating behind them on exit.
    for parent, key in ((controls, "DefaultBackground"), (views, "CommonScrollbars")):
        ref = parent.find(f"include[.='{key}']")
        if ref is not None:
            wrapper = ET.Element("control", type="group")
            ET.SubElement(wrapper, "visible").text = "!Control.IsVisible(51) + !Control.IsVisible(50)"
            parent.insert(list(parent).index(ref), wrapper)
            parent.remove(ref)
            wrapper.append(ref)
    poster = views.find("include[.='View_51_Poster']")
    views.remove(poster)
    views.remove(views.find("include[.='View_50_List']"))
    for rule in views.findall("control/visible"):
        rule.text = rule.text.replace("Control.IsVisible(50) | ", "")
    down = '<ondown condition="Control.IsVisible(50)">50</ondown><ondown condition="Control.IsVisible(51)">51</ondown>'
    other = [cid for cid in doc.findtext("views").split(",") if cid not in ("50", "51")]
    return_to_view = "".join(f'<ondown condition="Control.IsVisible({cid})">{cid}</ondown>' for cid in other)
    top = views.find("include[@content='TopBar']")
    for node in list(views):
        if node.get("content") == "BottomBar" or node.find("include[.='MediaFlags']") is not None:
            frame = ET.Element("control", type="group")
            ET.SubElement(frame, "visible").text = "!Control.IsVisible(51) + !Control.IsVisible(50)"
            views.insert(list(views).index(node), frame)
            views.remove(node)
            frame.append(node)
    shows = "Container.Content(tvshows) | Container.Content(seasons) | Container.Content(episodes)"
    sidebar = views.find("control[include='MediaMenuCommon']")
    shelf = sidebar.find("control[@id='9000']")
    shelf.find("top").text = "108"
    shelf.insert(1, ET.fromstring("<left>23</left>"))
    shelf.insert(2, ET.fromstring("<height>926</height>"))
    sidebar.insert(1, ET.fromstring(label("[B]$VAR[AbyssLibraryTitle][/B]", 46, 25, 410, 66, 31)))
    sidebar.insert(2, ET.fromstring(divider(45, 98, 424)))
    chrome = ""
    chrome += label("[B]$VAR[AbyssBrowseTitle][/B]", 100, 130, 1137, 62, 39, SECONDARY, test=TAB_ROOT)
    chrome += group(tool_glass(8370), f"![{TAB_ROOT}]")
    chrome += btn(8370, "[B]$VAR[AbyssLibraryTitle][/B]", 92, 130, 1137, 62, "Action(Back)",
                  nav(9000, 8373, 8101, 51), f"![{TAB_ROOT}]", icon="ChevronLeft", icon_x=3, offset=54,
                  size=39, color="FFCECED1", focus=WHITE)
    chrome += group(img("round", 80, 133, 56, 56, scene.PAPER) +
                    img("ChevronLeft", 95, 148, 26, 26, scene.BUTTON_INK), "Control.HasFocus(8370)")
    chrome += library_tool(8373, "$VAR[AbyssBrowseFilter]", "ListFilter", nav(8370, 8371, 8101, 51),
                           "Filter", f"Container.CanFilterAdvanced | {VIDEO_ROOT}")
    chrome += library_tool(8371, "$INFO[Container.SortMethod]", "ArrowDownUp", nav(8373, 8372, 8101, 51),
                           extra=('<onclick condition="Control.IsEnabled(3)">SetProperty(Abyss.Sort,1)</onclick>'
                                  '<onclick condition="Control.IsEnabled(3)">SendClick(3)</onclick>'
                                  '<onclick condition="!Control.IsEnabled(3)">SetFocus(9000)</onclick>'))
    chrome += view_button(51, 8101, "<ondown>51</ondown>")
    # Sets and music videos share MyVideoNav. Keep their own page selected
    # instead of jumping to Movies or Files after activating the tab.
    sets = "[Container.Content(sets) | String.StartsWith(Container.FolderPath,videodb://movies/sets/)]"
    clips = "[Container.Content(musicvideos) | String.StartsWith(Container.FolderPath,videodb://musicvideos/)]"
    movies = f"Container.Content(movies) + !{sets}"
    files = f"![{shows}] + !Container.Content(movies) + !{sets} + !{clips}"
    tabs = [(1, movies), (2, shows), (7, files), (8, sets), (11, clips)]
    shortcut = "Window.Property(Abyss.OpenShortcut)"
    tabs = [(i, f"String.IsEmpty({shortcut}) + [{rule}]") for i, rule in tabs]
    tabs.extend((i, f"String.IsEqual({shortcut},{key})") for i, key in FOLDER_TABS.items())
    # Video plug-ins can report movies or shows as their content type.
    plugin = "String.StartsWith(Container.FolderPath,plugin://)"
    tabs = [(i, f"!{plugin} + [{condition}]") for i, condition in tabs] + [(14, plugin)]
    up = "".join(f'<onup condition="{condition}">{HEADER_IDS[i]+1}</onup>' for i, condition in tabs)
    chrome = chrome.replace("<onup>8101</onup>", up)
    # The list and poster views have their own toolbar. In all other views
    # the same ribbon should lead down to the original view, never a hidden list.
    standard = "Control.IsVisible(51) | Control.IsVisible(50)"
    down_to_title = (f'<ondown condition="{standard}">8370</ondown>'
                     f'<ondown condition="![{standard}]">8374</ondown>')
    bar = img("fadeup", 0, 0, 1920, 100, "80FFFFFF", f"![{standard}]")
    for i, condition in tabs:
        dest = down_to_title
        if i in VIDEO_TABS:
            dest = media_down(i, f'<ondown condition="!{VIDEO_ROOT} + !Control.IsVisible(8373) + [{standard}]">8370</ondown>'
                              f'<ondown condition="![{standard}]">8374</ondown>')
        if i in FOLDER_TABS:
            # Empty slots should cost nothing when opening Kodi's file browser.
            bar += (f'<include condition="!String.IsEmpty(Skin.String(Abyss.Folders)) + '
                    f'!Skin.HasSetting(Abyss.Tab{FOLDER_TABS[i]})">AbyssFolderHeader{i}</include>')
        else:
            bar += group(header(i, 8370).replace("<ondown>8370</ondown>", dest), condition, cid=HEADER_IDS[i]+9)
    arrow = browser_title("$VAR[BreadcrumbsVideoVar]", up + up.replace("onup", "onright"), return_to_view)
    views[list(views).index(top)] = ET.fromstring(group(bar + group(arrow, f"![{standard}]"), "!$EXP[sidebar_visible]"))
    # Keep the filter, sort and view controls reachable when the title is a label.
    to_tools = ('<onup condition="Control.IsVisible(8370)">8370</onup>'
                f'<onup condition="!Control.IsVisible(8370) + [Container.CanFilterAdvanced | {VIDEO_ROOT}]">8373</onup>'
                f'<onup condition="!Control.IsVisible(8370) + ![Container.CanFilterAdvanced | {VIDEO_ROOT}]">8371</onup>')
    body = (visible("Container.Content(movies) | Container.Content(sets) | " + shows + " | $EXP[videoasset_true]") +
            "<viewtype label=\"20021\">icon</viewtype>" + nav(9000, 51, 8370, 51) +
            "<orientation>vertical</orientation>" + motion(2 * ROW_MS) + PENDING_PARENT)
    for focused in (False, True):
        kind = "focusedlayout" if focused else "itemlayout"
        card = img("poster", 0, 0, 264, 395, "FF171921")
        card += first(art("ListItem", "poster", "tvshow.poster", "thumb"),
                      lambda t, c: img(t, 0, 0, 264, 395, test=c, aspect="scale", mask="poster"),
                      lambda c: img("$INFO[ListItem.Icon]", 80, 148, 104, 104, test=c, aspect="keep"))
        if not focused:
            card += img("poster", 0, 0, 264, 395, "40000000")
        title = "[B]$INFO[ListItem.Label][/B]"
        if focused:
            card += img("round", 0, 420, 11, 11, WHITE, "Control.HasFocus(51)")
            card += label(title, 21, 406, 243, 39, 20, scene.PAPER, test="Control.HasFocus(51)",
                          extra="<scroll>true</scroll>")
        card += label(title, 0, 406, 264, 39, 20, "FFABABB1", test="!Control.HasFocus(51)" if focused else "")
        card += label("$INFO[ListItem.Year]$INFO[ListItem.Duration(hh:mm),  ·  ]", 0, 445, 264, 32, 18,
                      SECONDARY if focused else "FFABABB1")
        card += img("CircleCheck", 215, 15, 33, 33, WHITE, WATCHED + " + !ListItem.IsResumable")
        card += img("CirclePlay", 215, 15, 33, 33, WHITE, "ListItem.IsResumable")
        body += f'<{kind} width="291" height="515">{card}</{kind}>'
    # View visibility is controlled by CGUIMediaWindow, outside the chrome group.
    views.insert(1, ET.fromstring(group(backdrop(), standard)))
    views.insert(2, ET.fromstring(group(chrome.replace("<ondown>51</ondown>", down), standard)))
    panel = control("panel", 100, 218, 1746, 862, body.replace("<onup>8370</onup>", to_tools), 51)
    table = listing().replace("<onup>8370</onup>", to_tools)
    views.insert(3, ET.fromstring(poster_motion(preview() + panel + table)))
    return ET.tostring(doc.getroot(), encoding="unicode")


def poster_motion(content, rows=""):
    enabled = "!Skin.HasSetting(Abyss.Reduce) + Control.HasFocus(8372)"
    if not rows:
        enabled += " + " + MOVIES
    return group(tag("postermotion", enabled) + (tag("posterrows", rows) if rows else "") + content)


def show_gallery(video):
    # Kodi treats a TV show as a directory in MyVideoNav, regardless of the
    # file selection preference. A directory provider supports Info on OK.
    # Share the poster layout and leave the full native library accessible.
    poster = ET.fromstring(video).find(".//control[@id='51'][@type='panel']")
    for key in ("visible", "viewtype", "animation"):
        for node in poster.findall(key):
            poster.remove(node)
    poster.find("onleft").text = "8370"
    for route in poster.findall("onup"):
        poster.remove(route)
    ET.SubElement(poster, "onup").text = "8372"
    rows = "String.IsEqual(Window.Property(Abyss.Rows),1)"
    for focused in (False, True):
        kind = "focusedlayout" if focused else "itemlayout"
        poster.find(kind).set("condition", "!" + rows)
        layout = ET.SubElement(poster, kind, condition=rows, width="1746", height="90")
        layout.append(ET.fromstring(group(table_row(focused, 51), x=673, y=48, w=1069, h=82)))
    ET.SubElement(poster, "onclick").text = "Action(Info)"
    ET.SubElement(poster, "content", target="videos", sortby="title", sortorder="ascending",
                  limit="0", browse="never").text = "videodb://tvshows/titles/"
    body = backdrop() + header(2, 8370, shows=True).replace(
        "<ondown>8370</ondown>", '<ondown condition="Library.HasContent(tvshows)">8370</ondown>'
        '<ondown condition="!Library.HasContent(tvshows)">8375</ondown>')
    body += label("[B]$LOCALIZE[31735][/B]", 100, 130, 1137, 62, 39, SECONDARY)
    has_shows = "Library.HasContent(tvshows)"
    body += library_tool(8370, 14022, "ListVideo", nav(51, 8372, 8601, 51),
                         "ActivateWindow(Videos,videodb://tvshows/titles/,return)", has_shows, tools=SHOW_TOOLS)
    body += library_tool(8372, "", "Rows3", nav(8370, 51, 8601, 51), test=has_shows,
                         extra=(f'<onclick condition="!{rows}">SetProperty(Abyss.Rows,1)</onclick>'
                                f'<onclick condition="{rows}">ClearProperty(Abyss.Rows)</onclick>'),
                         tools=SHOW_TOOLS, selected=rows, selected_icon="LayoutGrid")
    table = movie_preview(rows, length=20360).replace("ListItem.", "Container(51).ListItem.")
    empty = label(20094, 103, 250, 1050, 52, 23, MUTED)
    empty += btn(8375, 10048, 100, 328, 580, 68, "ActivateWindow(Videos,sources://video/,return)",
                 nav(8600, 8601, 8601, 8601), icon="ListVideo", icon_x=18, offset=62, surface="CB1Panel")
    body += group(empty, "!" + has_shows)
    return ('<window id="1126"><defaultcontrol>51</defaultcontrol><menucontrol>8370</menucontrol>'
            '<onload condition="String.IsEqual(Skin.String(Abyss.ShowsView),List)">SetProperty(Abyss.Rows,1)</onload>'
            '<onload condition="!String.IsEqual(Skin.String(Abyss.ShowsView),List)">ClearProperty(Abyss.Rows)</onload>'
            '<onload condition="!Library.HasContent(tvshows)">SetFocus(8375)</onload>'
            '<onload>RunScript(skin.abyss,glass)</onload><controls>' + body
            + poster_motion(table + ET.tostring(poster, encoding="unicode"), rows) + '</controls></window>')


def details(base):
    doc = ET.parse(base / "DialogVideoInfo.xml")
    controls = doc.find("controls")
    commands = controls.find(".//control[@id='5000']/content")
    primary = ET.Element("content")
    for item in list(commands):
        if item.findtext("onclick") == "SendClick(8)":
            commands.remove(item)
            primary.append(item)
    meta = controls.find(".//control[@id='4000']")
    for key, value in (("left", 1021), ("top", 314), ("height", 508), ("onleft", 5010),
                       ("onright", 5010), ("onup", 5010), ("ondown", 5010)):
        meta.find(key).text = str(value)
    ET.SubElement(meta, "onback").text = "5002"
    for el in list(controls):
        if el.get("type") == "group":
            controls.remove(el)
    root = doc.getroot()
    ET.SubElement(root, "defaultcontrol", always="true").text = "170"
    for action in scene.details_actions():
        node = ET.SubElement(root, "onload")
        node.text = action
    ET.SubElement(root, "onload", condition=scene.SERIES).text = "SetFocus(5300)"
    body = scene.backdrop() + scene.header() + scene.title()
    for action in root.findall("onload"):
        if (action.text or "").startswith("SetFocus(5000"):
            action.set("condition", "!" + feature_view.FEATURE + " + !" + scene.SERIES)
    ET.SubElement(root,"onload",condition=feature_view.FEATURE).text="SetFocus(5200)"
    ET.SubElement(root,"onload",condition="ListItem.IsResumable").text="SetProperty(Ink.resume,yes)"
    people=[f"cast{i}{k}" for i in range(5) for k in ("name","role","thumbnail")]
    for prop in ("resume","audioID","subtitleID","audio","subtitle","source",*people):
        ET.SubElement(root,"onunload").text=f"ClearProperty(Ink.{prop})"
    copy = scene.summary() + scene.story(True) + scene.story(False)

    # Keep Kodi's original play/browse command for items outside the series library.
    actions = nav(5002, 5001, 170, 5100) + "<orientation>horizontal</orientation>"
    # A selected Kodi list item can retain focusedlayout after focus leaves its container.
    chips = []
    for focus in (False, True):
        chip = img("tab-active", 0, 0, 198, 48, scene.PAPER, border="24,0,24,0") if focus else scene.lens(5000,198)
        ink = scene.BUTTON_INK if focus else scene.PAPER
        chip += img("Play", 22, 12, 24, 24, ink)
        chip += label("[B]$INFO[ListItem.Label][/B]", 50, 0, 131, 48, 20, ink, "center")
        chips.append(chip)
    idle, active = chips
    selected = group(idle, "!Control.HasFocus(5000)", w=198, h=48)
    selected += group(active, "Control.HasFocus(5000)", w=198, h=48)
    actions += f'<itemlayout width="198" height="48">{idle}</itemlayout>'
    actions += f'<focusedlayout width="198" height="48">{selected}</focusedlayout>'
    copy += control("list", 640, 451, 198, 48, actions + ET.tostring(primary, encoding="unicode"), 5000)
    buttons = scene.disc(5001, "Heart", 850, 451, 48, "RunScript(skin.abyss,favourite)",
                          nav(5000, 5002, 170, 5100))
    buttons += scene.disc(5002, "Ellipsis", 910, 451, 48, ["SetProperty(Abyss.More,1)", "SetFocus(5010)"],
                          nav(5001, 5000, 170, 5100), extra="<onfocus>ClearProperty(Abyss.More)</onfocus>")
    copy += group(buttons)
    body += group(scene.appear(44, 7) + group(copy, "!" + feature_view.FEATURE + " + !" + scene.SERIES)
                  + group(series_view.description() + series_view.actions(), scene.SERIES)
                  + group(feature_view.summary(), feature_view.FEATURE))
    body += group(scene.appear(72, 10) + feature_view.cast() + scene.lower()
                  + group(series_view.seasons() + series_view.episodes(), scene.SERIES))
    body += scene.artwork()
    # Native metadata and all additional Kodi actions share one secondary sheet.
    close = "<onback>5002</onback>"
    extra = nav(4000, 4000, 5010, 5010) + close + motion(220)
    for focus in (False, True):
        kind = "focusedlayout" if focus else "itemlayout"
        ink = "CB1FocusText" if focus else "CB1Muted"
        line = img("corner", 0, 3, 537, 55, "CB1Focus", "Control.HasFocus(5010)", border=12) if focus else ""
        line += img("$INFO[ListItem.Icon]", 15, 16, 29, 29, ink, aspect="keep")
        line += label("$INFO[ListItem.Label]", 64, 0, 456, 61, 21, ink)
        extra += f'<{kind} width="548" height="61">{line}{divider(0,60,537)}</{kind}>'
    # Reuse the active movie dialog rather than changing the default Play action.
    for view, title, icon, key, show in (
            ("collection", 31746, "Grid3X3", "SetID", "Integer.IsGreater(ListItem.SetID,0)"),
            ("versions", 31748, "ListVideo", "DBID", "ListItem.HasVideoVersions"),
            ("cast", 31732, "Users", "DBID", "!String.IsEmpty(ListItem.Cast)")):
        entry = ET.Element("item")
        ET.SubElement(entry, "visible").text = "String.IsEqual(ListItem.DBType,movie) + " + show
        ET.SubElement(entry, "label").text = f"$LOCALIZE[{title}]"
        ET.SubElement(entry, "icon").text = "abyss/" + icon + ".png"
        ET.SubElement(entry, "onclick").text = f"RunScript(skin.abyss,{view},$INFO[ListItem.{key}])"
        commands.insert(0, entry)
    episode = series_view.ITEM
    saved = "String.IsEqual(Window.Property(Abyss.Star),yes)"
    played = f"Integer.IsGreater({episode}.PlayCount,0)"
    for title, icon, test, action in (
            (14076, "Heart", "!" + saved, "favourite"),
            (14077, "Heart", saved, "favourite"),
            (16103, "Check", "!" + played, "serieswatched"),
            (16104, "Check", played, "serieswatched"),
            (207, "ListVideo", "true", "seriesplot")):
        entry = ET.Element("item")
        ET.SubElement(entry, "visible").text = f"{scene.SERIES} + {series_view.AVAILABLE} + {test}"
        ET.SubElement(entry, "label").text = f"$LOCALIZE[{title}]"
        ET.SubElement(entry, "icon").text = "abyss/" + icon + ".png"
        target = "" if action == "favourite" else f",$INFO[{episode}.DBID]"
        ET.SubElement(entry, "onclick").text = f"RunScript(skin.abyss,{action}{target})"
        commands.insert(0, entry)
    extra += ET.tostring(commands, encoding="unicode")
    menu = img("colors/white.png", 0, 0, 1920, 1080, "AD030809")
    menu += glass(340, 193, 1240, 694)
    menu += label("[B]$LOCALIZE[31734][/B]", 394, 205, 1050, 80, 31)
    menu += divider(394, 283, 1132)
    menu += control("list", 394, 308, 548, 549, extra, 5010)
    menu += ET.tostring(meta, encoding="unicode")
    body += group(menu, "String.IsEqual(Window.Property(Abyss.More),1)")
    down = ('<ondown condition="Control.IsVisible(5102)">5102</ondown>'
            '<ondown condition="Control.IsVisible(5125)">5125</ondown>')
    body = body.replace("<ondown>5100</ondown>", down)
    body = body.replace("<ondown>5000</ondown>",
                        '<ondown condition="Control.IsVisible(5000)">5000</ondown>'
                        '<ondown condition="!Control.IsVisible(5000)">5001</ondown>')
    view=ET.fromstring(group(body))
    for parent in view.iter():
        if parent.get("id") in ("170", "171"):
            ET.SubElement(parent, "onback", condition=scene.SERIES).text = "5300"
        for rule in list(parent.findall("onback"))+list(parent.findall("ondown")):
            if rule.text=="5002" and rule.tag=="onback":
                parent.insert(0,ET.fromstring(f'<onback condition="{scene.SERIES}">5302</onback>'))
                parent.insert(0,ET.fromstring(f'<onback condition="{feature_view.FEATURE}">5252</onback>'))
            if rule.text=="5000" and rule.tag=="ondown" and parent.get("id") in ("170","171"):
                parent.insert(0,ET.fromstring(f'<ondown condition="{scene.SERIES}">5300</ondown>'))
                parent.insert(0,ET.fromstring(f'<ondown condition="{feature_view.FEATURE}">5200</ondown>'))
    controls.insert(8,view)
    return ET.tostring(root, encoding="unicode")


WATCHED = "Integer.IsGreater(ListItem.PlayCount,0)"
# Match Estuary's WatchedStatusVar, including sets grouped into a movie list.
HAS_COUNTS = ("[[String.IsEqual(ListItem.DBType,season) | String.IsEqual(ListItem.DBType,tvshow)]"
              " + Integer.IsGreater(ListItem.Property(TotalEpisodes),0)"
              " | String.IsEqual(ListItem.DBType,set) + Integer.IsGreater(ListItem.Property(Total),0)]")


def movie_row(focused):
    line = img("corner", 0, 1, 1059, 78, "FFF2F2F4", border=16) if focused else ""
    ink = "FF0F1012" if focused else "FFD6D5DD"
    secondary = "FF353539" if focused else "FFB2B0B5"
    title = "[B]$INFO[ListItem.Label][/B]" if focused else "$INFO[ListItem.Label]"
    line += first(art("ListItem", "thumb", "landscape", "fanart"),
                  lambda t, c: img(t, 13, 9, 108, 60, "FFFFFFFF" if focused else "CFFFFFFF",
                                   c, aspect="scale", mask="tile"),
                  lambda c: img("$INFO[ListItem.Icon]", 13, 9, 108, 60, test=c, aspect="keep"))
    line += control("progress", 20, 62, 94, 4,
                    '<visible>ListItem.IsResumable</visible><info>ListItem.PercentPlayed</info>'
                    '<texturebg colordiffuse="65FFFFFF">colors/white.png</texturebg>'
                    '<lefttexture/><righttexture/><overlaytexture/><midtexture>colors/white.png</midtexture>')
    line += img("CircleCheck", 94, 12, 23, 23, WHITE, WATCHED)
    line += label(title, 146, 0, 485, 80, 23, ink, extra="<scroll>true</scroll>" if focused else "")
    line += label("$INFO[ListItem.Year]", 653, 0, 94, 80, 20, secondary, "center")
    line += img("Star", 801, 29, 21, 21, secondary, "!String.IsEmpty(ListItem.Rating)")
    line += label("$INFO[ListItem.Rating]", 831, 0, 66, 80, 21, ink)
    line += label("$INFO[ListItem.Duration(hh:mm)]", 909, 0, 110, 80, 20, secondary, "right", "!" + HAS_COUNTS)
    line += label("$VAR[WatchedStatusVar]", 903, 0, 136, 80, 20, secondary, "right", HAS_COUNTS)
    return line


def table_row(focused, cid):
    row = movie_row(False)
    if not focused:
        return row
    return (group(row, f"!Control.HasFocus({cid})", w=1069, h=82)
            + group(movie_row(True), f"Control.HasFocus({cid})", w=1069, h=82))


def listing():
    body = (nav(9000, 9000, 8370, 50) + '<viewtype label="535">list</viewtype>'
            '<orientation>vertical</orientation>' + motion(260) + PENDING_PARENT)
    # One native view ID keeps Kodi's selection, sort and history for both layouts.
    body += (f'<animation effect="slide" start="0,0" end="-674,-40" time="1" '
             f'condition="!{MOVIES} + !{VIDEO_ROOT}">Conditional</animation>'
             '<animation effect="slide" start="0,0" end="-674,0" time="1" '
             f'condition="{VIDEO_ROOT} + !Container.Content(sets)">Conditional</animation>')
    for focused in (False, True):
        kind = "focusedlayout" if focused else "itemlayout"
        row = table_row(focused, 50)
        body += f'<{kind} width="1069" height="82" condition="{MOVIES}">{row}</{kind}>'
        line = img("corner", 0, 1, 880, 89, "CB1Focus", "Control.HasFocus(50)", border=14) if focused else ""
        line += img("$INFO[ListItem.Icon]", 1, 10, 108, 72, aspect="keep")
        ink = "CB1FocusText" if focused else SECONDARY
        rated = "String.IsEqual(ListItem.DBType,episode) + !String.IsEmpty(ListItem.Rating)"
        metadata = f"[{HAS_COUNTS} | [{rated}]]"
        for width, test in ((724, "!" + metadata), (556, metadata)):
            line += label("$INFO[ListItem.Label]", 126, 0, width, 92, 22, ink, test=test,
                          extra="<scroll>true</scroll>" if focused else "")
        line += label("$VAR[WatchedStatusVar]", 697, 0, 141, 92, 20, ink, "right", HAS_COUNTS)
        line += img("Star", 751, 35, 21, 21, ink, rated)
        line += label("$INFO[ListItem.Rating]", 780, 0, 58, 92, 21, ink, test=rated)
        line += img("CircleCheck", 853, 33, 25, 25, ink, WATCHED + " + !ListItem.IsResumable")
        line += img("CirclePlay", 853, 33, 25, 25, ink, "ListItem.IsResumable")
        body += f'<{kind} width="897" height="92">{line}{divider(0,91,880)}</{kind}>'
    body += ("<onfocus>SetProperty(Abyss.PosterSlot,list,videos)</onfocus>"
             "<onunfocus>ClearProperty(Abyss.PosterSlot,videos)</onunfocus>")
    return control("list", 773, 266, 1069, 9*82, body, 50)


def movie_preview(test=FILM_LIST, length=180):
    poster = first(art("ListItem", "poster"),
                   lambda t, c: img(t, *LIST_POSTER, test=c, aspect="scale", mask="jacket",
                                    extra="<fadetime>245</fadetime>"),
                   lambda c: img("$INFO[ListItem.Icon]", *LIST_POSTER, test=c, aspect="keep"))
    poster += label("[B]$INFO[ListItem.Label][/B]", 103, 797, 611, 57, 31, scene.PAPER, "center",
                    extra="<scroll>true</scroll>")
    poster += control("grouplist", 103, 855, 611, 46, "<orientation>horizontal</orientation><align>center</align>"
                      "<itemgap>12</itemgap>" + format_badges("ListItem"))
    poster += synopsis("Table", 103, 917, "FFD6D5DD", extra="<align>center</align>")
    table = group(poster, "!ListItem.IsParentFolder")
    for key, x, width, align in ((369, 919, 390, "left"), (562, 1426, 94, "center"),
                                 (563, 1567, 90, "center"), (length, 1682, 115, "right")):
        table += label(key, x, 205, width, 37, 18, "FFACABB2", align)
    table += img("colors/white.png", 786, 250, 1010, 1, "22FFFFFF")
    return group(table, test)


def preview():
    stock = ("String.StartsWith(ListItem.Icon,Default) + String.IsEmpty(ListItem.Art(landscape))"
             " + String.IsEmpty(ListItem.Art(fanart)) + String.IsEmpty(ListItem.Art(poster))"
             " + [String.IsEmpty(ListItem.Art(thumb)) | String.IsEqual(ListItem.Art(thumb),ListItem.Icon)]")
    artbox = first(art("ListItem", "thumb", "landscape", "fanart", "poster") + ["ListItem.Icon"],
                   lambda t, c: img(t, 1050, 238, 765, 427, test=c, aspect="keep", mask="tile",
                                    extra="<fadetime>260</fadetime>"))
    artbox = group(artbox, f"![{stock}]")
    artbox += img("$INFO[ListItem.Icon]", 1050, 417, 186, 186, "CB1Muted", stock, aspect="keep",
                  extra="<fadetime>260</fadetime>")
    artbox += label("[B]$INFO[ListItem.Label][/B]", 1050, 686, 757, 61, 29)
    artbox += synopsis("Video", 1050, 767)
    parent = img("FolderOpen", 1374, 366, 110, 110, "CB1Muted")
    parent += label(20094, 1050, 512, 765, 60, 30, "CB1Text", "center")
    parent += label("$LOCALIZE[342]    ·    $LOCALIZE[20343]", 1050, 580, 765, 44, 21, "CB1Muted", "center")
    preview = group(artbox, "!ListItem.IsParentFolder")
    preview += group(parent, "ListItem.IsParentFolder + String.StartsWith(Container.FolderPath,sources://video)")
    return movie_preview() + group(preview, f"Control.IsVisible(50) + !{MOVIES} + !{VIDEO_ROOT}")


def select_dialog(base):
    """Specialise the native list only while the matching chooser is open."""
    doc = ET.parse(base / "DialogSelect.xml").getroot()
    controls = doc.find("controls")
    default = controls.find("include[.='DefaultDialogSelectLayout']")
    test = "String.IsEqual(Window(Videos).Property(Abyss.Sort),1)"
    palette = "String.IsEqual(Window(Home).Property(Abyss.ChoosingPalette),1)"
    default.set("condition", default.get("condition") + " + !" + test + " + !" + palette)
    controls.insert(0, ET.fromstring(f'<include condition="{palette}">AbyssPaletteMenu</include>'))
    controls.insert(0, ET.fromstring(f'<include condition="{test} + !{palette}">AbyssSortMenu</include>'))
    ET.SubElement(doc, "onunload", condition=test).text = "ClearProperty(Abyss.Sort,Videos)"
    return ET.tostring(doc, encoding="unicode")


def palette_menu():
    from palettes import NAMES, colors, preview, swatches

    # Keep Kodi's selection, confirmation and Back handling on its standard list.
    items = nav(9002, 9002, 3, 3) + motion(210)
    for focus in (False, True):
        kind = "focusedlayout" if focus else "itemlayout"
        line = img("corner", 0, 3, 584, 76, "CB1Focus", "Control.HasFocus(3)", border=12) if focus else ""
        for key in NAMES:
            name = "Slate" if key == "Vert" else key
            colours = swatches(colors(key))
            cond = f"String.IsEqual(ListItem.Label,{name})"
            line += img("round", 19, 24, 34, 34, "FF53627A", cond)
            for i, colour in enumerate(colours):
                line += img("round", 21 + i * 21, 26, 30, 30, colour, cond)
        line += label("$INFO[ListItem.Label]", 116, 0, 390, 82, 25, "CB1FocusText" if focus else "CB1Text",
                      extra=f"<selectedcolor>{'CB1FocusText' if focus else 'CB1Tool'}</selectedcolor>")
        line += img("Check", 531, 27, 28, 28, "CB1Tool", "ListItem.IsSelected")
        items += f'<{kind} width="584" height="82">{line}</{kind}>'
    body = img("colors/white.png", 0, 0, "100%", "100%", "CB1Base")
    body += img("sheet-wash", 0, 0, 1920, 1080, "CB1Bottom")
    body += img("corner", 210, 261, 648, 558, "CB1Panel", border=20)
    body += label("[B]$LOCALIZE[31751][/B]", 254, 282, 490, 60, 29, "CB1Text")
    body += btn(9002, "", 772, 289, 46, 46, "Back", nav(3, 3, 3, 3), icon="X", color="CB1Muted")
    body += divider(242, 362, 584)
    body += control("list", 242, 378, 584, 410, items, 3)
    body += preview(900, 300, selecting=True)
    return group(body)


def sort_menu():
    items = nav(0, 9002, 3, 3) + motion(210)
    for focus in (False, True):
        kind = "focusedlayout" if focus else "itemlayout"
        line = img("corner", 0, 1, 522, 66, "CB1Focus", "Control.HasFocus(3)", border=10) if focus else ""
        line += label("$INFO[ListItem.Label]", 18, 0, 449, 68, 22, "CB1FocusText" if focus else "CB1Muted")
        line += img("Check", 481, 22, 23, 23, "CB1Tool", "ListItem.IsSelected")
        line += img("ChevronRight", 482, 23, 21, 21, MUTED, "!ListItem.IsSelected")
        line += img("colors/white.png", 0, 67, 518, 1, "11C1DFD5")
        items += f'<{kind} width="522" height="68">{line}</{kind}>'
    body = img("colors/white.png", 0, 0, "100%", "100%", "AD030809")
    body += img("sheet", 662, 206, 595, 668, border=22)
    body += label("[B]$LOCALIZE[31736][/B]", 699, 226, 438, 60, 31)
    body += btn(9002, "", 1182, 235, 43, 43, "Back", nav(3, 3, 3, 3), icon="X", color=MUTED)
    body += divider(699, 294, 522) + control("list", 699, 299, 522, 544, items, 3)
    body += img("ChevronDown", 948, 845, 23, 23, MUTED, "Container(3).HasNext")
    return group(body)
