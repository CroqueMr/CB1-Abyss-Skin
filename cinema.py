# SPDX-License-Identifier: GPL-2.0-only
from abyss.genres import SLOTS
from layout import (BOXES, DARK, MUTED, WHITE, btn, control, divider, group, img, label,
                    loc, motion, nav, panel, synopsis, tab_type, tag, visible, window)

ROW_MS = 170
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
    ("DVR", "DVR", "TVRecordings"), ("Music", 2, "Music"),
    ("Favourites", 10134, "FavouritesBrowser"), ("Files", 744, "Videos,sources://video/,return"),
    ("Sets", 31722, "Videos,videodb://movies/sets/,return"), ("Guide", 31721, "TVGuide"),
    ("Radio", 19021, "RadioChannels"), ("Clips", 31723, "Videos,videodb://musicvideos/titles/,return"),
    ("Pictures", 31724, "Pictures"), ("Games", 15016, "Games"), ("Addons", 24001, "AddonBrowser"),
    ("Programs", 10001, "Programs"), ("Weather", 8, "Weather"),
]
STANDARD_ROWS = [
    ("Resume", 31700, "special://skin/playlists/inprogress_movies.xsp", "videos"),
    ("Episodes", 31701, "$INFO[Window(Home).Property(Abyss.NextEpisodes)]", "videos"),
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


PROVIDERS = {"TV", "DVR", "Guide", "Radio", "Weather"}


def provider_actions(name, action):
    if name == "Weather":
        missing = "String.IsEmpty(Weather.Plugin)"
        setup = "ActivateWindow(servicesettings,weather)"
    else:
        missing = "!System.HasPVRAddon"
        setup = "ActivateWindow(addonbrowser,addons://default_binary_addons_source/kodi.pvrclient,return)"
    return (f'<onclick condition="{missing}">{setup}</onclick>'
            f'<onclick condition="![{missing}]">{action}</onclick>')


def home_destinations(xml):
    # The empty-library buttons replace the rail as the Down destination.
    return xml.replace("<ondown>510</ondown>",
                       '<ondown condition="Control.IsVisible(515)">516</ondown>'
                       '<ondown condition="!Control.IsVisible(515)">510</ondown>')


def top_bar(buttons, *, tabs=True):
    glass = img("$INFO[Window(Home).Property(Abyss.Glass)]", 0, 0, 1920, 125,
                extra="<fadetime>220</fadetime>") + img("ribbon", 0, 0, 1920, 125)
    if not tabs:
        # Keep the two original glass discs and clip the tab strip off the right.
        glass = control("grouplist", 0, 0, 192, 125,
                        "<orientation>vertical</orientation>" + group(glass, w=192, h=125))
    body = glass + label("[B]$INFO[System.Time(hh:mm)][/B]", 1640, 18, 234, 58, 19, WHITE, "right")
    accounts = "System.HasLoginScreen | Integer.IsGreater(System.ProfileCount,1)"
    body += label("$INFO[System.ProfileName]", 1470, 18, 272, 58, 19, WHITE, "right", accounts)
    body += img("Users", 1758, 35, 24, 24, WHITE, accounts)
    for i, (cid, icon, action, links) in enumerate(buttons):
        x = 46 + 58*i
        body += img("round", x-2, 21, 51, 51, WHITE, f"Control.HasFocus({cid})")
        body += btn(cid, "", x, 23, 47, 47, action, links, icon=icon, color="AFFFFFFF", focus="FF101115")
    return body


def header(active, down, defs=None):
    # The current tab is a label, never a stop for the remote.
    base = {2: 8600, 7: 8700}.get(active, 8100)
    body = top_bar(((base, "Menu", "ActivateWindow(1120)", nav(base+2, base+1, 0, down)),
                    (base+1, "Search", "ActivateWindow(1107)", nav(base, base+2, 0, down))))
    widths = (151, 133, 142, 112, 125, 161, 119, 125, 153, 136, 107, 184, 153, 136, 185, 201, 149)
    fixed = []
    for i, (name, title, action) in enumerate(TABS):
        # Short labels should not occupy as much space as Music or Collections.
        width = widths[i]
        items = ""
        show = enabled("Tab", i)
        if i == active:
            # Symmetric inset. The 2x mask is the exact size of the tab at 2160p.
            # Travel between tab centres only on a deliberate tab change.
            # No animation between pages or across a customised order.
            moves = ""
            for source in range(active//6*6, min(len(TABS), active//6*6+6)):
                if source == active:
                    continue
                dx = sum(widths[:source])-sum(widths[:active]) + (widths[source]-width)//2
                test = (f"String.IsEqual(Window(Home).Property(Abyss.TabMove),{source}-{active})"
                        " + String.IsEmpty(Skin.String(Abyss.TabOrder0))")
                moves += (f'<animation effect="slide" start="{dx},0" time="175" tween="cubic" '
                          f'easing="out" condition="{test}">Visible</animation>')
            items += group(img(f"tab-active-{width-6}", 3, 0, width-6, 43, "FFF5F5F7", extra=moves) +
                           label(loc(title), 0, 0, width, 43, 18, "FF121212", "center"), w=width, h=43, cid=base+10+i)
        else:
            actions = f"ActivateWindow({action})"
            if active in (1, 7) and action.startswith("Videos,"):
                actions = f"Container.Update({action.split(',')[1]},replace)"
            extra = ""
            if name in PROVIDERS:
                extra = provider_actions(name, actions)
                actions = ""
            if i in (1, 2):
                has = "Library.HasContent(" + ("movies" if i == 1 else "tvshows") + ")"
                empty = ("Container.Update(sources://video/,replace)" if active in (1, 7)
                         else "ActivateWindow(Videos,sources://video/,return)")
                if i == 2:
                    actions = "ActivateWindow(1126)"
                extra = (f'<onclick condition="{has}">{actions}</onclick>'
                         f'<onclick condition="!{has}">{empty}</onclick>')
                if i == 1:
                    extra += f'<onclick condition="{has}">Container.SetViewMode(51)</onclick>'
                if active in (1, 7):
                    if i == 1:
                        extra += f'<onclick condition="{has}">SetFocus(51)</onclick>'
                    extra += f'<onclick condition="!{has}">SetFocus(50)</onclick>'
                actions = ""
            actions = [f"SetProperty(Abyss.TabMove,{active}-{i},home)", actions]
            items += btn(base+10+i, loc(title), 0, 0, width, 43, actions, "", show,
                         align="center", extra=extra + "<scroll>true</scroll>", size=18, color="ADFFFFFF",
                         focus=WHITE, ring=True)
        items = tab_type(items, home=True)
        if defs is not None:
            defs[f"Tab{active}{name}"] = items
            # A horizontal grouplist overwrites its children's left/right
            # actions. Position the tabs within a page and scroll whole pages.
            x = sum(widths[i//6*6:i])
            if i != active:
                left = i-2 if i-1 == active else i-1
                right = i+2 if i+1 == active else i+1
                links = nav(base+10+left if left >= 0 else base+1,
                            base+10+right if right < len(TABS) else base, 0, down)
                items = items.replace("</control>", links + "</control>", 1)
            fixed.append(items.replace("<left>0</left>", tag("left", x), 1))
    if defs is not None:
        # sizeTabs() divides the 17 default destinations into 6 / 6 / 5.
        # Scroll a whole page at a time.
        pages = ""
        for page, start in enumerate(range(0, len(TABS), 6)):
            pages += group("".join(fixed[start:start+6]), w=824, h=44, cid=base+40+page)
        defs[f"Pages{active}"] = pages
        defs[f"CustomTabs{active}"] = ordered("Tab", f"Tab{active}")
    items = (f'<include condition="String.IsEmpty(Skin.String(Abyss.TabOrder0))">AbyssPages{active}</include>'
             f'<include condition="!String.IsEmpty(Skin.String(Abyss.TabOrder0))">AbyssCustomTabs{active}</include>')
    body += control("grouplist", 548, 25, 824, 44, nav(base+1, base, 0, down) +
                    '<defaultcontrol always="true">0</defaultcontrol><orientation>horizontal</orientation>'
                    '<align>center</align><scrolltime tween="cubic" easing="out">220</scrolltime>' + items, base+2)
    for x, icon, direction in [(512, "Left", "Previous"), (1386, "Right", "Next")]:
        body += img("Chevron" + icon, x, 35, 22, 22, "DCFFFFFF",
                    f"Container({base+2}).Has{direction}")
    if active == 0:
        if defs is not None:
            defs["Pages0"] = home_destinations(defs["Pages0"])
        return home_destinations(body)
    return body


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
        for prefix, time in (("!", 310), ("", 0)))


def backdrop():
    # Keep one texture alive across row changes so the outgoing backdrop
    # remains on screen while the next fanart is being loaded.
    fade = ('<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssFade125</include>'
            '<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssFade220</include>')
    back = img("$VAR[AbyssBackdrop]", 294, 0, 1920, 1080, aspect="scale", extra=fade)
    # One precomposed shade replaces three full-width translucent layers.
    # Scale the fanart together with its left mask. The lower shade rises
    # independently, without stretching the image or dimming the menu.
    layers = back + img("hero-shade", 0, 0, 1920, 1080)
    return (img("hero-shade", 0, -24, 328, 897, test=SCROLLER, aspect="scale")
            + group(shift("zoom", 83, center="1920,0") + shift("slide", "0,-24") + layers)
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


def format_badges(item):
    # The stream descriptor belongs to this title, never to the current HDMI output.
    result = ""
    for key, text, width in (("720", "HD", 46), ("1080", "Full HD", 78), ("4K", "4K", 42), ("8K", "8K", 42)):
        result += badge(text, width, f"String.IsEqual({item}.VideoResolution,{key})")
    for key, text, width in (("dolbyvision", "Dolby Vision", 119), ("hdr10plus", "HDR10+", 84),
                             ("hdr10", "HDR10", 74), ("hlg", "HLG", 58), ("hdr", "HDR", 58)):
        result += badge(text, width, f"String.IsEqual({item}.HdrType,{key})")
    codec = item + ".AudioCodec"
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
    copy = group('<include>AbyssScaleLogo</include>' + copy)
    facts = ""
    for kind, title, size in (("movie", 20338, 60), ("episode", 20359, 86), ("tvshow", 20364, 76)):
        facts += badge(f"[UPPERCASE]{loc(title)}[/UPPERCASE]", size, f"String.IsEqual({p}.DBType,{kind})", True)
    facts += label(f"$INFO[{p}.Year]$INFO[{p}.Duration(hh:mm),    ]", 0, 0, "auto", 46, 18, "FFC9C9CE")
    facts += label(f"$INFO[{p}.Genre]", 0, 0, "auto", 46, 18, "FFE6E6E9",
                   test=f"!String.IsEmpty({p}.Genre)")
    facts += rating_badge(p)
    copy += control("grouplist", 99, LOGO_TOP+115, 1560, 46,
                    "<orientation>horizontal</orientation><itemgap>12</itemgap>" + facts + format_badges(p))
    copy += synopsis("Home", 99, LOGO_TOP+162, "FFF1F1F1")
    return copy


def tile_art():
    p = "ListItem"
    out = img("corner", 0, 0, 329, 185, "FF172027", border=14)
    out += first(art(p, "landscape", "tvshow.landscape", "thumb", "fanart", "tvshow.fanart", "poster") + ["ListItem.Icon"],
                 lambda t, c: img(t, 0, 0, 329, 185, test=c, aspect="scale", mask="tile"))
    out += img("floor", 0, 90, 329, 95, "B0FFFFFF")
    out += first(art(p, "clearlogo", "tvshow.clearlogo"),
                 lambda t, c: control("image", 37, 51, 255, 78, f'<texture background="true">{t}</texture>' +
                                       visible(c + " + String.IsEmpty(ListItem.Art(landscape))") +
                                       "<aspectratio>keep</aspectratio>"))
    out += group(img("corner", 0, 0, 95, 29, "BA080A0F", border=8) +
                 label("S$INFO[ListItem.Season] E$INFO[ListItem.Episode]", 0, 0, 95, 29, 16, WHITE, "center"),
                 "String.IsEqual(ListItem.DBType,episode)", 12, 12, 95, 29)
    out += img("CircleCheck", 286, 12, 29, 29, WHITE, "ListItem.IsPlayed")
    out += control("progress", 28, 161, 273, 4,
                   '<visible>ListItem.IsResumable</visible><info>ListItem.PercentPlayed</info>'
                   '<texturebg colordiffuse="65FFFFFF">colors/white.png</texturebg>'
                   '<lefttexture/><righttexture/><overlaytexture/><midtexture>colors/white.png</midtexture>')
    return out


def tile(focused, cid):
    out = tile_art()
    if not focused:
        out += img("corner", 0, 0, 329, 185, "33000000", border=14)
    title = "[B]$INFO[ListItem.Label][/B]" if focused else "$INFO[ListItem.Label]"
    out += label(title, 0, 191, 329, 43, 18, WHITE if focused else "BFFFFFFF",
                 test=f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid}) | {SCROLLER}",
                 extra="<scroll>true</scroll>" if focused else "")
    return out


def edges(cid):
    # Keep the outline outside the list's clipping rectangle.
    return "".join(img("tab-ring", 102 + 345*i, 15, 339, 195, WHITE,
                       f"{SCROLLER} + Control.HasFocus({cid}) + Container({cid}).Position({i+1})",
                       border=22) for i in range(5))


def arrows(cid, top):
    # Both directions can wrap, even when the whole shelf fits on screen.
    show = f"Control.HasFocus({cid}) + Integer.IsGreater(Container({cid}).NumItems,1)"
    return "".join(img("Chevron" + side, x, top, 26, 26, MUTED, show)
                   for x, side in ((1740, "Left"), (1803, "Right")))


def neighbors():
    # Resolve labels in the configured order, skipping empty providers.
    out = ""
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
                 extra=(f'<include condition="!Skin.HasSetting(Abyss.Reduce)" content="AbyssRoll{cid}">'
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
            + f'<onup condition="String.IsEmpty(Control.GetLabel(5190)) + [{tab}]">8102</onup>'
            f'<onup condition="String.IsEmpty(Control.GetLabel(5190)) + ![{tab}]">8101</onup>'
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
    return group(heading, f"{SCROLLER} + [{active} | !String.IsEmpty(Control.GetLabel(5190))]")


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
    details = ""
    bg = group(panel(), "Control.IsVisible(515) | String.IsEmpty(Control.GetLabel(5192))")
    bg += group(backdrop(), '!Control.IsVisible(515)')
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
                "<endmovement>4</endmovement><aligny>top</aligny>" + motion(260, rail=True))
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
        body += (f'<animation effect="fade" condition="{SCROLLER} + !{active}" start="100" end="83" '
                 'time="110">Conditional</animation>')
        for kind in ("itemlayout", "focusedlayout"):
            body += f'<{kind} width="345" height="238">{tile(kind=="focusedlayout", cid)}</{kind}>'
        if row.startswith("Genre") or row == "Movies":
            body += ('<content target="videos" sortby="dateadded" sortorder="descending" '
                     f'limit="0" browse="never">{path}</content>')
        else:
            body += f'<content target="{target}" limit="0" browse="never">{path}</content>'
        if cid == 5100:
            body += '<content target="videos" limit="0" browse="never">special://skin/playlists/abyss_resume_episodes.xsp</content>'
        rail = control("fixedlist", -238, 20, 2257, 238, body, cid)
        # A dynamically populated directory gets its first update only when
        # the parent is visible. Don't require items before loading a new path.
        if row == "Episodes":
            show += " + !String.IsEmpty(Window(Home).Property(Abyss.NextEpisodes))"
        elif not row.startswith("Genre"):
            show += f" + [Integer.IsGreater(Container({cid}).NumItems,0) | Container({cid}).IsUpdating]"
        defs["Row" + row] = (f'<control type="group" id="{5400+i}">' + geometry("Origin")
                             + tag("width", 1920) + tag("height", 262) + visible(show)
                             + scroll_heading(title, cid, active) + rail + edges(cid)
                             + '</control>')
    content += group(shift("slide", "0,-308") + details)
    content += group("".join(arrows(5100+i, 726) for i in range(len(ROWS))), f"!{SCROLLER}")
    for y, icon, name in ((687, "Up", "Previous"), (1027, "Down", "Next")):
        content += control("label", -100, 0, 1, 1, tag("label", f"$VAR[Abyss{name}]") +
                           "<font>abyss16</font><textcolor>00FFFFFF</textcolor>",
                           5190 if icon == "Up" else 5191)
        content += img("Chevron" + icon, 99, y+7, 19, 19, MUTED,
                       f"!{SCROLLER} + !String.IsEmpty(Control.GetLabel({5190 if icon == 'Up' else 5191}))")
    rows = ordered("Row", "Row")
    defs["Instant"] = "<scrolltime>1</scrolltime>"
    content += ('<control type="grouplist" id="510"><left>0</left><width>1920</width>' +
                geometry("Viewport") + ('<onup condition="Control.IsEnabled(8102)">8102</onup>'
                                     '<onup condition="!Control.IsEnabled(8102)">8101</onup><ondown>noop</ondown>') +
                       "<orientation>vertical</orientation><usecontrolcoords>true</usecontrolcoords><itemgap>0</itemgap>" +
                       f'<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssTime{ROW_MS}</include>'
                       '<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssInstant</include>' + rows + '</control>')
    content += ordered("Row", "Heading")
    empty = " + ".join(f"!Control.IsVisible({5400+j})" for j in range(len(ROWS)))
    content += empty_library(empty)
    hide = ('<animation effect="fade" condition="Window.IsVisible(movieinformation)" '
            'start="100" end="0" time="42">Conditional</animation>')
    setup = ('<menucontrol>8100</menucontrol>'
             f'<onload condition="{SCROLL_SETTING}">SetProperty(Abyss.ScrollLayout,true,home)</onload>'
             f'<onload condition="!{SCROLL_SETTING}">ClearProperty(Abyss.ScrollLayout,home)</onload>'
             '<onload condition="Skin.HasSetting(Abyss.Reduce)">Skin.Reset(Abyss.Reduce)</onload>'
             '<onload>RunScript(skin.abyss,glass)</onload>')
    return window(510, bg + group(hide + content + header(0, 510, defs)), extra=setup)
