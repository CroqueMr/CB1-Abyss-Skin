# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path
import re
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from build import generate, package, unpack, variant


class Classic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.base = cls.root / "skin.estuary"
        cls.skin = cls.root / variant.ID
        unpack(Path(os.environ["PIERS_TAR"]), cls.base)
        generate.build(cls.base, cls.skin)
        cls.xml = "\n".join(f.read_text(encoding="utf-8") for f in cls.skin.rglob("*.xml"))
        cls.scripts = "\n".join(f.read_text(encoding="utf-8") for f in cls.skin.glob("*.py"))

    def test_library_list_preview(self):
        nav = ET.parse(self.skin / "xml/MyVideoNav.xml")
        for top in (797, 855, 917):
            control = nav.find(f".//control[top='{top}'][left='103']")
            self.assertEqual(control.findtext("align"), "center")
            self.assertEqual(2*int(control.findtext("left")) + int(control.findtext("width")), 2*238+341)
            self.assertLessEqual(top + int(control.findtext("height")), 1080)
        self.assertIn("238,266,341,512", self.xml)

    def test_scroll_durations(self):
        required = set(re.findall(r">(AbyssTime[0-9]+)</include>", self.xml))
        defined = set(re.findall(r'<include name="(AbyssTime[0-9]+)"', self.xml))
        self.assertTrue(required)
        self.assertFalse(required - defined)

    def test_isolated(self):
        for marker in ("System.CB1", "cb1.palette", "CB1.Lldv", "PlaybackModeMenu", "Abyss.Analysis",
                       "CanRestartInto", "abysslibraryparent", "Window.IsVisible(1128)", "/storage", "myvideos.selectaction", "filelists.showparentdiritems",
                       "CB1.AddFrame", "skin.abyss.classic.classic", "$LOCALIZE[4275", "# @"):
            self.assertNotIn(marker, self.xml + self.scripts)
        self.assertNotRegex(self.xml + self.scripts, r"skin\.abyss(?!\.classic)")
        self.assertFalse((self.skin / "resources/keymaps").exists())

    def test_palettes(self):
        roles = set(re.findall(r"\bCB1[A-Za-z]+\b", self.xml))
        self.assertGreater(len(roles), 10)
        colors = list((self.skin / "colors").glob("*.xml"))
        self.assertEqual({"defaults", "Slate", "Frost", "Altair", "Boreal"}, {f.stem for f in colors})
        for item in colors:
            self.assertFalse(roles - {e.get("name") for e in ET.parse(item).findall("color")}, item)
        for key in variant.PALETTES:
            self.assertIn(f"abyss/edge-{key}.png", self.xml)
        self.assertIn('lookandfeel.skincolors', self.scripts)

    def test_preview_uses_the_installed_palette(self):
        from palettes import NAMES, colors, preview, swatches
        for selecting in (False, True):
            xml = preview(0, 0, selecting=selecting)
            for name in NAMES:
                palette = colors(name)
                self.assertEqual(len(set(swatches(palette))), 3, name)
                for role in ("Active", "Focus", "Track", "Accent"):
                    self.assertIn(palette[role], xml, (name, role))

    def test_required_media(self):
        for image in set(re.findall(r"abyss/([A-Za-z0-9._-]+\.png)", self.xml)) | {"ribbon.png", "hero-shade.png"}:
            self.assertTrue((self.skin / "media/abyss" / image).is_file(), image)
        self.assertTrue((self.skin / "fonts/AbyssTabs.ttf").is_file())

    def test_sound_picker(self):
        for name in ("SkinSettings", "Custom_1125_Appearance"):
            root = ET.parse(self.skin / "xml" / (name + ".xml"))
            row = root.find(".//control[label='$LOCALIZE[34120]']")
            self.assertEqual(f"RunScript({variant.ID},sounds)", row.findtext("onclick"))
            for direction, reverse in (("onup", "ondown"), ("ondown", "onup")):
                other = root.find(f".//control[@id='{row.findtext(direction)}']")
                self.assertEqual(row.get("id"), other.findtext(reverse))

    def test_native_video(self):
        for name in ("DialogSeekBar", "VideoOSD", "SettingsSystemInfo"):
            def controls(root):
                return {c.get("id") for c in ET.parse(root / f"xml/{name}.xml").iter("control") if c.get("id")}
            self.assertFalse(controls(self.base) - controls(self.skin), name)

    def test_installable(self):
        archive = package(self.skin, self.root)
        with ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            self.assertTrue(all(name.startswith(variant.ID + "/") for name in z.namelist()))
            for notice in ("LICENSE.txt", "LICENSE-abyss-jellyfin.txt", "LICENSE-Lucide.txt",
                           "LICENSE-GoogleSans.txt", "CREDITS.md", "COPYING", "ARTWORK.txt"):
                self.assertIn(variant.ID + "/" + notice, z.namelist())
