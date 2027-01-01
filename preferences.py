# SPDX-License-Identifier: GPL-2.0-or-later
from xml.etree import ElementTree as ET

from layout import (MUTED, WHITE, btn, control, divider, glass, group, header_clock, img,
                    label, loc, motion, nav, panel, tab_type, tag, visible, window)
import variant
import palettes
from cinema import SCROLL_SETTING, PROVIDERS, TABS, provider_actions

SECTIONS = [
    (14200, "CirclePlay", "PlayerSettings"), (14211, "LibraryBig", "MediaSettings"),
    (14206, "Palette", "InterfaceSettings"), (14204, "Tv", "PVRSettings"),
    (14036, "Network", "ServiceSettings"), (15016, "Gamepad2", "GameSettings"),
    (13000, "Cog", "SystemSettings"), (10003, "FolderOpen", "FileManager"),
    (24001, "Puzzle", "AddonBrowser"), (138, "Info", "SystemInfo"),
    ("LibreELEC", "HardDrive", ""), (31067, "History", "EventLog"),
    (13200, "Users", "Profiles"), (31720, "SlidersHorizontal", "1123"),
]


def profile_tiles(width, height, *, login):
    # Kodi supplies the users and the Add action. Only the authenticated
    # management screen includes the latter.
    thumb = "ListItem.Art(thumb)" if login else "ListItem.Icon"
    photo = f"!String.IsEmpty({thumb}) + !String.IsEqual({thumb},DefaultUser.png)"
    add = "String.IsEqual(ListItem.Label,$LOCALIZE[20058])" if not login else ""
    if add:
        photo += " + !" + add
    mid = width // 2

    def tile(focused):
        content = ""
        if focused:
            content += img("round", mid-97, 7, 194, 194, "CB1Accent")
            content += img("round", mid-94, 10, 188, 188, "CB1Bottom")
        content += img("round", mid-88, 16, 176, 176, "CB1Focus" if focused else "CB1Active")
        content += img("Users", mid-33, 71, 66, 66, "CB1Text", "!" + add if add else "")
        if add:
            content += label("+", 0, 54, width, 90, 55, WHITE, "center", add)
        content += img(f"$INFO[{thumb}]", mid-88, 16, 176, 176, test=photo, aspect="scale", mask="circle-mask")
        content += label("$INFO[ListItem.Label]", 5, 216, width-10, 44, 26, WHITE if focused else MUTED, "center",
                         extra="<scroll>true</scroll>" if focused else "")
        if not login:
            content += label("$INFO[ListItem.Label2]", 5, 263, width-10, 40, 18, MUTED, "center", "!" + add)
        tagname = "focusedlayout" if focused else "itemlayout"
        return f'<{tagname} width="{width}" height="{height}">{content}</{tagname}>'

    return tile(False) + tile(True)


def accounts(folder):
    # Retain Kodi's list IDs, actions and profile locks, including its context
    # menu. No shortcut to profile management from the unauthenticated screen.
    login = ET.parse(folder / "LoginScreen.xml")
    root = login.getroot()
    users = root.find(".//control[@id='52']")
    power = root.find(".//control[@id='20']")
    for child in list(users):
        if child.tag in ("itemlayout", "focusedlayout"):
            users.remove(child)
    users.find("top").text = "422"
    users.find("focusposition").text = "3"
    users.extend(ET.fromstring("<layouts>" + profile_tiles(274, 300, login=True) + "</layouts>"))
    body = img("colors/white.png", 0, 0, 1920, 1080, "CB1Bottom")
    body += img("sheet-wash", 0, 0, 1920, 1080, "CB1Top")
    body += img(variant.BRAND, 88, 46, 118, 34, aspect="keep")
    body += img("ChevronRight", 227, 53, 20, 20, MUTED) + label(13200, 267, 35, 680, 56, 23, MUTED)
    body += header_clock(right=1832, y=39, profile=False)
    body += label("[B]$LOCALIZE[31759][/B]", 160, 268, 1600, 87, 45, WHITE, "center")
    body += label("$INFO[Container(52).ListItem.Label2]", 160, 717, 1600, 56, 20, MUTED, "center")
    controls = root.find("controls")
    controls[:] = ET.fromstring("<controls>" + body + "</controls>")[:]
    controls.append(users)
    power.find("height").text = "68"
    power.find("bottom").text = "90"
    power.find("width").text = "380"
    controls.append(power)
    login.write(folder / "LoginScreen.xml", encoding="utf-8", xml_declaration=True)

    prefs = ET.parse(folder / "SettingsProfile.xml")
    panel = prefs.find(".//control[@id='2']")
    for child in list(panel):
        if child.tag in ("itemlayout", "focusedlayout"):
            panel.remove(child)
    panel.extend(ET.fromstring("<layouts>" + profile_tiles(314, 370, login=False) + "</layouts>"))
    prefs.write(folder / "SettingsProfile.xml", encoding="utf-8", xml_declaration=True)


def settings_frame(title, *, system_info=False):
    body = img("colors/white.png", 0, 0, 1920, 1080, "CB1Bottom")
    body += img("sheet-wash", 0, 0, 1920, 1080, "CB1Top")
    body += img("libreelec-white" if system_info else variant.BRAND, 116, 43, 128 if system_info else 117, 34, aspect="keep")
    body += img("ChevronRight", 258, 51, 18, 18, MUTED) + label("$LOCALIZE[5] Kodi", 293, 30, 196, 60, 21, MUTED)
    if title:
        body += img("ChevronRight", 487, 51, 18, 18, MUTED)
        body += label(title, 531, 30, 1150, 60, 21, MUTED)
    for x, y, w, h in ((115, 118, 1690, 1), (498, 147, 1, 795), (115, 977, 1690, 1)):
        body += img("colors/white.png", x, y, w, h, "CB1Rule")
    return body


def rail(category, *, system_info=False):
    body = settings_frame("$INFO[Control.GetLabel(2)]" if category else "", system_info=system_info)
    content = 300 if system_info else 3 if category else 8340
    items = ""
    for i, (name, icon, target) in enumerate(SECTIONS):
        action = ("ReplaceWindow" if category and i < 7 else "ActivateWindow") + f"({target})"
        if system_info and target == "SystemInfo":
            action = "SetFocus(300)"
        if not target:
            action = "RunAddon(service.libreelec.settings)"
        show = {"": "System.AddonIsEnabled(service.libreelec.settings)",
                "GameSettings": "System.GetBool(gamesgeneral.enable)"}.get(target, "")
        extra = ""
        if category and i < 7:
            # The column fits every entry. Only Games can disappear above System.
            active = f"Window.IsActive({target}) + !Control.HasFocus({8300+i})"
            y = 148 + i * 56
            if target == "SystemSettings":
                body += img("corner", 116, y-56, 353, 56, "19FFFFFF",
                            active + " + !Control.IsVisible(8305)", border=12)
                active += " + Control.IsVisible(8305)"
            body += img("corner", 116, y, 353, 56, "19FFFFFF", active, border=12)
            extra = (f'<onclick condition="Window.IsActive({target})">SetFocus(3)</onclick>'
                     f'<onclick condition="!Window.IsActive({target})">{action}</onclick>')
            action = ""
        item = btn(8300+i, name, 0, 0, 353, 56, action,
                   nav(0, content, 0, 0), show, icon, extra, icon_x=14, offset=54)
        if category and i < 7:
            item = item.replace("<selected>false</selected>", f"<selected>Window.IsActive({target})</selected>")
            item = item.replace('textureradioonnofocus colordiffuse="FFC4C6CC"', 'textureradioonnofocus colordiffuse="CB1Accent"')
        items += item
    body += control("grouplist", 116, 148, 370, 788, (nav(0, content, 8320, 8300) if system_info else
                                                    nav(0, content, 8320 if category else 20, 20))
                    + motion(220) + items, 830)
    return body


def settings():
    body = rail(False)
    body += btn(8340, 31705, 548, 148, 842, 68, "RunScript(skin.abyss,configure)",
                nav(830, 0, 0, 8341) + tag("onback", 830), icon="Palette", icon_x=16, offset=56)
    body += btn(8341, 31706, 548, 220, 842, 68, "ActivateWindow(1121)",
                nav(830, 0, 8340, 8340) + tag("onback", 830), icon="Grid3X3", icon_x=16, offset=56)
    body += btn(20, 31705, 116, 1000, 353, 56, "RunScript(skin.abyss,configure)",
                nav(0, 8340, 830, 830), icon="SlidersHorizontal", icon_x=14, offset=54)
    return settings_window(830, body)


def settings_window(default, body):
    # A secondary window (Profiles, Events, File manager...) returns to its
    # launcher. Kodi clears the saved control on a new category activation.
    return window(default, body, restore_focus=True)


def to_rail(direction):
    # The seven category windows share a single XML layout. Select the active
    # section explicitly even when focus has never visited this rail.
    return "".join(f'<{direction} condition="Window.IsActive({target})">{8300+i}</{direction}>'
                   for i, (_, _, target) in enumerate(SECTIONS[:7])) + tag(direction, 830)


def switches(x, y):
    body = f"<radioposx>{x}</radioposx><radioposy>{y}</radioposy><radiowidth>48</radiowidth><radioheight>26</radioheight>"
    for state, ink in (("on", "CB1Track"), ("off", "CB1Muted")):
        for focus in ("focus", "nofocus"):
            tagname = f"textureradio{state}{focus}"
            body += f'<{tagname} colordiffuse="{ink}">abyss/setting-{state}.png</{tagname}>'
    return body


def categories():
    # Keep Kodi's template IDs. Kodi creates the actual categories and settings,
    # including CB1 entries, and owns dependencies, input, help and levels.
    body = rail(True) + control("label", 0, 0, 1, 1, visible("false"), 2)
    back = to_rail("onback")
    left = to_rail("onleft")
    body += btn(8320, "", 1749, 32, 56, 56, "PreviousMenu", left + nav(0, 0, 20, 8300) + back, icon="X")
    style = (f"<textcolor>{MUTED}</textcolor><focusedcolor>{WHITE}</focusedcolor>"
             "<disabledcolor>FF738082</disabledcolor><shadowcolor>00000000</shadowcolor>"
             '<texturefocus border="11" colordiffuse="CB1Focus">abyss/corner.png</texturefocus>'
             "<texturenofocus/><aligny>center</aligny>")
    # Kodi clones control 10 and keeps the selected category focused when the
    # user enters its settings. Size each underline from its translated label.
    body += img("colors/white.png", 548, 203, 1257, 1, "CB1Rule")
    body += control("grouplist", 548, 156, 1257, 48, left + nav(0, 8320, 8320, 5) + back +
                    "<orientation>horizontal</orientation><itemgap>8</itemgap>" + motion(225), 3)
    # Kodi halves the alpha of a plain button when focus leaves the strip.
    # A toggle retains the selected texture while editing a setting.
    focus = "".join(
        f'<include condition="{variant.palette_active(name)}">AbyssCategoryFocus{name}</include>'
        for name in palettes.NAMES
    )
    line = 'border="12,0,12,5" colordiffuse="CB1Track">abyss/category-line.png'
    body += tab_type('<control type="togglebutton" id="10"><width min="74" max="470">auto</width><height>48</height>'
             '<font>abyss21</font><align>center</align><aligny>center</aligny><textoffsetx>16</textoffsetx>'
             '<textcolor>CB1Muted</textcolor><focusedcolor>CB1Accent</focusedcolor>'
             '<shadowcolor>00000000</shadowcolor><texturenofocus/><alttexturenofocus/>'
             f'{focus}'
             f'<alttexturefocus {line}</alttexturefocus>'
             '<onclick>SetFocus(5)</onclick><altclick>SetFocus(5)</altclick>'
             '</control>')
    body += control("grouplist", 548, 224, 1257, 716,
                    left + nav(0, 0, 3, 3) + tag("onback", 3) + "<pagecontrol>60</pagecontrol>" + motion(210), 5)
    body += control("scrollbar", 1824, 224, 5, 716, nav(5, 5, 0, 0) + tag("onback", 5) +
                    '<orientation>vertical</orientation><showonepage>false</showonepage>'
                    '<texturesliderbackground colordiffuse="CB1Rule">colors/white.png</texturesliderbackground>'
                    '<texturesliderbar colordiffuse="CB1Muted">colors/white.png</texturesliderbar>'
                    '<texturesliderbarfocus colordiffuse="CB1Tool">colors/white.png</texturesliderbarfocus>', 60)
    for cid, kind in [(7, "button"), (8, "radiobutton"), (9, "spincontrolex"), (13, "sliderex"), (15, "colorbutton")]:
        row = style.replace(f"<textcolor>{MUTED}</textcolor>", "<textcolor>CB1Text</textcolor>")
        if kind == "radiobutton":
            row += switches(1186, 19)
        body += control(kind, 0, 0, 1257, 64, row + "<textoffsetx>18</textoffsetx>"
                        "<font>abyss21</font><invalidcolor>invalid</invalidcolor>", cid)
    body += control("image", 0, 0, 1257, 1, '<texture colordiffuse="CB1Rule">colors/white.png</texture>', 11)
    body += control("label", 0, 0, 1257, 50, "<font>abyss20</font><aligny>center</aligny><textoffsetx>16</textoffsetx>"
                    "<textcolor>CB1Muted</textcolor>", 14)
    # Both sides of the footer share a baseline and the same column insets.
    body += control("button", 116, 1000, 353, 56,
                    '<texturefocus border="12" colordiffuse="CB1Focus">abyss/corner.png</texturefocus>'
                    '<texturenofocus/><font>abyss21</font><align>center</align><textcolor>00FFFFFF</textcolor>'
                    '<focusedcolor>00FFFFFF</focusedcolor><onclick>SettingsLevelChange</onclick>'
                    + nav(0, 5, 8313, 8320), 20)
    for condition, ink in (("!Control.HasFocus(20)", "CB1Text"), ("Control.HasFocus(20)", "CB1FocusText")):
        caption = label("$INFO[Control.GetLabel(20)]", 0, 0, "auto", 56, 20, ink)
        caption = caption.replace("<width>", '<width min="1" max="285">')
        body += control("grouplist", 116, 1000, 353, 56, visible(condition) +
                        "<orientation>horizontal</orientation><align>center</align><itemgap>10</itemgap>" +
                        img("SlidersHorizontal", 0, 0, 24, 56, ink, aspect="keep") + caption)
    body += img("Info", 545, 1016, 24, 24, MUTED, "!String.IsEmpty(Control.GetLabel(6))")
    body += control("textbox", 582, 991, 1223, 74, "<font>abyss19</font><aligny>center</aligny>"
                    f'<textcolor>{MUTED}</textcolor><autoscroll time="1400" delay="2200" repeat="3200">true</autoscroll>', 6)
    return settings_window(3, body)


def popup(x, y, w, h):
    return img("colors/white.png", 0, 0, "100%", "100%", "AD030809") + img("sheet", x, y, w, h, border=22)


def heading(title, y, first, last, w=749, x=586, close=21):
    return (label("[B]" + loc(title) + "[/B]", x+36, y+20, w-123, 60, 31)
            + btn(close, "", x+w-77, y+30, 42, 42, "Back", nav(first, first, last, first), icon="X", color=MUTED)
            + divider(x+36, y+88, w-72))


def drawer_action(cid, name, icon, x, action, links):
    # Keep one full-size hit target and its accessible label. Let Kodi measure
    # the translated caption so the entire icon + caption pair is centred.
    text = "[B]" + loc(name) + "[/B]"
    button = ET.fromstring(btn(cid, text, x, 176, 244, 64, action, links, size=20, surface="CB1Active"))
    button.find("textcolor").text = button.find("focusedcolor").text = "00FFFFFF"
    body = ET.tostring(button, encoding="unicode")
    for test, ink in (("!", "CB1Text"), ("", "CB1FocusText")):
        row = visible(f"{test}Control.HasFocus({cid})")
        row += "<orientation>horizontal</orientation><align>center</align><itemgap>10</itemgap>"
        row += img(icon, 0, 0, 26, 64, ink, aspect="keep")
        caption = ET.fromstring(label(text, 0, 0, "auto", 64, 20, ink))
        caption.find("width").attrib = {"min": "1", "max": "184"}
        row += ET.tostring(caption, encoding="unicode")
        body += control("grouplist", x, 176, 244, 64, row)
    return body


def drawer():
    backdrop = img("$INFO[Window(Home).Property(Abyss.DrawerArt)]", 0, 0, 1920, 1080)
    backdrop += img("colors/white.png", 0, 0, "100%", "100%", "7A030809")
    body = glass(46, 84, 552, 588, flip=True)
    body += img(variant.BRAND, 88, 114, 130, 36, "F0FFFFFF", aspect="keep")
    body += btn(31, "", 528, 110, 44, 44, "Back", nav(33, 32, 38, 33), icon="X", color=MUTED)
    body += divider(72, 259, 500) + divider(72, 493, 500)
    for i, (name, icon, target) in enumerate([(31725, "Power", "shutdownmenu"), (5, "Settings", "playersettings"),
            (10134, "Heart", "1129"), (31726, "ListVideo", "VideoPlaylist"),
            (31706, "Grid3X3", "1121"), (31705, "Palette", "1125"), (31727, "Info", variant.SYSTEM_WINDOW)]):
        cid = 32+i
        action = f"ActivateWindow({target})"
        if target == "1125":
            action = ["Dialog.Close(1120,true)", "RunScript(skin.abyss,configure)"]
        elif target == "playersettings":
            action = ["SetProperty(Abyss.ReturnSettings,true,home)", "Dialog.Close(1120,true)",
                      action, "SetFocus(8300)"]
        elif target not in ("1121", "1125", "1128", "shutdownmenu"):
            action = ["Dialog.Close(1120)", action]
        if i < 2:
            links = nav(33 if not i else 32, 33 if not i else 32, 31, 34)
            body += drawer_action(cid, name, icon, 72+256*i, action, links)
        else:
            y = (277, 345, 413, 509, 577)[i-2]
            links = nav(0, 0, 32 if i == 2 else cid-1, cid+1 if i < 6 else 32)
            body += btn(cid, "[B]" + loc(name) + "[/B]", 72, y, 500, 64, action, links,
                        icon=icon, size=20, offset=56, icon_x=18)
            body += img("ChevronRight", 535, y+23, 17, 17, MUTED)
    active = "Window.IsModalDialogTopmost(1120)"
    backdrop = group(backdrop, active + " | Window.IsVisible(shutdownmenu)" + variant.SYSTEM_DIALOG)
    fade = '<animation effect="fade" time="85">VisibleChange</animation>'
    return window(32, backdrop + group(fade + body, active), 1120, '<animation effect="fade" time="160">WindowOpen</animation>'
                  '<animation effect="slide" start="-45,0" time="210" tween="cubic" easing="out" condition="!Skin.HasSetting(Abyss.Reduce)">WindowOpen</animation>')


def all_sections():
    body = popup(575, 85, 770, 910) + label("[B]$LOCALIZE[31706][/B]", 625, 112, 540, 70, 32)
    items = ""
    for i, (name, action, test) in enumerate([
            (31000, "Fullscreen", "Player.HasMedia + !Player.IsRemote"),
            (31000, "ActivateWindow(playercontrols)", "Player.HasMedia + Player.IsRemote + !Player.HasAudio"),
            (341, "PlayDisc", "System.HasMediaDVD"),
            (13424, "PlayPlaylist", "System.HasMediaBlurayPlaylist"),
            (600, "RipCD", "System.HasMediaAudioCD"),
            (13391, "EjectTray()", "System.HasMediaDVD")]):
        items += btn(120+i, name, 0, 0, 650, 61, ["Dialog.Close(1121)", action], "", test)
    for i, (key, name, target) in enumerate(TABS + [("Video", 3, "Videos,root,return")]):
        action = f"ActivateWindow({target})"
        extra = provider_actions(key, action) if key in PROVIDERS else tag("onclick", action)
        items += btn(80+i, name, 0, 0, 650, 61, "Dialog.Close(1121)", "", extra=extra)
    body += control("grouplist", 635, 211, 652, 743, nav(0, 0, 79, 79) + motion(210) + items, 79)
    return window(79, body, 1121)


def options(base):
    src = ET.parse(base / "SkinSettings.xml")
    items = ""
    for cid in (701, 702, 703, 704, 705, 706, 707, 708, 605, 623, 624):
        item = src.find(f".//control[@id='{cid}']")
        items += ET.tostring(item, encoding="unicode")
    body = popup(361, 84, 1198, 912) + label("[B]$LOCALIZE[31720][/B]", 417, 121, 1060, 66, 32)
    body += control("grouplist", 418, 213, 1084, 741, nav(0, 0, 700, 700) + motion(220) + items, 700)
    return window(700, body, 1123)


def skin(dialog=False):
    body = img("colors/white.png", 0, 0, 1920, 1080, "CB1Base")
    body += img("colors/white.png", 0, 0, 669, 1080, "CB1Bottom")
    body += img("sheet-wash", 0, 0, 669, 1080, "CB1Top", flipx=True)
    # This separates two columns of the same window, even with window rims off.
    body += img("colors/white.png", 668, 0, 1, 1080, "1DA0C1EB")
    body += btn(21, "", 68, 51, 56, 66, "Back", nav(0, 22, 26, 22), icon="ArrowLeft")
    body += label("[B]$LOCALIZE[31705][/B]", 123, 48, 510, 72, 34)
    body += divider(67, 146, 553) + divider(67, 929, 553)
    for i, (title, icon, command, y) in enumerate((
            (31751, "Palette", "RunScript(skin.abyss,palette)", 185),
            (31752, "Rows3", "ActivateWindow(1127)", 270),
            (31707, "Grid3X3", "RunScript(skin.abyss,configure)", 355),
            (34120, "AudioWaveform", "RunScript(skin.abyss,sounds)", 440),
            (31711, "RotateCcw", "ActivateWindow(1122)", 943))):
        cid = (22, 23, 24, 27, 26)[i]
        links = nav(21, 0, (21, 22, 23, 24, 27)[i], (23, 24, 27, 26, 21)[i])
        body += btn(cid, title, 67, y, 554, 84, command, links,
                    icon=icon, size=22, offset=55, icon_x=18)
        body += img("ChevronRight", 582, y+31, 21, 21, MUTED)
    for title, condition in variant.palette_labels():
        body += label(title, 408, 185, 160, 84, 21, "CB1Accent", "right", condition)
    for mode, check in ((31753, "!"), (31754, "")):
        body += label(mode, 394, 270, 174, 84, 21, "CB1Accent", "right", check + SCROLL_SETTING)
    body += img("Info", 84, 563, 22, 22, MUTED,
                "Control.HasFocus(22) | Control.HasFocus(23) | Control.HasFocus(27)")
    for title, condition in ((variant.THEME_HINT, "Control.HasFocus(22)"),
                             (31755, f"Control.HasFocus(23) + !{SCROLL_SETTING}"),
                             (31756, f"Control.HasFocus(23) + {SCROLL_SETTING}"),
                             (36373, "Control.HasFocus(27)")):
        body += control("textbox", 122, 559, 466, 138, visible(condition) +
                        "<font>abyss19</font><textcolor>CB1Muted</textcolor>" + tag("label", loc(title)))
    from palettes import preview
    body += preview(859, 278, "Control.HasFocus(22)")
    return window(22, group(body, "!Window.IsVisible(1122)"), 1125 if dialog else None)


# Five rows give four steps. Kodi plays the same timeline backwards on pulse.
DEMO_STEPS = (900, 2000, 3100, 4200)


def demo_motion(effect, start, end, center=None, step=0):
    # Hold the last frame in reduced motion. Kodi drops zero-duration
    # effects on dialog load, so use identical endpoints for a single tick.
    pivot = f' center="{center}"' if center else ""
    return ('<animation type="Conditional" condition="!Skin.HasSetting(Abyss.Reduce)" pulse="true">'
            f'<effect type="{effect}" start="{start}" end="{end}"{pivot} delay="{DEMO_STEPS[step]}" time="520" '
            'tween="cubic" easing="inout"/>'
            '<effect type="slide" start="0,0" end="0,0" time="5400"/></animation>'
            f'<animation effect="{effect}" condition="Skin.HasSetting(Abyss.Reduce)" '
            f'start="{end}" end="{end}"{pivot} time="1">Conditional</animation>')


# The first tile of each row also supplies the backdrop in both previews.
# Local artwork keeps setup independent of the media library and the network.
DEMO_ROWS = (
    ("summit", "city", "flight", "lighthouse", "trees"),
    ("racing", "arch", "balloon", "moon", "detective"),
    ("orbit", "waves", "trees", "stage", "summit"),
    ("detective", "flight", "city", "balloon", "arch"),
    ("sail", "valley", "lighthouse", "trees", "moon"),
)


def row_demo(scroll):
    # Keep every control within the preview, including during the transition.
    # This avoids nested, transformed clip regions on the different renderers.
    screen = img("colors/white.png", 0, 0, 704, 396, "FF07101F")
    backdrop = ""
    for line, row in enumerate(DEMO_ROWS):
        # The incoming illustration covers the previous one. Reversing the
        # row pulse reveals it again without a blank frame or a second timer.
        transition = demo_motion("fade", 0, 100, step=line-1) if line else ""
        backdrop += img(f"abyss/films/{row[0]}.png", 0, 0, 704, 396, extra=transition)
    logo = img(variant.BRAND, 35, 162, 154, 44, aspect="keep")
    logo += img("colors/white.png", 35, 219, 185, 5, "BCFFFFFF")
    logo += img("colors/white.png", 35, 231, 120, 4, "67FFFFFF")
    if scroll:
        backdrop += demo_motion("zoom", 100, 79, "704,0")
        logo += demo_motion("zoom", 100, 76, "35,206") + demo_motion("slide", "0,0", "0,-104")
    screen += group(backdrop, w=704, h=396)
    screen += img("scroll-veil" if scroll else "row-veil", 0, 0, 704, 396)
    screen += group(logo, w=704, h=396)
    screen += img("pill", 205, 11, 294, 22, "9E101116", border=11)
    screen += img("round", 209, 14, 16, 16, WHITE)
    screen += img("colors/white.png", 217, 14, 37, 16, WHITE)
    screen += img("round", 246, 14, 16, 16, WHITE)
    for x in (280, 336, 392, 448):
        screen += img("colors/white.png", x, 20, 32, 4, "C0FFFFFF")
    for line, row in enumerate(DEMO_ROWS):
        strip = img("colors/white.png", 35, 9, (79, 107, 92, 130, 102)[line], 6, "DEFFFFFF")
        for j, scene in enumerate(row):
            x = 35 + j*129
            strip += img(f"abyss/films/{scene}.png", x, 26, 120, 68, mask="demo-mask")
            if not line:
                strip += img("colors/white.png", x+11, 84, 98, 2, "50FFFFFF")
                strip += img("colors/white.png", x+11, 84, 30+10*j, 2)
        ring = img("demo-ring", 31, 22, 128, 76)
        # In scroll mode the previous row stays visible above the selection
        # for one more step. No new timers or actions in the actual home view.
        if line:
            strip += demo_motion("fade", 0, 100, step=line-1)
            strip += demo_motion("slide", "0,22", "0,0", step=line-1)
        if scroll and line < len(DEMO_STEPS):
            ring += demo_motion("fade", 100, 0, step=line)
            strip += demo_motion("slide", "0,0", "0,-113", step=line)
        exit_step = line + int(scroll)
        if exit_step < len(DEMO_STEPS):
            strip += demo_motion("fade", 100, 0, step=exit_step)
            strip += demo_motion("slide", "0,0", "0,-42", step=exit_step)
        strip += group(ring, w=704, h=109)
        screen += group(strip, y=269, w=704, h=108)
    return screen


def home_rows():
    body = img("colors/white.png", 0, 0, 1920, 1080, "C8030709")
    body += img("corner", 170, 144, 1580, 792, "CB1Panel", border=24)
    body += label("[B]$LOCALIZE[31752][/B]", 240, 178, 1440, 62, 36)
    body += label(31757, 240, 240, 1440, 38, 21, MUTED)
    for i, cid in enumerate((70, 71)):
        x = 240 + 736*i
        selected = SCROLL_SETTING if i else "!" + SCROLL_SETTING
        other = 70 if i else 71
        change = "!" + SCROLL_SETTING if i else SCROLL_SETTING
        body += group(row_demo(bool(i)), x=x, y=303, w=704, h=396)
        body += img("corner", x, 719, 704, 70, "CB1Active", border=12)
        body += btn(cid, 31753+i, x, 719, 704, 70, "Dialog.Close(1127)",
                    nav(other, other, 0, 0), size=24, align="center",
                    extra=(f'<onclick condition="{change}">Skin.ToggleSetting(Abyss.Scroller)</onclick>'
                           f'<onclick condition="{change}">ReloadSkin()</onclick>'),
                    color="CB1Muted")
        body += img("Check", x+647, 741, 26, 26, "CB1Accent", selected)
        body += label(31755+i, x, 795, 704, 50, 20, MUTED, "center")
    body += label(31758, 240, 865, 1440, 41, 19, MUTED, "center")
    return window(70, body, 1127, f'<onload condition="{SCROLL_SETTING}">SetFocus(71)</onload>')


def reset():
    body = popup(586, 375, 749, 330) + heading(31729, 375, 51, 52)
    body += control("textbox", 622, 478, 676, 120, "<label>$LOCALIZE[31730]</label><font>abyss22</font>")
    for cid, title, x, w, ink in ((51, 222, 622, 138, "0AFFFFFF"), (52, 31731, 1126, 171, "21FFFFFF")):
        body += img("corner", x, 618, w, 56, ink, border=12)
        action = "Back" if cid == 51 else ["RunScript(skin.abyss,reset)", "Dialog.Close(1122)"]
        body += btn(cid, title, x, 618, w, 56, action, nav(103-cid, 103-cid, 21, 21), align="center")
    return window(51, body, 1122)


def editor():
    body = panel() + label("[B]$LOCALIZE[31707][/B]", 355, 42, 805, 90, 39)
    body += btn(93, 222, 1192, 55, 145, 62, "", nav(95, 94, 90, 91), align="center")
    body += img("corner", 1360, 55, 137, 62, "CB1Active", border=12)
    body += img("corner", 1360, 55, 137, 62, "CB1Focus", "Control.HasFocus(94)", border=12)
    body += btn(94, 31713, 1360, 55, 137, 62, "", nav(93, 95, 90, 92), align="center",
                color="CB1Accent", focus="CB1FocusText")
    body += btn(95, "", 1505, 55, 63, 62, "", nav(94, 93, 90, 92), icon="X")
    body += divider(355, 133, 1210) + divider(355, 206, 1210)
    for i, zone in enumerate(("Tab", "Row")):
        x, width = (355, 223) if not i else (590, 260)
        selected = f"String.IsEqual(Window.Property(zone),{zone})"
        focused = f"Control.HasFocus({91+i})"
        # Match the original Quick Switch. Moving to a different tab
        # previews the next target without marking it as selected.
        body += btn(91+i, 31714+i, x, 158, width, 48, "", nav(92-i, 92-i, 94, 90),
                    align="center", color="00FFFFFF", focus="00FFFFFF")
        for condition, ink in ((selected, "CB1Accent"), ("!" + selected + " + " + focused, "CB1Text"),
                               ("!" + selected + " + !" + focused, "CB1Muted")):
            body += tab_type(label(31714+i, x+10, 158, width-20, 48, 21, ink, "center", condition))
        body += img("colors/white.png", x+10, 205, width-20, 2, "CB1Accent", selected)
        body += img("colors/white.png", x+10, 205, width-20, 2, "CB1Track", focused + " + !" + selected)
    rows = (nav(90, 90, 0, 94) + '<onup condition="String.IsEqual(Window.Property(zone),Row)">92</onup>'
            '<onup condition="!String.IsEqual(Window.Property(zone),Row)">91</onup>' + motion(220))
    for focused in (True, False):
        ink = WHITE if focused else MUTED
        line = ""
        if focused:
            line += img("corner", 0, 3, 1210, 56, "CB1Focus", "Control.HasFocus(90)", border=12)
            line += img("pill", 0, 16, 4, 30, "CB1Accent", "Control.HasFocus(90)", border=2)
        line += img("abyss/$INFO[ListItem.Property(mark)].png", 16, 20, 25, 25, ink)
        line += label("$INFO[ListItem.Label]", 63, 0, 915, 64, 21, ink,
                      test="String.IsEmpty(ListItem.Property(fixed))")
        line += label("$INFO[ListItem.Label]", 63, 0, 915, 64, 21, ink,
                      test="!String.IsEmpty(ListItem.Property(fixed))")
        line += label(31716, 997, 0, 187, 64, 19, MUTED, "right", "!String.IsEmpty(ListItem.Property(fixed))")
        for a, name in enumerate(("up", "down")):
            line += img("Chevron" + name.title(), 1098+a*54, 18, 27, 27, ink, f"!String.IsEmpty(ListItem.Property({name}))")
        item = f'width="1210" height="63">{line}{divider(0,62,1210)}'
        if focused:
            rows += f'<focusedlayout {item}</focusedlayout>'
        else:
            rows += f'<itemlayout {item}</itemlayout>'
    body += control("list", 355, 225, 1210, 693, rows, 90)
    body += label(31718, 355, 943, 1210, 58, 19, MUTED)
    return window(91, body)



def power_dialog(content):
    # Reuse the native command list, including capability, timer and profile checks.
    # From the drawer keep its anchor and blur. The standalone shortcut stays centred.
    direct = "!Window.IsVisible(1120)"
    shade = img("colors/white.png", 0, 0, "100%", "100%", "AD030809", direct)
    surface = ""
    offsets = ""
    row_height = 78 if variant.POWER_CHOICES else 68
    for n in range(1, 13):
        test = (f"Integer.IsEqual(Container(9000).NumItems,{n})" if n < 12 else
                "Integer.IsGreater(Container(9000).NumItems,11)")
        height = 118 + min(n,816//row_height)*row_height
        surface += glass(0, 0, 552, height, test, flip=True)
        offsets += (f'<animation effect="slide" end="638,{(1080-height)//2-84}" time="0" '
                    f'condition="{direct} + {test}">Conditional</animation>')

    header = btn(9001, "", 24, 21, 48, 48, "Back", nav(0, 9000, 9000, 9000), icon="ArrowLeft")
    header += label("[B]$LOCALIZE[31728][/B]", 87, 17, 430, 56, 25, "CB1Text")
    header += divider(26, 88, 500)
    rows = nav(9001, 9001, 9001, 9001) + motion(180)
    for focus in (False, True):
        kind = "focusedlayout" if focus else "itemlayout"
        colour = "CB1FocusText" if focus else "CB1Text"
        line = img("corner", 0, 2, 500, row_height-4, "CB1Focus", "Control.HasFocus(9000)", border=12) if focus else ""
        line += img("$INFO[ListItem.Icon]", 18, (row_height-26)//2, 26, 26, colour if focus else "CB1Muted")
        extra = "<scroll>true</scroll>" if focus else ""
        line += label("$INFO[ListItem.Label]", 60, 0, 420, row_height, 21, colour,
                      "left", "String.IsEmpty(ListItem.Label2)", extra=extra)
        if variant.POWER_CHOICES:
            detail = "!String.IsEmpty(ListItem.Label2)"
            line += label("$INFO[ListItem.Label]", 60, 4, 420, 37, 21, colour, "left", detail, extra=extra)
            line += label("$INFO[ListItem.Label2]", 60, 39, 420, 29, 16, "CB1Muted", "left", detail, extra=extra)
        rows += f'<{kind} width="500" height="{row_height}">{line}</{kind}>'
    listing = control("list", 26, 98, 500, min(12, 816//row_height)*row_height, rows + ET.tostring(content, encoding="unicode"), 9000)
    transition = ('<animation effect="fade" time="90">WindowOpen</animation>'
                  '<animation effect="fade" time="70">WindowClose</animation>')
    return window(9000, shade + group(offsets + surface + header + listing, x=46, y=84, w=552, h=934),
                  extra=transition)


def commands(base, name, search):
    doc = ET.parse(base / (name + ".xml")).getroot()
    controls = doc.find("controls")
    content = controls.find(".//control[@id='9000']/content")
    if search:
        content.insert(0, ET.fromstring(
            '<item><label>$LOCALIZE[3]</label><onclick>Dialog.Close(1107,true)</onclick>'
            '<onclick>RunScript(skin.abyss,search)</onclick></item>'))
    icons = {"Quit()": "LogOut", "Powerdown()": "Power", "Suspend()": "Moon", "Hibernate()": "Clock3",
             "Reset()": "RotateCcw", "RestartInto()": "HardDrive", "System.LogOff": "LogOut",
             "mastermode": "Lock", "InhibitIdleShutdown(true)": "TimerOff", "InhibitIdleShutdown(false)": "Clock3",
             "AlarmClock(shutdowntimer,Shutdown())": "AlarmClock", "CancelAlarm(shutdowntimer)": "TimerOff"}
    for item in content.findall("item"):
        command = item.findall("onclick")[-1].text
        ET.SubElement(item, "icon").text = "abyss/" + ("Search" if search else icons.get(command, "Power")) + ".png"
    if not search:
        if variant.POWER_CHOICES:
            variant.power_choices(content)
        return power_dialog(content)

    # The platform determines how many actions exist. Limit only the viewport.
    body = img("colors/white.png", 0, 0, "100%", "100%", "AD030809")
    for n in range(1, 13):
        test = (f"Integer.IsEqual(Container(9000).NumItems,{n})" if n < 12 else
                "Integer.IsGreater(Container(9000).NumItems,11)")
        h = 124+n*68
        y = (1080-h)//2
        body += img("sheet", 586, y, 749, h, test=test, border=22)
    offsets = "".join(f'<animation effect="slide" end="0,{(12-n)*34}" time="0" '
                      f'condition="Integer.IsEqual(Container(9000).NumItems,{n})">Conditional</animation>'
                      for n in range(1, 12))
    head = heading(137, 70, 9000, 9000, close=9001)
    rows = nav(0, 9001, 9000, 9000) + motion(220)
    for focus in (False, True):
        kind = "focusedlayout" if focus else "itemlayout"
        line = img("round", 634, 30, 8, 8, WHITE) if focus else ""
        line += img("$INFO[ListItem.Icon]", 1, 21, 25, 25, WHITE if focus else MUTED)
        line += label("$INFO[ListItem.Label]", 46, 0, 599, 68, 22, WHITE if focus else MUTED)
        line += img("ChevronRight", 655, 25, 18, 18, MUTED)
        line += img("colors/white.png", 0, 67, 673, 1, "11C1DFD5")
        rows += f'<{kind} width="676" height="68">{line}</{kind}>'
    listing = control("list", 622, 163, 676, 816, rows + ET.tostring(content, encoding="unicode"), 9000)
    controls.clear()
    controls.append(ET.fromstring(group(body + group(offsets + head + listing))))
    return ET.tostring(doc, encoding="unicode")
