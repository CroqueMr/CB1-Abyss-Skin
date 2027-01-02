# SPDX-License-Identifier: GPL-2.0-or-later
from abyss.genres import SLOTS, _combine
from abyss.views import tile_width, FORMATS, POSTERS, slots, FOLDERS, WINDOWS, WEEKS, setting
import rails
import transport
import variant
from abyss.header_metrics import FOLDER_HEADERS, SCROLL_ZOOM, home_glass_parts
from layout import (BOXES, MUTED, WHITE, btn, control, divider, group, header_button,
                    header_clock, img, label,
                    loc, motion, nav, panel, synopsis, tab_type, tag, visible, window)

ROW_MS = 131
FOLD_MS = 238
POSTER_MS = 312
RAIL_MS = 200
SCROLL_SETTING = "Skin.HasSetting(Abyss.Scroller)"
# Kodi defers ReloadSkin until the drawer closes. Bind live effects to the
# layout loaded by Home, so neither changes ahead of the other.
SCROLLER = "String.IsEqual(Window(Home).Property(Abyss.ScrollLayout),true)"
# A second row is useful only after moving past the first populated provider.
EXPANDED = f"{SCROLLER} + !String.IsEmpty(Control.GetLabel(5190))"
STEP = 313

LOGO_TOP = 670 - 162 - BOXES["Home"][1]

TABS = [
    ("Home", 10000, "Home"), ("Movies", 342, "Videos,videodb://movies/titles/,return"),
    ("Shows", 20343, "Videos,videodb://tvshows/titles/,return"), ("TV", "TV", "TVChannels"),
    ("DVR", "DVR", "TVRecordings"), ("Music", 2, "Music,musicdb://albums/,return"),
    ("Favourites", 10134, "1129"), ("Files", 744, "Videos,sources://video/,return"),
    ("Sets", 31722, "Videos,videodb://movies/sets/,return"), ("Guide", 31721, "TVGuide"),
    ("Radio", 19021, "RadioChannels"), ("Clips", 31723, "Videos,videodb://musicvideos/titles/,return"),
    ("Pictures", 31724, "Pictures,root,return"), ("Games", 15016, "Games,root,return"), ("Addons", 24001, "AddonBrowser"),
    ("Programs", 10001, "Programs,addons://sources/executable/,return"), ("Weather", 8, "Weather"),
] + [(key, f"$INFO[Window(Home).Property(Abyss.{key})]", "") for key in FOLDERS]
STANDARD_ROWS = [
    ("Resume", 31700, _combine(["special://skin/playlists/inprogress_movies.xsp",
                                "special://skin/playlists/abyss_resume_episodes.xsp"]), "videos"),
    ("Episodes", 31701, "plugin://skin.abyss/next/", "videos"),
    ("Movies", 31702, "videodb://movies/titles/", "videos"),
    ("Shows", 31717, "special://skin/playlists/abyss_recent_shows.xsp", "videos"),
    ("TV", 19020, "pvr://channels/tv/*?view=lastplayed", "tvchannels"),
    ("DVR", 19163, "pvr://recordings/tv/active?view=flat", "tvrecordings"),
    ("Music", 31704, "musicdb://recentlyaddedalbums/", "music"),
    ("Favourites", 10134, "$VAR[AbyssFavouriteRailAll]", "favouritesbrowser"),
]
ROWS = STANDARD_ROWS + [
    (f"Genre{i}", f"$INFO[Window(Home).Property(Abyss.Genre{i})]",
     f"$INFO[Window(Home).Property(Abyss.Genre{i}Path)]", "videos")
    for i in range(SLOTS)
]


def enabled(section, index):
    name = (TABS if section == "Tab" else ROWS)[index][0]
    if section == "Row" and index >= len(STANDARD_ROWS):
        return f"!String.IsEmpty(Window(Home).Property(Abyss.{name}))"
    if name in FOLDERS:
        return f"!String.IsEmpty(Window(Home).Property(Abyss.{name})) + !Skin.HasSetting(Abyss.Tab{name})"
    return f"!Skin.HasSetting(Abyss.{section}{name})"


def candidates(zone, slot):
    if zone == "Tab":
        yield from enumerate(TABS)
        return
    # Genre controls are assigned consecutively in the user's chosen order.
    # Only the standard rows can be interleaved between them.
    count = len(STANDARD_ROWS)
    yield from enumerate(STANDARD_ROWS)
    for i in range(max(count, slot), min(len(ROWS), slot + count + 1)):
        yield i, ROWS[i]


def ordered(zone, controls, page="Home"):
    entries = (TABS if zone == "Tab" else ROWS) if page=="Home" else list(rails.providers(page))
    out = ""
    for i, current in enumerate(entries):
        slot = f"Skin.String({setting(page,zone)}Order{i})"
        for _, (name, *_) in (candidates(zone, i) if page=="Home" else enumerate(entries)):
            check = f"String.IsEqual({slot},{name})"
            if name == current[0]:
                check += f" | String.IsEmpty({slot})"
            if zone == "Row":
                out += (f'<include condition="{check}" content="Abyss{controls}{name}">'
                        f'<param name="slot" value="{i}"/></include>')
            else:
                out += f'<include condition="{check}">Abyss{controls}{name}</include>'
    return out


PROVIDERS = {"TV": 1131, "DVR": 1132, "Guide": 1133, "Radio": 1134, "Weather": 1135}


def provider_actions(name, action):
    missing = "String.IsEmpty(Weather.Plugin)" if name == "Weather" else "!System.HasPVRAddon"
    setup = f"ActivateWindow({PROVIDERS[name]})"
    return (f'<onclick condition="{missing}">{setup}</onclick>'
            f'<onclick condition="![{missing}]">{action}</onclick>')


def home_destinations(xml):
    # The empty-library buttons replace the rail as the Down destination.
    return xml.replace("<ondown>510</ondown>",
                       '<ondown condition="Control.IsVisible(515)">516</ondown>'
                       '<ondown condition="!Control.IsVisible(515)">510</ondown>')


HEADER_IDS = {0: 8100, 1: 8100, 2: 8600, 3: 8100, 4: 8100, 5: 8100, 6: 8100, 7: 8700, 8: 8800,
              9: 8100, 10: 8600, 11: 8900, 12: 8100, 13: 8100, 14: 8500, 15: 8100, 16: 8100}
FOLDER_TABS = {i: name for i, (name, _, _) in enumerate(TABS) if name in FOLDERS}
HEADER_IDS.update(zip(FOLDER_TABS, FOLDER_HEADERS, strict=True))


def enter(mode, delay, duration, x=0, y=0, *, fade=None, when="", easing="cubic"):
    """Use the same playback clock in generated windows and shared controls."""
    cue = f"String.IsEqual(Window(Home).Property(Abyss.Entry),{mode})"
    if when:
        cue += " + " + when
    effects = (f'<effect type="fade" start="0" end="100" delay="{delay}" '
               f'time="{fade or duration}" tween="sine" easing="inout"/>')
    if x or y:
        effects += (f'<effect type="slide" start="{x},{y}" end="0,0" time="{duration}" '
                    f'delay="{delay}" tween="{easing}" easing="out"/>')
    return f'<animation type="Conditional" condition="{cue}" reversible="false">{effects}</animation>'


def drop(delay):
    return enter("full", delay, 288, y=-78, fade=202, easing="quadratic")


def home_button(name, clock_width, body):
    left, right = home_glass_parts(clock_width)[name]
    glass = img(f"$INFO[{glass_source(0)},,.{name}.png]", left, 0, right-left, 125)
    delay = {"menu": 52, "search": 72, "profile": 51, "clock": 77}[name]
    return group(drop(delay) + glass + body)


def copy_entry(delay, quick):
    return enter("full", delay, 262, x=22, fade=225) + enter("tab", quick, 145, x=8, fade=125)


def tile_entry(index, when="", count=5):
    # Keep the overall entry time independent of the number of columns.
    # Cold library providers create their item layouts after WindowOpen.
    # Arm the individual cells once the first selected item is bound.
    ready = "Skin.TimerIsRunning(abyssentry)"
    when = f"{ready} + {when}" if when else ready
    return (enter("full", 227+round(178*index/(count-1)), 287, y=40, fade=232, when=when)
            + enter("tab", 66+round(33*index/(count-1)), 131, y=13, fade=106, when=when))


def visible_tiles(cid):
    # Inside a list layout Kodi resolves both ListItem operands against
    # the current item. Read the shelf's visible positions outside it.
    # A cropped neighbour sits on either side of the visible slots.
    labels = "".join(control("label", -100, 0, 1, 1,
                            tag("label", f"$INFO[Container({cid}).ListItemPosition({slot}).CurrentItem]") +
                            "<font>abyss16</font><textcolor>00FFFFFF</textcolor>", cid*10+slot)
                    for slot in range(max(map(slots, FORMATS)) + 2))
    return group(labels, "!String.IsEmpty(Window(Home).Property(Abyss.Entry))")


def tile_cascade(count=5):
    motion = ""
    # On a cold start the list assigns CurrentItem while rendering its
    # first frame. Until then the first shelf starts at item one.
    shifted = "Integer.IsGreater(Control.GetLabel($PARAM[rail]1),1)"
    for i in range(count):
        slots=(0,1) if not i else (count,count+1) if i==count-1 else (i+1,)
        test = " | ".join(f"Integer.IsEqual(ListItem.CurrentItem,Control.GetLabel($PARAM[rail]{s}))"
                          for s in slots)
        initial = f"String.IsEqual(ListItem.CurrentItem,{i+1})"
        if i == count-1:
            initial = f"[{initial} | String.IsEqual(ListItem.CurrentItem,{count+1})]"
        motion += tile_entry(i, f"[[!{shifted} + {initial}] | [{shifted} + [{test}]]]", count)
    return motion


def glass_source(active):
    # The incoming page must never inherit the outgoing home image.
    if str(active).startswith("Rail"):
        return "Window(Home).Property(Abyss.Glass)"
    prop = {0: "Abyss.Glass", "Shows": "Abyss.ShowsGlass", 9: "Abyss.GuideGlass"}.get(active, "Abyss.LibraryGlass")
    return f"Window(Home).Property({prop})"


def top_bar(buttons, *, active):
    fallback = f"String.IsEmpty({glass_source(active)})"
    artwork = active == 0 or str(active).startswith("Rail")
    body = header_clock(fallback, decorate=home_button if artwork else None)
    for i, (cid, icon, action, links) in enumerate(buttons):
        button = header_button(cid, icon, 46 + 58*i, action, links, fallback)
        body += home_button(icon.lower(), 0, button) if artwork else button
    return body


def header_variables():
    xml = ""
    for i, (_, title, _) in enumerate(TABS):
        text = f"Window(Home).Property(Abyss.NavTitle{i})"
        xml += (f'<variable name="AbyssTabText{i}"><value condition="!String.IsEmpty({text})">$INFO[{text}]</value>'
                f'<value>{loc(title)}</value></variable>')
    # OnFocus actions run after focus changes. Read it directly so that a
    # quick reversal cannot show the previous page for a frame.
    for active, base in HEADER_IDS.items():
        xml += f'<variable name="AbyssTabPage{active}">'
        xml += '<value condition="String.IsEqual(Window(Home).Property(Abyss.NavReady),native)">0</value>'
        for i in range(len(TABS)):
            xml += (f'<value condition="Control.HasFocus({base+10+i})">'
                    f'$INFO[Window(Home).Property(Abyss.Page{i})]</value>')
        xml += f'<value>$INFO[Window(Home).Property(Abyss.Page{active})]</value></variable>'
    # Even the widest labels fit three per page. Switch the glass on the
    # very same frame as the focus, without any artwork work on a keypress.
    # Both the show shelf and Kodi's video library select tab 2. They
    # have distinct backgrounds, including while one fades into the other.
    for ribbon in (*HEADER_IDS, "Shows", *("Rail"+key for key in WINDOWS)):
        active = next((i for i,t in enumerate(TABS) if t[0]==str(ribbon).removeprefix("Rail")), ribbon)
        base = HEADER_IDS[active]
        xml += f'<variable name="AbyssRibbon{ribbon}">'
        source = glass_source(ribbon)
        neutral = "Window(Home).Property(Abyss.NavGlass)"
        for page in range(1, (len(TABS)+2)//3):
            test = f"String.IsEqual(Control.GetLabel({base+4}),{page})"
            xml += (f'<value condition="{test} + String.IsEmpty({source})">$INFO[{neutral},,.{page}.png]</value>'
                    f'<value condition="{test}">$INFO[{source},,.{page}.png]</value>')
        xml += (f'<value condition="String.IsEmpty({source})">$INFO[{neutral}]</value>'
                f'<value>$INFO[{source}]</value></variable>')
    return xml + transport.variables(HEADER_IDS, (len(TABS)+2)//3)


def tab_button(item, cid=None):
    tab = control("button", 0, 0, "auto", 48, item, cid)
    tab = tab.replace('<width>auto</width>', '<width min="80" max="220">auto</width>')
    return tab_type(tab, home=True)


def video_tab(target, condition=""):
    # Container.Update leaves Kodi's start directory pointing at the old tab.
    # Replace the root only within Videos so Back still returns to the caller.
    guard = f"{condition} + " if condition else ""
    return (f'<onclick condition="{guard}Window.IsActive(videos)">ReplaceWindow({target})</onclick>'
            f'<onclick condition="{guard}!Window.IsActive(videos)">ActivateWindow({target})</onclick>')


def header(active, down, defs=None, *, shows=False, rail=""):
    base = HEADER_IDS[active]
    ribbon = "Rail"+rail if rail else "Shows" if shows else active
    # Enter the list at the correct end. Kodi follows disabled controls'
    # links, including when the last slots are hidden or reordered.
    last = len(TABS)-1
    left = "".join(f'<onleft condition="String.IsEqual(Skin.String(Abyss.TabOrder{last}),{name})">'
                   f'{base+10+i}</onleft>' for i, (name, _, _) in enumerate(TABS[:-1]))
    # The first tab is a non-focusable anchor. Insert the playing item
    # between Search and this anchor, preserving the original links otherwise.
    entry = transport.link("right", base)
    buttons = top_bar(((base, "Menu", "ActivateWindow(1120)", left + nav(base+10+last, base+1, 0, down)),
                       (base+1, "Search", "ActivateWindow(1107)", entry + nav(base, base+10, 0, down))),
                      active=ribbon)
    ready = "Window(Home).Property(Abyss.NavReady)"
    body = control("label", 0, 0, 1, 1, f'<visible>false</visible><label>$VAR[AbyssTabPage{active}]</label>'
                   '<font>abyss18</font>', base+4)
    for i, (name, _, action) in enumerate(TABS):
        show = enabled("Tab", i)
        if i == active:
            actions = ""
            extra = ('<enable>false</enable>'
                     '<texturenofocus border="24,0,24,0" colordiffuse="FFF5F5F7">abyss/tab-active.png</texturenofocus>'
                     '<texturefocus border="24,0,24,0" colordiffuse="FFFFFFFF">abyss/tab-active.png</texturefocus>')
        else:
            actions = ""
            extra = ""
            if name in FOLDERS:
                actions = tag("onclick", f"RunScript(skin.abyss,folder,{name})")
            elif name in PROVIDERS:
                extra = provider_actions(name, f"ActivateWindow({action})")
            elif i == 2:
                actions = tag("onclick", "ActivateWindow(1126)")
            elif i == 1:
                has = "Library.HasContent(movies)"
                actions = (video_tab(action, has) + video_tab("Videos,sources://video/,return", f"!{has}") +
                           f'<onclick condition="!{has}">SetFocus(50)</onclick>'
                           f'<onclick condition="{has} + !String.IsEqual(Skin.String(Abyss.MoviesView),List)">Container.SetViewMode(51)</onclick>'
                           f'<onclick condition="{has} + String.IsEqual(Skin.String(Abyss.MoviesView),List)">Container.SetViewMode(50)</onclick>'
                           f'<onclick condition="{has}">SetFocus(8103)</onclick>')
            elif action.startswith("Videos,"):
                actions = video_tab(action)
            else:
                actions = tag("onclick", f"ActivateWindow({action})")
            extra += ('<texturefocus border="24,0,24,0" colordiffuse="FFF5F5F7">'
                      'abyss/tab-focus.png</texturefocus><texturenofocus/>')
            if i in HEADER_IDS and i != 1 and name not in FOLDERS:
                # Kodi redirects focus on a view ID to the active media view.
                # Files, sets and music videos can restore views without a header.
                target = 50 if i in (5, 7, 8, 11, 12, 13, 15) else HEADER_IDS[i] + 3
                guard = ' condition="System.HasPVRAddon"' if i in (3, 4, 9, 10) else ""
                if i == 16:
                    guard = ' condition="!String.IsEmpty(Weather.Plugin)"'
                extra += f'<onclick{guard}>SetFocus({target})</onclick>'
            if name == "Home":
                actions = '<onclick>SetProperty(Abyss.ExplicitHome,1,home)</onclick>' + actions
            if name in WINDOWS:
                # The focus action belongs to the original grid/list window only.
                route, _, texture = extra.partition("<texturefocus")
                texture, end, focus_action = texture.partition("<texturenofocus/>")
                actions = rails.shortcuts(name, actions + route + focus_action)
                extra = "<texturefocus" + texture + end
        page = f"Window(Home).Property(Abyss.Page{i})"
        on_page = f"String.IsEqual(Control.GetLabel({base+4}),{page})"
        # A newly enabled tab must wait for its own width and page assignment.
        shown = (f'{show} + [String.IsEmpty({ready}) | String.IsEqual({ready},native) | '
                 f'[String.Contains({ready},/{i}/) + {on_page}]]')
        text = (tag("label", f"$VAR[AbyssTabText{i}]") +
                '<align>center</align><aligny>center</aligny><font>abyss18</font>'
                '<textoffsetx>26</textoffsetx>')
        disabled = "FF121212" if i == active else "E0FFFFFF"
        focus = "FF121212" if i == active else "FFF5F5F7"
        shadow = "00000000" if i == active else "38000000"
        item = (f'<visible allowhiddenfocus="{show}">{shown}</visible>'
                + text + actions + extra + f'<textcolor>E0FFFFFF</textcolor>'
                f'<focusedcolor>{focus}</focusedcolor><shadowcolor>{shadow}</shadowcolor>'
                f'<disabledcolor>{disabled}</disabledcolor><selectedcolor>FF121212</selectedcolor>')
        if defs is not None:
            defs[f"Tab{active}{name}"] = tab_button(item, base+10+i)
            # Kodi offsets a hard shadow by (+1,+1). Spread it over adjacent
            # pixels using the same native glyphs, wrapping and page motion.
            shade = (visible(shown) + text + '<enable>false</enable><texturefocus/><texturenofocus/>'
                     '<disabledcolor>18000000</disabledcolor><shadowcolor>7C000000</shadowcolor>')
            defs[f"Shade{active}{name}"] = tab_button(shade)
    if defs is not None:
        for kind in ("Tab", "Shade"):
            defs[f"{kind}s{active}"] = ordered("Tab", f"{kind}{active}")
    # Centre whole pages. No fractional distribution of leftover space between tabs.
    row_opts = ('<orientation>horizontal</orientation><align>center</align><itemgap>6</itemgap>'
            '<measurebuttons>true</measurebuttons>')
    # Measure at full size. Keep the ribbon, text and shadow on one animation
    # clock and leave Kodi's native scrolling available if the worker fails.
    strip = (drop(0) if active == 0 else "") + (
        '<animation effect="fade" start="100" end="0" time="1" '
        f'condition="String.IsEmpty({ready}) + !Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(abyssnav),2)">'
        'Conditional</animation>')
    strip += img("tab-active", 545, 18, 830, 58, "990C1116",
                 f"String.IsEmpty({glass_source(ribbon)}) + String.IsEmpty(Window(Home).Property(Abyss.NavGlass))",
                 border="24,0,24,0")
    strip += img(f"$VAR[AbyssRibbon{ribbon}]", 0, 0, 1920, 125)
    # Native scrolling moves only the focused list, not its decorative copy.
    paged = f"!String.IsEmpty({ready}) + !String.IsEqual({ready},native)"
    strip += control("grouplist", 549, 23, 820, 48,
                     visible(paged) + row_opts + f'<enable>false</enable><include>AbyssShades{active}</include>')
    # Stock Kodi ignores the shared indicator and keeps the button textures.
    if defs is not None:
        defs[f"Indicator{active}"] = (
            f'<activetab>{base+10+active}</activetab>'
            '<texturefocus border="24,0,24,0" colordiffuse="FFF5F5F7">abyss/tab-active.png</texturefocus>')
    strip += control("grouplist", 550, 23, 820, 48, transport.link("left", base) +
                    transport.link("up", base) + nav(base+1, base, 0, down) +
                    '<defaultcontrol always="true">0</defaultcontrol>' + row_opts +
                    f'<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssIndicator{active}</include>'
                    f'<include>AbyssTabs{active}</include>', base+2)
    if active != 0 and not rail:
        body += img(f"$INFO[{glass_source(ribbon)},,.sides.png]", 0, 0, 1920, 125)
    body += group(transport.shift(base) + strip) + buttons
    # Land on the open page without making it a stop for the arrow keys.
    # Kodi follows the disabled button's links in the configured tab order.
    current = base + 10 + active
    body += control("button", -10, 0, 1, 1,
                    transport.link("left", base) + transport.link("up", base) +
                    nav(current, current, 0, down) + '<texturefocus/><texturenofocus/>'
                    f'<label>$VAR[AbyssTabText{active}]</label><textcolor>00000000</textcolor>'
                    '<focusedcolor>00000000</focusedcolor><onclick>noop</onclick>',
                    base+3)
    body += transport.pill(base, down, ribbon, active)
    return home_destinations(body) if active == 0 or rail else body


def art(prefix, *names):
    return [f"{prefix}.Art({n})" for n in names]


def first(keys, draw, fallback=None):
    out, prev = "", []
    for key in keys:
        cond = f"String.IsEmpty({key})"
        out += draw(f"$INFO[{key}]", " + ".join(prev + ["!" + cond]))
        prev.append(cond)
    if fallback:
        out += fallback(" + ".join(prev))
    return out


# Only Kodi shortcuts have these kinds. TV shows can also be folders, so
# ListItem.IsFolder cannot decide whether to use the media artwork.
SHORTCUTS = (("setting", "Settings"), ("addon", "Puzzle"), ("folder", "Folder"), ("other", "Ellipsis"))


def shortcut(item):
    return "[" + " | ".join(f"String.IsEqual({item}.Property(kind),{kind})" for kind, _ in SHORTCUTS) + "]"


def background_variable():
    def artwork(name, *keys):
        values = ""
        for cid in range(5100, 5100 + len(ROWS)):
            selected = f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
            item = f"Container({cid}).ListItem"
            if name == "Backdrop":
                # A favourite's thumbnail is an icon, not fanart.
                values += f'<value condition="{selected} + {shortcut(item)}">{variant.LUEUR}</value>'
            for key in art(item, *keys):
                values += f'<value condition="{selected} + !String.IsEmpty({key})">$INFO[{key}]</value>'
        return f'<variable name="Abyss{name}">{values}</variable>'
    return (artwork("Backdrop", "fanart", "tvshow.fanart", "landscape", "thumb", "poster")
            + artwork("ClearLogo", "clearlogo", "tvshow.clearlogo"))


def shift(effect, end, condition=EXPANDED, center=None, ms=FOLD_MS, *, lead=False):
    """Kodi reverses a conditional animation from its current position."""
    start = ' start="100" center="{}"'.format(center) if center else ''
    tween, ease = ("cubic", "out") if lead else ("sine", "inout")
    return "".join(
        f'<animation effect="{effect}" condition="{condition} + {prefix}Skin.HasSetting(Abyss.Reduce)"'
        f'{start} end="{end}" time="{time}" tween="{tween}" easing="{ease}">Conditional</animation>'
        for prefix, time in (("!", ms), ("", 0)))


def fold(page, effect, end, center=None):
    portrait = rails.portrait_view(page)
    return (shift(effect, end, f"{EXPANDED} + !{portrait}", center)
            + shift(effect, end, f"{EXPANDED} + {portrait}", center, POSTER_MS))


def backdrop(page):
    # Keep one texture alive across row changes so the outgoing backdrop
    # remains on screen while the next fanart is being loaded.
    fade = ('<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssFade125</include>'
            '<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssFade220</include>')
    back = img("$VAR[AbyssBackdrop]", 0, 0, 1920, 1080, "FFE6E6E6", aspect="scale", extra=fade)
    # Keep both edges covered as the second row rises. Shade only from below.
    layers = group(fold(page, "zoom", SCROLL_ZOOM, center="0,1080") + back)
    # Fade the final shade in place. A moving opaque edge sweeps over the
    # synopsis when changing direction before the row has settled.
    shade = img("floor", 0, 182, 1920, 278)
    shade += img("colors/white.png", 0, 460, 1920, 620, "FF080A0E")
    shade += img("colors/white.png", 0, 0, 1920, 1080, "70020912", rails.portrait_view(page))
    fade = (f'<animation effect="fade" time="{FOLD_MS}" condition="!Skin.HasSetting(Abyss.Reduce)" '
            'tween="sine" easing="inout">VisibleChange</animation>')
    return layers + img("floor", 0, -160, 1920, 1240) + group(fade + shade, EXPANDED)


def badge(title, width, condition, kind=False):
    height = 24 if kind else 26
    top = (46 - height) // 2
    item = img("format", 0, top, width, height, "1AFFFFFF", border=7)
    item += label(title if kind else f"[B]{title}[/B]", 0, top, width, height,
                  15 if kind else 16, WHITE, "center")
    return group(item, condition, w=width, h=46)


def rating_badge(item):
    chip = img("format", 0, 10, 78, 26, "1AFFFFFF", border=7)
    chip += img("Star", 9, 14, 18, 18, WHITE, aspect="keep")
    chip += label(f"[B]$INFO[{item}.Rating][/B]", 30, 10, 42, 26, 17, WHITE, "center")
    return group(chip, f"!String.IsEmpty({item}.Rating)", w=78, h=46)


def format_badges(item, *, properties=False):
    def field(name):
        return f"{item}.Property({name})" if properties else f"{item}.{name}"

    # The stream descriptor belongs to this title, never to the current HDMI output.
    result = ""
    for key, text, width in (("720", "HD", 46), ("1080", "Full HD", 78), ("4K", "4K", 42), ("8K", "8K", 42)):
        result += badge(text, width, f"String.IsEqual({field('VideoResolution')},{key})")
    for key, text, width in (("dolbyvision", "Dolby Vision", 119), ("hdr10plus", "HDR10+", 84),
                             ("hdr10", "HDR10", 74), ("hlg", "HLG", 58), ("hdr", "HDR", 58)):
        result += badge(text, width, f"String.IsEqual({field('HdrType')},{key})")
    codec = field("AudioCodec")
    # Atmos and DTS:X require an explicit codec profile. Channel count alone is ambiguous.
    def matches(keys):
        return " | ".join(f"String.IsEqual({codec},{key})" for key in keys)
    # Size by the text in Kodi's DefaultAltAudioMap, including codec aliases.
    groups = (
        (58, ("pcm", "pcm_bluray", "pcm_s16le", "pcm_s24le", "dts", "aac", "aac_latm",
              "mp1", "mp2", "mp3", "mp3float", "ogg", "ape", "wav", "wmav2")),
        (70, ("flac", "alac", "opus", "aif", "aifc", "aiff", "cdda", "wavpack", "vorbis")),
        (98, ("aac_lc", "aac_ssr", "aac_ltp", "he_aac", "he_aac_v2", "wmapro", "truehd")),
        (124, ("dtshd_ma", "dtshd_hra", "dtsma")),
        (142, ("ac3", "dolbydigital", "eac3")),
        (206, ("truehd_atmos", "eac3_ddp_atmos", "dtshd_ma_x")),
    )
    present = f"!String.IsEmpty({codec}) + !String.IsEqual({codec},unknown)"
    title = f"$MAP[DefaultAltAudioMap, {codec}]"
    for width, keys in groups:
        result += badge(title, width, matches(keys))
    known = matches(key for _, keys in groups for key in keys)
    result += badge(title, 235, f"{present} + ![{known}]")
    return result


def hero(cid, selected, compact, favourites=False, *, live_tv=False):
    p = f"Container({cid}).ListItem"
    no_art = " + ".join(f"String.IsEmpty({key})" for key in art(p, "clearlogo", "tvshow.clearlogo"))
    name = f"[B]$INFO[{p}.Label][/B]"
    # Shortcuts have a single type line in place of the film metadata.
    # Bring the title closer to it, but keep the compact side-by-side layout.
    inset = (f'<animation effect="slide" end="0,36" time="0" condition="{shortcut(p)}">'
             'Conditional</animation>') if favourites else ""
    facts = ""
    if live_tv:
        # A channel's Label (and any clearlogo) identifies the station. Kodi
        # supplies the current, parental-control-aware programme in Title.
        # Without guide data it can also return a localised placeholder.
        event = (f"[!String.IsEmpty({p}.StartTime) + !String.IsEmpty({p}.Title)"
                 f" + !String.IsEqual({p}.Title,$LOCALIZE[19055])]")
        programme = f"[B]$INFO[{p}.Title][/B]"
        fallback = ""
        for width, mode in ((1060, f"![{compact}]"), (493, compact)):
            fallback += label(programme, 99, LOGO_TOP-30, width, 147, 55, test=f"{event} + {mode}")
            fallback += label(name, 99, LOGO_TOP-30, width, 147, 55, test=f"!{event} + {mode}")
        facts += label(f"$INFO[{p}.Label]", 0, 0, "auto", 46, 18, "FFE6E6E9", test=event)
    else:
        fallback = label(name, 99, LOGO_TOP-30, 1060, 147, 55, test=f"{no_art} + ![{compact}]", extra=inset)
        fallback += label(name, 99, LOGO_TOP-30, 493, 147, 55, test=f"{no_art} + {compact}")
    if favourites:
        for kind, icon in SHORTCUTS:
            facts += img(icon, 0, 0, 24, 46, "CB1Tool", f"String.IsEqual({p}.Property(kind),{kind})", aspect="keep")
        facts += label(f"$INFO[{p}.Property(typeLabel)]", 0, 0, "auto", 46, 20, "CB1Text", test=shortcut(p))
    for kind, title, size in (("movie", 20338, 60), ("episode", 20359, 86), ("tvshow", 20364, 76)):
        facts += badge(f"[UPPERCASE]{loc(title)}[/UPPERCASE]", size, f"![{compact}] + String.IsEqual({p}.DBType,{kind})", True)
    facts += label(f"$INFO[{p}.Year]$INFO[{p}.Duration(hh:mm),    ]", 0, 0, "auto", 46, 18, "FFC9C9CE")
    facts += label(f"$INFO[{p}.Genre]", 0, 0, "auto", 46, 18, "FFE6E6E9",
                   test=f"![{compact}] + !String.IsEmpty({p}.Genre)")
    facts += rating_badge(p)
    facts = control("grouplist", 99, LOGO_TOP+115, 1560, 46,
                    "<orientation>horizontal</orientation><itemgap>12</itemgap>" +
                    facts + format_badges(p))
    # The second line needs headroom on the way back. Wait for the shelf
    # edge to clear it, without delaying first paint or horizontal navigation.
    restore = (f'<animation effect="fade" start="0" end="100" time="85" delay="100" '
               f'condition="{SCROLLER} + !Skin.HasSetting(Abyss.Reduce)">Visible</animation>')
    story = synopsis("Home", 99, LOGO_TOP+162, "FFF1F1F1", test=f"![{EXPANDED}]", extra=restore)
    story += label(f"$INFO[{p}.Plot]", 99, LOGO_TOP+162, 885, 32, 20, "FFF1F1F1", test=f"{EXPANDED} + ![{compact}]")
    story += label(f"$INFO[{p}.Plot]", 99, LOGO_TOP+162, 1280, 34, 19, WHITE, test=compact)
    # Trigger on genuine item movements only, including wrapping short shelves.
    step = (f"Control.HasFocus({cid}) + Integer.IsGreater(Container({cid}).NumItems,1)"
            f" + [Container({cid}).OnNext | Container({cid}).OnPrevious]")
    return step, group(fallback, selected), group(facts, selected), group(story, selected)


def item_motion(steps):
    step = "[" + " | ".join(steps) + "] + !Skin.HasSetting(Abyss.Reduce)"
    return (f'<animation type="Conditional" condition="{step}" reversible="false">'
            '<effect type="slide" end="22,0" time="0"/>'
            '<effect type="fade" end="40" time="0"/></animation>'
            f'<animation type="Conditional" condition="![{step}]" reversible="false">'
            '<effect type="slide" start="22,0" end="0,0" time="238" tween="cubic" easing="out"/>'
            '<effect type="fade" start="40" end="100" time="238" tween="quadratic" easing="out"/>'
            '</animation>')


def shortcut_art(w, h, mask, square=False):
    # Use the same light as the library and leave its one-pixel rim inside
    # the existing focus ring. Keep custom icons at their natural ratio.
    if square:
        out = img("ed-r14",0,0,w,h,"CB1Focus",border=14)
        out += img("ed-r14",1,1,w-2,h-2,"CB1Panel",border=14)
        out += img("ed-r14",1,1,w-2,h-2,"14FFFFFF",border=14)
    else:
        out = img(mask, 0, 0, w, h, "CB1Focus")
        out += img(variant.LUEUR, 1, 1, w-2, h-2, mask=mask)
        out += img("sheet-wash", 1, 1, w-2, h-2, "19FFFFFF", mask=mask)
    size = round(min(w, h) * .38)
    empty = "String.IsEmpty(ListItem.Art(thumb))"
    for kind, icon in SHORTCUTS:
        out += img(icon, (w-size)//2, (h-size)//2, size, size, "CB1Tool",
                   f"{empty} + String.IsEqual(ListItem.Property(kind),{kind})")
    iw, ih = round(w * .68), round(min(w, h) * .58)
    if square:
        out += img("$INFO[ListItem.Icon]", (w-iw)//2, (h-ih)//2, iw, ih,
                   test=empty+" + !"+shortcut("ListItem"), aspect="keep").replace('align="left"', 'align="center"')
    out += img("$INFO[ListItem.Art(thumb)]", (w-iw)//2, (h-ih)//2, iw, ih,
               test="!" + empty, aspect="keep", mask="corner").replace('align="left"', 'align="center"')
    return group(out, "" if square else shortcut("ListItem"), w=w, h=h)


def tile_art(count=5, shape="", height=None):
    w,h,step=FORMATS[count]
    h = height or h
    portrait=shape=="poster" if shape else count in POSTERS
    if shape:
        w=tile_width(h,shape)
    mask="poster" if portrait else "tile"
    names=(("poster","season.poster","tvshow.poster","thumb","landscape","fanart") if portrait else
           ("landscape","tvshow.landscape","thumb","fanart","tvshow.fanart","poster"))
    out=img(mask,0,0,w,h,"FF172027")
    out+=first(art("ListItem",*names)+["ListItem.Icon"],
               lambda t,c: img(t,0,0,w,h,test=c,aspect="scale",mask=mask).replace('align="left"','align="center"'))
    out+=img("floor",0,h-82,w,82,"B0FFFFFF",mask="tile-bottom")
    if not portrait:
        out+=first(art("ListItem","clearlogo","tvshow.clearlogo"),
                   lambda t,c: control("image",round(.11*w),round(.27*h),round(.775*w),round(.42*h),
                      f'<texture background="true">{t}</texture>'+visible(c+" + String.IsEmpty(ListItem.Art(landscape))"
                      " + String.IsEmpty(ListItem.Art(tvshow.landscape))")+"<aspectratio>keep</aspectratio>"))
    badge = min(95, w-24)
    out+=group(img("corner",0,0,badge,29,"BA080A0F",border=8)+
               label("S$INFO[ListItem.Season] E$INFO[ListItem.Episode]",0,0,badge,29,16,WHITE,"center"),
               "String.IsEqual(ListItem.DBType,episode)",12,12,badge,29)
    out+=img("CircleCheck",w-43,47 if w<155 else 12,29,29,WHITE,"Integer.IsGreater(ListItem.PlayCount,0)")
    out+=control("progress",24,h-21,w-48,4,
                 '<visible>ListItem.IsResumable</visible><info>ListItem.PercentPlayed</info>'
                 '<texturebg colordiffuse="65FFFFFF">colors/white.png</texturebg>'
                 '<lefttexture/><righttexture/><overlaytexture/><midtexture>colors/white.png</midtexture>')
    return out


def tile(focused, cid, count=5, favourites=False, shape="", height=None):
    w,h,step=FORMATS[count]
    h = height or h
    if shape:
        w = tile_width(h,shape)
    mask = {"poster":"poster","card":"tile","square":"ed-r14"}.get(shape,"poster" if count in POSTERS else "tile")
    out = tile_art(count, shape, h) if shape != "square" else ""
    # Only the favourite providers can mix actions with media. Keep the
    # other lists and the source of the poster animation free of extra layers.
    if favourites:
        if out:
            out = group(out, "!" + shortcut("ListItem"), w=w, h=h)
        out += shortcut_art(w,h,mask,shape=="square")
    if focused and shape:
        inset = rails.FOCUS_INSET
        out += img("demo-ring", -inset, -inset, w + 2*inset, h + 2*inset, WHITE,
                   f"{SCROLLER} + Control.HasFocus({cid})", border=26)
    if not focused:
        out+=img(mask,0,0,w,h,"33000000",border=14 if shape=="square" else 0)
    out+=label("[B]$INFO[ListItem.Label][/B]",0,h+6,w,43,18,WHITE if focused else "D9FFFFFF",
               test=f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid}) | {SCROLLER}",
               extra="<scroll>true</scroll>" if focused else "")
    return group(f'<include content="AbyssTileEntry{count}"><param name="rail" value="{cid}"/></include>'+out,
                 w=w,h=h+53)


def edges(cid, count=5):
    w, h, step = FORMATS[count]
    # Use the same native-size ring as the layout preview. Preserve the
    # whole corner in the nine-slice so it cannot stretch into a bevel.
    inset = rails.FOCUS_INSET
    return "".join(img("demo-ring", 107 + step*i - inset, rails.TILE_TOP - inset, w + 2*inset, h + 2*inset, WHITE,
                       f"{SCROLLER} + Control.HasFocus({cid}) + Container({cid}).Position({i+1})",
                       extra=f"<include>AbyssEdgeEntry{count}_{i}</include>", border=26) for i in range(slots(count)))


def arrows(cid, top):
    # Both directions can wrap, even when the whole shelf fits on screen.
    show = f"Control.HasFocus({cid}) + Integer.IsGreater(Container({cid}).NumItems,1)"
    return "".join(img("Chevron" + side, x, top, 26, 26, MUTED, show)
                   for x, side in ((1740, "Left"), (1803, "Right")))


def neighbors(page="Home"):
    # Resolve labels in the configured order, skipping empty providers.
    out = ""
    if page == "Home":
        out += "".join(rails.steps(row,n) for row,*_ in ROWS for n in FORMATS)
        out += '<variable name="AbyssHomeMix">'
        for j, (row, *_) in enumerate(ROWS):
            out += (f'<value condition="String.IsEqual(Window(Home).Property(Abyss.Row),{5100+j})">'
                    f'$INFO[Skin.String(Abyss.Mix{row})]</value>')
        out += '</variable><variable name="AbyssHomeColumns">'
        for j, (row, *_) in enumerate(ROWS):
            out += "".join(f'<value condition="String.IsEqual(Window(Home).Property(Abyss.Row),{5100+j}) + '
                           f'{rails.art_test(page,n,row)}">{n}</value>' for n in FORMATS)
        out += "".join(f'<value condition="{rails.art_test(page,n)}">{n}</value>' for n in FORMATS)
        out += '</variable>'
        for row, _, path, _ in STANDARD_ROWS[:2]:
            enabled = (f"!Skin.HasSetting(Abyss.Row{row}) + "
                       f"!String.IsEqual(Window(Home).Property(Abyss.{row}Reload),detach)")
            out += f'<variable name="Abyss{row}URL">'
            if row == "Resume":
                # Both directories must use the same age cutoff before the
                # shared lastplayed sort. Zero is explicit, unset is 12 weeks.
                for weeks in (0, *[w for w in WEEKS if w]):
                    source = path if not weeks else path.replace(".xsp", f"_{weeks}w.xsp")
                    out += (f'<value condition="{enabled} + String.IsEqual(Skin.String(Abyss.Weeks),{weeks})">'
                            f'{source}</value>')
                path = path.replace(".xsp", "_12w.xsp")
            out += f'<value condition="{enabled}">{path}</value><value></value></variable>'
    elif page == "Shows":
        out += ('<variable name="AbyssShowsEpisodesURL">'
                '<value condition="!Skin.HasSetting(Abyss.ShowsRowEpisodes) + '
                '!String.IsEqual(Window(Home).Property(Abyss.ShowsEpisodesReload),detach)">'
                'plugin://skin.abyss/next/</value><value></value></variable>')
    for direction, name in ((-1, "Previous"), (1, "Next")):
        values = ""
        comparison = "IsGreater" if direction < 0 else "IsLess"
        entries = ROWS if page=="Home" else list(rails.providers(page))
        slots = range(len(entries))
        for index in (reversed(slots) if direction < 0 else slots):
            for j, (key, *_) in (candidates("Row", index) if page=="Home" else enumerate(entries)):
                slot = f"Skin.String({setting(page,'RowOrder')}{index})"
                check = f"String.IsEqual({slot},{key})"
                if index == j:
                    check += f" | String.IsEmpty({slot})"
                test = (f"Integer.{comparison}(Window(Home).Property(Abyss.Slot),{index})"
                        f" + [{check}] + Control.IsVisible({5400+j}) + Control.IsEnabled({5400+j})")
                values += f'<value condition="{test}">{5100+j}</value>'
        out += f'<variable name="Abyss{page}{name}">{values}</variable>'
    if page == "Home":
        # Format of the adjacent visible provider, even if a disabled or empty
        # row sits between them in the user's configured order.
        for adjacent, label_id in (("Above", 5190), ("Below", 5191)):
            values = ""
            for j, (row, *_) in enumerate(ROWS):
                for n in FORMATS:
                    values += (f'<value condition="String.IsEqual(Control.GetLabel({label_id}),{5100+j})'
                               f' + {rails.art_test(page,n,row)}">{n}</value>')
            out += f'<variable name="Abyss{adjacent}Format">{values}</variable>'
    return out


def row_heading(cid, title, defs):
    # Keep one label per provider so a reversal starts at its current position.
    active = f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
    before = f"String.IsEqual(Control.GetLabel(5190),{cid})"
    after = f"String.IsEqual(Control.GetLabel(5191),{cid})"
    # Park offscreen titles at their own end of the roller. When a new
    # neighbour appears it must never move across the active heading.
    shown = (f"Control.IsVisible({cid+300}) + Control.IsEnabled({cid+300}) + "
             f"[{active} | {before} | {after}]")
    effects = f'<animation effect="fade" condition="![{shown}]" start="100" end="0" time="0">Conditional</animation>'
    for comparison, distance in (("IsGreater", -38), ("IsLess", 302)):
        cue = f"Integer.{comparison}(Window(Home).Property(Abyss.Slot),$PARAM[slot])"
        easing = "out" if distance < 0 else "in"
        effects += (f'<animation type="Conditional" condition="{cue}" reversible="true">'
                    f'<effect type="slide" end="25,{distance}" time="{ROW_MS}" tween="circle" easing="{easing}"/>'
                    f'<effect type="zoom" start="100" end="57" center="99,742" time="{ROW_MS}" tween="circle" easing="{easing}"/>'
                    '<effect type="fade" start="100" end="79" time="105"/></animation>')
    defs[f"Roll{cid}"] = effects
    defs[f"Still{cid}"] = effects.replace(f'time="{ROW_MS}"', 'time="0"').replace('time="105"', 'time="0"')
    title = f"[B]{loc(title)}[/B]"
    return label(title, 99, 715, 1400, 54, 28, test=f"!{SCROLLER}",
                 extra=('<include>AbyssHeadingEntry</include>'
                        f'<include condition="!Skin.HasSetting(Abyss.Reduce)" content="AbyssRoll{cid}">'
                        '<param name="slot" value="$PARAM[slot]"/></include>'
                        f'<include condition="Skin.HasSetting(Abyss.Reduce)" content="AbyssStill{cid}">'
                        '<param name="slot" value="$PARAM[slot]"/></include>' ))


def vertical_nav(base=8100, count=len(ROWS)):
    actions = ""
    for key, cue in (("up", 5190), ("down", 5191)):
        for i in range(count):
            cid = 5100 + i
            actions += f'<on{key} condition="String.IsEqual(Control.GetLabel({cue}),{cid})">{cid}</on{key}>'
    tab = " | ".join(enabled("Tab", i) for i in range(1, len(TABS)))
    return ((actions + f'<onback condition="{tab}">8102</onback>'
            f'<onback condition="![{tab}]">8101</onback>'
            '<onup condition="String.IsEmpty(Control.GetLabel(5190))">8101</onup>'
            '<ondown condition="String.IsEmpty(Control.GetLabel(5191))">noop</ondown>').replace("8101",str(base+1)).replace("8102",str(base+2)))


def scroll_shelf(count):
    # The second row stays aligned with the screen bottom. In portrait,
    # reclaim space from the inter-row gap instead of clipping the captions.
    inset = 35 if count in POSTERS else 51
    height = FORMATS[count][1] + (65 if count in POSTERS else 77)
    stride = height + inset
    return (1064 if count in POSTERS else 1033) - 2 * stride, stride, inset


def geometry(defs, page, part):
    def row_duration(ms, tween):
        key = f"RowDuration{ms}"
        ease = "inout" if tween == "sine" else "out"
        defs[key] = f'<scrolltime tween="{tween}" easing="{ease}">{ms}</scrolltime>'
        return (f'<include condition="!Skin.HasSetting(Abyss.Reduce)">Abyss{key}</include>'
                '<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssInstant</include>')


    test=rails.scroller(page)
    def generate(n,w,h,step):
        height=h+77
        top, stride, inset = scroll_shelf(n)
        if part=="Viewport":
            a = tag("top",1033-height)+tag("height",height)
            # Start on row one. Share the direction of the hero's easing,
            # including when Kodi reverses an interrupted transition.
            duration = POSTER_MS if n in POSTERS else FOLD_MS
            b = tag("top",top+stride)+tag("height",2*stride)
            b += shift("slide", f"0,{-stride}", ms=duration)
            a += row_duration(196 if n in POSTERS else ROW_MS, "circle")
            if page == "Home":
                b += tag("continuous", "true")
            b += row_duration(284 if n in POSTERS else duration, "sine")
        else:
            a = tag("top",0)
            b = tag("top",inset)
        name = f"Geometry{part}{n}"
        defs[name+"Carousel"]=a
        defs[name+"Scroll"]=b
        return (f'<include condition="!{test}">Abyss{name}Carousel</include>'
                f'<include condition="{test}">Abyss{name}Scroll</include>'
                + (tag("height",height-12 if n in POSTERS else height) if part=="Origin" else ""))
    return rails.geometry(defs,page,generate,part)


def pair(n, upper):
    # At the upper edge the focused row is first. On the way down it is last.
    pos = "Container(510).Position(0)"
    neighbour = f"String.IsEqual(Control.GetLabel({5194 if upper else 5195}),{n})"
    active = rails.current_art("Home", n)
    first, second = (active, neighbour) if upper else (neighbour, active)
    return f"[[{pos} + {first}] | [!{pos} + {second}]]"


def portrait_pair(upper):
    return "[" + " | ".join(pair(n, upper) for n in POSTERS) + "]"


def baseline(row, cid):
    # Carousel and Scroller both align the last visible title to the bottom.
    out = ""
    for largest, (_, height, _) in FORMATS.items():
        for n, (_, h, _) in FORMATS.items():
            if height <= h:
                continue
            test = f"String.IsEqual(Skin.String(Abyss.Stride),{largest}) + {rails.art_test('Home', n, row)}"
            offset = height-h-(12 if largest in POSTERS and n not in POSTERS else 0)
            out += shift("slide", f"0,{offset}", test, ms=1)
            # Close the unused space above a shorter bottom row. Never change
            # the native scroll extent or the focus order during a key repeat.
            upper = (f"[[Container(510).Position(0) + String.IsEqual(Window(Home).Property(Abyss.Row),{cid})]"
                     f" | [!Container(510).Position(0) + String.IsEqual(Control.GetLabel(5190),{cid})]]")
            test = f"{EXPANDED} + String.IsEqual(Skin.String(Abyss.Stride),{largest}) + {upper} + {pair(n, False)}"
            out += shift("slide", f"0,{offset}", test, ms=210)
    return out


def raised(body, page):
    # All rows share a baseline, including the cropped category cues.
    adjust = "".join(f'<animation effect="slide" end="0,{185-h}" time="140" tween="sine" easing="inout" condition="{rails.current_art(page,n)}">'
                     'Conditional</animation>' for n,(w,h,step) in FORMATS.items() if h!=185)
    return group(adjust + body)


def scroll_heading(title, cid, active):
    heading = label(f"[B]{loc(title)}[/B]", 99, -42, 1400, 54, 28,
                    extra=f'<animation effect="fade" condition="!{active}" start="100" end="76" '
                          'time="100">Conditional</animation>')
    heading += arrows(cid, -29)
    return group("<include>AbyssHeadingEntry</include>" + heading,
                 f"{SCROLLER} + [{active} | !String.IsEmpty(Control.GetLabel(5190))]")


def empty_library(empty):
    # The empty-row test also fires if a user hides all rows. Keep access
    # to the library, including sources that are already configured.
    body = img("colors/white.png", 0, 0, 1920, 1080, "CB1Bottom")
    body += img("sheet-wash", 0, 0, 1920, 1080, "CB1Top")
    body += label("[B]$LOCALIZE[14022][/B]", 193, 265, 960, 88, 55, "CB1Text")
    body += label(20094, 195, 384, 760, 56, 23, "CB1Muted")
    body += divider(194, 451, 734)
    actions = (
        (516, 10048, "ListVideo", "ActivateWindow(Videos,sources://video/,return)", 8101, 518),
        (518, 10049, "Disc3", "ActivateWindow(Music,sources://music/,return)", 516, 517),
        (517, 5, "Settings", "ActivateWindow(Settings)", 518, 8100),
    )
    for i, (cid, title, icon, action, up, down) in enumerate(actions):
        y = 477 + 86 * i
        body += img("corner", 194, y, 734, 76, "CB1Focus", f"Control.HasFocus({cid})", border=12)
        body += btn(cid, title, 194, y, 734, 76, action, nav(8100, 8101, up, down),
                    icon=icon, icon_x=24, offset=78, size=24, color="CB1Muted", focus="CB1FocusText")
        body += img("ChevronRight", 878, y+27, 22, 22, "CB1Muted")
    for x, y, icon, colour in ((1152, 396, "ListVideo", "10FFFFFF"), (1374, 321, "Disc3", "17FFFFFF"),
                               (1596, 396, "Tv", "10FFFFFF")):
        body += img("corner", x, y, 198, 288, colour, border=12)
        body += img(icon, x+63, y+108, 72, 72, "CB1Tool" if icon == "Disc3" else "CB1Muted")
    # Kodi can report a child as visible while its parent group is hidden.
    return group(body, empty, cid=515)


def hero_offset(count):
    # The first expanded heading starts 34 px below the landscape synopsis.
    if count in POSTERS:
        return 106 - (LOGO_TOP + 185 - FORMATS[count][1])
    top, _, inset = scroll_shelf(count)
    bottom = LOGO_TOP + 185 - FORMATS[count][1] + 162 + 32
    return top + inset - 42 - 34 - bottom


def logo_rect(count, expanded):
    y = LOGO_TOP + 185 - FORMATS[count][1]
    if not expanded:
        return 99, y, 493, 119
    y += hero_offset(count)
    if count in POSTERS:
        return 102, y, 276, 67
    return 99, y + 25, 375, 90


def side_step(compact, dy):
    # Move beside the logo before rising above its baseline. Both axes run
    # on the same reversible clock, even if Up follows Down mid-transition.
    cross = round(POSTER_MS * .62)
    return (f'<animation type="Conditional" condition="{compact} + !Skin.HasSetting(Abyss.Reduce)">'
            f'<effect type="slide" end="311,0" time="{cross}" tween="sine" easing="out"/>'
            f'<effect type="slide" end="0,{dy}" delay="{POSTER_MS-cross}" time="{cross}" tween="sine" easing="inout"/>'
            '</animation>'
            f'<animation effect="slide" end="311,{dy}" time="0" '
            f'condition="{compact} + Skin.HasSetting(Abyss.Reduce)">Conditional</animation>')


def hero_stack(rows, page, compact):
    # Keep the animated parents visible when Kodi swaps the selected provider.
    # Otherwise a row change instantiates the next logo at its final scale.
    steps, names, facts, stories = zip(*rows)
    change = item_motion(steps)
    # A single image control retains the old texture while the next file loads.
    tv_id = 5100 + next(i for i, row in enumerate(ROWS) if row[0] == "TV")
    show_art = f"!String.IsEqual(Window(Home).Property(Abyss.Row),{tv_id})" if page == "Home" else ""
    art = img("$VAR[AbyssClearLogo]", 99, LOGO_TOP, 493, 119, aspect="keep", test=show_art,
              extra="<fadetime>105</fadetime>") + "".join(names)
    motion = ""
    for n in FORMATS:
        motion += shift("slide", f"0,{hero_offset(n)}", f"{EXPANDED} + {rails.current_art(page, n)}",
                        ms=POSTER_MS if n in POSTERS else FOLD_MS, lead=n in POSTERS)
    if page == "Home":
        # Keep the two lines of copy clear of the upper shelf even if the
        # neighbouring format changes before the previous scroll settles.
        for n in FORMATS:
            if n in POSTERS:
                continue
            displacement = 106 - (LOGO_TOP + 185 - FORMATS[n][1] + hero_offset(n))
            motion += shift("slide", f"0,{displacement}", f"{compact} + {rails.current_art(page,n)}", ms=FOLD_MS)
        for upper in (False, True):
            motion += shift("slide", "0,76", f"{compact} + !{portrait_pair(upper)}", ms=FOLD_MS)
    size = shift("zoom", 76, f"{EXPANDED} + ![{compact}]", f"99,{LOGO_TOP+105}")
    size += shift("zoom", 56, compact, f"99,{LOGO_TOP}", POSTER_MS, lead=True)
    def layer(entry, controls):
        return group(entry + group(change + controls))

    # Transfer ownership on the first frame; crossfading leaves a second
    # logo at the origin. On return keep the zero-distance effect running
    # until the moving copy is back, with the original texture still warm.
    transfer = ('<animation type="Conditional" condition="Window.IsActive(movieinformation)">'
                '<effect type="fade" start="100" end="0" time="1"/>'
                '<effect type="slide" start="0,0" end="0,0" time="160"/></animation>')
    logo = group(transfer + shift("slide", "3,0", compact, ms=POSTER_MS)
                 + group(size + layer(copy_entry(86, 59), art)))
    meta = group(side_step(compact, -119) + layer(copy_entry(122, 67), "".join(facts)))
    story = group(side_step(compact, -128) + layer(copy_entry(155, 72), "".join(stories)))
    return raised(group(motion + logo + meta + story), page)


def home(defs,page="Home"):
    primary = page=="Home"
    rows = ROWS if primary else list(rails.providers(page))
    index = next(i for i,t in enumerate(TABS) if t[0]==page)
    base = HEADER_IDS[index]
    prefix = "" if primary else page
    scroll = rails.scroller(page)
    fast = "[String.IsEqual(Window(Home).Property(Abyss.QuickHome),1) + !Window.Previous(fullscreenvideo)]"
    defs["HeadingEntry"] = (enter("full", 188, 262, y=12, fade=225)
                            + enter("tab", 76, 145, y=5, fade=125))
    if primary:
        for count in FORMATS:
            rails.layouts(defs, count, tile)
            defs[f"Mixed{count}"] = rails.mixed_layout(count, tile)
            defs[f"Free{count}"] = rails.mixed_layout(count, tile, free=True)
            rails.layouts(defs, count, tile, favourites=True)
            defs[f"TileEntry{count}"] = tile_cascade(slots(count))
            for i in range(slots(count)):
                defs[f"EdgeEntry{count}_{i}"] = tile_entry(i,count=slots(count))
    details = []
    compact = f"{EXPANDED} + {rails.portrait_view(page)}"
    if primary:
        compact += f" + [{portrait_pair(True)} | {portrait_pair(False)}]"
    # Keep a painted surface under the fanart while it fades in. Never
    # fade the whole window through black on a return from another tab.
    bg = group(panel(), "Control.IsVisible(515) | String.IsEmpty(Control.GetLabel(5192)) | "
               "!String.IsEmpty(Window(Home).Property(Abyss.Entry))")
    bg += group(f'<animation effect="fade" condition="!{fast}" start="0" end="100" '
                'time="369" tween="quadratic" easing="out">WindowOpen</animation>'
                f'<animation effect="fade" condition="{fast}" start="55" end="100" '
                'time="190">WindowOpen</animation>' + backdrop(page), '!Control.IsVisible(515)')
    content = control("label", -100, 0, 1, 1, "<label>$VAR[AbyssBackdrop]</label><textcolor>00FFFFFF</textcolor>", 5192)
    if primary:
        for label_id, name in enumerate(("Above", "Below"), 5194):
            content += control("label", -100, 0, 1, 1, f"<label>$VAR[Abyss{name}Format]</label>"
                               "<font>abyss16</font><textcolor>00FFFFFF</textcolor>", label_id)
    content += control("label", -100, 0, 1, 1, "<label>$VAR[AbyssActivePlot]</label><textcolor>00FFFFFF</textcolor>", 5193)

    if page in ("Favourites", "Home"):
        from favourites import subscription
        content += subscription()

    for i, (row, title, path, target) in enumerate(rows):
        cid = 5100+i
        show = enabled("Row", i) if primary else f"!Skin.HasSetting({setting(page,'Row'+row)})"
        if target.startswith("tv"):
            show += " + PVR.HasTVChannels"
        selected = (f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
                    f" + Integer.IsGreater(Container({cid}).NumItems,0) + {show}")
        favourites_row = target == "favouritesbrowser" or row.startswith("Genre")
        details.append(hero(cid, selected, compact, favourites_row, live_tv=target == "tvchannels"))
        heading = row_heading(cid,title,defs)
        for n,(_,h,_) in FORMATS.items():
            name = prefix+f"Roll{cid}_{n}"
            defs[name] = defs[f"Roll{cid}"].replace("25,302",f"25,{302+h-185}")
        dynamic = "".join(f'<include condition="{rails.art_test(page,n)}" content="Abyss{prefix}Roll{cid}_{n}">'
                          '<param name="slot" value="$PARAM[slot]"/></include>' for n in FORMATS)
        if primary:
            # The next-category cue follows the current row, not its own format.
            dynamic = "".join(f'<include content="Abyss{prefix}Roll{cid}_{n}">'
                              '<param name="slot" value="$PARAM[slot]"/></include>' for n in FORMATS)
            for n in FORMATS:
                key = f"{prefix}Roll{cid}_{n}"
                defs[key] = defs[key].replace('condition="Integer.', f'condition="{rails.current_art(page,n)} + Integer.')
        defs[prefix+"Heading"+row]=heading[:heading.index('<include condition=')]+dynamic+'</control>'
        # Self-navigation loops Kodi's fixed list without duplicating short shelves.
        sideways = nav(cid, cid, 0, 0)
        body = (sideways + vertical_nav(base,len(rows)) + tag("onfocus", f"SetProperty(Abyss.Row,{cid},home)") +
                tag("onfocus", "SetProperty(Abyss.Slot,$PARAM[slot],home)") +
                "<orientation>horizontal</orientation><focusposition>1</focusposition>"
                "<aligny>top</aligny>" + motion(RAIL_MS, rail=True))
        if primary:
            body += tag("onfocus",f"SetProperty(Abyss.ActiveMix,$INFO[Skin.String(Abyss.Mix{row})],home)")
            body += "".join(f'<onfocus condition="{rails.art_test(page,n,row)}">'
                            f'SetProperty(Abyss.Columns,{n},home)</onfocus>' for n in FORMATS)
        # Kodi treats a series as a folder even with "Show information" enabled.
        # Route library shows into seasons. Files keep the native OK action.
        if row == "Music":
            body += (f'<onclick condition="String.IsEqual(Container({cid}).ListItem.DBType,album)">'
                     f'RunScript(skin.abyss,album,$INFO[Container({cid}).ListItem.DBID])</onclick>')
        if row == "Shows" or row.startswith("Genre") or (page=="Shows" and row=="All"):
            item = f"Container({cid}).ListItem"
            body += (f'<onclick condition="String.IsEqual({item}.DBType,tvshow) + '
                     f'!String.IsEmpty({item}.DBID)">Action(Info)</onclick>')
        # One vertical scroller moves both rails. Only opacity is animated
        # on the children, so interrupted key repeats cannot separate them.
        active = f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
        defs[f"Opacity{cid}"] = (f'<animation effect="fade" condition="[{active} | {SCROLLER}]" start="65" end="100" '
                 f'time="{ROW_MS}" tween="circle" easing="out">Conditional</animation>'
                 f'<animation effect="fade" condition="!{active} + !{SCROLLER}" start="100" end="77" '
                 f'time="{ROW_MS}" tween="circle" easing="out">Conditional</animation>')
        defs[f"Short{cid}"] = (f'<animation effect="fade" condition="[{active} | {SCROLLER}]" start="55" end="100" '
                              'time="115">Conditional</animation>')
        body += (f'<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssOpacity{cid}</include>'
                 f'<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssShort{cid}</include>')
        body += ('<animation effect="fade" condition="!String.IsEmpty(Window(Home).Property(Abyss.Entry)) + '
                 '!Skin.TimerIsRunning(abyssentry)" start="100" end="0" time="0">Conditional</animation>'
                 f'<animation effect="fade" condition="{SCROLLER} + !{active}" start="100" end="83" '
                 'time="110">Conditional</animation>')
        if primary and row in ("Resume", "Episodes"):
            path = f"$VAR[Abyss{row}URL]"
        if row.startswith("Genre"):
            # A personal shelf already has a deliberate order. Only database
            # genres should be sorted by date, never the shortcuts in between.
            user = f"String.IsEqual(Skin.String(Abyss.User{row}),1)"
            defs["Hand"+row] = f'<content target="videos" limit="0" browse="never">{path}</content>'
            defs["Auto"+row] = (f'<content target="videos" sortby="dateadded" sortorder="descending" '
                                f'limit="0" browse="never">{path}</content>')
            body += (f'<include condition="{user}">AbyssHand{row}</include>'
                     f'<include condition="!{user}">AbyssAuto{row}</include>')
        elif row in ("Movies", "Resume"):
            sort = "lastplayed" if row == "Resume" else "dateadded"
            body += (f'<content target="videos" sortby="{sort}" sortorder="descending" '
                     f'limit="0" browse="never">{path}</content>')
        else:
            body += f'<content target="{target}" limit="0" browse="never">{path}</content>'
        rail = rails.list_layout(defs, page, cid, body, edges, favourites_row, row if primary else None)
        # A dynamically populated directory gets its first update only when
        # the parent is visible. Don't require items before loading a new path.
        if page == "Favourites" or row == "Favourites":
            # Never gate a deferred provider by its own item count. Kodi
            # suspends hidden controls before the directory has a chance to load.
            show += " + Integer.IsGreater(Container(8550).NumItems,0)"
            if page == "Favourites" and row != "All":
                show += f" + !String.IsEqual(Window.Property(Abyss.Empty{row}),Container(8550).NumItems)"
        elif not row.startswith("Genre"):
            loading = (f" | !String.IsEmpty(Window(Home).Property(Abyss.{prefix}{row}Reload))"
                       if row in ("Resume", "Episodes") else "")
            show += f" + [Integer.IsGreater(Container({cid}).NumItems,0) | Container({cid}).IsUpdating{loading}]"
        defs[prefix+"Row"+row] = (f'<control type="group" id="{5400+i}">' + geometry(defs,page,"Origin")
                             + tag("width", 1920) + visible(show)
                             # IsUpdating wakes the provider on a hidden shelf. Give
                             # it space and input only once it really has content.
                             + tag("enable",f"Integer.IsGreater(Container({cid}).NumItems,0)")
                             + control("label", -100, 0, 1, 1, "<label>$PARAM[slot]</label><font>abyss16</font><textcolor>00FFFFFF</textcolor>", 5500+i)
                             + (baseline(row, cid) if primary else "")
                             + scroll_heading(title, cid, active) + visible_tiles(cid) + rail
                             + '</control>')
    content += hero_stack(details, page, compact)
    cues = group("<include>AbyssHeadingEntry</include>" + "".join(
        arrows(5100+i, 726) for i in range(len(rows))), f"!{SCROLLER}")
    for y, icon, name in ((687, "Up", "Previous"), (1027, "Down", "Next")):
        content += control("label", -100, 0, 1, 1, tag("label", f"$VAR[Abyss{page}{name}]") +
                           "<font>abyss16</font><textcolor>00FFFFFF</textcolor>",
                           5190 if icon == "Up" else 5191)
        cue = img("Chevron" + icon, 99, y+7, 19, 19, MUTED,
                       f"!{SCROLLER} + !String.IsEmpty(Control.GetLabel({5190 if icon == 'Up' else 5191}))",
                       extra="<include>AbyssHeadingEntry</include>")
        if icon=="Down":
            content+=cue
        else:
            cues+=cue
    rail_order = ordered("Row", prefix+"Row", page)
    defs["Instant"] = "<scrolltime>1</scrolltime>"
    content += ('<control type="grouplist" id="510"><left>0</left><width>1920</width>' +
                geometry(defs,page,"Viewport") + '<onup>8101</onup><ondown>noop</ondown>' +
                       "<orientation>vertical</orientation><usecontrolcoords>true</usecontrolcoords><itemgap>0</itemgap>" +
                       "<collapsedisabled>true</collapsedisabled>" + rail_order + '</control>')
    content += raised(cues + ordered("Row",prefix+"Heading",page),page)
    empty = " + ".join(f"!Control.IsVisible({5400+j})" for j in range(len(rows)))
    if page == "Favourites":
        # A cold plugin listing is asynchronous. Do not steal its focus with
        # the Add sources menu while the active profile is resolving its items.
        from favourites import empty as empty_favourites
        content += empty_favourites()
    else:
        content += empty_library(empty)
    # A running film already animates into the dock. Replaying a second,
    # asynchronously armed tile cascade can reveal and then blank warm posters.
    returning = f"[Window.Previous(fullscreenvideo) + {transport.DOCK}]"
    setup = ('<menucontrol>8100</menucontrol>'
             f'<onload condition="{fast}">SetProperty(Abyss.Entry,tab,home)</onload>'
             f'<onload condition="!{fast} + !{returning}">SetProperty(Abyss.Entry,full,home)</onload>'
             f'<onload condition="{returning}">ClearProperty(Abyss.Entry,home)</onload>'
             '<onload>ClearProperty(Abyss.QuickHome,home)</onload>'
             '<onunload>ClearProperty(Abyss.Entry,home)</onunload>'
             f'<onload condition="{scroll}">SetProperty(Abyss.ScrollLayout,true,home)</onload>'
             f'<onload condition="!{scroll}">ClearProperty(Abyss.ScrollLayout,home)</onload>'
             '<onload condition="Skin.HasSetting(Abyss.Reduce)">Skin.Reset(Abyss.Reduce)</onload>'
             '<onload condition="!Window.Previous(fullscreenvideo) | '
             'String.IsEmpty(Window(Home).Property(Abyss.Worker))">RunScript(skin.abyss,glass)</onload>')
    # WindowOpen runs before onload. Mask the cached frame until Kodi has
    # evaluated the entry conditions, leaving an existing header in place.
    start = '<animation effect="fade" start="0" end="100" time="56">WindowOpen</animation>'
    if primary:
        setup += '<onload>SetProperty(Abyss.Columns,$VAR[AbyssHomeColumns],home)</onload>'
        setup += '<onload>SetProperty(Abyss.ActiveMix,$VAR[AbyssHomeMix],home)</onload>'
    else:
        for n in FORMATS:
            setup+=f'<onload condition="{rails.art_test(page,n)}">SetProperty(Abyss.Columns,{n},home)</onload>'
    if page == "Favourites":
        setup += "".join(f"<onunload>ClearProperty(Abyss.Empty{key})</onunload>" for key, *_ in rows)
    if primary:
        setup+=rails.startup()
    else:
        setup+='<onunload condition="Window.Next(home)">SetProperty(Abyss.QuickHome,1,home)</onunload>'
    chrome = group(f'<animation condition="!{fast} + ![{transport.DOCK}]" effect="fade" start="0" end="100" '
                   'time="56">WindowOpen</animation>' + header(index,510,defs if primary else None,rail=prefix))
    if page=="Favourites":
        chrome=chrome.replace("<ondown>510</ondown>",'<ondown condition="Integer.IsGreater(Container(8550).NumItems,0)">510</ondown><ondown>8375</ondown>')
    # IsActive turns false as soon as the sheet starts closing. IsVisible
    # stays true until after its last frame, leaving an empty backdrop.
    crossfade = ('<animation effect="fade" condition="Window.IsActive(movieinformation)" '
                 'start="100" end="0" time="132" tween="cubic" easing="out">Conditional</animation>')
    doc = window(510, bg + group(crossfade + group(start + content) + chrome), extra=setup, restore_focus=True)
    if not primary:
        doc=doc.replace("<window>",f'<window id="{WINDOWS[page]}">',1)
        doc=doc.replace(">8100</",f">{base}</").replace(">8101</",f">{base+1}</")
    return doc
