# SPDX-License-Identifier: GPL-2.0-or-later
"""Colour roles shared with the three players. Leave the home glass and timing alone."""
import variant
from xml.etree import ElementTree as ET

from layout import WHITE, MUTED
from windows import BLOCKS

ROLES = {
    WHITE: "CB1Text", MUTED: "CB1Muted", "FF72E79D": "CB1Accent",
    "FC10171A": "CB1Panel", "FF10171A": "CB1Panel",
    "FF101417": "CB1Base", "1FFFFFFF": "CB1Focus"
}


def native_roles(node):
    # Kodi uses selectedcolor even when the focused item has its own textcolor.
    # Resolve inherited list styles as well as native includes and inline labels.
    changed = False
    if node.tag.endswith("color") or node.tag == "controllerdiffuse":
        if node.text in ("selected", "button_focus", "button_alt_focus"):
            node.text = "CB1Tool"
            changed = True
    shade = node.get("colordiffuse")
    if shade in ("button_focus", "button_alt_focus", "selected"):
        role = "CB1Focus" if node.tag in ("texturefocus", "alttexturefocus") or node.text in BLOCKS else "CB1Tool"
        node.set("colordiffuse", "CB1Active" if shade == "button_alt_focus" else role)
        changed = True
    for attr in (None, "value"):
        value = (node.get(attr) if attr else node.text) or ""
        if "[COLOR" not in value:
            continue
        result = value
        for key in ("button_focus", "selected"):
            result = result.replace(f"[COLOR {key}]", "[COLOR CB1Tool]").replace(f"[COLOR={key}]", "[COLOR=CB1Tool]")
        if result != value:
            if attr:
                node.set(attr, result)
            else:
                node.text = result
            changed = True
    return changed


def outline(image):
    # Let Kodi resize the rim with the image, including variable-height dialogs.
    tex = image.find("texture")
    if image.get("type") != "image" or tex is None:
        return False
    radius = tex.get("border", "")
    if tex.text == "abyss/sheet.png":
        mask, corners = "round-mask", "26"
    elif (tex.text == "abyss/corner.png"
          and tex.get("colordiffuse") in ("CB1Panel", "FC10171A")
          and radius in ("12", "18", "20", "22", "24", "12,0,12,12")):
        mask, corners = "corner", radius
    else:
        return False
    for child in ("bordersize", "bordertexture"):
        old = image.find(child)
        if old is not None:
            image.remove(old)
    ET.SubElement(image, "bordertexture", border=corners, infill="false",
                  colordiffuse="CB1SheetEdge" if mask == "round-mask" else "CB1Edge").text = f"abyss/{mask}.png"
    ET.SubElement(image, "bordersize").text = "1,0,1,1" if "," in corners else "1"
    return True


def apply(xml, editor):
    for path in [*xml.glob("*.xml"), *editor.glob("*.xml")]:
        if path.stem in ("Startup", "Font", "Timers", "DialogPlayerProcessInfo"):
            continue
        native_only = path.stem in ("Home", "MyVideoNav", "DialogVideoInfo", "Custom_1126_Shows",
                                    "Custom_1129_Favourites", "Custom_1130_FavouriteTypes", "Includes")
        tree = ET.parse(path)
        updated = False
        for node in tree.iter():
            updated |= native_roles(node)
            # The first fully opaque pixel on corner.png's top edge is at
            # x=14. A smaller slice stretches the curve across the entire row.
            if (node.text == "abyss/corner.png" and node.get("colordiffuse") in ("CB1Focus", "CB1Active", "1FFFFFFF")
                    and node.get("border", "").isdigit() and int(node.get("border")) < 15):
                node.set("border", "15")
                updated = True
            if native_only:
                continue
            if node.tag.endswith("color") and node.text in ROLES:
                node.text = "CB1FocusText" if node.tag == "focusedcolor" else ROLES[node.text]
                updated = True
            if node.text == "spinner.png":
                # Both native rotations, dimensions and delays are unchanged.
                node.text = "abyss/loading.png"
                node.set("colordiffuse", "00FFFFFF" if node.get("flipx") else "CB1Text")
                updated = True
            elif node.text == "abyss/studio.png":
                node.text = "colors/white.png"
                node.set("colordiffuse", "CB1Base")
                updated = True
            elif node.text in ("abyss/sheet.png", "abyss/panel.png", "abyss/drawer.png"):
                node.set("colordiffuse", "CB1SurfaceTint")
                updated = True
            elif path.stem in ("VideoOSD", "MusicOSD") and node.text in (
                    *variant.OSD_ICONS,
                    "abyss/Monitor.png", "abyss/SlidersHorizontal.png", "abyss/AudioWaveform.png"):
                focus = path.stem == "VideoOSD" and node.tag.endswith(("offfocus", "onfocus"))
                node.set("colordiffuse", "FF07121F" if focus else "CB1Tool")
                updated = True
            elif node.get("colordiffuse") in ROLES:
                role = ROLES[node.get("colordiffuse")]
                if node.tag.endswith(("offfocus", "onfocus")) and role == "CB1Text":
                    role = "CB1FocusText"
                if path.stem in ("VideoOSD", "MusicOSD") and role == "CB1Accent":
                    role = "CB1Track"
                node.set("colordiffuse", role)
                updated = True
        # Do not outline buttons, video thumbnails or full-screen backgrounds.
        if tree.getroot().tag == "window":
            panels = [tree.getroot()]
        else:
            panels = [e for e in tree.findall("include") if e.get("name", "").startswith(
                ("AbyssNativeDialog", "AbyssNativeSettingsDialog", "AbyssSelector", "AbyssPalette",
                 "AbyssSort", "AbyssNativeGameDialog"))]
        for panel in panels:
            for image in panel.iter("control"):
                updated |= outline(image)
        if updated:
            tree.write(path, encoding="UTF-8", xml_declaration=True)
