# SPDX-License-Identifier: GPL-2.0-or-later
"""Movie / episode information, using Kodi's own cast container."""

from layout import WHITE, MUTED, control, label, img, tag, btn, divider, group, nav
from cinema import format_badges, rating_badge
from scene import lens, PAPER, BUTTON_INK, MOVIE, EPISODE, fade
from abyss.header_metrics import FILM_TOOLS

FEATURE = f"[[{MOVIE} | {EPISODE}] + Integer.IsGreater(ListItem.DBID,0)]"
RESUME = "String.IsEqual(Window.Property(Ink.resume),yes)"


def chips():
    out = ""
    for cid, icon, text, action, left, right in (
        (5200, "Play", 31856, "resume", 5252, 5201),
        (5201, "RotateCcw", 31857, "start", 5200, 5251),
        (5251, "Heart", None, "favourite", 5201, 5252),
        (5252, "Ellipsis", None, None, 5251, 5200),
    ):
        x, y, w = FILM_TOOLS[cid]
        focus = f"Control.HasFocus({cid})"
        body = lens(cid, w)
        body += img("tab-active", 0, 0, w, 48, PAPER, focus, border="24,0,24,0")
        for cond, ink in ((focus, BUTTON_INK), ("!" + focus, WHITE)):
            body += img(icon, 22 if text else 12, 12, 24, 24, ink, cond)
            if text:
                body += label(
                    f"[B]$LOCALIZE[{text}][/B]",
                    50,
                    0,
                    w - 67,
                    48,
                    20,
                    ink,
                    "center",
                    cond + (" + " + RESUME if cid == 5200 else ""),
                )
                if cid == 5200:
                    body += label(
                        "[B]$LOCALIZE[208][/B]", 50, 0, w - 67, 48, 20, ink, "center", cond + " + !" + RESUME
                    )
        if cid == 5251:
            body += img("Check", 31, -1, 20, 20, PAPER, "String.IsEqual(Window.Property(Abyss.Star),yes)")
        run = (
            ["SetProperty(Abyss.More,1)", "SetFocus(5010)"]
            if action is None
            else "RunScript(skin.abyss," + action + ")"
        )
        links = nav(left, right, 170, 5210 if cid in (5200, 5201) else 5211)
        if cid == 5252:
            links += "<onfocus>ClearProperty(Abyss.More)</onfocus>"
        body += btn(cid, "", 0, 0, w, 48, run, links, focus=BUTTON_INK)
        if cid in (5251, 5252):
            body += (
                f'<animation effect="slide" end="-212,0" time="1" condition="!{RESUME}">Conditional</animation>'
            )
        out += group(body, RESUME if cid == 5201 else "", x, y, w, 48)
    return out


def summary():
    body = ""
    line = label(
        "$INFO[ListItem.Year]$INFO[ListItem.Duration,    ]$INFO[ListItem.Genre,    ]", 0, 0, "auto", 46, 21
    )
    line += rating_badge("ListItem") + format_badges("ListItem")
    body += control(
        "grouplist", 453, 316, 1324, 46, "<orientation>horizontal</orientation><itemgap>12</itemgap>" + line
    )
    body += control(
        "textbox",
        453,
        381,
        1070,
        141,
        tag("label", "$VAR[VideoInfoPlotVar]") + "<font>abyss24</font><textcolor>FFF0F1F4</textcolor>",
        5221,
    )
    body += btn(
        5220,
        "",
        444,
        368,
        1092,
        163,
        "RunScript(skin.abyss,plot)",
        nav(170, 170, 170, 5200),
        "Integer.IsGreater(Container(5221).NumPages,1)",
    )
    # Keep the incoming title clear of metadata until it reaches its slot.
    body = chips() + group(fade(95, 135, 34) + body)
    for i, (name, field) in enumerate(
        ((31858, "audio"), (31739, "director"), (31859, "subtitle"), (31860, "source"))
    ):
        cid = 5210 + i
        x, y = 100 + (i % 2) * 878, 674 + (i // 2) * 69
        value = (
            "$INFO[ListItem.Director(comma)]"
            if field == "director"
            else "$INFO[Window.Property(Ink." + field + ")]"
        )
        selected = f"Control.HasFocus({cid})"
        body += img("tab-active", x, y, 818, 56, PAPER, selected, border="24,0,24,0")
        for test, ink in ((selected, BUTTON_INK), ("!" + selected, WHITE)):
            body += label(f"[B]$LOCALIZE[{name}][/B]", x + 25, y, 252, 56, 22, ink, test=test)
            body += label(value, x + 267, y, 492, 56, 20, ink, "right", test)
            body += img("ChevronRight", x + 772, y + 17, 21, 21, ink, test)
        body += divider(x + 12, y + 62, 794)
        other = cid + (1 if not i % 2 else -1)
        links = nav(other, other, 5200 if i < 2 else cid - 2, cid + 2 if i < 2 else 5260)
        body += btn(cid, "", x, y, 818, 56, "RunScript(skin.abyss," + field + ")", links, focus=BUTTON_INK)
    return body.replace(
        "<onup>170</onup><ondown>521",
        '<onup condition="Control.IsVisible(5220)">5220</onup><onup>170</onup><ondown>521',
    )


def cast():
    body = label("[B]$LOCALIZE[31732][/B]", 100, 839, 1300, 52, 27)
    for i in range(5):
        key = "Window.Property(Ink.cast" + str(i)
        tile = img("round", 0, 6, 98, 98, "CB1Active") + img("Users", 32, 38, 34, 34, MUTED)
        tile += img("$INFO[" + key + "thumbnail)]", 0, 6, 98, 98, aspect="scale", mask="round").replace(
            'align="left"', 'align="center"'
        )
        tile += label("[B]$INFO[" + key + "name)][/B]", 115, 17, 224, 39, 18, extra="<scroll>true</scroll>")
        tile += label("$INFO[" + key + "role)]", 115, 54, 222, 33, 17, MUTED)
        body += group(tile, "!String.IsEmpty(" + key + "name))", 100 + 342 * i, 900, 340, 122)
    body += btn(
        5260,
        "",
        87,
        894,
        1730,
        124,
        "RunScript(skin.abyss,cast,$INFO[ListItem.DBID])",
        nav(0, 0, 5212, 0),
        MOVIE,
    )
    return group(body, FEATURE + " + !String.IsEmpty(Window.Property(Ink.cast0name))")
