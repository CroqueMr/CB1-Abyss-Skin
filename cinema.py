# SPDX-License-Identifier: GPL-2.0-or-later
from abyss.genres import SLOTS, _combine
from abyss.header_metrics import home_glass_parts
from layout import (BOXES, DARK, MUTED, WHITE, btn, control, divider, group, header_button,
                    header_clock, img, label,
                    loc, motion, nav, panel, synopsis, tab_type, tag, visible, window)

ROW_MS = 131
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
]
STANDARD_ROWS = [
    ("Resume", 31700, _combine(["special://skin/playlists/inprogress_movies.xsp",
                                "special://skin/playlists/abyss_resume_episodes.xsp"]), "videos"),
    ("Episodes", 31701, "plugin://skin.abyss/next/", "videos"),
    ("Movies", 31702, "videodb://movies/titles/", "videos"),
    ("Shows", 31717, "special://skin/playlists/abyss_recent_shows.xsp", "videos"),
    ("TV", 19020, "pvr://channels/tv/*?view=lastplayed", "tvchannels"),
    ("DVR", 19163, "pvr://recordings/tv/active?view=flat", "tvrecordings"),
    ("Music", 31704, "musicdb://recentlyaddedalbums/", "music"),
    ("Favourites", 10134, "favourites://", "favouritesbrowser"),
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
    if section == "Tab" and index == 0:
        return "true"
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


def ordered(zone, controls):
    entries = TABS if zone == "Tab" else ROWS
    out = ""
    for i, current in enumerate(entries):
        slot = f"Skin.String(Abyss.{zone}Order{i})"
        for _, (name, *_) in candidates(zone, i):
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


def enter(mode, delay, duration, x=0, y=0, *, fade=None, when="", easing="cubic", shared=False):
    """Final milliseconds. quick_motion halves window XML, not shared includes."""
    cue = f"String.IsEqual(Window(Home).Property(Abyss.Entry),{mode})"
    if when:
        cue += " + " + when
    scale = 1 if shared else 2
    effects = (f'<effect type="fade" start="0" end="100" delay="{delay*scale}" '
               f'time="{(fade or duration)*scale}" tween="sine" easing="inout"/>')
    if x or y:
        effects += (f'<effect type="slide" start="{x},{y}" end="0,0" time="{duration*scale}" '
                    f'delay="{delay*scale}" tween="{easing}" easing="out"/>')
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


def tile_entry(index, when=""):
    # First five visible columns. The last finishes at 692 ms / 230 ms.
    # Cold library providers create their item layouts after WindowOpen.
    # Arm the individual cells once the first selected item is bound.
    ready = "Skin.TimerIsRunning(abyssentry)"
    when = f"{ready} + {when}" if when else ready
    return (enter("full", (227, 272, 316, 361, 405)[index], 287, y=40, fade=232, when=when, shared=True)
            + enter("tab", (66, 74, 82, 91, 99)[index], 131, y=13, fade=106, when=when, shared=True))


def visible_tiles(cid):
    # Inside a list layout Kodi resolves both ListItem operands against
    # the current item. Read the shelf's visible positions outside it.
    # Slots 0 and 6 are the cropped neighbours when the shelf is scrolled.
    slots = "".join(control("label", -100, 0, 1, 1,
                            tag("label", f"$INFO[Container({cid}).ListItemPosition({slot}).CurrentItem]") +
                            "<font>abyss16</font><textcolor>00FFFFFF</textcolor>", cid*10+slot)
                    for slot in range(7))
    return group(slots, "!String.IsEmpty(Window(Home).Property(Abyss.Entry))")


def tile_cascade():
    motion = ""
    # On a cold start the list assigns CurrentItem while rendering its
    # first frame. Until then the first shelf starts at item one.
    shifted = "Integer.IsGreater(Control.GetLabel($PARAM[rail]1),1)"
    for i, slots in enumerate(((0, 1), (2,), (3,), (4,), (5, 6))):
        test = " | ".join(f"Integer.IsEqual(ListItem.CurrentItem,Control.GetLabel($PARAM[rail]{s}))"
                          for s in slots)
        initial = f"String.IsEqual(ListItem.CurrentItem,{i+1})"
        if i == 4:
            initial = f"[{initial} | String.IsEqual(ListItem.CurrentItem,6)]"
        motion += tile_entry(i, f"[[!{shifted} + {initial}] | [{shifted} + [{test}]]]")
    return motion


def glass_source(active):
    # The incoming page must never inherit the outgoing home image.
    prop = {0: "Abyss.Glass", "Shows": "Abyss.ShowsGlass", 9: "Abyss.GuideGlass"}.get(active, "Abyss.LibraryGlass")
    return f"Window(Home).Property({prop})"


def top_bar(buttons, *, active):
    fallback = f"String.IsEmpty({glass_source(active)})"
    body = header_clock(fallback, decorate=home_button if active == 0 else None)
    for i, (cid, icon, action, links) in enumerate(buttons):
        button = header_button(cid, icon, 46 + 58*i, action, links, fallback)
        body += home_button(icon.lower(), 0, button) if active == 0 else button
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
    for ribbon in (*HEADER_IDS, "Shows"):
        active = 2 if ribbon == "Shows" else ribbon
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
    return xml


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


def header(active, down, defs=None, *, shows=False):
    base = HEADER_IDS[active]
    ribbon = "Shows" if shows else active
    # Enter the list at the correct end. Kodi follows disabled controls'
    # links, including when the last slots are hidden or reordered.
    last = len(TABS)-1
    left = "".join(f'<onleft condition="String.IsEqual(Skin.String(Abyss.TabOrder{last}),{name})">'
                   f'{base+10+i}</onleft>' for i, (name, _, _) in enumerate(TABS[:-1]))
    buttons = top_bar(((base, "Menu", "ActivateWindow(1120)", left + nav(base+10+last, base+1, 0, down)),
                       (base+1, "Search", "ActivateWindow(1107)", nav(base, base+10, 0, down))),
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
            if name in PROVIDERS:
                extra = provider_actions(name, f"ActivateWindow({action})")
            elif i == 2:
                actions = tag("onclick", "ActivateWindow(1126)")
            elif i == 1:
                has = "Library.HasContent(movies)"
                actions = (video_tab(action, has) + video_tab("Videos,sources://video/,return", f"!{has}") +
                           f'<onclick condition="!{has}">SetFocus(50)</onclick>'
                           f'<onclick condition="{has}">Container.SetViewMode(51)</onclick>'
                           f'<onclick condition="{has}">SetFocus(8103)</onclick>')
            elif action.startswith("Videos,"):
                actions = video_tab(action)
            else:
                actions = tag("onclick", f"ActivateWindow({action})")
            extra += ('<texturefocus border="24,0,24,0" colordiffuse="FFF5F5F7">'
                      'abyss/tab-focus.png</texturefocus><texturenofocus/>')
            if i in HEADER_IDS and i != 1:
                # Kodi redirects focus on a view ID to the active media view.
                # Files, sets and music videos can restore views without a header.
                target = 50 if i in (5, 7, 8, 11, 12, 13, 15) else HEADER_IDS[i] + 3
                guard = ' condition="System.HasPVRAddon"' if i in (3, 4, 9, 10) else ""
                if i == 16:
                    guard = ' condition="!String.IsEmpty(Weather.Plugin)"'
                extra += f'<onclick{guard}>SetFocus({target})</onclick>'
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
    rail = ('<orientation>horizontal</orientation><align>center</align><itemgap>6</itemgap>'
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
                     visible(paged) + rail + f'<enable>false</enable><include>AbyssShades{active}</include>')
    # Stock Kodi ignores the shared indicator and keeps the button textures.
    if defs is not None:
        defs[f"Indicator{active}"] = (
            f'<activetab>{base+10+active}</activetab>'
            '<texturefocus border="24,0,24,0" colordiffuse="FFF5F5F7">abyss/tab-active.png</texturefocus>')
    strip += control("grouplist", 550, 23, 820, 48, nav(base+1, base, 0, down) +
                    '<defaultcontrol always="true">0</defaultcontrol>' + rail +
                    f'<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssIndicator{active}</include>'
                    f'<include>AbyssTabs{active}</include>', base+2)
    body += group(strip) + buttons
    # Land on the open page without making it a stop for the arrow keys.
    # Kodi follows the disabled button's links in the configured tab order.
    current = base + 10 + active
    body += control("button", -10, 0, 1, 1,
                    nav(current, current, 0, down) + '<texturefocus/><texturenofocus/>'
                    f'<label>$VAR[AbyssTabText{active}]</label><textcolor>00000000</textcolor>'
                    '<focusedcolor>00000000</focusedcolor><onclick>noop</onclick>',
                    base+3)
    return home_destinations(body) if active == 0 else body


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


def background_variable():
    values = ""
    for i in range(len(ROWS)):
        cid = 5100 + i
        selected = f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
        for key in art(f"Container({cid}).ListItem", "fanart", "tvshow.fanart", "landscape", "thumb", "poster"):
            values += f'<value condition="{selected} + !String.IsEmpty({key})">$INFO[{key}]</value>'
    return '<variable name="AbyssBackdrop">' + values + '</variable>'


def shift(effect, end, condition=EXPANDED, center=None):
    """Kodi reverses a conditional animation from its current position."""
    start = ' start="100" center="{}"'.format(center) if center else ''
    return "".join(
        f'<animation effect="{effect}" condition="{condition} + {prefix}Skin.HasSetting(Abyss.Reduce)"'
        f'{start} end="{end}" time="{time}" tween="cubic" easing="out">Conditional</animation>'
        for prefix, time in (("!", 238), ("", 0)))


def backdrop():
    # Keep one texture alive across row changes so the outgoing backdrop
    # remains on screen while the next fanart is being loaded.
    fade = ('<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssFade125</include>'
            '<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssFade220</include>')
    back = img("$VAR[AbyssBackdrop]", 0, 0, 1920, 1080, "FFE6E6E6", aspect="scale", extra=fade)
    # Keep both edges covered as the second row rises. Shade only from below.
    layers = back + img("floor", 0, -160, 1920, 1240)
    return (group(shift("slide", "0,-24") + layers)
            + group(shift("slide", "0,-898") + img("floor", 0, 1080, 1920, 278)
                    + img("colors/white.png", 0, 1358, 1920, 620, "FF080A0E"), SCROLLER))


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


def hero(cid):
    p = f"Container({cid}).ListItem"
    copy = first(art(p, "clearlogo", "tvshow.clearlogo"),
                 lambda t, c: img(t, 99, LOGO_TOP, 493, 119, test=c, aspect="keep"),
                 lambda c: label(f"[B]$INFO[{p}.Label][/B]", 99, LOGO_TOP-30, 1060, 147, 55, test=c))
    copy = group('<include>AbyssScaleLogo</include>' + copy_entry(86, 59) + copy)
    facts = ""
    for kind, title, size in (("movie", 20338, 60), ("episode", 20359, 86), ("tvshow", 20364, 76)):
        facts += badge(f"[UPPERCASE]{loc(title)}[/UPPERCASE]", size, f"String.IsEqual({p}.DBType,{kind})", True)
    facts += label(f"$INFO[{p}.Year]$INFO[{p}.Duration(hh:mm),    ]", 0, 0, "auto", 46, 18, "FFC9C9CE")
    facts += label(f"$INFO[{p}.Genre]", 0, 0, "auto", 46, 18, "FFE6E6E9",
                   test=f"!String.IsEmpty({p}.Genre)")
    facts += rating_badge(p)
    copy += control("grouplist", 99, LOGO_TOP+115, 1560, 46,
                    "<orientation>horizontal</orientation><itemgap>12</itemgap>" +
                    copy_entry(122, 67) + facts + format_badges(p))
    copy += synopsis("Home", 99, LOGO_TOP+162, "FFF1F1F1", extra=copy_entry(155, 72))
    # Kodi reports a single movement frame, even when a short shelf wraps.
    # Seed that frame, then ease the entire copy in together. Never reverse
    # the previous slide when another key arrives during the transition.
    step = (f"Control.HasFocus({cid}) + Integer.IsGreater(Container({cid}).NumItems,1)"
            f" + [Container({cid}).OnNext | Container({cid}).OnPrevious]"
            " + !Skin.HasSetting(Abyss.Reduce)")
    return (f'<animation type="Conditional" condition="{step}" reversible="false">'
            '<effect type="slide" end="22,0" time="0"/>'
            '<effect type="fade" end="40" time="0"/></animation>'
            f'<animation type="Conditional" condition="![{step}]" reversible="false">'
            '<effect type="slide" start="22,0" end="0,0" time="360" tween="cubic" easing="out"/>'
            '<effect type="fade" start="40" end="100" time="360" tween="quadratic" easing="out"/>'
            '</animation>' + copy)


def tile_art():
    p = "ListItem"
    out = img("tile", 0, 0, 329, 185, "FF172027")
    out += first(art(p, "landscape", "tvshow.landscape", "thumb", "fanart", "tvshow.fanart", "poster") + ["ListItem.Icon"],
                 lambda t, c: img(t, 0, 0, 329, 185, test=c, aspect="scale", mask="tile"))
    out += img("floor", 0, 90, 329, 95, "B0FFFFFF", mask="tile-bottom")
    out += first(art(p, "clearlogo", "tvshow.clearlogo"),
                 lambda t, c: control("image", 37, 51, 255, 78, f'<texture background="true">{t}</texture>' +
                                       visible(c + " + String.IsEmpty(ListItem.Art(landscape))"
                                               " + String.IsEmpty(ListItem.Art(tvshow.landscape))") +
                                       "<aspectratio>keep</aspectratio>"))
    out += group(img("corner", 0, 0, 95, 29, "BA080A0F", border=8) +
                 label("S$INFO[ListItem.Season] E$INFO[ListItem.Episode]", 0, 0, 95, 29, 16, WHITE, "center"),
                 "String.IsEqual(ListItem.DBType,episode)", 12, 12, 95, 29)
    out += img("CircleCheck", 286, 12, 29, 29, WHITE, "Integer.IsGreater(ListItem.PlayCount,0)")
    out += control("progress", 28, 161, 273, 4,
                   '<visible>ListItem.IsResumable</visible><info>ListItem.PercentPlayed</info>'
                   '<texturebg colordiffuse="65FFFFFF">colors/white.png</texturebg>'
                   '<lefttexture/><righttexture/><overlaytexture/><midtexture>colors/white.png</midtexture>')
    return out


def tile(focused, cid):
    out = tile_art()
    if not focused:
        out += img("tile", 0, 0, 329, 185, "33000000")
    out += label("[B]$INFO[ListItem.Label][/B]", 0, 191, 329, 43, 18, WHITE if focused else "D9FFFFFF",
                 test=f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid}) | {SCROLLER}",
                 extra="<scroll>true</scroll>" if focused else "")
    return group(f'<include content="AbyssTileEntry"><param name="rail" value="{cid}"/></include>' + out,
                 w=329, h=238)


def edges(cid):
    # Keep the outline outside the list's clipping rectangle.
    return "".join(img("rail-ring", 102 + 345*i, 15, 339, 195, WHITE,
                       f"{SCROLLER} + Control.HasFocus({cid}) + Container({cid}).Position({i+1})",
                       extra=f"<include>AbyssEdgeEntry{i}</include>") for i in range(5))


def arrows(cid, top):
    # Both directions can wrap, even when the whole shelf fits on screen.
    show = f"Control.HasFocus({cid}) + Integer.IsGreater(Container({cid}).NumItems,1)"
    return "".join(img("Chevron" + side, x, top, 26, 26, MUTED, show)
                   for x, side in ((1740, "Left"), (1803, "Right")))


def neighbors():
    # Resolve labels in the configured order, skipping empty providers.
    out = ""
    for row, _, path, _ in STANDARD_ROWS[:2]:
        out += (f'<variable name="Abyss{row}URL"><value condition="!Skin.HasSetting(Abyss.Row{row}) + '
                f'!String.IsEqual(Window(Home).Property(Abyss.{row}Reload),detach)">'
                f'{path}</value><value></value></variable>')
    for direction, name in ((-1, "Previous"), (1, "Next")):
        values = ""
        comparison = "IsGreater" if direction < 0 else "IsLess"
        slots = range(len(ROWS))
        for index in (reversed(slots) if direction < 0 else slots):
            for j, (key, *_) in candidates("Row", index):
                slot = f"Skin.String(Abyss.RowOrder{index})"
                check = f"String.IsEqual({slot},{key})"
                if index == j:
                    check += f" | String.IsEmpty({slot})"
                test = (f"Integer.{comparison}(Window(Home).Property(Abyss.Slot),{index})"
                        f" + [{check}] + Control.IsVisible({5400+j})")
                values += f'<value condition="{test}">{5100+j}</value>'
        out += f'<variable name="Abyss{name}">{values}</variable>'
    return out


def row_heading(cid, title, defs):
    # Keep one label per provider so a reversal starts at its current position.
    active = f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
    before = f"String.IsEqual(Control.GetLabel(5190),{cid})"
    after = f"String.IsEqual(Control.GetLabel(5191),{cid})"
    # Park offscreen titles at their own end of the roller. When a new
    # neighbour appears it must never move across the active heading.
    shown = f"Control.IsVisible({cid+300}) + [{active} | {before} | {after}]"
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


def vertical_nav():
    actions = ""
    for key, cue in (("up", 5190), ("down", 5191)):
        for i in range(len(ROWS)):
            cid = 5100 + i
            actions += f'<on{key} condition="String.IsEqual(Control.GetLabel({cue}),{cid})">{cid}</on{key}>'
    tab = " | ".join(enabled("Tab", i) for i in range(1, len(TABS)))
    return (actions + f'<onback condition="{tab}">8102</onback>'
            f'<onback condition="![{tab}]">8101</onback>'
            '<onup condition="String.IsEmpty(Control.GetLabel(5190))">8101</onup>'
            '<ondown condition="String.IsEmpty(Control.GetLabel(5191))">noop</ondown>')


def row_geometry(defs):
    # The same providers and control IDs serve both layouts. The extra 51 px
    # belong to each native grouplist child, so empty rows leave no gap.
    defs["CarouselOrigin"] = tag("top", 0)
    defs["ScrollOrigin"] = tag("top", STEP - 262)
    defs["CarouselViewport"] = tag("top", 771) + tag("height", 262)
    defs["ScrollViewport"] = (tag("top", 404) + tag("height", 2 * STEP) +
                              shift("slide", "0,316", "String.IsEmpty(Control.GetLabel(5190))"))
    defs["ScaleLogo"] = shift("zoom", 76, center=f"99,{LOGO_TOP+105}")


def geometry(part):
    return (f'<include condition="!{SCROLL_SETTING}" content="AbyssCarousel{part}"/>'
            f'<include condition="{SCROLL_SETTING}" content="AbyssScroll{part}"/>')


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


def home(defs):
    row_geometry(defs)
    fast = "[String.IsEqual(Window(Home).Property(Abyss.QuickHome),1) + !Window.Previous(fullscreenvideo)]"
    defs["HeadingEntry"] = (enter("full", 188, 262, y=12, fade=225, shared=True)
                            + enter("tab", 76, 145, y=5, fade=125, shared=True))
    defs["TileEntry"] = tile_cascade()
    for i in range(5):
        defs[f"EdgeEntry{i}"] = tile_entry(i)
    details = ""
    # Keep a painted surface under the fanart while it fades in. Never
    # fade the whole window through black on a return from another tab.
    bg = group(panel(), "Control.IsVisible(515) | String.IsEmpty(Control.GetLabel(5192)) | "
               "!String.IsEmpty(Window(Home).Property(Abyss.Entry))")
    bg += group(f'<animation effect="fade" condition="!{fast}" start="0" end="100" '
                'time="738" tween="quadratic" easing="out">WindowOpen</animation>'
                f'<animation effect="fade" condition="{fast}" start="55" end="100" '
                'time="380">WindowOpen</animation>' + backdrop(), '!Control.IsVisible(515)')
    content = control("label", -100, 0, 1, 1, "<label>$VAR[AbyssBackdrop]</label><textcolor>00FFFFFF</textcolor>", 5192)
    content += control("label", -100, 0, 1, 1, "<label>$VAR[AbyssActivePlot]</label><textcolor>00FFFFFF</textcolor>", 5193)

    for i, (row, title, path, target) in enumerate(ROWS):
        cid = 5100+i
        show = enabled("Row", i)
        if target.startswith("tv"):
            show += " + PVR.HasTVChannels"
        details += group(hero(cid), f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
                         f" + Integer.IsGreater(Container({cid}).NumItems,0) + {show}")
        defs["Heading" + ROWS[i][0]] = row_heading(cid, title, defs)
        # Self-navigation loops Kodi's fixed list without duplicating short shelves.
        sideways = nav(cid, cid, 0, 0)
        body = (sideways + vertical_nav() + tag("onfocus", f"SetProperty(Abyss.Row,{cid},home)") +
                tag("onfocus", "SetProperty(Abyss.Slot,$PARAM[slot],home)") +
                "<orientation>horizontal</orientation><focusposition>1</focusposition>"
                "<endmovement>4</endmovement><aligny>top</aligny>" + motion(RAIL_MS, rail=True))
        # Kodi treats a series as a folder even with "Show information" enabled.
        # Route library shows into seasons. Files keep the native OK action.
        if row == "Music":
            body += (f'<onclick condition="String.IsEqual(Container({cid}).ListItem.DBType,album)">'
                     f'RunScript(skin.abyss,album,$INFO[Container({cid}).ListItem.DBID])</onclick>')
        if row == "Shows" or row.startswith("Genre"):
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
        for kind in ("itemlayout", "focusedlayout"):
            body += f'<{kind} width="345" height="238">{tile(kind=="focusedlayout", cid)}</{kind}>'
        if row in ("Resume", "Episodes"):
            path = f"$VAR[Abyss{row}URL]"
        if row.startswith("Genre") or row in ("Movies", "Resume"):
            sort = "lastplayed" if row == "Resume" else "dateadded"
            body += (f'<content target="videos" sortby="{sort}" sortorder="descending" '
                     f'limit="0" browse="never">{path}</content>')
        else:
            body += f'<content target="{target}" limit="0" browse="never">{path}</content>'
        rail = control("fixedlist", -238, 20, 2257, 238, body, cid)
        # A dynamically populated directory gets its first update only when
        # the parent is visible. Don't require items before loading a new path.
        if not row.startswith("Genre"):
            loading = (f" | !String.IsEmpty(Window(Home).Property(Abyss.{row}Reload))"
                       if row in ("Resume", "Episodes") else "")
            show += f" + [Integer.IsGreater(Container({cid}).NumItems,0) | Container({cid}).IsUpdating{loading}]"
        defs["Row" + row] = (f'<control type="group" id="{5400+i}">' + geometry("Origin")
                             + tag("width", 1920) + tag("height", 262) + visible(show)
                             + scroll_heading(title, cid, active) + visible_tiles(cid) + rail + edges(cid)
                             + '</control>')
    content += group(shift("slide", "0,-308") + details)
    content += group("<include>AbyssHeadingEntry</include>" + "".join(
        arrows(5100+i, 726) for i in range(len(ROWS))), f"!{SCROLLER}")
    for y, icon, name in ((687, "Up", "Previous"), (1027, "Down", "Next")):
        content += control("label", -100, 0, 1, 1, tag("label", f"$VAR[Abyss{name}]") +
                           "<font>abyss16</font><textcolor>00FFFFFF</textcolor>",
                           5190 if icon == "Up" else 5191)
        content += img("Chevron" + icon, 99, y+7, 19, 19, MUTED,
                       f"!{SCROLLER} + !String.IsEmpty(Control.GetLabel({5190 if icon == 'Up' else 5191}))",
                       extra="<include>AbyssHeadingEntry</include>")
    rows = ordered("Row", "Row")
    defs["Instant"] = "<scrolltime>1</scrolltime>"
    content += ('<control type="grouplist" id="510"><left>0</left><width>1920</width>' +
                geometry("Viewport") + '<onup>8101</onup><ondown>noop</ondown>' +
                       "<orientation>vertical</orientation><usecontrolcoords>true</usecontrolcoords><itemgap>0</itemgap>" +
                       f'<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssTime{ROW_MS}</include>'
                       '<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssInstant</include>' + rows + '</control>')
    content += ordered("Row", "Heading")
    empty = " + ".join(f"!Control.IsVisible({5400+j})" for j in range(len(ROWS)))
    content += empty_library(empty)
    hide = ('<animation effect="fade" condition="Window.IsVisible(movieinformation)" '
            'start="100" end="0" time="42">Conditional</animation>')
    setup = ('<menucontrol>8100</menucontrol>'
             f'<onload condition="{fast}">SetProperty(Abyss.Entry,tab,home)</onload>'
             f'<onload condition="!{fast}">SetProperty(Abyss.Entry,full,home)</onload>'
             '<onload>ClearProperty(Abyss.QuickHome,home)</onload>'
             '<onunload>ClearProperty(Abyss.Entry,home)</onunload>'
             f'<onload condition="{SCROLL_SETTING}">SetProperty(Abyss.ScrollLayout,true,home)</onload>'
             f'<onload condition="!{SCROLL_SETTING}">ClearProperty(Abyss.ScrollLayout,home)</onload>'
             '<onload condition="Skin.HasSetting(Abyss.Reduce)">Skin.Reset(Abyss.Reduce)</onload>'
             '<onload>RunScript(skin.abyss,glass)</onload>')
    # WindowOpen runs before onload. Mask the cached frame until Kodi has
    # evaluated the entry conditions, leaving an existing header in place.
    start = '<animation effect="fade" start="0" end="100" time="112">WindowOpen</animation>'
    chrome = group(f'<animation condition="!{fast}" effect="fade" start="0" end="100" '
                   'time="112">WindowOpen</animation>' + header(0, 510, defs))
    return window(510, bg + group(hide + group(start + content) + chrome), extra=setup, restore_focus=True)
