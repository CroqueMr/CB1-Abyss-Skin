# SPDX-License-Identifier: GPL-2.0-or-later
"""Unmodified Kodi integration. Resolve colours with the native theme selector."""
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

from runtime import include

ID = "skin.abyss.classic"
HERE = Path(__file__).resolve().parent
COLORS = HERE / "palettes"
LUEUR = "$VAR[AbyssLueurTexture]"
EDGE = "$VAR[AbyssEdgeTexture]"
EDGE_VISIBLE = ""
BRAND = "kodi-white"
POWER_CHOICES = False
SYSTEM_WINDOW = "SystemInfo"
HIDE_PENDING_PARENT = False
SYSTEM_DIALOG = ""
THEME_HINT = 31762
SAMPLES = (("Info", "$LOCALIZE[31597]"), ("Palette", "$LOCALIZE[31705]"), ("Settings", "$LOCALIZE[5]"))
OSD_ICONS = ()
SIMPLE_LIST = ""
PALETTES = {"Ink": "SKINDEFAULT", "Vert": "Slate", "Altair": "Altair", "Frost": "Frost", "Boreal": "Boreal"}


def palette_active(name):
    if name == "Ink":
        return "![" + " | ".join(palette_active(k) for k in PALETTES if k != name) + "]"
    key = PALETTES[name]
    return (f"[String.IsEqual(Skin.CurrentColourTheme,{key}) | "
            f"String.IsEqual(Skin.CurrentColourTheme,{key}.xml)]")


def palette_labels():
    for name in PALETTES:
        yield ("Slate" if name == "Vert" else name), palette_active(name)


def selector_button(button):
    pass


def display_details(doc):
    pass


def seek(timers):
    return ""


def video(base, dest, write):
    from video_osd import osd
    xml = dest / "xml"
    seekbar = ET.parse(xml / "DialogSeekBar.xml")
    ET.SubElement(seekbar.getroot(), "visible").text = "!Window.IsActive(videoosd) | VideoPlayer.Content(livetv)"
    seekbar.write(xml / "DialogSeekBar.xml", encoding="utf-8", xml_declaration=True)
    write(xml, "VideoOSD", osd(base / "xml"))


def system(xml, write):
    # SystemInfo uses the native window and does not need a helper script.
    pass


def prepare(dest):
    include(dest, "glass.py", {"palette_backdrop": (
        'theme = xbmc.getInfoLabel("Skin.CurrentColourTheme").rsplit(".xml", 1)[0]\n'
        'return page_backdrop("Vert" if theme == "Slate" else theme, kind)\n')})
    include(dest, "sections.py", dict.fromkeys(
        ("library_hooks", "list_ready", "initial_action", "system_info"), ""))
    include(dest, "sheets_runtime.py", {"theme_hooks": (HERE / "theme_hooks.py").read_text(encoding="utf-8") + "\n"})
    for name in ("LICENSE-abyss-jellyfin.txt", "CREDITS.md", "COPYING", "ARTWORK.txt", "APACHE.txt"):
        shutil.copyfile(HERE / name, dest / name)
    colors = dest / "colors"
    base = ET.parse(colors / "defaults.xml")
    for item in colors.glob("*.xml"):
        item.unlink()
    for name, theme in PALETTES.items():
        doc = ET.parse(COLORS / (name + ".xml"))
        if theme == "SKINDEFAULT":
            base.getroot().extend(doc.getroot())
            doc = base
        doc.write(colors / ("defaults.xml" if theme == "SKINDEFAULT" else theme + ".xml"),
                  encoding="utf-8", xml_declaration=True)


def finish(dest):
    # Classic only uses the common Omega/Piers GUI controls.
    manifest = dest / "addon.xml"
    doc = ET.parse(manifest)
    doc.find("./requires/import[@addon='xbmc.gui']").set("version", "5.17.0")
    doc.write(manifest, encoding="utf-8", xml_declaration=True)
    path = dest / "xml/Includes.xml"
    edge = '<variable name="AbyssLueurTexture">'
    for name in PALETTES:
        if name != "Ink":
            edge += f'<value condition="{palette_active(name)}">abyss/lueur-{name}.jpg</value>'
    edge += '<value>abyss/lueur-Ink.jpg</value></variable>'
    edge += '<variable name="AbyssEdgeTexture">'
    for name in PALETTES:
        if name != "Ink":
            edge += f'<value condition="{palette_active(name)}">abyss/edge-{name}.png</value>'
    edge += '<value>abyss/edge-Ink.png</value></variable>'
    path.write_text(path.read_text(encoding="utf-8").replace("</includes>", edge + "</includes>"), encoding="utf-8")
    for lang in ("en_gb", "fr_fr", "fr_ca"):
        catalog = dest / "language" / ("resource.language." + lang) / "strings.po"
        if catalog.exists():
            translation = "Choisissez les couleurs de l’habillage." if lang.startswith("fr") else ""
            with catalog.open("a", encoding="utf-8") as handle:
                handle.write('\nmsgctxt "#31762"\nmsgid "Choose the colours of this skin."\n'
                             f'msgstr "{translation}"\n')
    # The stock skin and the built-in variant can be installed together.
    for path in dest.rglob("*"):
        if path.suffix not in {".xml", ".py", ".po", ".xsp"}:
            continue
        old = path.read_text(encoding="utf-8")
        text = old.replace("skin.abyss", ID).replace("CB1 Skins", "CB1 Abyss Skin")
        if text != old:
            path.write_text(text, encoding="utf-8")
    glass = dest / "glass.py"
    source = glass.read_text(encoding="utf-8")
    source = source.replace("Image.Resampling.", 'getattr(Image, "Resampling", Image).')
    glass.write_text(source, encoding="utf-8")
