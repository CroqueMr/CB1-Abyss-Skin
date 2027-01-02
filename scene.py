# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared poster and title motion, expressed in Kodi's native coordinate space."""
from abyss.views import FORMATS, slots, tile_width
from abyss.header_metrics import DETAIL_FALLBACK, FILM_FLOOR, FILM_TINT, SHOW_ART, SHOW_FLOOR, SHOW_SHADE
from cinema import (SCROLL_ZOOM, TABS, art, first, format_badges, logo_rect, rating_badge,
                    scroll_shelf, tile_art)
from layout import (LIST_POSTER, MUTED, btn, control, glass_control, group, header_button, header_clock, header_surface, img, label,
                    motion, nav, tab_type, tag, visible)

HOME = "[Window.IsVisible(home) | Window.IsVisible(1141) | Window.IsVisible(1142) | Window.IsVisible(1143) | Window.IsVisible(1144)]"
GRID = "[Window.IsVisible(videos) | Window.IsVisible(1126)]"
SET = "String.IsEqual(ListItem.DBType,set)"
FILM = "Container(50).ListItem"
HAS_FILMS = f"{SET} + Integer.IsGreater(Container(50).NumItems,0)"
MOVIE = "String.IsEqual(ListItem.DBType,movie)"
EPISODE = "String.IsEqual(ListItem.DBType,episode)"
SEASON = "String.IsEqual(ListItem.DBType,season)"
SHOW = "String.IsEqual(ListItem.DBType,tvshow) + !String.IsEmpty(ListItem.DBID)"
LIBRARY_SEASON = f"{SEASON} + Integer.IsGreater(ListItem.TvShowDBID,0)"
SERIES = f"[[{SHOW}] | [{LIBRARY_SEASON}]]"
PREVIEW = ("String.IsEqual(Window.Property(Abyss.Preview),episode) + Control.IsVisible(5104) + "
           f"[[{LIBRARY_SEASON}] | String.IsEqual(Window.Property(Abyss.PreviewSeason),Container(5104).ListItem.Season)]")
COMPACT = SET
DEEP = "String.IsEqual(Window(Home).Property(Abyss.Expanded),1)"
TRAVEL = "!Skin.HasSetting(Abyss.Reduce)"
MASK = "Window(Home).Property(Abyss.ActiveMix)"
MIXED = f"[Window.IsVisible(home) + !String.IsEmpty({MASK})]"
POSTER = (f"[[{MOVIE} + String.Contains({MASK},m)] | [{SHOW} + String.Contains({MASK},s)]"
          f" | [{EPISODE} + String.Contains({MASK},e)]]")
X, Y, W, H = 100, 164, 304, 456
STILL = 171
INK_VEIL = "1D8798DC"
BLACK = "FF000000"
PAPER = "FFF5F5F7"
BUTTON_INK = "FF101115"


def effect(kind, start, end, ms, delay=0, ease="linear", center="", direction="out"):
    origin = f' center="{center}"' if center else ""
    return (f'<effect type="{kind}" start="{start}" end="{end}" time="{ms}" delay="{delay}" '
            f'tween="{ease}" easing="{direction}"{origin}/>')


def pair(opening, closing, when=TRAVEL):
    return (f'<animation type="WindowOpen" condition="{when}">{opening}</animation>'
            f'<animation type="WindowClose" condition="{when}">{closing}</animation>')


def fade(time, delay, back, back_delay=0):
    return pair(effect("fade", 0, 100, time, delay), effect("fade", 100, 0, back, back_delay))


def travel(kind, start, end, when, opening=230, closing=165, center="", *, lead=False):
    tween, direction = ("cubic", "out") if lead else ("sine", "inout")
    return pair(effect(kind, start, end, opening, ease=tween, center=center, direction=direction),
                effect(kind, end, start, closing, ease="quadratic", center=center), f"{TRAVEL} + [{when}]")


def appear(delay, rise):
    return pair(effect("fade", 0, 100, 103, delay)
                + effect("slide", f"0,{rise}", "0,0", 114, delay, "quadratic"),
                effect("fade", 100, 0, 72, 12))


def backdrop():
    # Keep the fanart registered with the home hero while its lower shade changes.
    # On a shelf the same fanart is already behind the dialog. Fading a
    # black backing plane on top first would produce a dark pulse.
    bg = img("colors/white.png", 0, 0, 1920, 1080, BLACK, "!" + HOME)
    def background(t, c):
        return img(t, 0, 0, 1920, 1080, test=c, aspect="scale")
    bg += first(art("ListItem", "fanart", "tvshow.fanart", "landscape", "thumb", "poster"),
                background, lambda c: group(first(art(FILM, "fanart", "landscape", "thumb"), background),
                                            f"[{HAS_FILMS}] + {c}"))
    shade = img("floor", 0, 0, 1920, FILM_FLOOR, BLACK)
    shade += img("colors/white.png", 0, FILM_FLOOR-1, 1920, 1081-FILM_FLOOR, BLACK)
    shade += img("colors/white.png", 0, 0, 1920, 1080, FILM_TINT)
    match = travel("zoom", SCROLL_ZOOM, 100, f"{HOME} + {DEEP}", center="0,1080")
    # Keep the new composition local to the series dialog. The other
    # callers use the original crop and match their home shelf on return.
    show = first(art("ListItem", "fanart", "tvshow.fanart", "landscape", "thumb", "poster"),
                 lambda t, c: img(t, 0, 0, *SHOW_ART, test=c, aspect="scale"))
    show += img("detail-gradient", *SHOW_SHADE) + img("floor", 0, 0, 1920, SHOW_FLOOR)
    show += img("colors/white.png", 0, SHOW_FLOOR-1, 1920, 1081-SHOW_FLOOR, "FF080A0E")
    return group(fade(128, 0, 132, 33) + group(group(match + bg) + shade, "!" + SERIES) + group(show, SERIES))


def tile_face(height):
    # Reuse the shelf artwork (including title and badges) at the moving
    # cover's origin. Blend to the poster inside the same animated rectangle.
    # Otherwise landscape artwork jumps to a squashed portrait on frame one.
    overlays = ""
    for n, (w, h, _) in FORMATS.items():
        when = f"{HOME} + {TRAVEL} + String.IsEqual(Window(Home).Property(Abyss.Columns),{n})"
        dissolve = pair(effect("fade", 100, 0, 80, 27, "sine", direction="inout"),
                        effect("fade", 0, 100, 60, 105, "sine", direction="inout"))
        for shape, test in (("", "!"+MIXED), ("poster", MIXED+" + "+POSTER), ("card", MIXED+" + !"+POSTER)):
            width = tile_width(h,shape) if shape else w
            scale = (f'<animation effect="zoom" end="{100*W/width:.4f},{100*height/h:.4f}" '
                     'center="0,0" time="0" condition="true">Conditional</animation>')
            overlays += group(dissolve + scale + tile_art(n,shape), when + " + " + test, w=width, h=h)
    return overlays


def jacket(wide):
    height = STILL if wide else H
    ratio = "still" if wide else "jacket"
    sources = (("thumb", "landscape", "tvshow.fanart", "fanart") if wide
               else ("season.poster", "poster", "tvshow.poster", "thumb", "tvshow.fanart", "fanart"))
    def photo(t, c):
        return img(t, 0, 0, W, height, test=c, aspect="scale", mask=ratio)
    # The grid already supplies the starting pixels. An opaque placeholder
    # here flashes through while Kodi resolves the first season texture.
    cover = img(ratio, 0, 0, W, height, "FF192123", f"!{SET} + !{SERIES}")
    regular = first(art("ListItem", *sources), photo,
                    lambda c: img("$INFO[ListItem.Icon]", (W-254)//2, (height-192)//2, 254, 192,
                                  test=f"!{SET} + {c}", aspect="keep"))
    if wide:
        cover += regular
    else:
        # One texture owns the jacket. Browsing episodes never remounts it.
        cover += group(regular, "!" + SERIES)
        cover += control("image", 0, 0, W, H, visible(SERIES) +
                         '<texture background="true" diffuse="abyss/jacket.png">$VAR[AbyssSeasonPoster]</texture>'
                         '<aspectratio>scale</aspectratio><fadetime>110</fadetime>')
    # Animate each aspect ratio independently. The landscape must be the same
    # tile as in the home rail, including its logo and resume bar.
    destination = f"{X},{Y},{W},{height}"
    transform = ""
    for n,(w,h,step) in FORMATS.items():
        check=f"{HOME} + String.IsEqual(Window(Home).Property(Abyss.Columns),{n})"
        # Going up from a lower shelf leaves focus on the upper visible
        # row. Its source rectangle is one full stride above the lower one.
        upper = "String.IsEqual(Window(Home).Property(Abyss.Upper),1)"
        top, stride, inset = scroll_shelf(n)
        base = 976 - h
        low = top + stride + inset + 20
        positions = [(low - stride, upper)]
        if low == base:
            positions.append((low, "!" + upper))
        else:
            scroll = "String.IsEqual(Window(Home).Property(Abyss.ScrollLayout),true)"
            positions += [(low, f"{scroll} + !{upper}"), (base, "!" + scroll)]
        for slot in range(slots(n)):
            source = f"{check} + String.IsEqual(Window(Home).Property(Abyss.HomeSlot),{1+slot})"
            for y, row in positions:
                pos = f"{107+step*slot},{y},{w},{h}"
                transform += travel("zoom", pos, destination, f"{source} + {row} + !{MIXED}")
                # Fixed lists pin the scrolling selection at slot one.
                # At the variable-width tail use the normal sheet fade.
                if slot == 0:
                    for shape, test in (("poster", POSTER), ("card", "!"+POSTER)):
                        rect = f"107,{y},{tile_width(h,shape)},{h}"
                        transform += travel("zoom",rect,destination,f"{source} + {row} + {MIXED} + {test}")
    if not wide:
        listing = "String.IsEqual(Window(Videos).Property(Abyss.PosterSlot),list)"
        transform += travel("zoom", ",".join(map(str, LIST_POSTER)), destination, f"{GRID} + [{MOVIE} | [{SHOW}]] + {listing}", 170, 140)
        for index in range(12):
            pos = f"{100+291*(index%6)},{218+515*(index//6)},264,395"
            slot = f"String.IsEqual(Window(Videos).Property(Abyss.PosterSlot),{index})"
            transform += travel("zoom", pos, destination, f"{GRID} + {slot}", 170, 140)
    transform += fade(70, 0, 66, 74)
    portrait = group(transform + cover + tile_face(height), x=X, y=Y, w=W, h=height)
    landscape = f"{EPISODE} + [!String.IsEmpty(ListItem.Art(thumb)) | !String.IsEmpty(ListItem.Art(landscape))]"
    return group(portrait, landscape if wide else f"![{landscape}]")


def artwork():
    reveal = f'<animation effect="fade" time="105" condition="{TRAVEL}">VisibleChange</animation>'
    # Kodi's set container is also used for cast. Never take art from an actor.
    film_fallback = f"[{HAS_FILMS}] + String.IsEmpty(ListItem.Art(poster))"
    film = img(f"$INFO[{FILM}.Art(poster)]", 0, 0, W, H, aspect="scale", mask="jacket",
               extra="<fadetime>100</fadetime>")
    film += group(first(art(FILM, "landscape", "thumb", "fanart"),
                        lambda t, c: img(t, 0, 0, W, STILL, test=c, aspect="scale", mask="still")),
                  f"String.IsEmpty({FILM}.Art(poster))", w=W, h=STILL)
    return (group(reveal + jacket(False) + jacket(True), f"![{film_fallback}]")
            + group(film, film_fallback, X, Y, W, H))


def title():
    logo = first(art("ListItem", "clearlogo", "tvshow.clearlogo"),
                 lambda t, c: img(t, 0, 0, 474, 114, test=c, aspect="keep"),
                 lambda c: label("[B]$INFO[ListItem.Title][/B]", 0, 0, 1104, 114, 53, test=c))
    animation = ""
    # Title and cover have different destinations on the compact show sheet.
    # Nest the static translation so it cannot change the zoom's pivot.
    for n in FORMATS:
        column = f"{HOME} + String.IsEqual(Window(Home).Property(Abyss.Columns),{n})"
        for expanded in (False, True):
            x, y, w, h = logo_rect(n, expanded)
            when = column + " + " + (DEEP if expanded else "!" + DEEP)
            for dx, layout in ((0, f"![{COMPACT}]"), (187, f"[{COMPACT}]")):
                animation += travel("zoom", f"{x-dx},{y},{w},{h}", "453,193,474,114", f"{when} + {layout}", lead=True)
    # Kodi runs the first matching WindowOpen/Close on a control. Leave
    # the generic fade last for callers that have no matching source tile.
    animation += fade(125, 23, 100)
    offset = f'<animation effect="slide" end="187,0" time="0" condition="{COMPACT}">Conditional</animation>'
    series = first(art("ListItem", "clearlogo", "tvshow.clearlogo"),
                   lambda t, c: img(t, 453, 164, 420, 99, test=c, aspect="keep"),
                   lambda c: label("[B]$VAR[AbyssShowTitle][/B]", 453, 164, 835, 99, 46, test=c))
    return (group(offset + group(animation + logo, x=453, y=193, w=474, h=114), "!" + SERIES)
            + group(appear(82, 5) + series, SERIES))


def facts(item, description):
    row = label(description, 0, 0, "auto", 46, 21)
    row += rating_badge(item) + format_badges(item)
    return control("grouplist", 640, 370, 1152, 46,
                   "<orientation>horizontal</orientation><itemgap>12</itemgap>" + row)


def summary():
    typical = f"!{EPISODE} + !{SEASON}"
    regular = ("$INFO[ListItem.Year]$INFO[ListItem.Duration,    ·    ]"
               "$INFO[ListItem.MPAA,    ]")
    data = group(facts("ListItem", regular), typical)
    data += group(facts("ListItem", "[B]$INFO[ListItem.Title][/B]$INFO[ListItem.Duration,     ]"), SEASON)
    data += group(facts("ListItem", "[B]S$INFO[ListItem.Season]  E$INFO[ListItem.Episode][/B]"
                        "$INFO[ListItem.Duration,     ]"), EPISODE)
    text = label("[B]$INFO[ListItem.Title][/B]", 640, 532, 1104, 45, 27, test=EPISODE)
    text += label("$INFO[ListItem.Genre]", 640, 533, 1104, 40, 21, MUTED, test="!" + EPISODE)
    data += text
    film = facts(FILM, f"$INFO[{FILM}.Year]$INFO[{FILM}.Duration,    ·    ]")
    film += label(f"[B]$INFO[{FILM}.Label][/B]", 640, 532, 1090, 45, 25)
    return group(data, f"![{HAS_FILMS}]") + group(film, HAS_FILMS)


def story(compact):
    # Page Kodi's own wrapped lines, so neither translations nor resolution
    # changes can cut off the last lines or the credits.
    cid, height, size = (5120, 140, 20) if compact else (5123, 425, 22)
    test = COMPACT if compact else f"![{COMPACT}]"
    page, cursor = cid+1, cid+2
    text = (tag("label", "$VAR[AbyssDetailText]") + tag("font", f"abyss{size}") +
            tag("textcolor", PAPER) + tag("pagecontrol", page) + tag("scrolltime", 130))
    body = control("textbox", 640, 580, 1085, height, visible(test) + text, cid)
    focus = f"Control.HasFocus({cursor})"
    bar = ("<orientation>vertical</orientation><showonepage>false</showonepage>"
           '<texturesliderbackground colordiffuse="30FFFFFF">colors/white.png</texturesliderbackground>'
           '<texturesliderbar colordiffuse="CB1Muted">colors/white.png</texturesliderbar>'
           '<texturesliderbarfocus colordiffuse="CB1Tool">colors/white.png</texturesliderbarfocus>'
           '<textureslidernib/><textureslidernibfocus/>')
    destination = 5100 if compact else 5000
    body += control("scrollbar", 1752, 582, 4, height-4, visible(test) + bar +
                    nav(cursor, cursor, 5000, destination) + tag("onback", destination), page)
    body += img("colors/white.png", 621, 582, 3, height-4, "CB1Tool", focus)
    previous, more = f"Container({cid}).HasPrevious", f"Container({cid}).HasNext"
    # Kodi resolves numeric navigation after executing PageUp/PageDown.
    # Snapshot all actions together so turning the last page keeps focus.
    links = (f'<onup condition="{previous}">PageUp({page})</onup>'
             f'<onup condition="!{previous} + Control.IsVisible(5000)">SetFocus(5000)</onup>'
             f'<onup condition="!{previous} + !Control.IsVisible(5000)">SetFocus(5001)</onup>'
             f'<ondown condition="{more}">PageDown({page})</ondown>'
             f'<ondown condition="!{more}">SetFocus({destination})</ondown>'
             f'<onclick condition="{more}">PageDown({page})</onclick>'
             f'<onclick condition="!{more}">SetFocus({destination})</onclick>'
             f'<onback>{destination}</onback>')
    return body + btn(cursor, "", 625, 580, 1126, height, "", links,
                      f"[{test}] + Integer.IsGreater(Container({cid}).NumPages,1)", focus="CB1Tool")


def lens(cid, w, compact=""):
    source = "Window(Home).Property(Abyss.DetailGlass)"
    idle = f"String.IsEmpty({source})"
    body = header_surface(0, 0, w, idle, tint=DETAIL_FALLBACK)
    normal = "!" + idle
    if compact:
        body += img(f"$INFO[{source},,.{cid}.short.png]", -15, -15, w+30, 80, test=f"{normal} + [{compact}]")
        normal += f" + ![{compact}]"
    return body + img(f"$INFO[{source},,.{cid}.png]", -15, -15, w+30, 80, test=normal)


def disc(cid, icon, x, y, size, action, links, extra="", compact=""):
    selected = {}
    if icon == "Heart":
        selected = dict(selected="String.IsEqual(Window.Property(Abyss.Star),yes)", selected_icon="HeartFilled")
    body = lens(cid, size, compact) + glass_control(cid, icon, 0, 0, size, action, links, extra=extra, **selected)
    return group(body, x=x, y=y, w=size, h=size)


def detail_tabs(defs):
    from cinema import tab_button
    for i,(name,_,_) in enumerate(TABS):
        page=f"Window(Home).Property(Abyss.Page{i})"
        on_page=f"String.IsEqual(Window(Home).Property(Abyss.DetailPage),{page})"
        visible_tab=f"String.Contains(Window(Home).Property(Abyss.NavReady),/{i}/) + {on_page}"
        active=f"String.IsEqual(Window(Home).Property(Abyss.DetailTab),{i})"
        title=tag("label",f"$VAR[AbyssTabText{i}]")
        style=('<align>center</align><aligny>center</aligny><font>abyss18</font>'
               '<textoffsetx>26</textoffsetx><enable>false</enable><texturefocus/>')
        normal=('<texturenofocus/><shadowcolor>7C000000</shadowcolor><disabledcolor>E0FFFFFF</disabledcolor>')
        selected=('<texturenofocus border="24,0,24,0" colordiffuse="FFF5F5F7">abyss/tab-active.png</texturenofocus>'
                  '<shadowcolor>00000000</shadowcolor><disabledcolor>FF121212</disabledcolor>')
        defs["FilmStamp"+name]=(tab_button(visible(visible_tab+" + "+active)+title+style+selected)
                                +tab_button(visible(visible_tab+" + !"+active)+title+style+normal))


def header():
    home = ["Dialog.Close(movieinformation)", "ActivateWindow(Home)"]
    fallback = "String.IsEmpty(Window(Home).Property(Abyss.DetailGlass))"
    body = img("$VAR[AbyssDetailRibbon]", 0, 0, 1920, 125, extra="<fadetime>68</fadetime>")
    # Project the real tab order and the actual measured page of the caller.
    # Do not clone interactive control IDs into the video info dialog.
    from cinema import ordered
    row=('<orientation>horizontal</orientation><align>center</align><itemgap>6</itemgap>'
         '<measurebuttons>true</measurebuttons>'+ordered("Tab","FilmStamp"))
    body+=control("grouplist",550,23,820,48,row)
    # The tab strip is shared visual chrome. Fading both copies as the
    # dialog closes briefly dims the selected pill. Only switch the tools.
    tools = header_clock(fallback)
    tools += header_button(170, "ArrowLeft", 46, "Action(Back)", nav(171, 171, 5000, 5000), fallback)
    tools += header_button(171, "House", 104, home, nav(170, 170, 5000, 5000), fallback)
    return body + group(fade(62, 0, 70, 77) + tools)


def lower():
    # List 50 doubles as Kodi's cast list. Only enable it for movie sets.
    ink = "$VAR[AbyssTabInk5102]"
    tab = tab_type(btn(5102, 342, 0, 0, 172, 47, "", nav(0, 0, 5122, 50), HAS_FILMS,
                       size=21, extra="<onclick>SetFocus(50)</onclick>", align="center", color=ink, focus=ink))
    tab += img("colors/white.png", 10, 46, 152, 2, "CB1Accent")
    body = group(group(tab, HAS_FILMS, 972, 0, 172, 58), SET, 100, 734, 1720, 60, 5100)
    cards = nav(50, 50, 5100, 0) + "<orientation>horizontal</orientation>" + motion(260)
    tile = first(art("ListItem", "thumb", "landscape", "season.poster", "tvshow.poster", "fanart") + ["ListItem.Icon"],
                 lambda t, c: img(t, 8, 8, 262, 147, aspect="scale", mask="tile", test=c))
    for focus in (False, True):
        kind = "focusedlayout" if focus else "itemlayout"
        item = tile
        if focus:
            item += img("episode-ring", 0, 0, 278, 163, "CB1Accent", "Control.HasFocus(50)")
        item += label("$INFO[ListItem.Label]", 8, 163, 262, 29, 18, "CB1Accent" if focus else "CB1Text",
                      extra="<scroll>true</scroll>" if focus else "")
        cards += f'<{kind} width="282" height="226">{item}</{kind}>'
    return body + control("panel", 632, 800, 1692, 226, visible(SET) + cards + tag("enable", SET), 50)


def details_actions():
    yield "SetProperty(Abyss.Kind,$INFO[ListItem.DBType],movieinformation)"
    yield "SetProperty(Abyss.Media,$INFO[ListItem.DBID],movieinformation)"
    for name in ("More", "Star", "Preview", "PreviewSeason", "OpenEpisodes"):
        yield f"ClearProperty(Abyss.{name},movieinformation)"
    yield "RunScript(skin.abyss,details)"


def variables():
    # Home shares its fanart with the dialog. A library page does not.
    # Use the neutral reflection while Kodi caches that artwork.
    ribbon = ('<variable name="AbyssDetailRibbon">'
              '<value condition="!String.IsEmpty(Window(Home).Property(Abyss.DetailGlass))">'
              '$INFO[Window(Home).Property(Abyss.DetailGlass)]</value>')
    for i in range((len(TABS)+2)//3):
        page = f"String.IsEqual(Window(Home).Property(Abyss.DetailPage),{i})"
        suffix = f",,.{i}.png" if i else ""
        for caller, key in ((HOME, "Glass"), ("true", "NavGlass")):
            ribbon += f'<value condition="{page} + {caller}">$INFO[Window(Home).Property(Abyss.{key}){suffix}]</value>'
    ribbon += "</variable>"
    tabs = '<variable name="AbyssTabInk5102"><value>CB1Accent</value></variable>'
    poster = ('<variable name="AbyssSeasonPoster">'
              f'<value condition="[{SHOW}] + !String.IsEmpty(Container(5106).ListItem.Art(poster))">'
              '$INFO[Container(5106).ListItem.Art(poster)]</value>'
              '<value condition="!String.IsEmpty(ListItem.Art(poster))">$INFO[ListItem.Art(poster)]</value>'
              '<value condition="!String.IsEmpty(ListItem.Art(tvshow.poster))">$INFO[ListItem.Art(tvshow.poster)]</value>'
              '<value>$INFO[ListItem.Icon]</value></variable>'
              '<variable name="AbyssShowTitle">'
              f'<value condition="{SEASON}">$INFO[ListItem.TVShowTitle]</value>'
              '<value>$INFO[ListItem.Title]</value></variable>')
    episode = "Container(5104).ListItem"
    director = "[CR][CR][B][COLOR CB1Tool]$LOCALIZE[31739][/COLOR][/B]    "
    cast = "[CR][B][COLOR CB1Tool]$LOCALIZE[31732][/COLOR][/B]    "
    text = ('<variable name="AbyssEpisodeCast">'
            f'<value condition="!String.IsEmpty({episode}.Cast)">$INFO[{episode}.Cast(comma)]</value>'
            f'<value condition="String.IsEqual(Window(Home).Property(Abyss.EpisodeCastId),{episode}.DBID) + '
            '!String.IsEmpty(Window(Home).Property(Abyss.EpisodeCast))">$INFO[Window(Home).Property(Abyss.EpisodeCast)]</value>'
            '<value>$INFO[ListItem.Cast(comma)]</value></variable>'
            '<variable name="AbyssDetailText">'
            '<value condition="String.IsEqual(ListItem.DBType,episode) | String.IsEqual(ListItem.DBType,movie)">'
            f'$VAR[VideoInfoPlotVar]$INFO[ListItem.Director(comma),{director}]$INFO[ListItem.Cast(comma),{cast}]</value>'
            f'<value condition="[{HAS_FILMS}] + !String.IsEmpty({FILM}.Plot)">$INFO[{FILM}.Plot]</value>'
            '<value>$VAR[VideoInfoPlotVar]</value></variable>')
    return (ribbon + tabs + poster + text + '<variable name="AbyssSeriesKey">'
            f'<value condition="{SEASON}">$INFO[ListItem.TvShowDBID]</value>'
            '<value>$INFO[ListItem.DBID]</value></variable>'
            '<variable name="AbyssSeasonKey">'
            # All seasons exposes a blank label, unlike Specials (season zero).
            f'<value condition="{SEASON} + String.IsEmpty(ListItem.Season)">-1</value>'
            f'<value condition="{SEASON}">$INFO[ListItem.Season]</value>'
            f'<value condition="{SHOW}">$INFO[Container(5106).ListItem.Season]</value>'
            '</variable>')
