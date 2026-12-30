# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the actual Classic window and include graphs against upstream Piers."""
import os
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from build import generate, unpack, variant


class BrowserHeaders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        base = Path(temp.name) / "skin.estuary"
        unpack(Path(os.environ["PIERS_TAR"]), base)
        dest = base.parent / variant.ID
        generate.build(base, dest)
        cls.xml = dest / "xml"
        cls.includes = ET.parse(cls.xml / "Includes.xml")

    def test_favourites_share_selection_and_keep_the_classic_plugin_local(self):
        page = ET.parse(self.xml / "Custom_1129_Favourites.xml")
        panel = page.find(".//control[@id='51']")
        for layout in ("itemlayout", "focusedlayout"):
            layouts = panel.findall(layout)
            self.assertEqual([node.get("condition") for node in layouts],
                             ["Skin.HasSetting(Abyss.FavouriteLines)", "!Skin.HasSetting(Abyss.FavouriteLines)"])
        self.assertEqual(page.findtext(".//control[@id='8550']/content"), "favourites://")
        source = self.includes.findtext(".//variable[@name='AbyssFavouriteURL']/value")
        self.assertTrue(source.startswith(f"plugin://{variant.ID}/items/"))
        manifest = ET.parse(self.xml.parent / "addon.xml")
        plugin = manifest.find("extension[@point='xbmc.python.pluginsource']")
        self.assertTrue((self.xml.parent / plugin.get("library")).is_file())
        for control in range(8375, 8379):
            self.assertEqual(page.findtext(f".//control[@id='{control}']/onup"), "8101")
        self.assertEqual(page.findtext(".//control[@id='8373']/onclick"), "ActivateWindow(1130)")

    def test_browser_tabs_live_outside_empty_and_populated_lists(self):
        for name, base, index in (("MyFavourites", 8100, 6), ("AddonBrowser", 8500, 14)):
            page = ET.parse(self.xml / (name + ".xml"))
            ribbon = page.find(f"./controls/control[@id='{base+9}']")
            self.assertEqual(ribbon.findtext("visible"), "!$EXP[sidebar_visible]")
            self.assertIsNone(page.find(".//include[@content='AbyssNativeTopBar']"))
            self.assertIsNotNone(ribbon.find(f".//include[.='AbyssTabs{index}']"))
            anchor = ribbon.find(f".//control[@id='{base+3}']")
            self.assertEqual(anchor.findtext("onright"), str(base + 10 + index))
            self.assertEqual(ribbon.findtext(".//control[@id='8374']/onup"), str(base+1))
            for cid in (base, base+1, base+2, base+3, 8374):
                links = ribbon.findall(f".//control[@id='{cid}']/ondown")
                self.assertEqual({link.text for link in links}, set(page.findtext("views").split(",")))
                for link in links:
                    self.assertEqual(link.get("condition"), f"Control.IsVisible({link.text})")
            self.assertIsNotNone(page.find(".//control[@id='9000']"))
            self.assertIn("glass", page.findtext("onload"))

    def test_browser_views_keep_their_own_way_up(self):
        views = [n for n in self.includes.findall("./include") if n.get("name", "").startswith("AbyssBrowser")]
        containers = [node for view in views for node in view.findall(".//control[viewtype]")]
        self.assertEqual({n.get("id") for n in containers}, {"$PARAM[list_id]", "52", "53", "55", "500"})
        for node in containers:
            self.assertEqual({n.text for n in node.findall("onup")}, {"8374"})
        stock = self.includes.find("include[@name='ListContainer']")
        if stock is not None:
            self.assertEqual(stock.findtext(".//control[viewtype]/onup"), "$PARAM[list_id]")

    def test_active_video_tab_survives_view_changes(self):
        page = ET.parse(self.xml / "MyVideoNav.xml")
        for base in (8100, 8500, 8600, 8700, 8800, 8900):
            ribbon = page.find(f".//control[@id='{base+9}']")
            self.assertIn("plugin://", ribbon.findtext("visible"))
            self.assertNotIn("Control.IsVisible(50)", ribbon.findtext("visible"))
            self.assertIn(str(base+1), [n.text for n in page.findall(".//control[@id='8374']/onup")])
            down = ribbon.findall(f".//control[@id='{base+1}']/ondown")
            if base in (8700, 8800, 8900):
                button = {8700: 9414, 8800: 9416, 8900: 9422}[base]
                self.assertEqual([link.text for link in down], [str(button), "8373", "8370", "8374"])
                self.assertEqual(down[0].get("condition"), f"Control.IsVisible({button+100})")
                self.assertIn("!Control.IsVisible(8373)", down[2].get("condition"))
                self.assertEqual(down[3].get("condition"), "![Control.IsVisible(51) | Control.IsVisible(50)]")
                continue
            self.assertEqual([link.text for link in down], ["8370", "8374"])
            self.assertEqual(down[1].get("condition"), f"![{down[0].get('condition')}]")
        self.assertEqual(page.findtext(".//control[@id='8509']/visible"),
                         "String.StartsWith(Container.FolderPath,plugin://)")
        self.assertIsNone(page.find(".//include[@content='AbyssVideoTopBar']"))

    def test_media_tabs_switch_kodi_views_without_duplicating_directories(self):
        for window, keys in (("MyVideoNav", (7, 8, 11)), ("MyMusicNav", (5,)), ("MyPics", (12,)),
                             ("MyGames", (13,)), ("MyPrograms", (15,))):
            with self.subTest(window=window):
                page = ET.parse(self.xml / (window + ".xml"))
                grid = 51 if window == "MyVideoNav" else 52
                switch, = page.findall(".//control[@id='8372']")
                self.assertEqual(switch.findtext("selected"), "Control.IsVisible(50)")
                self.assertEqual([x.text for x in switch.findall("onclick")],
                                 ["Container.SetViewMode(50)", f"Container.SetViewMode({grid})"])
                self.assertEqual(switch.findtext("textureradioonfocus"), "abyss/LayoutGrid.png")
                for view in (50, grid):
                    body, = page.findall(f".//control[@id='{view}']")
                    self.assertIsNone(body.find("content"))
                    for kind in ("itemlayout", "focusedlayout"):
                        items = body.findall(kind)
                        self.assertGreaterEqual(len(items), len(keys))
                        self.assertIsNone(items[-1].get("condition"))
                        for item in items[:len(keys)]:
                            self.assertIn("AbyssBrowseName", ET.tostring(item, encoding="unicode"))
                for key in keys:
                    cid = 9400 + 2 * key
                    blank, = page.findall(f".//control[@id='{cid+100}']")
                    self.assertIn("!Container.Filtered", blank.findtext("visible"))
                    self.assertIn("!Container.IsUpdating", blank.findtext("visible"))
                    for side in (0, 1):
                        button = blank.find(f".//control[@id='{cid+side}']")
                        self.assertEqual(button.findtext("onright"), str(cid+1-side))
                        self.assertTrue(button.findtext("onclick"))
                    if key in (7, 12, 13):
                        self.assertIn("ListItemAbsolute(2)", blank.findtext("visible"))
                        self.assertEqual(blank.findtext(f".//control[@id='{cid}']/onclick"),
                                         f"RunScript({variant.ID},addsource)")

    def test_seven_media_tabs_keep_scoped_labels_and_empty_state_navigation(self):
        import media
        for lang in (*media.TEXT, "fr_ca"):
            po = self.xml.parent / "language" / f"resource.language.{lang}" / "strings.po"
            data = po.read_text(encoding="utf-8")
            for key in range(31768, 31784):
                self.assertEqual(1, data.count(f'msgctxt "#{key}"'), (lang, key))
                if lang != "en_gb":
                    text = media.TEXT["fr_fr" if lang == "fr_ca" else lang][key-31768]
                    self.assertIn(f'msgstr "{text}"', data)
        timers = ET.parse(self.xml / "Timers.xml")
        timer = timers.find(".//timer[name='AbyssEmptyMedia']")
        self.assertIn("!System.HasActiveModalDialog", timer.findtext("start"))
        self.assertIn("Abyss.Adding", timer.findtext("start"))
        self.assertEqual({node.text for node in timer.findall("onstart")},
                         {f"SetFocus({9400+i*2})" for i in (5, 7, 8, 11, 12, 13, 15)})
