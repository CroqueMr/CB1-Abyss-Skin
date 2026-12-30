# SPDX-License-Identifier: GPL-2.0-or-later
"""Native PVR and add-on views. All media and actions stay with Kodi."""
import xml.etree.ElementTree as ET

import cinema
import library
import scene
from layout import WHITE, btn, control, divider, group, img, label, loc, nav, tab_type, window

DIM = "CB1Muted"
PVR_CLIENTS = "ActivateWindow(addonbrowser,addons://default_binary_addons_source/kodi.pvrclient,return)"
PVR_SETTINGS = "ActivateWindow(pvrsettings)"
WEATHER_SETTINGS = "ActivateWindow(servicesettings,weather)"
RADIO = "Window.IsActive(10705)"
EMPTY = "!Integer.IsGreater(Container.NumItems,0)"
TEXT = {
    "en_gb": ("No TV channels yet", "No recordings yet", "No guide data available", "No radio stations yet",
              "No weather provider selected", "No location selected", "Weather data unavailable", "Daily",
              "No timers yet", "No add-ons found", "No programmes found", "Visibility"),
    "fr_fr": ("Aucune chaîne TV", "Aucun enregistrement", "Guide indisponible", "Aucune station radio",
              "Aucun service météo sélectionné", "Aucune ville sélectionnée", "Données météo indisponibles",
              "Par jour", "Aucune programmation", "Aucune extension trouvée", "Aucun programme trouvé", "Visibilité"),
    "de_de": ("Keine TV-Sender", "Keine Aufnahmen", "Keine Programmdaten", "Keine Radiosender",
              "Kein Wetterdienst ausgewählt", "Kein Ort ausgewählt", "Keine Wetterdaten",
              "Täglich", "Keine Timer", "Keine Add-ons gefunden", "Keine Sendungen gefunden", "Sichtweite"),
    "es_es": ("Sin canales de TV", "Sin grabaciones", "Guía no disponible", "Sin emisoras de radio",
              "Ningún servicio meteorológico seleccionado", "Ninguna ubicación seleccionada", "Datos no disponibles",
              "Por días", "Sin temporizadores", "No se encontraron complementos", "No se encontraron programas", "Visibilidad"),
    "hu_hu": ("Nincsenek tévécsatornák", "Nincsenek felvételek", "Nincs műsorújság", "Nincsenek rádióadók",
              "Nincs kiválasztva időjárás-szolgáltató", "Nincs kiválasztva hely", "Nincs időjárási adat",
              "Napi", "Nincsenek időzítők", "Nincs ilyen kiegészítő", "Nincs ilyen műsor", "Látótávolság"),
    "it_it": ("Nessun canale TV", "Nessuna registrazione", "Guida non disponibile", "Nessuna stazione radio",
              "Nessun servizio meteo selezionato", "Nessuna località selezionata", "Dati meteo non disponibili",
              "Giorni", "Nessun timer", "Nessun add-on trovato", "Nessun programma trovato", "Visibilità"),
    "nl_nl": ("Geen tv-zenders", "Geen opnamen", "Geen programmagids", "Geen radiozenders",
              "Geen weerdienst gekozen", "Geen locatie gekozen", "Geen weergegevens",
              "Per dag", "Geen timers", "Geen add-ons gevonden", "Geen programma’s gevonden", "Zicht"),
    "pl_pl": ("Brak kanałów TV", "Brak nagrań", "Brak danych przewodnika", "Brak stacji radiowych",
              "Nie wybrano dostawcy pogody", "Nie wybrano lokalizacji", "Brak danych pogodowych",
              "Dzienna", "Brak zaplanowanych nagrań", "Nie znaleziono dodatków", "Nie znaleziono programów", "Widoczność"),
    "ru_ru": ("Нет телеканалов", "Нет записей", "Нет данных телепрограммы", "Нет радиостанций",
              "Не выбрана служба погоды", "Не выбрано местоположение", "Нет данных о погоде",
              "По дням", "Нет таймеров", "Дополнения не найдены", "Передачи не найдены", "Видимость"),
}
MISSING = {3: ("Tv", 31784), 4: ("Disc3", 31785), 9: ("Calendar", 31786), 10: ("AudioWaveform", 31787),
           16: ("resource://resource.images.weathericons.default/30.png", 31788)}


def title(text):
    return label("[B]" + loc(text) + "[/B]", 100, 129, 825, 65, 39)


def pill(cid, text, x, y, width, command, links, icon="", extra="", chosen="false"):
    active = f"Control.HasFocus({cid})"
    base = img("tab-active", x, y, width, 52, "CB1Active", border="24,0,24,0")
    base += img("tab-active", x, y, width, 52, scene.PAPER, active, border="24,0,24,0")
    button = btn(cid, text, x, y, width, 52, command, links, size=18, align="center" if not icon else "left",
                 icon=icon, icon_x=16 if text else None, offset=50, focus=scene.BUTTON_INK, extra=extra,
                 selected=chosen, selected_icon="LayoutGrid" if icon == "Rows3" else "")
    return base + tab_type(button, home=True)


def state(icon, message, choices=(), up=8101):
    out = img(icon, 918, 396, 84, 84, aspect="keep")
    out += label("[B]" + loc(message) + "[/B]", 120, 512, 1680, 68, 36, WHITE, "center")
    return out + state_buttons(choices, up)


def state_buttons(choices, up):
    out = ""
    for i, (text, action) in enumerate(choices):
        other = 9511-i
        out += pill(9510+i, text, 619+i*350, 623, 332, action, nav(other, other, up, 9510+i))
    return out


def no_provider(index, wid):
    weather = index == 16
    actions = ((24029, WEATHER_SETTINGS), (14222, "ActivateWindow(interfacesettings,regional)")) if weather else (
        (19279, PVR_CLIENTS), (14204, PVR_SETTINGS))
    body = library.backdrop() + cinema.header(index, 9510) + title(cinema.TABS[index][1])
    body += state(*MISSING[index], actions, cinema.HEADER_IDS[index]+1)
    return window(9510, body, extra='<onload>RunScript(skin.abyss,glass)</onload>'
                  '<onunload condition="Window.Next(home)">SetProperty(Abyss.QuickHome,1,home)</onunload>').replace(
                      "<window>", f'<window id="{wid}">')


def transition(grid=False, view_id=None):
    # Animate the page contents only. The tab strip and view switch stay put.
    offset = "0,44" if grid else "-42,0"
    # CGUIViewControl force-hides inactive containers, so a VisibleChange
    # alone never fires on the incoming list or panel.
    kind = "Conditional" if view_id else "VisibleChange"
    test = "!Skin.HasSetting(Abyss.Reduce)"
    if view_id:
        test += f" + Control.IsVisible({view_id})"
    return (f'<animation type="{kind}" reversible="false" condition="{test}">'
            '<effect type="fade" start="0" end="100" time="240" tween="sine" easing="out"/>'
            f'<effect type="slide" start="{offset}" end="0,0" time="440" tween="cubic" easing="out"/>'
            '</animation>')


def toolbar(items, down=50, up=8101, start=8370):
    x = 1820 - sum(i[2]+14 for i in items) + 14
    out = ""
    for i, (text, icon, width, command) in enumerate(items):
        cid = start+i
        links = nav(start+(i-1) % len(items), start+(i+1) % len(items), up, down)
        extra = ""
        if command == "trash":
            # The recordings window reads the toggled state of its own radio
            # control. SendClick alone sends a notification without toggling.
            extra = ('<onclick condition="Control.IsVisible(7)">SetFocus(7)</onclick>'
                     '<onclick condition="Control.IsVisible(7)">Action(Select)</onclick>'
                     '<onclick condition="Control.IsVisible(7)">SetFocus(50)</onclick>'
                     '<enable>Control.IsVisible(7)</enable>')
            command = ""
        elif command in ("ActivateWindow(TVTimers,return)", "ActivateWindow(TVSearch,return)"):
            radio = "Window.IsActive(10706)" if "Timers" in command else "Window.IsActive(10707)"
            extra = (f'<onclick condition="!{radio}">{command}</onclick>'
                     f'<onclick condition="{radio}">{command.replace("TV", "Radio")}</onclick>')
            command = ""
        elif icon == "Rows3":
            extra = (f'<onclick condition="!Control.IsVisible(50)">Container.SetViewMode(50)</onclick>'
                     f'<onclick condition="Control.IsVisible(50)">Container.SetViewMode({command})</onclick>')
            command = ""
        out += pill(cid, text, x, 137, width, command, links, icon, extra, "Control.IsVisible(50)")
        x += width+14
    return out


def plot(x, y, width, height, field="ListItem.Plot"):
    return control("textbox", x, y, width, height,
                   f"<font>abyss21</font><label>$INFO[{field}]</label><textcolor>{DIM}</textcolor>")


def visual(kind, x, y, w, h):
    # EPG art and station logos are distinct. Never crop an add-on or channel logo.
    field = {"channel": "EpgEventIcon", "guide": "EpgEventIcon", "record": "Art(thumb)"}.get(kind)
    out = img("corner", x, y, w, h, "CB1Active", border=12)
    if field:
        out += img(f"$INFO[ListItem.{field}]", x, y, w, h, aspect="scale", mask="round-mask",
                   test=f"!String.IsEmpty(ListItem.{field})")
    size = min(w, h)
    return out + img("$INFO[ListItem.Icon]", x+(w-size)//2, y, size, size, aspect="keep", mask="round-mask",
                     test=f"String.IsEmpty(ListItem.{field})" if field else "")


def preview(kind):
    square = kind in ("addon", "radio")
    w = 352 if square else 642
    y, h = (309, 352) if square else (337, 361)
    addon = kind == "addon"
    text = "ListItem.Title" if kind in ("channel", "radio", "guide") else "ListItem.Label"
    out = visual(kind, 421-w//2, y, w, h)
    out += label("[B]$INFO[" + text + "][/B]", 88, y+h+21, 666, 59, 32, WHITE, "center")
    sub = ("$INFO[ListItem.AddonVersion]" if addon else
           "$INFO[ListItem.ChannelName]     $INFO[ListItem.StartTime]$INFO[ListItem.EndTime, – ]")
    out += label(sub, 97, y+h+81, 648, 42, 21, DIM, "center")
    out += plot(112, y+h+140, 618, 137, "ListItem.AddonSummary" if addon else "ListItem.Plot")
    return out


def row(kind, focus):
    color = scene.BUTTON_INK if focus else WHITE
    muted = "FF415267" if focus else DIM
    channel = kind == "channel"
    addon = kind == "addon"
    out = img("corner", 0, 3, 1006, 90, scene.PAPER, border=13) if focus else divider(15, 95, 976)
    if channel:
        out += label("$INFO[ListItem.ChannelNumberLabel]", 9, 0, 67, 96, 19, muted, "center")
    out += visual("logo" if channel else kind, 82 if channel else 19, 16, 68 if channel or addon else 114, 64)
    x = 110 if addon else 169
    if kind == "guide":
        out += label("$INFO[ListItem.StartTime]", 152, 0, 117, 96, 19, muted)
        x = 284
    if channel:
        out += label("[B]$INFO[ListItem.Label][/B]", x, 0, 249, 96, 21, color)
        out += label("$INFO[ListItem.Title]", 440, 0, 393, 96, 21, color)
        out += control("progress", 440, 74, 268, 4,
                       "<info>ListItem.Progress</info><texturebg colordiffuse=\"33678098\">colors/white.png</texturebg>"
                       "<midtexture colordiffuse=\"CB1Text\">colors/white.png</midtexture>")
        right = "EndTime"
    else:
        text = "$VAR[PVRMySearchLabel1Var]" if kind == "search" else "$INFO[ListItem.Label]"
        out += label("[B]" + text + "[/B]", x, 0, 748-x, 96, 21, color)
        right = {"addon": "Label2", "record": "Duration", "timer": "Label2",
                 "guide": "EndTime", "search": "Date"}.get(kind, "Label2")
    out += label("$INFO[ListItem." + right + "]", 839 if channel else 762, 0,
                 145 if channel else 222, 96, 19, muted, "right")
    return out


def card(kind, focus):
    square = kind in ("radio", "addon")
    width, height = (291, 265) if square else (436, 230)
    w = width-26
    out = ""
    if focus:
        out += img("corner", 0, 0, w+12, height+12, scene.PAPER, border=16)
    out += visual(kind, 6, 6, w, height)
    y = height+22
    out += label("[B]$INFO[ListItem.Label][/B]", 7, y, w, 38, 22)
    key = {"addon": "Label2", "record": "Duration"}.get(kind, "Title")
    out += label(f"$INFO[ListItem.{key}]", 7, y+39, w, 36, 19, DIM)
    if kind == "channel":
        out += label("$INFO[ListItem.StartTime]$INFO[ListItem.EndTime, – ]", 7, y+76, w, 32, 18, DIM)
    return width, out


def view(kind, cid, grid=False):
    guide = kind == "guide"
    up = 11 if guide else 8370
    side = 60 if guide else 9000
    body = (nav(side, cid if grid else side, up, cid) + transition(grid, cid)
            + '<orientation>vertical</orientation><scrolltime tween="cubic" easing="out">197</scrolltime>'
            + ('<viewtype label="536">icon</viewtype>' if grid else '<viewtype label="535">list</viewtype>'))
    if guide:
        body += "<pagecontrol>60</pagecontrol>"
    for focus, layout in ((False, "itemlayout"), (True, "focusedlayout")):
        variants = (("radio", RADIO), ("channel", "")) if grid and kind == "channel" else ((kind, ""),)
        for key, when in variants:
            width, cells = card(key, focus) if grid else (1006, row(key, focus))
            condition = f' condition="{when}"' if when else ""
            body += f'<{layout} width="{width}" height="{404 if grid else 96}"{condition}>{cells}</{layout}>'
    if grid:
        return control("panel", 94, 227, 1746, 808, body, cid)
    return control("list", 814, 256, 1006, 768, body, cid)


def lists(kind, grid):
    out = view(kind, 50)
    if grid:
        out += view(kind, grid, True)
    details = transition()
    if kind == "channel":
        details += group(preview("channel"), "!"+RADIO) + group(preview("radio"), RADIO)
        for x, text in ((896, 19029), (1254, 19030), (1693, 19081)):
            details += label(text, x, 204, 172, 44, 18, DIM)
    else:
        details += preview(kind)
    return out + group(details, f"Control.IsVisible(50) + ![{EMPTY}]")


def browser(xml, name, key, kind):
    path = xml / (name + ".xml")
    doc = ET.parse(path)
    root = doc.getroot()
    controls = root.find("controls")
    outer = controls.find("control")
    sidebar = next(c for c in outer.findall("control") if c.find("include[.='AbyssNativeMediaMenuCommon']") is not None)
    # Keep Kodi's sort, view, group, filter and client-specific controls in the drawer.
    for el in list(outer):
        if el is not sidebar and el.text not in ("AbyssNativePVRChannelNumberInput", "AbyssNativeMediaMenuMouseOverlay"):
            outer.remove(el)
    controls.remove(outer)
    controls.remove(controls.find("include[.='AbyssNativeDefaultBackground']"))
    controls.insert(0, ET.fromstring(library.backdrop()))
    addon = kind == "addon"
    grid = 52 if addon else 51 if kind in ("record", "channel") else None
    root.find("views").text = "50" if not grid else f"50,{grid}"
    if addon:
        bar = title(24001)
        tools = [(5, "Settings", 221, "SetFocus(9000)")]
        up = 8501
    else:
        ET.SubElement(root, "onload").text = "RunScript(skin.abyss,glass)"
        ET.SubElement(root, "onunload", condition="Window.Next(home)").text = "SetProperty(Abyss.QuickHome,1,home)"
        bar = cinema.header(key, 8370)
        up = 8101
        if kind == "channel":
            bar = group(bar + title("TV"), "!"+RADIO, cid=8109)
            bar += group(cinema.header(10, 8370) + title(19021), RADIO, cid=8609)
            tools = [("$INFO[Control.GetLabel(29)]", "ListFilter", 282, "SendClick(28)"),
                     (33063, "Settings", 202, "SetFocus(9000)")]
        elif kind == "record":
            trash = "String.Contains(Container.FolderPath,/deleted/)"
            bar += group(title("$LOCALIZE[19017]$INFO[Control.GetLabel(30),   ·   ]"), "!"+trash)
            bar += group(title(19184), trash)
            tools = [(19040, "AlarmClock", 212, "ActivateWindow(TVTimers,return)"),
                     (19184, "RotateCcw", 316, "trash")]
        elif kind == "timer":
            bar += title("$LOCALIZE[19040]$INFO[Control.GetLabel(30),   ·   ]")
            tools = [(33063, "Settings", 232, "SetFocus(9000)")]
        else:
            bar += title("$LOCALIZE[31721]   ·   $LOCALIZE[137]")
            tools = [(33063, "Settings", 218, "SetFocus(9000)")]
    if grid:
        tools.append(("", "Rows3", 56, grid))
    bar += toolbar(tools, up=up)
    if kind == "channel":
        bar = bar.replace("<onup>8101</onup>", '<onup condition="Window.IsActive(10705)">8601</onup>'
                          '<onup condition="!Window.IsActive(10705)">8101</onup>')
        bar = bar.replace("<ondown>50</ondown>", f'<ondown condition="{EMPTY}">9510</ondown>'
                          f'<ondown condition="![{EMPTY}]">50</ondown>')
    controls.append(ET.fromstring(group(bar, "!$EXP[sidebar_visible]")))
    controls.append(ET.fromstring(group(lists(kind, grid))))
    message = {"record": 31785, "timer": 31792, "search": 31794, "addon": 31793}.get(kind)
    if message:
        icon = {"search": "Search", "addon": "Puzzle"}.get(kind, "Clock3")
        empty = img(icon, 920, 438, 80, 80, WHITE)
        empty += label(message, 90, 536, 1740, 70, 32, WHITE, "center")
    else:
        empty = group(state(*MISSING[3]), "!"+RADIO) + group(state(*MISSING[10]), RADIO)
        empty += state_buttons(((19146, "SendClick(28)"), (14204, PVR_SETTINGS)), 8370)
    if kind == "timer":
        # Kodi keeps the Add timer action in an otherwise empty directory.
        hint = "Integer.IsEqual(Container.NumItems,1) + String.StartsWith(ListItem.Path,pvr://timers/addtimer)"
        controls.append(ET.fromstring(label(31792, 813, 617, 1007, 58, 24, DIM, "center", hint)))
    controls.append(ET.fromstring(group(empty, EMPTY)))
    controls.append(outer)
    ET.indent(doc, space="  ")
    doc.write(path, encoding="utf-8", xml_declaration=True)


def apply(xml, write):
    for name, key, kind in (("MyPVRChannels", 3, "channel"), ("MyPVRRecordings", 4, "record"),
                            ("MyPVRTimers", 4, "timer"), ("MyPVRSearch", 9, "search"),
                            ("AddonBrowser", 14, "addon")):
        if (xml / (name + ".xml")).exists():
            browser(xml, name, key, kind)
    write(xml, "DialogPVRChannelGuide", channel_guide())
    details(xml, False)
    details(xml, True)
    for index in MISSING:
        name = cinema.TABS[index][0]
        wid = cinema.PROVIDERS[name]
        write(xml, f"Custom_{wid}_{name}", no_provider(index, wid))


def set_fields(node, **fields):
    for name, value in fields.items():
        attr = node.find(name)
        if attr is None:
            attr = ET.SubElement(node, name)
        attr.text = str(value)


def channel_guide():
    body = library.backdrop() + title("$LOCALIZE[19069]   ·   $INFO[Container(11).ListItem.ChannelName]")
    body += label("$INFO[Container(11).ListItem.StartDate]", 1120, 129, 691, 65, 24, DIM, "right")
    body += group(preview("guide"), "Integer.IsGreater(Container(11).NumItems,0)")
    body += view("guide", 11)
    body += control("scrollbar", 1840, 257, 6, 768, nav(11, 11, 0, 0)+"<orientation>vertical</orientation>", 60)
    body += control("label", 0, 0, 1, 1, "<visible>false</visible><font>abyss18</font>", 2)
    body += label(31786, 90, 490, 1740, 70, 32, WHITE, "center", "!Integer.IsGreater(Container(11).NumItems,0)")
    return window(11, body)


def details(xml, addon):
    """Reuse the actual core-controlled buttons, plot viewer and metadata actions."""
    path = xml / ("DialogAddonInfo.xml" if addon else "DialogPVRInfo.xml")
    if not path.exists():
        return
    doc = ET.parse(path)
    controls = doc.find("controls")
    cid = 9000 if addon else 5000
    actions = controls.find(f".//control[@id='{cid}']")
    set_fields(actions, left=99, top=862, width=1722, height=152, itemgap=12)
    header = library.backdrop()
    if addon:
        parent = controls.find(".//control[@id='9000']/..")
        parent.remove(actions)
        # No screenshots is a normal case for providers. Keep the native
        # gallery and changelog, but omit the three empty placeholder images.
        empty_shots = parent.find("control[visible='Integer.IsEqual(Container(50).NumItems,0)']")
        parent.remove(empty_shots)
        frame = controls.find("control")
        top = frame.find("include[@content='AbyssNativeInfoDialogTopBarInfo']")
        frame.remove(top)
        heading = ET.fromstring(group("", "Integer.IsGreater(Container(50).NumItems,0)"))
        heading.append(top)
        frame.append(heading)
        frame.append(ET.fromstring(group(title(24001), "Integer.IsEqual(Container(50).NumItems,0)")))
        summary = label("[B]$INFO[ListItem.AddonName][/B]", 629, 187, 1167, 76, 42)
        summary += label("$INFO[ListItem.AddonVersion]    $INFO[ListItem.AddonCreator]", 630, 278, 1167, 54, 24, DIM)
        parent.append(ET.fromstring(group(summary, "Integer.IsEqual(Container(50).NumItems,0)")))
        controls.find("control").append(actions)
        controls.insert(0, ET.fromstring(header))
    else:
        meta = controls.find(".//control[@id='4000']")
        set_fields(meta, left=1341, top=311, width=480, height=443, itemgap=2)
        plot_group = controls.find(".//control[@id='140']")
        set_fields(plot_group, left=843, top=311, width=978, height=443)
        for node in plot_group.findall("control"):
            if node.get("type") == "image":
                plot_group.remove(node)
                continue
            full = node.findtext("visible", "").startswith("!")
            width = 978 if full else 482
            if node.get("type") == "button":
                set_fields(node, width=width, height=443)
            else:
                set_fields(node, left=23, top=22, width=width-46, height=396, font="abyss21")
        header += title(19047)
        header += label("[B]$INFO[ListItem.Label][/B]", 843, 193, 969, 62, 36)
        header += label("$INFO[ListItem.ChannelName]    $INFO[ListItem.StartTime]$INFO[ListItem.EndTime, – ]"
                        "    $INFO[ListItem.Duration]", 843, 252, 963, 45, 21, DIM)
        header += visual("guide", 99, 311, 706, 397)
        header += divider(99, 814, 1722)
        controls.clear()
        controls.append(ET.fromstring(group(header)))
        controls.extend([plot_group, meta, actions])
    ET.indent(doc, space="  ")
    doc.write(path, encoding="utf-8", xml_declaration=True)
