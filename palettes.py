# SPDX-License-Identifier: GPL-2.0-only
"""The selector and the appearance panel sample the installed colour definitions."""
from pathlib import Path
from xml.etree import ElementTree as ET

from layout import divider, group, img, label

import variant


def preview(x, y, visible="", *, selecting=False):
    pages = ""
    for name in ("Ink", "Vert", "Altair", "Frost", "Boreal"):
        caption = "Slate" if name == "Vert" else name
        active = (f"String.IsEqual(Container(3).ListItem.Label,{caption})" if selecting
                  else variant.palette_active(name))
        doc = ET.parse(variant.COLORS / (name + ".xml"))
        c = {a.get("name")[3:]: a.text for a in doc.findall("color") if a.get("name").startswith("CB1")}
        card = img("corner", 0, 0, 810, 480, c["Edge"], border=20)
        card += img("corner", 1, 1, 808, 478, c["Bottom"], border=20)
        card += img("sheet-wash", 1, 1, 808, 478, c["Top"], mask="round-mask")
        card += img("Palette", 52, 45, 37, 37, c["Tool"])
        card += label("[B]" + caption + "[/B]", 110, 30, 450, 64, 34, c["Text"])
        for j, k in enumerate(("Focus", "Track", "Tool")):
            card += img("round", 659+j*34, 51, 24, 24, c[k])
        card += divider(50, 112, 710)
        card += img("corner", 46, 151, 718, 74, c["Focus"], border=14)
        for i, (icon, caption) in enumerate(variant.SAMPLES):
            ink = c["Text" if i else "FocusText"]
            card += img(icon, 75, 171+i*80, 34, 34, c["Tool"], aspect="keep")
            card += label(caption, 140, 151+i*80, 520, 74, 25, ink)
            card += img("ChevronRight", 705, 178+i*80, 19, 19, ink)
        card += img("colors/white.png", 53, 417, 704, 6, c["Rule"])
        card += img("colors/white.png", 53, 417, 386, 6, c["Track"])
        card += img("round", 427, 408, 24, 24, c["Track"])
        pages += group(card, active, w=810, h=480)
    return group(pages, visible, x, y, 810, 480)
