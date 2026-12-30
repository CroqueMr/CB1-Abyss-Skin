# SPDX-License-Identifier: GPL-2.0-or-later
"""Read forecasts through Kodi so the provider, units and locations stay global."""
import xml.etree.ElementTree as ET

from broadcast import DIM, WEATHER_SETTINGS, state, state_buttons, title, toolbar, transition
import cinema
import library
import scene
from layout import WHITE, control, divider, group, img, label, nav, window

CURRENT = "!String.IsEmpty(Weather.Data(Current.Condition))"
LOCATION = "!String.IsEmpty(Weather.Data(Current.Location))"
MODE = "Window.Property(Abyss.Forecast)"
MAPS = "!String.IsEmpty(Weather.Data(Map.1.Area))"


def data(key):
    return f"$INFO[Weather.Data({key})]"


def icon(name, x, y, size):
    return img("$VAR[WeatherOutlookIconPrefixVar]" + name + "$VAR[WeatherOutlookIconPostfixVar]",
               x, y, size, size, aspect="keep")


def week():
    out = label("[B]" + data("Current.Location") + "[/B]", 99, 245, 733, 64, 34, WHITE, "center")
    out += icon(data("Current.FanartCode"), 244, 323, 190)
    out += control("label", 464, 323, 368, 190, "<font>WeatherTemp</font><aligny>center</aligny>"
                   f"<label>{data('Current.Temperature')}</label><textcolor>CB1Text</textcolor>")
    out += label(data("Current.Condition"), 99, 513, 733, 55, 30, WHITE, "center")
    out += label("$LOCALIZE[402]  " + data("Current.FeelsLike"), 99, 574, 733, 44, 21, DIM, "center")
    stats = ((383, "Current.Wind"), (406, "Current.Humidity"), (1376, "Current.Pressure"),
             (31795, "Current.Visibility"), (33027, "Today.Sunrise"), (33028, "Today.Sunset"))
    for i, (name, field) in enumerate(stats):
        x, y = 913 + i%2*475, 266+i//2*124
        cell = label(name, x, y, 415, 35, 20, DIM)
        cell += label("[B]" + data(field) + "[/B]", x, y+37, 415, 51, 26)
        cell += label("—", x, y+37, 415, 51, 26, DIM, test=f"String.IsEmpty(Weather.Data({field}))")
        out += cell
    out += divider(99, 658, 1722)
    out += label("[B]$LOCALIZE[31019][/B]", 99, 681, 815, 51, 24)
    out += label("$INFO[Weather.LastUpdated]", 950, 681, 869, 51, 19, DIM, "right")
    for day in range(7):
        x = 99 + day * 246
        key = f"Day{day}."
        tile = label(data(key+"Title"), x, 754, 246, 40, 23, WHITE, "center")
        tile += icon(data(key+"FanartCode"), x+70, 807, 106)
        tile += label(data(key+"HighTemp")+"    "+data(key+"LowTemp"), x, 934, 246, 47, 21, WHITE, "center")
        out += group(tile, f"!String.IsEmpty(Weather.Data({key}Title))")
    return out


def table(mode, cid):
    # Basic providers publish Day0..6 through Kodi. Extended fields are optional.
    hourly = mode == "hours"
    body = nav(cid, cid, 8371 if hourly else 8372, cid) + '<onback>8370</onback>'
    body += '<scrolltime tween="cubic" easing="out">197</scrolltime>'
    for focus, layout in enumerate(("itemlayout", "focusedlayout")):
        ink = scene.BUTTON_INK if focus else WHITE
        row = img("corner", 0, 3, 1722, 91, scene.PAPER, border=13) if focus else divider(15, 97, 1692)
        row += icon("$INFO[ListItem.Property(code)]", 265, 13, 72)
        for field, x, w in (("Label", 33, 224), ("Label2", 389, 522), ("Property(temp)", 941, 293),
                            ("Property(wet)", 1248, 177), ("Property(wind)", 1460, 238)):
            row += label(f"$INFO[ListItem.{field}]", x, 0, w, 98, 23, ink)
            if field in ("Property(wet)", "Property(wind)"):
                row += label("—", x, 0, w, 98, 23, ink, test=f"String.IsEmpty(ListItem.{field})")
        body += f'<{layout} width="1722" height="98">{row}</{layout}>'
    entries = ""
    for i in range(1, 49 if hourly else 8):
        key = f"Hourly.{i}." if hourly else f"Day{i-1}."
        extra = key if hourly else f"Daily.{i}."
        time = key + ("Time" if hourly else "Title")
        temp = data(key+"Temperature") if hourly else data(key+"HighTemp")+"    "+data(key+"LowTemp")
        entries += (f'<item id="{i}"><visible>!String.IsEmpty(Weather.Data({time}))</visible>'
                    f'<label>{data(time)}</label><label2>{data(key+"Outlook")}</label2>'
                    f'<property name="code">{data(key+"FanartCode")}</property>'
                    f'<property name="temp">{temp}</property>'
                    f'<property name="wet">{data(extra+"Precipitation")}</property>'
                    f'<property name="wind">{data(extra+"WindSpeed")}</property><onclick>noop</onclick></item>')
    row = transition(True)
    for x, w, text in ((132, 465, 33036 if hourly else 31791), (1040, 274, 401), (1347, 192, 1448), (1559, 252, 383)):
        row += label(text, x, 222, w, 46, 19, DIM)
    row += control("list", 99, 283, 1722, 686, body + "<content>" + entries + "</content>", cid)
    row += label(19055, 150, 490, 1620, 56, 32, WHITE, "center", test=f"Integer.IsEqual(Container({cid}).NumItems,0)")
    return group(row, f"String.IsEqual({MODE},{mode})", cid=cid+1)


def maps():
    links = nav(8370, 8370, 8370, 8370) + "<onback>8370</onback>"
    layers = img("$INFO[ListItem.Icon]", 0, 0, 1722, 750, aspect="keep")
    layers += img("$INFO[ListItem.Property(layer)]", 0, 0, 1722, 750, aspect="keep")
    cells = "".join(f'<{tag} width="1722" height="750">{layers}</{tag}>'
                    for tag in ("itemlayout", "focusedlayout"))
    entries = "".join(f'<item id="{i}"><visible>!String.IsEmpty(Weather.Data(Map.{i}.Area))</visible>'
                      f'<label>{i}</label><icon>{data(f"Map.{i}.Area")}</icon>'
                      f'<property name="layer">{data(f"Map.{i}.Layer")}</property><onclick>noop</onclick></item>'
                      for i in range(1, 6))
    return group(control("list", 99, 221, 1722, 750, links+cells+"<content>"+entries+"</content>", 70000),
                 f"String.IsEqual({MODE},maps)", cid=70001)


def page():
    header = cinema.header(16, 8370).replace(
        "<ondown>8370</ondown>", '<ondown condition="Control.IsVisible(9599)">8370</ondown>'
        '<ondown condition="Control.IsVisible(9598)">9510</ondown>')
    content = library.backdrop() + header + title(8)
    buttons = [("$INFO[Weather.Location]", "ChevronDown", 292, "RunScript(skin.abyss,location)"),
               (33036, "Clock3", 202, "SetProperty(Abyss.Forecast,hours)"),
               (31791, "Calendar", 202, "SetProperty(Abyss.Forecast,days)"),
               ("", "RotateCw", 56, "Weather.Refresh"), ("", "Settings", 56, WEATHER_SETTINGS)]
    tools = toolbar(buttons).replace("<onclick>RunScript(skin.abyss,location)</onclick>",
                                     "<onfocus>ClearProperty(Abyss.Forecast)</onfocus>"
                                     "<onclick>RunScript(skin.abyss,location)</onclick>")
    down = "".join(f'<ondown condition="Control.IsVisible({cid+1}) + '
                   f'Integer.IsGreater(Container({cid}).NumItems,0)">{cid}</ondown>'
                   for cid in (15200, 15100, 70000))
    down += f'<ondown condition="String.IsEmpty({MODE}) + {MAPS}">8375</ondown>'
    forecast = tools.replace("<ondown>50</ondown>", down)
    forecast += group(week(), f"String.IsEmpty({MODE})")
    forecast += table("hours", 15200) + table("days", 15100)
    map_button = toolbar([(33035, "Images", 220, "SetProperty(Abyss.Forecast,maps)")],
                         down=8375, start=8375).replace("<top>137</top>", "<top>998</top>")
    forecast += group(map_button + maps(), MAPS)
    content += group(forecast, CURRENT, cid=9599)
    empty = ""
    for when, msg in (("![" + LOCATION + "]", 31789), (LOCATION, 31790)):
        empty += group(state("resource://resource.images.weathericons.default/30.png", msg), when)
    empty += state_buttons(((184, "Weather.Refresh"), (5, WEATHER_SETTINGS)), 8101)
    content += group(empty, f"![{CURRENT}]", cid=9598)
    return window(8370, content, extra='<onload>ClearProperty(Abyss.Forecast)</onload><onload>RunScript(skin.abyss,glass)</onload>'
                  '<onunload condition="Window.Next(home)">SetProperty(Abyss.QuickHome,1,home)</onunload>')


def focus_timers(timers):
    # A child can report visible while its parent is hidden. Wait for the
    # actual forecast page and its entries before handing the remote to it.
    def add(name, condition, cid):
        start = "Window.IsActive(weather) + !System.HasActiveModalDialog + " + condition
        timer = ET.SubElement(timers, "timer")
        ET.SubElement(timer, "name").text = "AbyssWeather" + name
        ET.SubElement(timer, "start").text = start
        ET.SubElement(timer, "stop").text = f"![{start}]"
        ET.SubElement(timer, "onstart").text = f"SetFocus({cid})"

    add("Summary", "Control.IsVisible(9599) + [String.IsEmpty(System.CurrentControlID) | "
        "Control.HasFocus(9510) | Control.HasFocus(9511)]", 8370)
    add("Empty", "Control.IsVisible(9598) + [String.IsEmpty(System.CurrentControlID) | "
        "ControlGroup(9599).HasFocus]", 9510)
    # Kodi clears all weather window properties on refresh, including MODE,
    # even when the remote still points at a list inside the old page.
    add("Reset", f"Control.IsVisible(9599) + [[![{MAPS}] + Control.HasFocus(8375)] | "
        f"[String.IsEmpty({MODE}) + [Control.HasFocus(15100) | Control.HasFocus(15200) | "
        "Control.HasFocus(70000)]]]", 8370)
    for cid, trigger in ((15200, 8371), (15100, 8372), (70000, 8375)):
        add(str(cid), f"Control.IsVisible(9599) + Control.IsVisible({cid+1}) + Control.HasFocus({trigger}) + "
            f"Integer.IsGreater(Container({cid}).NumItems,0)", cid)
