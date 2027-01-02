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

    def test_explicit_arial_overrides_language_for_library_and_editor(self):
        xml = self.skin / "xml"
        fonts = ET.parse(xml / "Font.xml")
        includes = ET.parse(xml / "Includes.xml")
        arial = fonts.find("./fontset[@id='Arial']")
        selected = [(i.text, i.get("condition")) for i in arial.findall("include")]
        self.assertEqual(selected, [("AbyssCJKFonts", None), ("EditorCJK", None)])
        for name, _ in selected:
            faces = includes.findall(f"./include[@name='{name}']/font")
            self.assertTrue(faces)
            self.assertEqual({f.findtext("filename") for f in faces}, {"arial.ttf"})
        default = fonts.find("./fontset[@id='Default']")
        self.assertEqual({i.text for i in default.findall("include") if i.get("condition")},
                         {"AbyssNativeFonts", "AbyssCJKFonts", "EditorLatin", "EditorCJK", "EditorDefault"})

    def test_music_seek_knobs_share_the_track_centre(self):
        xml = self.skin / "xml"
        bar = ET.parse(xml / "Includes.xml").find(".//include[@name='AbyssRecord']//control[@type='progress']")
        group = ET.parse(xml / "MusicOSD.xml").find(".//control[@type='slider']/..")
        seek = [c for c in group.findall("control[@type='slider']") if c.findtext("action") == "seek"]
        self.assertEqual(len(seek), 2)
        origin = 1080 - int(group.findtext("bottom")) - int(group.findtext("height"))
        for slider in seek:
            self.assertEqual(slider.findtext("texturesliderbar"), slider.findtext("textureslidernib"))
            self.assertEqual(slider.find("texturesliderbar").get("colordiffuse"), "00FFFFFF")
            self.assertEqual(origin + int(slider.findtext("top")) + int(slider.findtext("height")) / 2,
                             int(bar.findtext("top")) + int(bar.findtext("height")) / 2)
            for axis in ("left", "width"):
                self.assertEqual(slider.findtext(axis), bar.findtext(axis))

    def test_illustrated_home_keeps_kodi_logo_independent_of_build_brand(self):
        from unittest.mock import patch
        import layout_preview
        import preferences

        with patch.object(variant, "BRAND", "libreelec-cb1-white"):
            for preview in (layout_preview.backdrop(), preferences.row_demo(True), preferences.row_demo(False)):
                self.assertIn("kodi-white.png", preview)
                self.assertNotIn("libreelec-cb1-white.png", preview)

    def test_home_restores_the_launch_tab_and_animates_only_real_steps(self):
        home = ET.parse(self.skin / "xml/Home.xml")
        self.assertEqual(home.findtext("defaultcontrol[@always='false']"), "510")
        heroes = home.findall(".//control[label='$VAR[AbyssHomePlot]']")
        self.assertTrue(heroes)
        transitions = [a.get("condition") for a in home.findall(".//animation[effect]")
                       if a.find("effect").get("end") == "22,0"]
        self.assertEqual(len(transitions), 3)
        for step in transitions:
            for cid in range(5100, 5100 + len(heroes)):
                self.assertIn(f"Integer.IsGreater(Container({cid}).NumItems,1)", step)
        self.assertEqual(len(home.findall(".//control[texture='$VAR[AbyssClearLogo]']")), 1)
        self.assertNotIn("ListItem.IsPlayed", self.xml)
        tiles = ET.parse(self.skin / "xml/Includes.xml")
        logos = [c for c in tiles.findall(".//control[texture]")
                 if c.findtext("texture") in ("$INFO[ListItem.Art(clearlogo)]",
                                             "$INFO[ListItem.Art(tvshow.clearlogo)]")
                 and c.findtext("width") == "255"]
        self.assertTrue(logos)
        for logo in logos:
            for art in ("landscape", "tvshow.landscape"):
                self.assertIn(f"String.IsEmpty(ListItem.Art({art}))", logo.findtext("visible"))

    def test_settings_back_and_focus_are_separate_from_selection(self):
        menu = ET.parse(self.skin / "xml/Custom_1120_Abyss.xml")
        entry = menu.findall(".//control[@id='33']/onclick")
        self.assertEqual([a.text for a in entry][-2:], ["ActivateWindow(playersettings)", "SetFocus(8300)"])
        timers = ET.parse(self.skin / "xml/Timers.xml")
        restore = timers.find(".//timer[name='AbyssRestoreTab']")
        self.assertIsNotNone(restore)
        actions = [a.text for a in restore.findall("onstart")]
        self.assertIn("SetFocus(8103)", actions)
        self.assertIn("SetFocus(8703)", actions)
        self.assertIn("SetFocus(8603)", actions)
        shared = "[Window.IsActive(videos) | Window.IsActive(tvchannels) | Window.IsActive(radiochannels)]"
        for action in restore.findall("onstart[@condition]"):
            anchor = int(action.text.removeprefix("SetFocus(").removesuffix(")"))
            self.assertEqual(action.get("condition"),
                             f"[{shared} + Control.IsVisible({anchor + 6})] | "
                             f"[!{shared} + Control.IsVisible({anchor})]")
        self.assertNotIn("ActivateWindow(1120)", actions)
        self.assertEqual(actions[-1], "ClearProperty(Abyss.ReturnSettings,home)")
        doc = ET.parse(self.skin / "xml/SettingsCategory.xml")
        tab = doc.find(".//control[@id='10']")
        includes = ET.parse(self.skin / "xml/Includes.xml")
        for name in variant.PALETTES:
            key = f"AbyssCategoryFocus{name}"
            ref = tab.find(f"include[.='{key}']")
            self.assertEqual(ref.get("condition"), variant.palette_active(name))
            face = includes.find(f"include[@name='{key}']/texturefocus")
            self.assertEqual(face.get("border"), "12,0,12,0")
            self.assertEqual(face.text, f"abyss/category-{name}.png")
            self.assertTrue((self.skin / "media" / face.text).is_file())
        self.assertEqual(tab.find("alttexturefocus").get("colordiffuse"), "CB1Track")
        self.assertEqual(tab.findtext("alttexturefocus"), "abyss/category-line.png")
        toggle = doc.find(".//control[@id='8']")
        for suffix in ("focus", "nofocus"):
            self.assertEqual(toggle.find("textureradioon" + suffix).get("colordiffuse"), "CB1Track")
            self.assertEqual(toggle.find("textureradiooff" + suffix).get("colordiffuse"), "CB1Muted")
        for action in ("onclick", "altclick"):
            self.assertEqual(tab.findtext(action), "SetFocus(5)")
        rows = doc.find(".//control[@id='5']")
        self.assertIsNone(rows.find("onright"))
        self.assertEqual(rows.findtext("pagecontrol"), "60")
        self.assertEqual(rows.findtext("onback"), "3")
        self.assertEqual(doc.findtext(".//control[@id='3']/onback"), "8300")

    def test_video_tabs_focus_the_active_view(self):
        doc = ET.parse(self.skin / "xml/Includes.xml")
        for page in (0, 1, 2, 6, 7, 8, 9, 11, 14):
            for index, name, path in ((7, "Files", "sources://video/"), (8, "Sets", "videodb://movies/sets/"),
                                      (11, "Clips", "videodb://musicvideos/titles/")):
                if page != index:
                    tab = doc.find(f"./include[@name='AbyssTab{page}{name}']/control")
                    actions = [item.text for item in tab.findall("onclick")]
                    self.assertIn(path, actions[-2])
                    self.assertEqual(actions[-1], "SetFocus(50)", (page, name))

    def test_video_tabs_replace_the_start_directory_inside_videos(self):
        doc = ET.parse(self.skin / "xml/Includes.xml")
        targets = {"Movies": ("videodb://movies/titles/", "sources://video/"),
                   "Files": ("sources://video/",), "Sets": ("videodb://movies/sets/",),
                   "Clips": ("videodb://musicvideos/titles/",)}
        for name, paths in targets.items():
            page = 7 if name == "Movies" else 1
            tab = doc.find(f"./include[@name='AbyssTab{page}{name}']/control")
            clicks = {item.text: item.get("condition") for item in tab.findall("onclick")}
            for path in paths:
                for verb, guard in (("ReplaceWindow", "Window.IsActive(videos)"),
                                    ("ActivateWindow", "!Window.IsActive(videos)")):
                    condition = clicks[f"{verb}(Videos,{path},return)"]
                    self.assertEqual(condition.split(" + ")[-1], guard)

    def test_file_preview_rounds_the_art_not_the_icons(self):
        nav = ET.parse(self.skin / "xml/MyVideoNav.xml")
        previews = nav.findall(".//control[@type='image'][left='1050'][top='238']")
        self.assertEqual(len(previews), 5)
        for image in previews:
            self.assertEqual(image.findtext("aspectratio"), "keep")
            self.assertEqual(image.find("texture").get("diffuse"), "abyss/tile.png")
            self.assertEqual(image.find("aspectratio").get("scalediffuse"), "true")
        stock = nav.find(".//control[@type='image'][left='1050'][top='417']")
        self.assertNotIn("diffuse", stock.find("texture").attrib)

    def test_tabs_and_ribbon_use_the_current_focus_instead_of_queued_actions(self):
        doc = ET.parse(self.skin / "xml/Includes.xml")
        home = ET.parse(self.skin / "xml/Home.xml")
        self.assertEqual(home.findtext(".//control[@id='8104']/label"), "$VAR[AbyssTabPage0]")
        shadows = home.find(".//include[.='AbyssShades0']/..")
        self.assertIn("!String.IsEmpty(Window(Home).Property(Abyss.NavReady))", shadows.findtext("visible"))
        self.assertIn("!String.IsEqual(Window(Home).Property(Abyss.NavReady),native)", shadows.findtext("visible"))
        previous = home.findall(".//control[@id='8100']/onleft")
        self.assertEqual(previous[-1].text, "8131")
        self.assertIsNone(previous[-1].get("condition"))
        self.assertEqual(previous[7].get("condition"), "String.IsEqual(Skin.String(Abyss.TabOrder21),Files)")
        self.assertEqual(previous[7].text, "8117")
        page = doc.find("variable[@name='AbyssTabPage0']")
        self.assertEqual(page.findtext("value[@condition='Control.HasFocus(8117)']"),
                         "$INFO[Window(Home).Property(Abyss.Page7)]")
        for layer in ("Tab", "Shade"):
            item = doc.find(f"./include[@name='Abyss{layer}0Files']/control")
            self.assertIn("Control.GetLabel(8104)", item.findtext("visible"))
            self.assertIsNone(item.find("onfocus"))
        var = doc.find("variable[@name='AbyssRibbon0']")
        self.assertTrue(any("Abyss.NavGlass" in v.text for v in var))
        self.assertTrue(any("Control.GetLabel(8104)" in v.get("condition", "") for v in var))

    def test_library_list_preview(self):
        nav = ET.parse(self.skin / "xml/MyVideoNav.xml")
        for top in (797, 855, 917):
            control = nav.find(f".//control[top='{top}'][left='103']")
            self.assertEqual(control.findtext("align"), "center")
            self.assertEqual(2*int(control.findtext("left")) + int(control.findtext("width")), 2*238+341)
            self.assertLessEqual(top + int(control.findtext("height")), 1080)
        self.assertIn("238,266,341,512", self.xml)

    def test_shipped_animation_clocks(self):
        # Check the final add-on, after the native window speed pass.
        xml = self.skin / "xml"
        rails = [xml / "Home.xml", *xml.glob("Custom_*Rails.xml")]
        self.assertEqual(len(rails), 5)
        for path in rails:
            root = ET.parse(path)
            clocks = {a.get("time") for a in root.findall(".//animation[@center='0,1080']")}
            self.assertEqual(clocks, {"0", "238", "312"}, path.name)
            self.assertIsNone(root.find(".//animation[@condition='Window.IsVisible(movieinformation)']"))
            handoff = root.find(".//animation[@condition='Window.IsActive(movieinformation)'][effect]")
            self.assertIsNotNone(handoff)
            self.assertEqual(handoff.find("effect[@type='fade']").get("time"), "1")
            self.assertEqual(handoff.find("effect[@type='slide']").get("time"), "160")
        scene = ET.parse(xml / "DialogVideoInfo.xml")
        # No two translucent copies of the active tab during handoff.
        ribbon = scene.find(".//texture[.='$VAR[AbyssDetailRibbon]']/..")
        self.assertIsNotNone(ribbon)
        parents = {child: parent for parent in scene.iter() for child in parent}
        while ribbon in parents:
            self.assertIsNone(ribbon.find("./animation/effect[@type='fade']"))
            ribbon = parents[ribbon]
        for action, ms in (("WindowOpen", 230), ("WindowClose", 165)):
            moves = [a.find("effect") for a in scene.findall(f".//animation[@type='{action}'][effect]")
                     if "Abyss.Columns" in a.get("condition", "")]
            self.assertTrue(moves)
            self.assertEqual({e.get("time") for e in moves}, {str(ms)})
        inc = ET.parse(xml / "Includes.xml")
        for ms in (131, 196, 238, 284):
            self.assertEqual(inc.findtext(f".//include[@name='AbyssRowDuration{ms}']/scrolltime"), str(ms))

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

    def test_supported_gui_and_dock(self):
        manifest = ET.parse(self.skin / "addon.xml")
        self.assertEqual(manifest.find("./requires/import[@addon='xbmc.gui']").get("version"), "5.17.0")
        self.assertIn("Abyss.Parked", self.xml)
        self.assertIn("Abyss.Dock", self.xml)

    def test_installable(self):
        archive = package(self.skin, self.root)
        with ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            self.assertTrue(all(name.startswith(variant.ID + "/") for name in z.namelist()))
            for notice in ("LICENSE.txt", "LICENSE-abyss-jellyfin.txt", "LICENSE-Lucide.txt",
                           "LICENSE-GoogleSans.txt", "CREDITS.md", "COPYING", "ARTWORK.txt"):
                self.assertIn(variant.ID + "/" + notice, z.namelist())
