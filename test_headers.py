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
            self.assertEqual([link.text for link in down], ["8370", "8374"])
            self.assertEqual(down[1].get("condition"), f"![{down[0].get('condition')}]")
        self.assertEqual(page.findtext(".//control[@id='8509']/visible"),
                         "String.StartsWith(Container.FolderPath,plugin://)")
        self.assertIsNone(page.find(".//include[@content='AbyssVideoTopBar']"))
