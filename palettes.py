# SPDX-License-Identifier: GPL-2.0-or-later
"""The selector and the appearance panel sample the installed colour definitions."""
from pathlib import Path
from xml.etree import ElementTree as ET

from abyss.header_metrics import flat_tint, DETAIL_FALLBACK, FILTER_ALPHA, MATRIX
from layout import divider, group, img, label

import variant


NAMES = ("Ink", "Vert", "Altair", "Frost", "Boreal")
FLAT_GREY = "CC404040"


def colors(name):
    doc = ET.parse(variant.COLORS / (name + ".xml"))
    return {a.get("name")[3:]: a.text for a in doc.findall("color") if a.get("name").startswith("CB1")}


def flat(name):
    """Match the 80% surface approved in the five native theme previews."""
    mix = {
        "Ink": {"Active": 68, "Focus": 32},
        "Frost": {"Focus": 88, "Track": 12},
        "Boreal": {"Focus": 92, "Accent": 8},
        "Altair": {"Active": 34, "Focus": 61, "Accent": 5},
        "Vert": {"Focus": 96, "Text": 4},
    }[name]
    rgb = {k: bytes.fromhex(v[2:]) for k, v in colors(name).items()}
    shade = bytes(round(sum(rgb[k][i]*n for k, n in mix.items()) / 100) for i in range(3))
    return "CC" + shade.hex().upper()


def category_focus():
    # Cloned category buttons accept only static focus textures. Resolve
    # their two-tone face when loading the skin, before Kodi clones them.
    return "".join(
        f'<include name="AbyssCategoryFocus{name}"><texturefocus border="12,0,12,0">'
        f'abyss/category-{name}.png</texturefocus></include>' for name in NAMES
    )


def swatches(palette):
    if palette["Track"] == palette["Accent"]:
        return palette["Base"], palette["Active"], palette["Accent"]
    return palette["Active"], palette["Track"], palette["Accent"]


def header_colors():
    # Native Kodi windows have no artwork worker. A flat field is unchanged
    # by blur, so evaluate the same saturation matrix on the sheet locally.
    xml = '<variable name="AbyssFlat">'
    for level in ("none", "high", "low"):
        test = "" if level == "low" else f"String.IsEqual(Skin.String(Abyss.AlphaButtons),{level}) + "
        xml += f'<value condition="{test}Skin.HasSetting(Abyss.GreyButtons)">{flat_tint(FLAT_GREY,level)}</value>'
        for name in NAMES:
            xml += f'<value condition="{test}{variant.palette_active(name)}">{flat_tint(flat(name),level)}</value>'
    xml += f'<value>{flat("Ink")}</value></variable>'
    for side, weight in (("Left", 1), ("Right", .4)):
        xml += f'<variable name="AbyssGlass{side}">'
        if side == "Right":
            # The shelf art is already diffuse. Let it show through the clock
            # and account reflection. Kodi treats an all-zero diffuse colour
            # as unspecified, so use zero alpha with non-zero RGB.
            xml += ('<value condition="Window.IsActive(music) | Window.IsActive(pictures) | '
                    'Window.IsActive(videoplaylist) | Window.IsActive(musicplaylist) | '
                    'Window.IsActive(favouritesbrowser)">00FFFFFF</value>')
        xml += f'<value condition="Window.IsActive(movieinformation)">{DETAIL_FALLBACK}</value>'
        for name in NAMES:
            palette = colors(name)
            top, bottom = (bytes.fromhex(palette[key])[1:] for key in ("Top", "Bottom"))
            field = [b + (a-b)*weight for a, b in zip(top, bottom)]
            result = [round(sum(v*k for v, k in zip(field, MATRIX[i:i+3]))) for i in (0, 4, 8)]
            tint = bytes([FILTER_ALPHA] + [max(0, min(255, v)) for v in result]).hex().upper()
            xml += f'<value condition="{variant.palette_active(name)}">{tint}</value>'
        xml += '<value>00FFFFFF</value></variable>'
    return xml


def preview(x, y, visible="", *, selecting=False):
    pages = ""
    for name in NAMES:
        caption = "Slate" if name == "Vert" else name
        active = (f"String.IsEqual(Container(3).ListItem.Label,{caption})" if selecting
                  else variant.palette_active(name))
        c = colors(name)
        card = img("corner", 0, 0, 810, 480, c["Edge"], border=20)
        card += img("corner", 1, 1, 808, 478, c["Bottom"], border=20)
        card += img("sheet-wash", 1, 1, 808, 478, c["Top"], mask="round-mask")
        card += img("Palette", 52, 45, 37, 37, c["Tool"])
        card += label("[B]" + caption + "[/B]", 110, 30, 450, 64, 34, c["Text"])
        for j, colour in enumerate(swatches(c)):
            card += img("round", 659+j*34, 51, 24, 24, colour)
        card += divider(50, 112, 710)
        step = 240 // len(variant.SAMPLES)
        for i, (icon, caption) in enumerate(variant.SAMPLES):
            y0 = 151 + i * step
            card += img("corner", 46, y0, 718, step - 6, c["Active" if i else "Focus"], border=14)
            ink = c["Text" if i else "FocusText"]
            card += img(icon, 75, 151+i*step+(step-40)//2, 34, 34, c["Tool"], aspect="keep")
            card += label(caption, 140, 151+i*step, 520, step - 6, 25, ink)
            card += img("ChevronRight", 705, 151+i*step+(step-26)//2, 19, 19, ink)
        card += img("colors/white.png", 53, 417, 704, 6, c["Rule"])
        card += img("colors/white.png", 53, 417, 386, 6, c["Track"])
        card += img("round", 427, 408, 24, 24, c["Track"])
        pages += group(card, active, w=810, h=480)
    return group(pages, visible, x, y, 810, 480)
