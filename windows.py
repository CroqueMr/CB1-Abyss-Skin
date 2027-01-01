# SPDX-License-Identifier: GPL-2.0-or-later
"""Skin the native Kodi windows without rebuilding their input graphs."""
from copy import deepcopy
from xml.etree import ElementTree as ET

import variant
import library
import media
import preferences
from layout import (CLOCK_FORMATS, MUTED, PROFILE_VISIBLE, WHITE, back_button, clock_face, divider, group,
                    header_clock, img, label, profile_backdrop, rail_edge)

# The startup redirect and the player overlay keep their own include graphs.
NATIVE = {"Startup", "DialogPlayerProcessInfo"}
INK = {"button_focus": "CB1Tool", "button_alt_focus": "CB1Active", "blue": WHITE,
       "selected": "CB1Tool", "white": WHITE, "grey": MUTED,
       "dialog_tint": "FC10171A", "dialog_header_tint": "FC10171A",
       "primary_background": "FFFFFFFF", "secondary_background": "0CFFFFFF",
       "text_shadow": "24000000", "bg_image": "FF505456", "bg_overlay": "18FFFFFF"}
FONTS = {"font10": 18, "font12": 21, "font13": 23, "font14": 25, "font27": 22,
         "font32": 27, "font37": 32, "font45": 36, "font_clock": 23,
         "font23_narrow": 19, "font25_narrow": 20, "font27_narrow": 21}
BLOCKS = {"lists/focus.png", "buttons/button-fo.png", "buttons/dialogbutton-fo.png",
          "buttons/roundbutton-fo.png", "osd/fullscreen/buttons/button-fo.png"}
BACKS = {"dialogs/dialog-bg.png", "dialogs/dialog-bg-nobo.png", "lists/panel-mediamenu.png",
         "osd/buffer-bg.png"}
BUTTONS = {"buttons/button-nofo.png", "buttons/dialogbutton-nofo.png"}


def put(node, key, value):
    child = node.find(key)
    if child is None:
        child = ET.SubElement(node, key)
    child.text = value
    return child


def surface(node, colour, radius=12):
    node.text = "abyss/corner.png"
    node.set("border", str(radius))
    node.set("colordiffuse", colour)


def place(node, **fields):
    for key, value in fields.items():
        put(node, key, str(value))
    return node


def settings_page(doc, title):
    controls = doc.find("controls")
    frame = ET.fromstring("<controls>" + preferences.settings_frame(title) + "</controls>")
    # Keep Kodi's lists, actions and visibility rules in their native groups.
    controls[:] = list(frame) + controls.findall("control[@type='group']")
    controls.append(ET.fromstring(back_button(9000)))
    return controls


def profile_settings(doc):
    controls = settings_page(doc, 13200)
    right, side = controls.findall("control[@type='group']")
    place(right, left=548, top=148, width=1257, height=794)
    for decoration in right.findall("control[@type='image']"):
        right.remove(decoration)
    panel = right.find("control[@id='2']")
    place(panel, left=0, top=0, bottom=0, onback=9000)
    general = right.find("control[@id='9001']")
    place(general, top=0, onback=9000)
    for row in general.findall("control"):
        place(row, width=1257, height=64, font="abyss21", textoffsetx=18, textcolor="CB1Text")
        if row.get("id") == "4":
            row.extend(ET.fromstring("<radio>" + preferences.switches(1186, 19) + "</radio>"))
    side.remove(side.find("include[@content='ContentPanel']"))
    menu = side.find("control[@id='9000']")
    place(menu, left=116, top=148, width=353, height=132, onup=8320, onleft=8320)
    for layout in menu.findall("itemlayout") + menu.findall("focusedlayout"):
        layout.attrib.update(width="353", height="66")
        focused = layout.tag == "focusedlayout"
        row = ""
        if focused:
            row += img("corner", 0, 1, 353, 62, "CB1Active", "!Control.HasFocus(9000)", border=12)
            row += img("corner", 0, 1, 353, 62, "CB1Focus", "Control.HasFocus(9000)", border=12)
        for cid, icon in ((1, "Cog"), (2, "Users")):
            row += img(icon, 16, 20, 24, 24, "CB1Muted", f"String.IsEqual(ListItem.Label,$LOCALIZE[{128 if cid == 1 else 13200}])")
        row += label("$INFO[ListItem.Label]", 55, 0, 280, 64, 21, "CB1FocusText" if focused else "CB1Text")
        layout[:] = ET.fromstring("<row>" + row + "</row>")[:]


def event_log(doc):
    controls = settings_page(doc, 31067)
    listing = controls.find(".//control[@id='50']")
    place(listing, left=548, top=148, right=115, bottom=140, onback=9000)
    for layout in listing.findall("itemlayout") + listing.findall("focusedlayout"):
        layout.set("height", "132")
        for child in layout.findall("control"):
            ET.SubElement(child, "visible").text = "Integer.IsGreater(Container(50).NumItems,0)"
        focused = layout.tag == "focusedlayout"
        for image in layout.findall("control[@type='image']"):
            if image.findtext("texture") == "lists/focus.png":
                surface(image.find("texture"), "CB1Focus")
                place(image, top=2, bottom=2)
            else:
                place(image, left=18, top=20, width=92, height=92, aspectratio="keep")
                image.remove(image.find("bordertexture"))
                image.remove(image.find("bordersize"))
        title, stamp = layout.findall("control[@type='label']")
        place(title, left=130, top=14, right=340, font="abyss23", textcolor="CB1FocusText" if focused else "CB1Text")
        place(stamp, top=14, right=22, font="abyss18", textcolor="CB1Muted")
        place(layout.find("control[@type='textbox']"), left=130, top=54, height=65, font="abyss19",
              textcolor="CB1Text" if focused else "CB1Muted")
    side = controls.find(".//control[@id='9000']/..")
    side.remove(side.find("include[@content='ContentPanel']"))
    side.remove(side.find("control[@type='image']"))
    menu = side.find("control[@id='9000']")
    place(menu, left=116, top=148, width=353, height=780, itemgap=4, onup=8320, onleft=8320)
    for row in menu.findall("control"):
        place(row, width=353, height=64, aligny="center", textoffsetx=18, textoffsety=0,
              font="abyss21", textcolor="CB1Text")
        if row.get("id") == "22":
            row.extend(ET.fromstring("<radio>" + preferences.switches(287, 19) + "</radio>"))
            put(row, "textwidth", "276")
    bar = controls.find(".//control[@id='60']")
    place(bar, right=91, top=148, bottom=140, width=5, showonepage="false", onback=9000)
    bar.remove(bar.find("animation"))
    for key, ink in (("texturesliderbackground", "CB1Rule"), ("texturesliderbar", "CB1Muted"),
                     ("texturesliderbarfocus", "CB1Tool")):
        put(bar, key, "colors/white.png").attrib = {"colordiffuse": ink}
    empty = "Integer.IsEqual(Container(50).NumItems,0)"
    controls.append(ET.fromstring(img("History", 1146, 452, 60, 60, "CB1Muted", empty)))
    controls.append(ET.fromstring(label(2080, 548, 532, 1257, 48, 23, MUTED, "center", empty)))


def inset_dialog_actions(panel):
    # The stock 300 px action artwork includes transparent side padding.
    # Preserve the gutter when replacing it with a solid focus surface.
    width = panel.findtext("width", "")
    if not width.isdigit():
        return
    for rail in panel.findall("control[@type='grouplist']"):
        buttons = rail.findall("include[@content='DefaultDialogButton']")
        left = rail.findtext("left", "")
        if not buttons or not left.isdigit() or rail.findtext("orientation") == "horizontal":
            continue
        if rail.find("control") is not None or any(b.find("param[@name='width']") is not None for b in buttons):
            continue
        # Only the standard sidebars are flush with the edge or 10 px short.
        if int(width) - int(left) not in (300, 310):
            continue
        inset, button_width = 20, 260
        put(rail, "left", str(int(width) - inset - button_width))
        put(rail, "width", str(button_width))
        for button in buttons:
            ET.SubElement(button, "param", name="width", value=str(button_width))


def dialog_navigation(root):
    # Pass a return destination through the shared header, since both the
    # action rail and the list ID depend on the dialog using it.
    for panel in root.findall(".//include[@content='DialogBackgroundCommons']/.."):
        frame = panel.find("include[@content='DialogBackgroundCommons']")
        target = None
        for rail in panel.findall(".//control[@type='grouplist']"):
            action = rail.find("include[@content='DefaultDialogButton']")
            if action is None and rail.find("include[@content='AbyssConfirmButton']") is None:
                continue
            cid = rail.get("id")
            if rail.findtext("onup") not in (None, cid):
                continue
            put(rail, "onup", "22003")
            target = cid or action.find("param[@name='id']").get("value")
            break
        if root.get("name") == "SettingsDialogLayout":
            target = "11100"
            put(panel.find(".//control[@id='11100']"), "onright", "22003")
        elif panel.find("control[@id='3000']") is not None and root.findtext("defaultcontrol") == "1000":
            target = "1000"
            put(root.find(".//control[@id='1000']"), "onright", "22003")
        elif panel.find("control[@id='4']") is not None and root.findtext("defaultcontrol") == "21":
            target = "23"
            put(panel.find("control[@type='grouplist']"), "onup", "22003")
        elif panel.find(".//include/param[@name='id'][@value='9901']") is not None:
            target = "9901"
            action = panel.find(".//include/param[@name='id'][@value='9901']/..")
            ET.SubElement(action, "param", name="header_focus", value="22003")
        if target:
            ET.SubElement(frame, "param", name="close_return", value=target)
            for listing in panel.findall("control[@type='list']") + panel.findall("control[@type='fixedlist']"):
                if listing.findtext("onup") == listing.get("id"):
                    put(listing, "onup", "22003")


def style(root):
    dialog_navigation(root)
    for node in root.iter():
        value = node.text or ""
        if node.tag.endswith("color") or node.tag == "backgroundcolor":
            node.text = INK.get(value, value)
        if node.tag == "font" and value in FONTS:
            node.text = "abyss" + str(FONTS[value])
        if node.tag == "param" and node.get("value") and "[COLOR button_focus]" in node.get("value"):
            node.set("value", node.get("value").replace("[COLOR button_focus]", "[COLOR " + MUTED + "]"))
        if node.tag == "param" and node.get("name") == "font" and node.get("value") in FONTS:
            node.set("value", "abyss" + str(FONTS[node.get("value")]))
        if node.tag in ("label", "label2", "altlabel"):
            node.text = value.replace("[COLOR button_focus]", "[COLOR " + WHITE + "]")
        if "texture" not in node.tag:
            continue
        colour = node.get("colordiffuse")
        if colour in INK:
            node.set("colordiffuse", INK[colour])
        if value == "lists/panel.png":
            node.text = "colors/white.png"
            node.set("colordiffuse", "76080D0F")
        elif value in BACKS or (colour == "dialog_tint" and value == "colors/white.png"):
            surface(node, "FC10171A")
        elif value in BLOCKS:
            surface(node, "CB1Focus" if "focus" in node.tag else "06FFFFFF", 8)
        elif value in BUTTONS:
            surface(node, "0BFFFFFF", 8)
        elif value == "dialogs/separator-grey.png":
            node.text = "colors/white.png"
            node.set("colordiffuse", "1AFFFFFF")
        elif value == "frame/InfoBar.png":
            node.text = "abyss/fadeup.png"
            node.set("colordiffuse", "80FFFFFF")
        elif colour == "primary_background" and value.startswith("special://skin/extras/backgrounds/"):
            node.text = "abyss/panel.png"
        elif value == "colors/black.png" and colour == "80FFFFFF":
            node.set("colordiffuse", "A6FFFFFF")
    # A translucent focus surface over a playing video lets the frame
    # colour obscure the focused text. Retain the dialog surface instead.
    for parent in root.findall(".//texturefocus/.."):
        idle = parent.find("texturenofocus")
        focus = parent.find("texturefocus")
        if idle is not None and idle.get("colordiffuse") == "FC10171A" and focus.text == "abyss/corner.png":
            surface(focus, "FC10171A")
    for item in root.iter("control"):
        kind = item.get("type")
        if kind == "group":
            inset_dialog_actions(item)
        if kind == "grouplist" and item.find("include[@content='DefaultDialogButton']") is not None:
            # Estuary overlaps the transparent margins on 100 px button art.
            # The solid focus surfaces need a real gap instead.
            put(item, "itemgap", "10")
        if kind in {"button", "togglebutton", "radiobutton", "edit", "spincontrolex"}:
            if item.find("font") is None and item.find("include") is None:
                put(item, "font", "abyss22")
            if item.find("focusedcolor") is None:
                put(item, "focusedcolor", "CB1FocusText")
            if item.find("texturefocus") is None and item.find("include") is None:
                surface(ET.SubElement(item, "texturefocus"), "CB1Focus", 8)
                if item.find("texturenofocus") is None:
                    put(item, "texturenofocus", "")
        if kind in {"label", "textbox", "fadelabel"}:
            if item.find("font") is None and item.find("include") is None:
                put(item, "font", "abyss23")
        if kind in {"list", "grouplist", "panel", "wraplist", "fixedlist"} and item.find("scrolltime") is None:
            ET.SubElement(item, "scrolltime", tween="circle", easing="out").text = "210"
    for focused in root.iter("focusedlayout"):
        for item in focused.iter("control"):
            if item.get("type") == "label" and item.findtext("textcolor", WHITE) in (WHITE, MUTED, "white", "grey"):
                put(item, "textcolor", "CB1FocusText")
            if item.get("type") == "image" and item.findtext("texture") == "abyss/corner.png":
                texture = item.find("texture")
                if texture.get("colordiffuse") == "06FFFFFF":
                    texture.set("colordiffuse", "CB1Focus")
    name = root.get("name")
    if name == "TopBarLabels":
        put(root, "left", "95")
        put(root, "top", "13")
    elif name == "TopBar":
        sub = root.find(".//control[@id='18900']")
        put(sub, "top", "66")
        put(sub, "left", "96")
        put(sub, "font", "abyss17")
        put(sub, "textcolor", MUTED)
        rail = root.find(".//control[@type='grouplist'][right='20']")
        if rail is not None:
            put(rail, "right", "46")
            identity = rail.find("control/control[label='$INFO[System.ProfileName]']/..")
            if identity is not None:
                put(identity, "visible", f"[{PROFILE_VISIBLE}] + !Player.HasMedia")
                put(identity, "width", "340")
                # The native rail supplies a 10 px gap before the clock.
                identity.insert(list(identity).index(identity.find("control")), ET.fromstring(profile_backdrop(350, 23)))
                name_label = identity.find("control[@type='label']")
                name_label.remove(name_label.find("visible"))
                put(name_label, "left", "30")
                put(name_label, "top", "23")
                put(name_label, "width", "252").attrib.clear()
                put(name_label, "height", "48")
                put(name_label, "font", "abyss19")
                avatar = identity.find("control[@type='image']")
                put(avatar, "top", "35")
                put(avatar, "left", "294")
                put(avatar, "width", "24")
                put(avatar, "height", "24")
                identity.append(ET.fromstring(img("Users", 294, 35, 24, 24, WHITE,
                                                  "!Skin.HasSetting(show_profileavatar)")))
            clock = rail.find("control[label='$INFO[System.Time]']")
            if clock is not None:
                for width, test in CLOCK_FORMATS:
                    face = clock_face(width, width, 23, "", False)
                    capsule = ET.fromstring(group(face, test, w=width, h=200))
                    capsule.extend(clock.findall("animation"))
                    rail.insert(list(rail).index(clock), capsule)
                rail.remove(clock)
    elif name == "FileManagerPanel":
        put(root.find("definition/control"), "onup", "8320")
    elif name == "PVRSideBar":
        # The nested shortcut row handles Back before the outer media menu.
        row = root.find(".//control[@id='6056']")
        if row is not None:
            put(row, "onback", "50")
    elif name == "MediaMenuCommon":
        backdrop = root.findall("control[@type='image']")[1]
        put(backdrop, "width", "520")
        put(backdrop, "texture", "colors/white.png").attrib = {"colordiffuse": "CB1Bottom"}
        at = list(root).index(backdrop) + 1
        root.insert(at, ET.fromstring(img("sheet-wash", 0, 0, 520, "100%", "CB1Top", flipx=True)))
        root.insert(at+1, ET.fromstring(rail_edge(519, "100%")))
    elif name == "MediaMenuItemsCommon":
        for key in ("texturefocus", "alttexturefocus"):
            surface(root.find(key), "CB1Focus", 12)
        put(root, "textcolor", "FFCFD1D8")
        put(root, "focusedcolor", "CB1FocusText")
        put(root, "width", "467")
        put(root, "height", "65")
        put(root, "textoffsetx", "21")
        put(root, "font", "abyss21")
    elif name == "MediaMenuLabelCommon":
        put(root, "height", "58")
        put(root, "font", "abyss18")
        put(root, "textcolor", "FFA9ACB7")
    elif name == "BreadcrumbsLabel":
        put(root, "font", "abyss32")
    elif name == "ColoredBackgroundImages":
        base = root.find("control[@type='image']")
        wash = deepcopy(base)
        put(base, "texture", "colors/white.png").attrib = {"colordiffuse": "CB1Bottom"}
        put(wash, "texture", "abyss/sheet-wash.png").attrib = {"colordiffuse": "CB1Top"}
        root.insert(list(root).index(base)+1, wash)
    elif name == "SettingsDialogLayout":
        # The number of rows depends on the stream. Let Kodi's own list
        # place the bottom cap after the last visible action.
        root.find("param[@name='height']").text = "590"
        frame = root.find("definition/control")
        body = frame.find("control[@id='11000']")
        body.insert(0, ET.fromstring(img("colors/white.png", 0, -16, "$PARAM[width]", 17, "CB1Panel")))
        rows = body.find("control[@id='11100']")
        rows.append(ET.fromstring(img("corner", 0, 0, "$PARAM[width]", 22, "CB1Panel", border="12,0,12,12")))
        # NumItems excludes disabled rows. Stream selection always paints all
        # three buttons, including single streams and unavailable subtitles.
        streams = "String.IsEqual(Window(Home).Property(settingsdialog_content),streamselection)"
        for n in range(1, 10):
            test = (f"Integer.IsEqual(Container(11100).NumItems,{n})" if n < 9
                    else "Integer.IsGreater(Container(11100).NumItems,8)")
            test = f"{streams} | {test}" if n == 3 else f"!{streams} + {test}"
            for side in ("left", "right"):
                edge = ET.fromstring(img("colors/white.png", 0, -16, 1, 16+64*n, "CB1Edge", test))
                edge.find("left").tag = side
                body.append(edge)
    elif name == "DialogSettingButton":
        root.find("param[@name='height']").text = "64"
        root.find("param[@name='textoffsetx']").text = "36"
        row = root.find("definition")
        put(row, "font", "abyss22")
        put(row, "textcolor", "CB1Text")
        put(row, "focusedcolor", "CB1FocusText")
        for key, ink in (("texturefocus", "CB1Focus"), ("texturenofocus", "CB1Panel")):
            put(row, key, "colors/white.png").attrib = {"colordiffuse": ink}
    elif name == "ContentPanel":
        panel = root.find(".//control[@type='image']")
        put(panel, "bordertexture", "")
        panel.find("texture").set("colordiffuse", "33000000")
    elif name == "ListThumbInfoPanel":
        for image in root.findall(".//control[@type='image']"):
            if image.findtext("texture") != "$VAR[IconWallThumbVar]" or image.findtext("height") != "470":
                continue
            # Reserve the large artwork area for real covers, not stock icons.
            icon = deepcopy(image)
            put(icon, "left", "214")
            put(icon, "width", "172")
            put(icon, "height", "172")
            put(icon, "top", "331")
            icon.find("texture").set("colordiffuse", "B9FFFFFF")
            # Kodi populates Art(thumb) with e.g. DefaultMusicPlaylists.png
            # even when the folder does not have any actual cover.
            stock = ("[String.IsEmpty(ListItem.Art(thumb)) | String.StartsWith(ListItem.Art(thumb),Default)]"
                     " + String.IsEmpty(ListItem.Art(poster)) + String.IsEmpty(ListItem.Art(cover))")
            ET.SubElement(icon, "visible").text = stock
            ET.SubElement(image, "visible").text = f"![{stock}]"
            root.find(".//control[@type='group']").append(icon)
    elif name == "DefaultDialogButton":
        root.find("param[@name='height']").text = "62"
        root.find("param[@name='font']").text = "abyss21"
        item = root.find("definition/control")
        put(item, "onup", "$PARAM[header_focus]")
        put(item, "aligny", "center")
        put(item, "textcolor", "CB1Text")
        put(item, "focusedcolor", "CB1FocusText")
        surface(item.find("texturefocus"), "CB1Focus")
        surface(item.find("texturenofocus"), "CB1Active")
    elif name == "PlaylistWindowButton":
        item = root.find("definition/control")
        place(item, height=64, aligny="center", textoffsetx=18, textoffsety=0, font="abyss21",
              textcolor="CB1Text", focusedcolor="CB1FocusText")
    elif name == "DefaultDialogSelectLayout":
        panel = root.find("control")
        # Keep the native sidebar and extra controls for format notes and multi-select.
        rule = panel.find("control[@type='image']")
        for key, value in (("left", "926"), ("width", "1"), ("top", "98"), ("bottom", "28")):
            put(rule, key, value)
        put(rule, "texture", "colors/white.png").attrib = {"colordiffuse": "CB1Rule"}
        sidebar = panel.find("control[@id='9001']")
        put(sidebar, "left", "946")
        put(sidebar, "top", "100")
        put(sidebar, "itemgap", "10")
        for button in sidebar.findall("include"):
            variant.selector_button(button)
            for name, value in (("width", "252"), ("height", "62"), ("font", "abyss21")):
                if button.find(f"param[@name='{name}']") is None:
                    ET.SubElement(button, "param", name=name, value=value)
        note = sidebar.find("control[@id='9010']")
        if note is not None:
            place(note, width="252", height="230", left="0", textcolor="CB1Muted")
        put(panel.find("control[@type='label']"), "textcolor", "CB1Muted")
        scroll = panel.find("control[@id='61']")
        put(scroll, "left", "916")
        put(scroll, "width", "6")
        for key, role in (("texturesliderbackground", "CB1Rule"), ("texturesliderbar", "CB1Muted"),
                          ("texturesliderbarfocus", "CB1Tool")):
            put(scroll, key, "colors/white.png").attrib = {"colordiffuse": role}
        simple = panel.find("control[@id='3']/include")
        fontcolor = simple.find("param[@name='fontcolor']")
        if fontcolor is not None:
            fontcolor.set("value", "CB1Text")
        ET.SubElement(simple, "param", name="checkmark", value="true")
        ET.SubElement(simple, "param", name="endgap", value="53")
        selected_rows(panel.find("control[@id='6']"), "53", "ListItem.IsSelected")
    elif name == "DefaultSimpleListLayout":
        root.find("param[@name='font']").text = "abyss23"
        root.find("param[@name='fontcolor']").text = "CB1Muted"
        for key, value in (("checkmark", "false"), ("endgap", "20")):
            param = ET.Element("param", name=key)
            param.text = value
            root.insert(0, param)
        selected_rows(root.find("definition"), "$PARAM[endgap]", "$PARAM[checkmark] + ListItem.IsSelected")
    elif name == "DialogBackgroundCommons":
        ET.SubElement(root.find("include"), "param", name="close_return", value="$PARAM[close_return]")
    elif name == "DialogBackground":
        panel = root.find("control")
        header, body = panel.findall("control[@type='image']")[:2]
        put(body, "top", "0")
        surface(body.find("texture"), "CB1Panel", 22)
        title = panel.find("control[@type='label']")
        put(title, "font", "abyss27")
        put(title, "textcolor", "CB1Text")
        put(title, "shadowcolor", "00000000")
        close = panel.find("control[@type='radiobutton']")
        touch = panel.find("control[@type='button'][visible='Skin.HasSetting(touchmode)']")
        for button in (close, touch):
            button.set("id", "22003")
            place(button, right=22, ondown="$PARAM[close_return]", onleft="$PARAM[close_return]",
                  label="$LOCALIZE[15067]", textcolor="00FFFFFF", focusedcolor="00FFFFFF")
            surface(button.find("texturefocus"), "CB1Focus")
        # Keep the native touch hit box. The icon is identical in either mode.
        put(touch, "texturenofocus", "")
        glyph = ET.fromstring(img("X", 0, 23, 25, 25, "CB1Text", "Skin.HasSetting(touchmode)"))
        glyph.remove(glyph.find("left"))
        put(glyph, "right", "34")
        panel.append(glyph)
        for key in ("radiowidth", "radioheight"):
            put(close, key, "25")
        for key in ("radioposx", "radioposy"):
            put(close, key, "12")
        for texture in close:
            if texture.tag.startswith("textureradio"):
                texture.text = "abyss/X.png"
                texture.set("colordiffuse", "CB1Muted" if "nofocus" in texture.tag else "CB1FocusText")
        # A fine divider replaces the separate coloured header.
        panel.remove(header)
        put(header, "top", "69")
        put(header, "height", "1")
        header.find("texture").set("colordiffuse", "CB1Rule")
        panel.insert(list(panel).index(body)+1, header)



def shelf_header():
    head = library.backdrop() + img(variant.BRAND, 116, 43, 117, 34, aspect="keep")
    head += img("ChevronRight", 262, 50, 20, 20, "CB1Muted")
    for test, title in (("pictures", 1213), ("videoplaylist", 31065), ("musicplaylist", 31066), ("music", 2), ("favouritesbrowser", 1036)):
        head += label(title, 309, 30, 1200, 60, 25, "CB1Text", test=f"Window.IsActive({test})")
    head += header_clock(right=1804, y=36)
    head += divider(116, 118, 1688) + divider(116, 960, 1688)
    head += img("ArrowLeft", 116, 1000, 23, 23, "CB1Muted", "!Window.IsActive(favouritesbrowser)")
    head += label(33063, 155, 985, 430, 52, 20, "CB1Muted", test="!Window.IsActive(favouritesbrowser)")
    head += label("$INFO[Container.CurrentItem]   /   $INFO[Container.NumItems]", 1484, 985, 296, 52,
                  20, "CB1Text", "right", "Integer.IsGreater(Container.CurrentItem,0)")
    return head


def picture(x, y, w, h):
    # A local photo may have no thumb when picture thumbnail generation is off.
    # Never open a folder, video or arbitrary plugin path as an image.
    fallback = ("String.IsEmpty(ListItem.Art(thumb)) + !ListItem.IsFolder + "
                "String.IsEqual(ListItem.Icon,DefaultPicture.png) + String.IsEmpty(Container.PluginName)")
    result = img("$INFO[ListItem.Art(thumb)]", x, y, w, h, aspect="keep")
    result += img("$INFO[ListItem.FileNameAndPath]", x, y, w, h, test=fallback, aspect="keep",
                  extra="<fadetime>150</fadetime>").replace("<texture ", '<texture background="true" ')
    return result.replace('align="left"', 'align="center"')


def picture_strip(variants):
    # Keep Kodi's Shift container, remote bindings, page control and timing.
    source = variants["AbyssNativeView_53_Shift"]
    strip = deepcopy(source.find(".//control[@id='53']"))
    for attr, value in (("left", "116"), ("top", "755"), ("width", "1688"), ("height", "175")):
        put(strip, attr, value)
    for row in (strip.find("itemlayout"), strip.find("focusedlayout")):
        row.clear()
        row.set("width", "244")
        tile = img("corner", 0, 0, 224, 142, "0DFFFFFF", border=12)
        tile += img("FolderOpen", 89, 48, 46, 46, "CB1Muted", "ListItem.IsFolder")
        tile += picture(0, 0, 224, 142)
        if row.tag == "focusedlayout":
            tile += img("corner", 0, 153, 224, 4, "CB1Tool", "Control.HasFocus(53)", border=2)
        else:
            tile += img("corner", 0, 0, 224, 142, "57000000", border=12)
        row.extend(ET.fromstring("<tile>" + tile + "</tile>"))

    view = shelf_header()
    view += picture(116, 161, 1060, 545)
    view += img("FolderOpen", 565, 355, 154, 154, "CB1Muted", "ListItem.IsFolder")
    view += label("[B]$INFO[ListItem.Label][/B]", 1230, 298, 572, 62, 32, "CB1Text", extra="<scroll>true</scroll>")
    view += divider(1230, 387, 574)
    for k, (icon, field) in enumerate((("Images", "PictureResolution"), ("Calendar", "Date"), ("HardDrive", "Size"))):
        test = f"!String.IsEmpty(ListItem.{field}) + !ListItem.IsFolder"
        view += img(icon, 1230, 423+54*k, 25, 25, "CB1Muted", test)
        view += label(f"$INFO[ListItem.{field}]", 1275, 407+54*k, 528, 56, 22, "CB1Muted", test=test)
    host = ET.fromstring('<include name="AbyssPictureStrip">' + group(view, "Control.IsVisible(53)") + '</include>')
    for animation in reversed(source.findall(".//control[@type='group']/animation")):
        host.find("control").insert(0, deepcopy(animation))
    host.append(strip)
    variants["AbyssPictureStrip"] = host


def shelf_view(doc, variants, window):
    """Reuse the wide list, its scrollbars and native view switching for photos and queues."""
    pictures = window == "MyPics"
    if pictures:
        picture_strip(variants)
    fallback = "!Control.IsVisible(55)" + (" + !Control.IsVisible(53)" if pictures else "")
    for node in list(doc.iter("control")):
        for index, ref in enumerate(list(node)):
            if ref.tag != "include":
                continue
            key = ref.get("content") or ref.text
            if key == "AbyssNativeView_55_WideList":
                ref.text = "AbyssShelfList"
            elif pictures and key == "AbyssNativeView_53_Shift":
                ref.text = "AbyssPictureStrip"
            elif key in ("AbyssNativeListThumbInfoPanel", "AbyssNativeTopBar", "AbyssNativeBottomBar",
                         "AbyssNativeMediaFlags"):
                name = f"Abyss{window}{key.removeprefix('AbyssNative')}{index}"
                wrapper = ET.fromstring(f'<include name="{name}"><control type="group"><visible>{fallback}</visible></control></include>')
                wrapper.find("control").append(ref)
                variants[name] = wrapper
                node[index] = ET.fromstring(f"<include>{name}</include>")
    if "AbyssShelfList" in variants:
        return

    template = deepcopy(variants["AbyssNativeView_55_WideList"])
    template.set("name", "AbyssShelfList")
    variants["AbyssShelfList"] = template
    parent = template.find("definition/control")
    listing = parent.find("control[@id='55']")
    for key, value in (("left", "727"), ("right", "116"), ("top", "164"), ("bottom", "168")):
        put(listing, key, value)
    for child in list(listing):
        if child.tag in ("itemlayout", "focusedlayout"):
            listing.remove(child)

    photos = "Window.IsActive(pictures)"
    music = "Window.IsActive(musicplaylist)"
    movies = "Window.IsActive(videoplaylist)"
    has_media = "!String.IsEmpty(ListItem.Label) + !String.IsEqual(ListItem.Label,-) + !String.IsEqual(ListItem.Label,..)"
    library = "Window.IsActive(music)"
    playing = "ListItem.IsPlaying"
    track = music + " + !String.IsEmpty(ListItem.Title)"
    rows_visible = f"Integer.IsGreater(Container.NumItems,0) | {photos} | {library}"
    for focused in (False, True):
        kind = "focusedlayout" if focused else "itemlayout"
        row = divider(22, 67, 1033)
        if focused:
            row += img("corner", 0, 1, 1077, 66, "CB1Focus", "Control.HasFocus(55)", border=12)
        row += img("$INFO[ListItem.Icon]", 22, 20, 28, 28, test=photos + " | " + library, aspect="keep")
        row += img("Play", 24, 21, 25, 25, "CB1Tool", "!" + photos + " + !" + library + " + " + playing)
        row += label("$INFO[ListItem.CurrentItem]", 7, 0, 60, 68, 18, "CB1Muted", "center",
                     "!" + photos + " + !" + library + " + !" + playing)
        row += label(31738, 69, 0, 773, 68, 23, "CB1Text", test="ListItem.IsParentFolder")
        for field, test in (("Title", track), ("Label", f"![{track}] + !ListItem.IsParentFolder")):
            row += label(f"$INFO[ListItem.{field}]", 69, 0, 773, 68, 23, "CB1Text", test=test,
                         extra="<scroll>true</scroll>" if focused else "")
        row += label("$VAR[ListLabel2Var]", 854, 0, 200, 68, 19, "CB1Muted", "right")
        listing.append(ET.fromstring(f'<{kind} height="68">{group(row, rows_visible, w=1077, h=68)}</{kind}>'))

    head = divider(678, 162, 1, 750)
    head += label("$INFO[Container.SortMethod]", 750, 985, 650, 52, 20, "CB1Muted", test=photos + " | " + library)
    head += label("$INFO[Container.TotalTime]", 750, 985, 650, 52, 20, "CB1Muted", test=movies + " | " + music)
    stock = "[String.IsEmpty(ListItem.Art(thumb)) | String.StartsWith(ListItem.Art(thumb),Default)]"
    for test, icon in ((photos, "Images"), (movies, "ListVideo"), (music, "ListOrdered"), (library, "Disc3")):
        head += img(icon, 312, 392, 114, 114, "CB1Muted", test + " + " + stock)
    head += group(picture(124, 170, 490, 547), "!" + stock)
    for field, test in (("Title", track), ("Label", f"![{track}]")):
        head += label(f"[B]$INFO[ListItem.{field}][/B]", 116, 744, 508, 55, 26, "CB1Text", "center",
                      has_media + " + " + test, extra="<scroll>true</scroll>")
    head += label("$INFO[ListItem.Artist]", 116, 803, 508, 43, 21, "CB1Muted", "center", music)
    head += label("$INFO[ListItem.PictureResolution]", 116, 803, 508, 43, 21, "CB1Muted", "center", photos)
    head += label("$INFO[ListItem.Year]", 116, 803, 508, 43, 21, "CB1Muted", "center", movies)
    folder = f"[{library} | {photos}] + ListItem.IsParentFolder"
    head += label("$INFO[Container.FolderName]", 116, 744, 508, 55, 26, "CB1Text", "center", folder)
    head += label(504, 116, 803, 508, 43, 21, "CB1Muted", "center",
                  folder + " + Integer.IsEqual(Container.NumItems,0)")
    empty = f"[{music} | {movies}] + Integer.IsEqual(Container.NumItems,0)"
    placeholder = img("ListPlus", 912, 368, 96, 96, "CB1Tool")
    placeholder += label("[B]$LOCALIZE[31726][/B]  ·  $LOCALIZE[504]", 310, 493, 1300, 68, 32, "CB1Text", "center")
    placeholder += label("$LOCALIZE[31734]   ›   $LOCALIZE[13347]", 310, 583, 1300, 58, 23, "CB1Muted", "center")
    chrome = shelf_header()
    chrome += group(head, f"![{empty}]") + group(placeholder, empty)
    parent.insert(0, ET.fromstring(group(chrome)))


def empty_favourites(doc, variants):
    empty = doc.find("./controls/control[visible='Integer.IsEqual(Container.NumItems,0)']")
    top = empty.find("include[@content='AbyssNativeTopBar']")
    text = empty.find("control[@type='textbox']")
    text.remove(text.find("bottom"))
    for attr, value in (("top", "517"), ("height", "145"), ("left", "500"), ("width", "920")):
        put(text, attr, value)
    chrome = library.backdrop() + img("Heart", 911, 373, 98, 98, "CB1Tool")
    variants["AbyssNoFavourites"] = ET.fromstring(f'<include name="AbyssNoFavourites">{chrome}</include>')
    empty.remove(top)
    empty.insert(1, ET.fromstring("<include>AbyssNoFavourites</include>"))


def playback_settings(doc):
    """Style Kodi's shared settings dialog without replacing its setting templates."""
    panel = doc.find("./controls/control[@type='group']")
    put(panel, "top", "198")
    put(panel, "width", "1392")
    bg = panel.find("include[@content='DialogBackgroundCommons']")
    for key, value in (("width", "1392"), ("height", "684")):
        bg.find(f"param[@name='{key}']").set("value", value)
    # One surface and a divider between the native settings and dialog actions.
    line = panel.find("control[@type='image']")
    for key, value in (("left", "1106"), ("top", "100"), ("width", "1"), ("height", "554")):
        put(line, key, value)
    put(line, "texture", "colors/white.png").attrib = {"colordiffuse": "CB1Rule"}
    def place(cid, **values):
        control = panel.find(f"control[@id='{cid}']")
        for key, value in values.items():
            put(control, key, str(value))
        return control

    place(5, left=24, top=98, width=1054, height=558)
    for cid in (7, 8, 9, 12, 13, 14):
        row = place(cid, font="abyss21", height=62, textoffsetx=18, textcolor="CB1Text")
        put(row, "width", "1054")
        if cid == 8:
            row.extend(ET.fromstring("<radio>" + preferences.switches(986, 18) + "</radio>"))
        elif cid == 13:
            put(row, "textwidth", "726")
            put(row, "sliderheight", "22")
            for suffix, color in (("", "CB1Muted"), ("focus", "CB1Tool"), ("disabled", "disabled")):
                put(row, "texturesliderbar" + suffix, "abyss/slider-track.png").attrib = {"colordiffuse": color}
                put(row, "textureslidernib" + suffix, "abyss/slider-dot.png").attrib = {"colordiffuse": color}
    put(place(11, height=1, width=1054), "texture", "colors/white.png").attrib = {"colordiffuse": "CB1Rule"}
    bar = place(60, left=1088, top=98, width=5, height=558, showonepage="false")
    for key, ink in (("texturesliderbackground", "CB1Rule"), ("texturesliderbar", "CB1Muted"),
                     ("texturesliderbarfocus", "CB1Tool")):
        put(bar, key, "colors/white.png").attrib = {"colordiffuse": ink}
    sidebar = place(9000, left=1132, top=98, width=234, height=240, itemgap=10)
    for action in sidebar.findall("include"):
        for key, value in (("width", "234"), ("height", "62"), ("font", "abyss21")):
            ET.SubElement(action, "param", name=key, value=value)
    place(100, right=26, top=395, width=234, height=234)


def fit_selector(variants):
    """Fit the surface to a short list without duplicating any interactive control."""
    panel = variants["AbyssNativeDefaultDialogSelectLayout"].find("control")
    # Keep Kodi's full page for details, extra actions, LLDV and pagination.
    simple = ("Control.IsVisible(3) + !Control.IsVisible(8) + !Control.IsVisible(9)"
              + variant.SIMPLE_LIST)
    count = "Container(3).NumItems"
    compact = f"{simple} + Integer.IsGreater({count},0) + Integer.IsLess({count},9)"
    commons = deepcopy(variants["AbyssNativeDialogBackgroundCommons"])
    frame = deepcopy(variants["AbyssNativeDialogBackground"])
    panel.find("include").set("content", "AbyssSelectorCommons")
    commons.find("include").set("content", "AbyssSelectorFrame")
    for name, template in (("AbyssSelectorCommons", commons), ("AbyssSelectorFrame", frame)):
        template.set("name", name)
        variants[name] = template

    body = frame.find("control")
    surface = body.find("control[@type='image']")
    rule = panel.find("control[@type='image']")
    footer = panel.find("control[@type='label']")
    put(footer, "visible", f"{footer.findtext('visible', 'true')} + ![{compact}]")
    put(surface, "visible", f"![{compact}]")
    put(rule, "visible", f"![{compact}]")
    for rows in range(2, 9):
        condition = (f"{compact} + Integer.IsLess({count},3)" if rows == 2 else
                     f"{simple} + Integer.IsEqual({count},{rows})")
        height = 120 + 70 * rows
        for parent, original, size in ((body, surface, height), (panel, rule, height - 122)):
            background = deepcopy(original)
            background.remove(background.find("bottom"))
            put(background, "height", str(size))
            put(background, "visible", condition)
            parent.insert(list(parent).index(original), background)
        # Recenter the frame in the same render pass. Never animate between sizes.
        ET.SubElement(panel, "animation", effect="slide", end=f"0,{(750-height)//2}",
                      time="0", condition=condition).text = "Conditional"


def selected_rows(parent, inset, visible):
    # A tick stays on each chosen option when focus moves to another row.
    for kind in ("itemlayout", "focusedlayout"):
        row = parent.find(kind)
        ink = "CB1FocusText" if kind == "focusedlayout" else "CB1Tool"
        for text in row.findall(".//control[@type='label']"):
            put(text, "selectedcolor", ink)
            put(text, "right", inset)
        mark = ET.fromstring(img("Check", 0, 0, 27, 27, ink, visible))
        mark.remove(mark.find("left"))
        mark.remove(mark.find("top"))
        put(mark, "right", "17")
        put(mark, "centertop", "50%")
        row.append(mark)


def progress_bar(control):
    for tag, ink in (("texturebg", "CB1Rule"), ("midtexture", "CB1Tool")):
        put(control, tag, "colors/white.png").attrib = {"colordiffuse": ink}
    place(control, lefttexture="", righttexture="", overlaytexture="", height=7)


def background_progress(doc):
    # Kodi updates these three control IDs for background jobs. Keep the
    # percentage inside the panel, even with a long localized job title.
    panel = doc.find("controls/control")
    place(panel, right=42, top=30, width=590, height=126)
    for animation in panel.findall("animation"):
        animation.set("end", "0,-160")
    bg = panel.find("control[@type='image']")
    place(bg, left=0, top=0, width=590, height=126)
    surface(bg.find("texture"), "CB1Panel", 20)
    icon = panel.find("control[@type='group']")
    wheel, spinner = icon.findall("control")
    icon.remove(wheel)
    place(spinner, left=22, top=27, width=40, height=40)
    put(spinner, "texture", "abyss/loading.png").attrib = {"colordiffuse": "CB1Tool"}
    row = panel.find("control[@type='grouplist']")
    place(row, left=80, top=12, width=486, height=36, align="left")
    heading, percent = row.findall("control")
    for control, size, ink in ((heading, 400, "CB1Text"), (percent, 86, "CB1Tool")):
        control.find("width").attrib.clear()
        place(control, width=size, height=36, aligny="center", textcolor=ink, font="abyss21")
    place(percent, align="right", label="$INFO[Control.GetLabel(32),,%]")
    place(panel.find("control[@id='31']"), left=80, top=49, width=486, height=34, font="abyss18",
          textcolor="CB1Muted", align="left", aligny="center")
    progress_bar(place(panel.find("control[@id='32']"), left=24, top=97, width=542))


def confirmation(doc, button):
    # Kodi supplies the answers, visibility, default focus and timeout.
    panel = doc.find("./controls/control[@type='group']")
    put(panel, "height", "316")
    panel.find("include/param[@name='height']").set("value", "316")
    for cid, top, height in ((9, 90, 98), (20, 192, 14), (9000, 224, 60)):
        item = panel.find(f"control[@id='{cid}']")
        put(item, "left", "40")
        put(item, "width", "835")
        put(item, "top", str(top))
        put(item, "height", str(height))
    put(panel.find("control[@id='9']"), "textcolor", "FFD7DFE0")
    progress_bar(panel.find("control[@id='20']"))
    row = panel.find("control[@id='9000']")
    put(row, "align", "right")
    put(row, "itemgap", "16")
    for ref in row.findall("include[@content='DefaultDialogButton']"):
        ref.set("content", "AbyssConfirmButton")
    button.set("name", "AbyssConfirmButton")
    for name, value in (("width", "252"), ("height", "60"), ("font", "abyss22")):
        button.find(f"param[@name='{name}']").text = value
    item = button.find("definition/control")
    put(item, "textoffsetx", "0")
    put(item, "aligny", "center")
    put(item, "textcolor", "CB1Text")
    put(item, "focusedcolor", "CB1Accent")
    surface(item.find("texturefocus"), "CB1Focus")
    surface(item.find("texturenofocus"), "CB1Active")


def key_shape(key, width, height):
    native = key.find("include[.='KeyboardButton']")
    if native is not None:
        key.remove(native)
        put(key, "align", "center")
        put(key, "aligny", "center")
        put(key, "font", "abyss29")
    put(key, "width", str(width))
    put(key, "height", str(height))
    put(key, "textcolor", "CB1Text")
    put(key, "focusedcolor", "CB1FocusText")
    surface(put(key, "texturefocus", ""), "CB1Focus", 11)
    surface(put(key, "texturenofocus", ""), "CB1Active", 11)


def numeric_keyboard(doc):
    panel = doc.find("./controls/control")
    put(panel, "width", "650")
    panel.find("include/param[@name='width']").set("value", "650")
    field = panel.find("control[@type='image']")
    surface(field.find("texture"), "CB1Base")
    for item in (field, panel.find("control[@id='4']"), panel.find("control[@id='1']")):
        put(item, "left", "30")
        put(item, "width", "590")
    for column in panel.findall("control[@type='grouplist']"):
        digits = column.get("id") == "4000"
        put(column, "left", "30" if digits else "400")
        put(column, "top", "266")
        put(column, "height", "362")
        put(column, "itemgap", "10")
        for row in column.findall("control[@type='grouplist']"):
            put(row, "height", "83")
            put(row, "itemgap", "10")
        for key in column.iter("control"):
            if key is column or key.get("type") == "grouplist":
                continue
            if digits:
                key_shape(key, 110, 83)
                if key.get("type") == "radiobutton":
                    put(key, "radioposx", "37")
            else:
                key_shape(key, 220, 176)
                key.remove(key.find("angle"))


def keyboard(doc):
    """Style Kodi's actual keys. Kodi owns the layout, IME candidates and masked input."""
    panel = doc.find("./controls/control")
    shade, background, field, edge = panel.findall("control[@type='image']")
    put(shade, "texture", "colors/black.png").attrib = {"colordiffuse": "BFFFFFFF"}
    for node, x, y, w, h, color in ((background, 148, 198, 1624, 684, "CB1Panel"),
                                   (field, 200, 300, 1520, 76, "CB1Base")):
        for anchor in ("centerleft", "bottom"):
            if node.find(anchor) is not None:
                node.remove(node.find(anchor))
        for key, value in (("left", x), ("top", y), ("width", w), ("height", h)):
            put(node, key, str(value))
        surface(node.find("texture"), color, 18)
    panel.remove(edge)
    panel.insert(list(panel).index(field), ET.fromstring(img("Keyboard", 202, 242, 32, 32, "CB1Tool")))
    title = panel.find("control[@id='311']")
    title.remove(title.find("centerleft"))
    put(title, "left", "252")
    put(title, "align", "left")
    entry = panel.find("control[@id='312']")
    for node, y, w, h, font in ((title, 226, 1450, 64, 27), (entry, 300, 1460, 76, 29)):
        put(node, "top", str(y))
        put(node, "width", str(w))
        put(node, "height", str(h))
        put(node, "font", f"abyss{font}")
        put(node, "textcolor", "CB1Text")
        put(node, "shadowcolor", "00000000")
    # Keep Kodi's row shifts for the varying number of keys on each locale.
    keys = panel.find("control[@id='78500']")
    put(keys, "centerleft", "50%")
    put(keys, "bottom", "246")
    put(keys, "height", "422")
    for line, row in enumerate(keys.findall("control[@type='grouplist']")):
        put(row, "left", "380")
        put(row, "top", str(86 * line))
        put(row, "itemgap", "10")
        for key in row.findall("control"):
            key_shape(key, 350 if key.get("id") == "32" else 80, 76)
            if key.get("type") == "radiobutton":
                space = key.get("id") == "32"
                icon = 126 if space else 38
                put(key, "radiowidth", str(icon))
                put(key, "radioheight", "10" if space else "33")
                put(key, "radioposx", str(((350 if space else 80) - icon) // 2))
                put(key, "radioposy", "33" if space else "21")
                for tex in key:
                    if tex.tag.startswith("textureradio"):
                        value = "CB1Tool" if tex.tag == "textureradioonnofocus" else "CB1Text"
                        tex.set("colordiffuse", value if tex.tag.endswith("nofocus") else "CB1FocusText")

    actions = panel.find("control[@id='95200']")
    put(actions, "centerleft", "81%")
    put(actions, "width", "330")
    put(actions, "bottom", "248")
    put(actions, "height", "420")
    put(actions, "itemgap", "10")
    for ref in actions.findall("include"):
        ref.set("content", "AbyssNativeDefaultDialogButton")
        ref.find("param[@name='width']").set("value", "330")
        ET.SubElement(ref, "param", name="height", value="76")
        ET.SubElement(ref, "param", name="font", value="abyss21")

    # Reserve the space above the sheet for the optional composition area.
    candidates = panel.find("control[@id='9010']")
    put(candidates, "bottom", "892")
    put(candidates, "height", "180")
    for layout in ("itemlayout", "focusedlayout"):
        for tex in candidates.find(layout).iter("texture"):
            surface(tex, "CB1Focus" if layout == "focusedlayout" else "CB1Panel")
    for item in panel.iter("control"):
        if item.findtext("top") in ("290", "370"):
            put(item, "top", "10" if item.findtext("top") == "290" else "96")
            put(item, "height", "78")
            if item.get("type") == "image":
                surface(item.find("texture"), "CB1Active")


def quick_motion(root, *, preserve_demo=False):
    # Only shorten visual transitions, never timers, text reading or repeat delays.
    # The home-row comparison is a tutorial, not an interface transition.
    demo = set(root.findall(".//animation[@pulse='true']/effect")) if preserve_demo else set()
    for node in root.iter():
        if node.tag in ("animation", "effect") and node not in demo:
            for key in ("time", "delay"):
                value = node.get(key, "")
                if value.isdigit():
                    node.set(key, str((int(value) + 1) // 2))
        elif node.tag in ("fadetime", "scrolltime") and (node.text or "").isdigit():
            node.text = str((int(node.text) + 1) // 2)


def apply(xml, write):
    # Build private variants only for includes reachable from themed windows.
    # Keep Kodi’s input graph and the player overlay independent of the skin.
    files = {path.stem: ET.parse(path).getroot() for path in sorted(xml.glob("*.xml"), key=lambda p: p.name)}
    templates = {part.get("name"): part for doc in files.values() if doc.tag == "includes"
                 for part in doc.findall("include[@name]") if not part.get("name").startswith("Abyss")}
    variants = {}

    def decorate(doc, video=False, browser=False, authored=False):
        style(doc)
        # The generated shelves and detail sheet are already timed against
        # Includes.xml. Halving only the window splits the header from the rows.
        if not authored:
            quick_motion(doc)
        for ref in doc.iter("include"):
            if ref.get("name") or ref.get("file"):
                continue
            key = ref.get("content") or (ref.text or "").strip()
            if key not in templates:
                continue
            view = key.startswith("View_") or key == "ListContainer"
            nav = video and (view or key == "MediaMenuCommon")
            shelf = browser and view
            name = ("AbyssVideo" if nav else "AbyssBrowser" if shelf else "AbyssNative") + key
            if name not in variants:
                variant = deepcopy(templates[key])
                variants[name] = variant
                decorate(variant, nav, shelf)
                if shelf:
                    for container in variant.findall(".//control[viewtype]"):
                        for route in container.findall("onup"):
                            route.text = "8374"
                if nav:
                    library.video_view(variant)
                variant.set("name", name)
            if ref.get("content"):
                ref.set("content", name)
            else:
                ref.text = name

    for name, doc in files.items():
        if doc.tag != "window" or name in NATIVE:
            continue
        if name.startswith("Custom_112"):
            quick_motion(doc, preserve_demo=name == 'Custom_1127_HomeRows')
            write(xml, name, ET.tostring(doc, encoding="unicode"))
            continue
        if name == "DialogSettings":
            playback_settings(doc)
        if name == "FileManager":
            doc.find("controls").append(ET.fromstring(back_button(20, x=847, y=18)))
        if name == "AddonBrowser":
            # Use the same inset on both sides of the 520 px drawer. Put
            # Back in the list so it remains reachable in every view mode.
            menu = doc.find(".//control[@id='9000']")
            put(menu, "top", "24")
            # Kodi reads the first geometry value, before the stock include.
            menu.insert(0, ET.fromstring("<left>26</left>"))
            menu.insert(1, ET.fromstring("<height>928</height>"))
            menu.insert(2, ET.fromstring(back_button(9000, x=0, y=0)))
            footer = doc.find(".//include[@content='LeftAlignedInfo']/..")
            place(footer, left=26, bottom=16)
        if name == "SettingsProfile":
            profile_settings(doc)
        if name == "EventLog":
            event_log(doc)
        if name == "DialogNumeric":
            numeric_keyboard(doc)
        if name == "DialogKeyboard":
            keyboard(doc)
            write(xml, name, ET.tostring(doc, encoding="unicode"))
            continue
        if name == "DialogTextViewer":
            variant.display_details(doc)
        if name == "DialogExtendedProgressBar":
            background_progress(doc)
        if name == "VideoOSDBookmarks":
            actions = doc.find(".//control[@id='9001']")
            put(actions, "top", "9")
            put(actions, "height", "62")
        if name == "DialogSubtitles":
            row = doc.find(".//control[@type='grouplist']/include[@content='DefaultDialogButton']/..")
            action = row.find("include")
            put(row, "left", "0")
            action.find("param[@name='width']").set("value", "370")
            action.find("param[@name='height']").set("value", "72")
            ET.SubElement(action, "param", name="wrapmultiline", value="true")
            put(doc.find(".//control[@id='140']"), "top", "202")
        if name == "DialogConfirm":
            button = deepcopy(templates["DefaultDialogButton"])
            confirmation(doc, button)
            variants["AbyssConfirmButton"] = button
        if name == "DialogContextMenu":
            # Kodi creates and positions each option using these templates.
            parent = doc.find("./controls/control[@type='group']")
            for anim in parent.findall("animation"):
                parent.remove(anim)
            bg = parent.find("control[@id='999']")
            listing = parent.find("control[@id='996']")
            button = doc.find(".//control[@id='1000']")
            # Kodi clamps control 999 to the screen using its inner dimensions.
            # Reserve a safe margin there and draw the visible panel inside it.
            inset, width, row_h = 24, 691, 65
            limit = int(listing.find("height").get("max")) // row_h
            put(parent, "left", str(inset))
            put(parent, "top", str(inset))
            put(bg, "width", str(width + 2*inset))
            put(bg, "height", str(126 + limit*row_h + 2*inset))
            bg.find("texture").clear()
            for n in range(1, limit + 1):
                test = (f"Integer.IsEqual(Container(996).NumItems,{n})" if n < limit else
                        f"Integer.IsGreater(Container(996).NumItems,{limit-1})")
                panel = img("corner", 0, 0, width, 126 + n*row_h, "CB1Panel", test, border=22)
                parent.insert(n, ET.fromstring(panel))
            put(listing, "left", "36")
            put(listing, "top", "101")
            put(listing, "width", "618")
            put(button, "width", "618")
            put(button, "align", "left")
            put(button, "height", str(row_h))
            put(button, "textoffsetx", "32")
            put(button, "textcolor", "CB1Text")
            put(button, "font", "abyss22")
            surface(put(button, "texturefocus", ""), "CB1Focus")
            put(button, "texturenofocus", "abyss/sheet-line.png").attrib.clear()
            for node in parent.findall("include/param"):
                if node.get("name") == "posx":
                    node.set("value", "323")
                if node.get("name") == "up_posy":
                    node.set("value", "55")
                if node.get("name") == "down_posy":
                    node.set("value", "868")
            title = ET.fromstring(label("[B]$INFO[ListItem.Label][/B]", 36, 11, 618, 60, 29,
                                        test="!String.IsEmpty(ListItem.Label)"))
            parent.append(title)
            parent.append(ET.fromstring(label("[B]$LOCALIZE[31734][/B]", 36, 11, 618, 60, 29,
                                               test="String.IsEmpty(ListItem.Label)")))
            parent.append(ET.fromstring(divider(36, 76, 618)))
        if name == "SlideShow":
            doc.find(".//texture").text = "abyss/Play.png"
        if name == "Pointer":
            for item in doc.findall(".//control"):
                if item.get("id") in {"2", "4"}:
                    item.find("texture").set("colordiffuse", WHITE)
        browser = {"MyFavourites": 6, "AddonBrowser": 14}.get(name)
        authored = name in ("Home", "DialogVideoInfo") or name.endswith("Rails")
        decorate(doc, name == "MyVideoNav", browser is not None, authored)
        if name in ("MyPics", "MyPlaylist", "MyMusicNav"):
            shelf_view(doc, variants, name)
        if name in media.BROWSERS:
            media.browser(doc, media.BROWSERS[name])
        if name == "MyFavourites":
            empty_favourites(doc, variants)
        if browser is not None:
            library.browser_header(doc, browser)
        write(xml, name, ET.tostring(doc, encoding="unicode"))
    include = files["Includes"]
    media.alternate_views(variants)
    fit_selector(variants)
    include.extend(variants.values())
    write(xml, "Includes", ET.tostring(include, encoding="unicode"))
