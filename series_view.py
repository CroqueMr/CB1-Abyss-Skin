# SPDX-License-Identifier: GPL-2.0-or-later
"""Single-page TV details using Kodi's season and episode directory providers."""
from abyss.header_metrics import SERIES_ACTIONS
from cinema import art, first, format_badges
from layout import MUTED, btn, control, group, img, label, motion, nav, tag, visible
from scene import BUTTON_INK, LIBRARY_SEASON, PAPER, PREVIEW, SHOW, TRAVEL, disc, lens

ITEM = "Container(5104).ListItem"
AVAILABLE = (f"String.IsEqual({ITEM}.DBType,episode) + Integer.IsGreater({ITEM}.DBID,0) + "
             "!Container(5104).IsUpdating + "
             f"[[{LIBRARY_SEASON}] | String.IsEqual(Container(5106).ListItem.Season,{ITEM}.Season)]")
DOWN = (f'<ondown condition="{SHOW}">5106</ondown>'
        f'<ondown condition="{LIBRARY_SEASON}">5104</ondown>')
NUMBER = f"S$INFO[{ITEM}.Season] E$INFO[{ITEM}.Episode]"


def description():
    show = "$INFO[ListItem.Year]$INFO[ListItem.Genre,  ·  ]"
    episode = NUMBER + f"$INFO[{ITEM}.Duration,  ·  ]"
    meta = label(show, 0, 0, "auto", 46, 21, test=f"![{PREVIEW}]")
    meta += label(episode, 0, 0, "auto", 46, 21, test=PREVIEW)
    meta += format_badges(ITEM)
    out = control("grouplist", 454, 276, 1050, 46,
                  "<orientation>horizontal</orientation><itemgap>12</itemgap>" + meta)
    copy = label(f"[B]$INFO[{ITEM}.Title][/B]", 454, 324, 807, 50, 32)
    copy += control("textbox", 454, 378, 795, 94, tag("label", f"$INFO[{ITEM}.Plot]") +
                    '<font>abyss23</font><textcolor>FFE2E9F0</textcolor>')
    copy += label("[B]$LOCALIZE[31732][/B]   [COLOR FFC5D1DF]$VAR[AbyssEpisodeCast][/COLOR]",
                  454, 481, 807, 38, 20, test=f"!String.IsEmpty({ITEM}.Cast) | !String.IsEmpty(ListItem.Cast) | "
                  f"[String.IsEqual(Window(Home).Property(Abyss.EpisodeCastId),{ITEM}.DBID) + "
                  "!String.IsEmpty(Window(Home).Property(Abyss.EpisodeCast))]")
    appear = (f'<animation type="Visible" condition="{TRAVEL}">'
              '<effect type="slide" start="0,6" end="0,0" time="110" tween="quadratic" easing="out"/>'
              '<effect type="fade" start="0" end="100" time="90"/></animation>')
    out += group(appear + copy, PREVIEW)
    out += control("textbox", 454, 339, 778, 188, visible(f"![{PREVIEW}]") + tag("label", "$VAR[VideoInfoPlotVar]")
                   + '<font>abyss25</font><textcolor>FFE2E9F0</textcolor>')
    return out


def actions():
    x, y, width = SERIES_ACTIONS[5300]
    focus = "Control.HasFocus(5300)"
    play = lens(5300, width) + img("tab-active", 0, 0, width, 48, PAPER, focus, border="24,0,24,0")
    for test, color in ((focus, BUTTON_INK), ("!" + focus, PAPER)):
        play += img("Play", 20, 12, 24, 24, color, test)
        play += label("[B]$VAR[AbyssContinueEpisode][/B]", 49, 0, width-65, 48, 21, color, "center", test,
                      extra="<scroll>true</scroll>" if test == focus else "")
    run = (f'<onclick condition="{AVAILABLE}">RunScript(skin.abyss,seriesplay,$INFO[{ITEM}.DBID])</onclick>'
           '<onclick condition="!Container(5104).IsUpdating + !Integer.IsGreater(Container(5104).NumItems,0)">'
           'SendClick(8)</onclick>')
    play += btn(5300, "", 0, 0, width, 48, "", nav(5302, 5301, 170, 0) + DOWN, extra=run, focus=BUTTON_INK)
    line = group(play, x=x, y=y, w=width, h=48)
    x, y, w = SERIES_ACTIONS[5301]
    line += disc(5301, "Heart", x, y, w, "RunScript(skin.abyss,favourite)", nav(5300, 5302, 170, 0) + DOWN)
    line += img("Check", x+32, y-2, 20, 20, PAPER, "String.IsEqual(Window.Property(Abyss.Star),yes)")
    line += disc(5302, "Ellipsis", *SERIES_ACTIONS[5302], ["SetProperty(Abyss.More,1)", "SetFocus(5010,0,absolute)"],
                 nav(5301, 5300, 170, 0) + DOWN, extra="<onfocus>ClearProperty(Abyss.More)</onfocus>")
    return line


def seasons():
    # Keep both providers mounted. Only the episode directory changes when
    # stepping through seasons. OK waits until the selected season is ready.
    links = ('<onup>5300</onup><onback>5300</onback>'
             '<onunfocus>ClearProperty(Abyss.OpenEpisodes)</onunfocus>')
    for key in ("onclick", "ondown"):
        links += (f'<{key} condition="{AVAILABLE}">SetFocus(5104)</{key}>'
                  f'<{key} condition="![{AVAILABLE}]">SetProperty(Abyss.OpenEpisodes,1)</{key}>')
    body = links + "<orientation>horizontal</orientation>" + motion(260)
    focused = "Control.HasFocus(5106)"
    for active, kind in ((False, "itemlayout"), (True, "focusedlayout")):
        title = "[B]$INFO[ListItem.Label][/B]"
        tab = label(title, 0, 0, 158, 53, 22, MUTED, "center")
        if active:
            tab = img("tab-active", 2, 2, 154, 48, PAPER, focused, border="24,0,24,0")
            tab += label(title, 0, 0, 158, 53, 22, BUTTON_INK, "center", focused)
            tab += label(title, 0, 0, 158, 53, 22, PAPER, "center", "!" + focused)
            tab += img("colors/white.png", 9, 70, 140, 3, PAPER)
        body += f'<{kind} width="162" height="74">{tab}</{kind}>'
    body += '<content target="videos" browse="never" limit="0">videodb://tvshows/titles/$INFO[ListItem.DBID]/</content>'
    out = img("colors/white.png", 100, 762, 1720, 1, "35B4C4D8")
    out += control("list", 100, 690, 1458, 74, visible(SHOW) + body, 5106)
    out += label("[B]$INFO[ListItem.Label][/B]", 100, 690, 970, 53, 22, test=LIBRARY_SEASON)
    out += label("$INFO[Container(5104).NumItems] $LOCALIZE[20360]", 1505, 690, 315, 53, 20,
                 MUTED, "right", f"![{PREVIEW}]")
    out += label("$LOCALIZE[20359] $INFO[Container(5104).CurrentItem] / $INFO[Container(5104).NumItems]",
                 1505, 690, 315, 53, 20, MUTED, "right", PREVIEW)
    return out


def episodes():
    links = (f'<onup condition="{SHOW}">5106</onup><onback condition="{SHOW}">5106</onback>'
             f'<onup condition="{LIBRARY_SEASON}">5300</onup><onback condition="{LIBRARY_SEASON}">5300</onback>'
             f'<onclick>RunScript(skin.abyss,seriesplay,$INFO[{ITEM}.DBID])</onclick>'
             f'<onfocus>SetProperty(Abyss.PreviewSeason,$INFO[{ITEM}.Season])</onfocus>'
             '<onfocus>SetProperty(Abyss.Preview,episode)</onfocus>')
    body = links + "<orientation>horizontal</orientation>" + motion(260)
    tile = img("tile", 8, 8, 270, 152, "FF172226")
    tile += first(art("ListItem", "thumb", "landscape", "tvshow.fanart", "fanart") + ["ListItem.Icon"],
                  lambda t, c: img(t, 8, 8, 270, 152, aspect="scale", mask="tile", test=c))
    watched = "Integer.IsGreater(ListItem.PlayCount,0)"
    tile += img("round", 240, 16, 29, 29, "ED0B1421", watched)
    tile += img("Check", 246, 22, 17, 17, PAPER, watched)
    tile += control("progress", 23, 144, 240, 4,
                    '<visible>ListItem.IsResumable</visible><info>ListItem.PercentPlayed</info>'
                    '<texturebg colordiffuse="65FFFFFF">colors/white.png</texturebg>'
                    '<lefttexture/><righttexture/><overlaytexture/><midtexture>colors/white.png</midtexture>')
    for focus, kind in ((False, "itemlayout"), (True, "focusedlayout")):
        card = tile + label("[B]$INFO[ListItem.Episode,,. ]$INFO[ListItem.Title][/B]", 8, 172, 270, 34, 20)
        card += label("$INFO[ListItem.Duration]", 8, 207, 264, 29, 18, MUTED)
        if focus:
            card += img("episode-ring", 0, 0, 286, 168, PAPER, "Control.HasFocus(5104)",
                        extra=f'<animation effect="fade" start="55" end="100" time="84" condition="{TRAVEL}">Focus</animation>')
        body += f'<{kind} width="290" height="242">{card}</{kind}>'
    # No limit: six visible cards share one native, horizontally scrolling list.
    body += ('<content target="videos" browse="never" limit="0" sortby="episode" sortorder="ascending">'
             'videodb://tvshows/titles/$VAR[AbyssSeriesKey]/$VAR[AbyssSeasonKey]/</content>')
    ready = f"[{LIBRARY_SEASON}] | [[{SHOW}] + !String.IsEmpty(Container(5106).ListItem.Season)]"
    return control("list", 92, 788, 1740, 242, visible(ready) + body, 5104)


def variables():
    return ('<variable name="AbyssContinueEpisode">'
            f'<value condition="{ITEM}.IsResumable">$LOCALIZE[31856] {NUMBER}</value>'
            f'<value condition="Integer.IsGreater({ITEM}.DBID,0)">$LOCALIZE[208] {NUMBER}</value>'
            '<value>$LOCALIZE[208]</value></variable>')
