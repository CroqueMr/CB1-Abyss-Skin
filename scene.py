# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared poster and title motion, expressed in Kodi's native coordinate space."""
from abyss.views import FORMATS
from cinema import (SCROLL_ZOOM, TABS, art, first, format_badges, logo_rect, rating_badge,
                    scroll_shelf, tile_art)
from layout import (LIST_POSTER, MUTED, btn, control, group, header_button, header_clock, img, label,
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
PICKED = f"[{SHOW}] + !String.IsEmpty(Window.Property(Abyss.Season))"
LIBRARY_SEASON = f"{SEASON} + Integer.IsGreater(ListItem.TvShowDBID,0)"
SEASONS_OPEN = f"[{SHOW}] + !String.IsEqual(Window.Property(Abyss.Tab),episodes)"
EPISODES_OPEN = f"[{SHOW} + String.IsEqual(Window.Property(Abyss.Tab),episodes)] | [{LIBRARY_SEASON}]"
PREVIEW = ("String.IsEqual(Window.Property(Abyss.Preview),episode) + Control.IsVisible(5104) + "
           "Integer.IsGreater(Container(5104).NumItems,0)")
SEASON_PREVIEW = f"[{SEASONS_OPEN}] + String.IsEqual(Window.Property(Abyss.Preview),season)"
COMPACT = f"[{SHOW}] | [{LIBRARY_SEASON}] | {SET}"
NO_BROWSE = f"[[{LIBRARY_SEASON}] | String.IsEqual(Window.Property(Abyss.Preview),season)] + ![{PREVIEW}]"
DEEP = "String.IsEqual(Window(Home).Property(Abyss.Expanded),1)"
TRAVEL = "!Skin.HasSetting(Abyss.Reduce)"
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
    shade = img("floor", 0, 0, 1920, 845, BLACK)
    shade += img("colors/white.png", 0, 844, 1920, 236, BLACK)
    shade += img("colors/white.png", 0, 0, 1920, 1080, "43010711")
    match = travel("zoom", SCROLL_ZOOM, 100, f"{HOME} + {DEEP}", center="0,1080")
    return group(fade(128, 0, 132, 33) + group(match + bg) + shade)


RAIL_X, RAIL_Y, INSET = 94, 800, 8


def rail_geometry(seasons):
    # width, height, pitch, visible slots
    return (102, 153, 158, 7) if seasons else (262, 147, 282, 6)


def lift(seasons):
    width, height, step, count = rail_geometry(seasons)
    # Season art lives inside the series jacket. Episode stills are in
    # window coordinates. Use the same inset and pitch as the list below.
    dx, dy = (X, Y) if seasons else (0, 0)
    end = f"{X-dx},{Y-dy},{W},{H if seasons else STILL}"
    slot = "Container(5106).Position" if seasons else "Container(5104).Position"
    animations = ""
    for index in range(count):
        match = f"String.IsEqual({slot},{index})"
        if seasons:
            saved = f"String.IsEqual(Window.Property(Abyss.SeasonSlot),{index})"
            match = f"[[Control.IsVisible(5106) + {match}] | [!Control.IsVisible(5106) + {saved}]]"
        condition = f"{TRAVEL} + {match}"
        start = f"{RAIL_X+INSET+step*index-dx},{RAIL_Y+INSET-dy},{width},{height}"
        animations += (f'<animation type="Visible" condition="{condition}">'
                       + effect("zoom", start, end, 185, ease="quadratic")
                       + effect("fade", 0, 100, 65) + "</animation>")
        animations += (f'<animation type="Hidden" condition="{condition}">'
                       + effect("zoom", end, start, 145, ease="quadratic")
                       + effect("fade", 100, 0, 95, 50) + "</animation>")
    return animations


def tile_face(height):
    # Reuse the shelf artwork (including title and badges) at the moving
    # cover's origin. Blend to the poster inside the same animated rectangle.
    # Otherwise landscape artwork jumps to a squashed portrait on frame one.
    overlays = ""
    for n, (w, h, _) in FORMATS.items():
        when = f"{HOME} + {TRAVEL} + String.IsEqual(Window(Home).Property(Abyss.Columns),{n})"
        scale = (f'<animation effect="zoom" end="{100*W/w:.4f},{100*height/h:.4f}" '
                 'center="0,0" time="0" condition="true">Conditional</animation>')
        dissolve = pair(effect("fade", 100, 0, 80, 27, "sine", direction="inout"),
                        effect("fade", 0, 100, 60, 105, "sine", direction="inout"))
        overlays += group(dissolve + scale + tile_art(n), when, w=w, h=h)
    return overlays


def jacket(wide):
    height = STILL if wide else H
    ratio = "still" if wide else "jacket"
    sources = (("thumb", "landscape", "tvshow.fanart", "fanart") if wide
               else ("season.poster", "poster", "tvshow.poster", "thumb", "tvshow.fanart", "fanart"))
    def photo(t, c):
        return img(t, 0, 0, W, height, test=c, aspect="scale", mask=ratio)
    cover = img(ratio, 0, 0, W, height, "FF192123", "!" + SET)
    cover += first(art("ListItem", *sources), photo,
                   lambda c: img("$INFO[ListItem.Icon]", (W-254)//2, (height-192)//2, 254, 192,
                                 test=f"!{SET} + {c}", aspect="keep"))
    if not wide:
        season = lift(seasons=True)
        season += img("$VAR[AbyssSeasonPoster]", 0, 0, W, H, aspect="scale", mask="jacket",
                      extra="<fadetime>100</fadetime>")
        cover += group(season, f"[{SEASON_PREVIEW}] | [{PICKED}] | [{PREVIEW}]", w=W, h=H)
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
        for slot in range(n):
            source = f"{check} + String.IsEqual(Window(Home).Property(Abyss.HomeSlot),{1+slot})"
            for y, row in positions:
                pos = f"{107+step*slot},{y},{w},{h}"
                transform += travel("zoom", pos, destination, f"{source} + {row}")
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
    source = "Container(5104).ListItem"
    keys = art(source, "thumb", "landscape")
    available = " | ".join(f"!String.IsEmpty({key})" for key in keys)
    show_still = f"[{PREVIEW}] + [{available}]"
    still = first(keys,
                  lambda t, c: img(t, 0, 0, W, STILL, aspect="scale", mask="still",
                                   test=c, extra="<fadetime>100</fadetime>"))
    change = lift(seasons=False)
    reveal = f'<animation effect="fade" time="105" condition="{TRAVEL}">VisibleChange</animation>'
    # Kodi's set container is also used for cast. Never take art from an actor.
    film_fallback = f"[{HAS_FILMS}] + String.IsEmpty(ListItem.Art(poster))"
    film = img(f"$INFO[{FILM}.Art(poster)]", 0, 0, W, H, aspect="scale", mask="jacket",
               extra="<fadetime>100</fadetime>")
    film += group(first(art(FILM, "landscape", "thumb", "fanart"),
                        lambda t, c: img(t, 0, 0, W, STILL, test=c, aspect="scale", mask="still")),
                  f"String.IsEmpty({FILM}.Art(poster))", w=W, h=STILL)
    return (group(reveal + jacket(False) + jacket(True), f"![{show_still}] + ![{film_fallback}]")
            + group(film, film_fallback, X, Y, W, H)
            + group(change + still, show_still, X, Y, W, STILL))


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
    return group(offset + group(animation + logo, x=453, y=193, w=474, h=114))


def facts(item, description):
    row = label(description, 0, 0, "auto", 46, 21)
    row += rating_badge(item) + format_badges(item)
    return control("grouplist", 640, 370, 1152, 46,
                   "<orientation>horizontal</orientation><itemgap>12</itemgap>" + row)


def summary():
    typical = f"!{EPISODE} + !{SEASON} + ![{PICKED}] + ![{SEASON_PREVIEW}]"
    regular = ("$INFO[ListItem.Year]$INFO[ListItem.Duration,    ·    ]"
               "$INFO[ListItem.MPAA,    ]")
    data = group(facts("ListItem", regular), typical)
    data += group(facts("ListItem", "[B]$INFO[ListItem.Title][/B]$INFO[ListItem.Duration,     ]"), SEASON)
    data += group(facts("ListItem", "[B]S$INFO[ListItem.Season]  E$INFO[ListItem.Episode][/B]"
                        "$INFO[ListItem.Duration,     ]"), EPISODE)
    data += label("[B]$INFO[Window.Property(Abyss.SeasonName)][/B]", 640, 365, 980, 56, 30, test=PICKED)
    data += label("[B]$INFO[Container(5106).ListItem.Label][/B]", 640, 365, 980, 56, 30, test=SEASON_PREVIEW)
    text = label("[B]$INFO[ListItem.Title][/B]", 640, 532, 1104, 45, 27, test=EPISODE)
    text += label("$INFO[ListItem.Genre]", 640, 533, 1104, 40, 21, MUTED, test="!" + EPISODE)
    data += text
    source = "Container(5104).ListItem"
    preview = label(f"[B]$INFO[{source}.Label][/B]$INFO[{source}.Duration,      ]", 640, 532, 1090, 45, 25)
    preview += facts(source, f"[B]S$INFO[{source}.Season]  E$INFO[{source}.Episode][/B]"
                     f"$INFO[{source}.Year,    ]")
    film = facts(FILM, f"$INFO[{FILM}.Year]$INFO[{FILM}.Duration,    ·    ]")
    film += label(f"[B]$INFO[{FILM}.Label][/B]", 640, 532, 1090, 45, 25)
    return (group(data, f"![{PREVIEW}] + ![{HAS_FILMS}]")
            + group(preview, PREVIEW) + group(film, HAS_FILMS))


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


def lens(cid,w):
    idle="String.IsEmpty(Window(Home).Property(Abyss.DetailGlass))"
    varsym=f"$INFO[Window(Home).Property(Abyss.DetailGlass),,.{cid}.png]"
    body=img("tab-active",0,0,w,48,"660F1821",idle,border="24,0,24,0")
    body+=img("header-icon" if w==48 else "header-clock",-15,-15,w+30,80,test=idle,border="39,0,39,0")
    body+=img(varsym,-15,-15,w+30,80,test="!"+idle)
    return body


def disc(cid, icon, x, y, size, action, links, extra=""):
    focused = f"Control.HasFocus({cid})"
    body = group(lens(cid,size), "!"+focused, x,y,size,size)
    body += img("round", x, y, size, size, PAPER, focused)
    return body + btn(cid, "", x, y, size, size, action, links, icon=icon, extra=extra,
                      color="CCE6E6EB", focus=BUTTON_INK)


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


def rail(cid, url, condition, parent, seasons=False):
    links = nav(cid, cid, parent, 0)
    if seasons:
        # Keep the season cursor alive while its episodes are displayed.
        links += ('<onfocus>SetProperty(Abyss.Preview,season)</onfocus>'
                  '<onclick>SetProperty(Abyss.SeasonSlot,$INFO[Container(5106).Position])</onclick>'
                  '<onclick>SetProperty(Abyss.SeasonArt,$ESCINFO[Container(5106).ListItem.Art(poster)])</onclick>'
                  '<onclick>SetProperty(Abyss.SeasonName,$ESCINFO[Container(5106).ListItem.Label])</onclick>'
                  '<onclick>SetProperty(Abyss.Season,$INFO[Container(5106).ListItem.Season])</onclick>'
                  '<onclick>SetProperty(Abyss.Tab,episodes)</onclick>'
                  '<onclick>SetProperty(Abyss.OpenEpisodes,1)</onclick>'
                  '<onclick>SetFocus(5101)</onclick>')
    if cid == 5104:
        links += '<onfocus>SetProperty(Abyss.Preview,episode)</onfocus>'
        links += f'<onback condition="{PICKED}">5107</onback>'
    cards = links + "<orientation>horizontal</orientation>" + motion(260)
    w, h, step, count = rail_geometry(seasons)
    sources = ("poster", "tvshow.poster", "thumb") if seasons else (
        "thumb", "landscape", "season.poster", "tvshow.poster", "fanart")
    # Keep the entire focus stroke inside the item, including at the list edges.
    width = step * count
    inset = INSET
    art_tile = img("poster", inset, inset, w, h, "FF172226") if seasons else ""
    art_tile += first(art("ListItem", *sources) + ["ListItem.Icon"],
                      lambda t, c: img(t, inset, inset, w, h, aspect="scale",
                                       mask="poster" if seasons else "tile", test=c))
    for focus in (False, True):
        kind = "focusedlayout" if focus else "itemlayout"
        item = art_tile
        if focus:
            item += img("season-ring" if seasons else "episode-ring", 0, 0, w + 2*inset, h + 2*inset,
                        "CB1Accent", f"Control.HasFocus({cid})")
        item += label("$INFO[ListItem.Label]", inset, h+16, step-20, 29, 20 if seasons else 18,
                      "CB1Accent" if focus else "CB1Text", extra="<scroll>true</scroll>" if focus else "")
        if seasons:
            item += label("$INFO[ListItem.Property(TotalEpisodes),, $LOCALIZE[20360]]",
                          inset, h+45, step-20, 25, 16, "CB1Muted")
        cards += f'<{kind} width="{step}" height="226">{item}</{kind}>'
    # Kodi reserves list 50 for credits. Keep its data and page movement, but
    # only pass clicks to Kodi for sets, whose items are actual films.
    if cid == 50:
        cards += "<enable>String.IsEqual(ListItem.DBType,set)</enable>"
        return control("panel", 632, 800, width, 226, visible(condition) + cards, cid)
    sort = "" if seasons else ' sortby="episode" sortorder="ascending"'
    cards += f'<content target="videos" browse="never" limit="0"{sort}>{url}</content>'
    cards += f'<animation effect="fade" time="100" condition="{TRAVEL}">VisibleChange</animation>'
    return control("list", RAIL_X, RAIL_Y, width, 226, visible(condition) + cards, cid)


def lower():
    episodes = f"[{SHOW}] | [{LIBRARY_SEASON}]"
    tabs = ""
    for cid, title, test, opened, target, other, x in (
            (5107, 31740, SHOW, SEASONS_OPEN, 5106, 5101, 0),
            (5101, 20360, episodes, EPISODES_OPEN, 5104, 5107, 192),
            (5102, 342, HAS_FILMS, SET, 50, 0, 1144-172)):
        # Moving the cursor only changes the highlight. Down always returns
        # to the open rail. Only OK can switch it or clear the episode.
        go = f'<onclick condition="[{opened}]">SetFocus({target})</onclick>'
        links = nav(other, other, 5122, 0)
        if other:
            alternate = 5104 if target == 5106 else 5106
            pending = "OpenSeasons" if target == 5106 else "OpenEpisodes"
            links += f'<onunfocus>ClearProperty(Abyss.{pending})</onunfocus>'
            links += (f'<ondown condition="[{opened}]">{target}</ondown>'
                      f'<ondown condition="![{opened}]">{alternate}</ondown>')
            actions = (("SetProperty(Abyss.Tab,seasons)", "ClearProperty(Abyss.Season)",
                        "SetProperty(Abyss.Preview,season)", "SetProperty(Abyss.OpenSeasons,1)")
                       if target == 5106 else
                       ("SetProperty(Abyss.Tab,episodes)", "SetProperty(Abyss.OpenEpisodes,1)"))
            go += "".join(f'<onclick condition="![{opened}]">{action}</onclick>' for action in actions)
        else:
            links += "<ondown>50</ondown>"
        if cid == 5101:
            links += f'<onback condition="{PICKED}">5107</onback>'
        ink = f"$VAR[AbyssTabInk{cid}]"
        tab = tab_type(btn(cid, title, 0, 0, 172, 47, "", links, test,
                  size=21, extra=go, align="center", color=ink, focus=ink))
        tab += img("colors/white.png", 10, 46, 152, 2, "CB1Accent", opened)
        tab += img("colors/white.png", 10, 46, 152, 2, "CB1Track", f"Control.HasFocus({cid}) + ![{opened}]")
        if cid == 5101:
            tab += f'<animation effect="slide" end="-192,0" time="0" condition="{SEASON}">Conditional</animation>'
        tabs += group(tab, test, x, 0, 172, 58)
    body = group(tabs, x=100, y=734, w=1720, h=60, cid=5100)
    body += rail(50, None, SET, 5100)
    body += rail(5106, "videodb://tvshows/titles/$INFO[ListItem.DBID]/", SEASONS_OPEN, 5107, True)
    body += rail(5104, "videodb://tvshows/titles/$VAR[AbyssSeriesKey]/$VAR[AbyssSeasonKey]/",
                 EPISODES_OPEN, 5101)
    return body


def details_actions():
    yield "SetProperty(Abyss.Kind,$INFO[ListItem.DBType],movieinformation)"
    yield "SetProperty(Abyss.Media,$INFO[ListItem.DBID],movieinformation)"
    for name in ("More", "Tab", "Star", "Season", "SeasonName", "SeasonArt", "SeasonSlot", "Preview",
                 "OpenEpisodes", "OpenSeasons"):
        yield f"ClearProperty(Abyss.{name},movieinformation)"
    yield "RunScript(skin.abyss,details)"


def variables():
    # Keep the caller's glass in place until the detail blur is ready.
    ribbon = ('<variable name="AbyssDetailRibbon">'
              '<value condition="!String.IsEmpty(Window(Home).Property(Abyss.DetailGlass))">'
              '$INFO[Window(Home).Property(Abyss.DetailGlass)]</value>')
    for i in range((len(TABS)+2)//3):
        page = f"String.IsEqual(Window(Home).Property(Abyss.DetailPage),{i})"
        suffix = f",,.{i}.png" if i else ""
        for caller, key in ((HOME, "Glass"), ("Window.IsVisible(1126)", "ShowsGlass"), ("true", "LibraryGlass")):
            ribbon += f'<value condition="{page} + {caller}">$INFO[Window(Home).Property(Abyss.{key}){suffix}]</value>'
    ribbon += "</variable>"
    tabs = "".join(f'<variable name="AbyssTabInk{cid}"><value condition="{test}">CB1Accent</value>'
                   f'<value condition="Control.HasFocus({cid})">CB1Text</value><value>CB1Muted</value></variable>'
                   for cid, test in ((5107, SEASONS_OPEN), (5101, EPISODES_OPEN), (5102, "true")))
    poster = ('<variable name="AbyssSeasonPoster">'
              f'<value condition="{SEASON_PREVIEW}">$INFO[Container(5106).ListItem.Art(poster)]</value>'
              f'<value condition="[{PICKED}] + !String.IsEmpty(Window.Property(Abyss.SeasonArt))">'
              '$INFO[Window.Property(Abyss.SeasonArt)]</value>'
              f'<value condition="{PREVIEW}">$INFO[Container(5104).ListItem.Art(season.poster)]</value>'
              '</variable>')
    episode = "Container(5104).ListItem"
    director = "[CR][CR][B][COLOR CB1Tool]$LOCALIZE[31739][/COLOR][/B]    "
    cast = "[CR][B][COLOR CB1Tool]$LOCALIZE[31732][/COLOR][/B]    "
    text = ('<variable name="AbyssEpisodeCast">'
            f'<value condition="!String.IsEmpty({episode}.Cast)">$INFO[{episode}.Cast(comma)]</value>'
            f'<value condition="String.IsEqual(Window(Home).Property(Abyss.EpisodeCastId),{episode}.DBID) + '
            '!String.IsEmpty(Window(Home).Property(Abyss.EpisodeCast))">$INFO[Window(Home).Property(Abyss.EpisodeCast)]</value>'
            '<value>$INFO[ListItem.Cast(comma)]</value></variable>'
            '<variable name="AbyssDetailText">'
            f'<value condition="{PREVIEW}">$INFO[{episode}.Plot]$VAR[AbyssEpisodeCast,{cast}]</value>'
            '<value condition="String.IsEqual(ListItem.DBType,episode) | String.IsEqual(ListItem.DBType,movie)">'
            f'$VAR[VideoInfoPlotVar]$INFO[ListItem.Director(comma),{director}]$INFO[ListItem.Cast(comma),{cast}]</value>'
            f'<value condition="[{HAS_FILMS}] + !String.IsEmpty({FILM}.Plot)">$INFO[{FILM}.Plot]</value>'
            '<value>$VAR[VideoInfoPlotVar]</value></variable>')
    return (ribbon + tabs + poster + text + '<variable name="AbyssSeriesKey">'
            f'<value condition="{SEASON}">$INFO[ListItem.TvShowDBID]</value>'
            '<value>$INFO[ListItem.DBID]</value></variable>'
            '<variable name="AbyssSeasonKey">'
            f'<value condition="{SEASON}">$INFO[ListItem.Season]</value>'
            f'<value condition="{PICKED}">$INFO[Window.Property(Abyss.Season)]</value>'
            '<value>-1</value></variable>')
