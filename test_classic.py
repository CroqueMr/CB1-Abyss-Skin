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

    def test_native_video_actions(self):
        source = ET.parse(self.base / "xml/VideoOSD.xml")
        output = ET.parse(self.skin / "xml/VideoOSD.xml")
        for cid in (600, 601, 603, 606, 607, 608, 804, *range(70040, 70049)):
            def commands(doc):
                item = doc.find(f".//control[@id='{cid}']")
                return [(e.tag, e.text, e.attrib) for e in item
                        if e.tag in ("onclick", "enable", "visible")]
            self.assertTrue(commands(source))
            self.assertEqual(commands(source), commands(output), cid)
        self.assertEqual(output.findtext(".//control[@id='602']/onclick"), "PlayerControl(Play)")
        self.assertEqual(output.findtext(".//control[@id='87']/onright"), "StepForward")
        self.assertEqual(output.findtext(".//control[@type='progress']/info"), "Player.Progress")
        self.assertEqual(output.findtext(".//control[@id='70044']/onclick"), "ActivateWindow(videobookmarks)")
        for marker in ("Omniphony", "Quick Switch", "CB1.", "PlayerInfo", "SignalAnalyzer"):
            self.assertNotIn(marker.lower(), ET.tostring(output.getroot(), encoding="unicode").lower())

    def test_rows_from_settings(self):
        rows = ET.parse(self.skin / "xml/Custom_1127_HomeRows.xml")
        self.assertIn("ActivateWindow(1127)", self.xml)
        for cid, other in ((70, 71), (71, 70)):
            item = rows.find(f".//control[@id='{cid}']")
            self.assertEqual(item.findtext("onright"), str(other))
            self.assertIn("Skin.ToggleSetting(Abyss.Scroller)", [e.text for e in item.findall("onclick")])
        for kind in ("fade", "slide"):
            delays = {e.get("delay") for e in rows.iter("effect")
                      if e.get("type") == kind and e.get("time") == "520"}
            self.assertEqual(delays, {"900", "2000", "3100", "4200"})

    def test_vanilla_compatibility(self):
        manifest = ET.parse(self.skin / "addon.xml")
        imports = {i.get("addon"): i.get("version") for i in manifest.findall("requires/import")}
        self.assertEqual(imports, {"xbmc.gui": "5.17.0", "xbmc.python": "3.0.0", "script.module.pil": "5.1.0"})
        self.assertNotIn("31597", str(variant.SAMPLES))

    def test_installable(self):
        archive = package(self.skin, self.root)
        with ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            self.assertTrue(all(name.startswith(variant.ID + "/") for name in z.namelist()))
            for notice in ("LICENSE.txt", "LICENSE-abyss-jellyfin.txt", "LICENSE-Lucide.txt",
                           "LICENSE-GoogleSans.txt", "CREDITS.md", "COPYING", "ARTWORK.txt"):
                self.assertIn(variant.ID + "/" + notice, z.namelist())
