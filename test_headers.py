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

    def test_round_library_controls_use_the_home_search_lens(self):
        for name, ids in (
            ("Home", (8101,)),
            ("MyVideoNav", (8372,)),
            ("MyMusicNav", (8372, 8374, 8375)),
            ("Custom_1126_Shows", (8372,)),
            ("Custom_1129_Favourites", (8372,)),
            ("DialogVideoInfo", (5001, 5002, 5251, 5252, 5301, 5302)),
        ):
            page = ET.parse(self.xml / (name + ".xml"))
            for cid in ids:
                with self.subTest(page=name, cid=cid):
                    button, = page.findall(f".//control[@id='{cid}']")
                    disc, = page.findall(f".//control[texture='abyss/round.png'][visible='Control.HasFocus({cid})']")
                    for dimension in ("width", "height"):
                        self.assertEqual(button.findtext(dimension), "48")
                        self.assertEqual(button.findtext("radio" + dimension), "26")
                        self.assertEqual(disc.findtext(dimension), "52")
                    for axis in ("top", "left"):
                        self.assertEqual(int(disc.findtext(axis)), int(button.findtext(axis)) - 2)
                    self.assertEqual(button.find("textureradiooffnofocus").get("colordiffuse"), "E0FFFFFF")
                    if cid in (5001, 5251, 5301):
                        self.assertEqual(button.findtext("textureradioonfocus"), "abyss/HeartFilled.png")
                        self.assertIn("Abyss.Star", button.findtext("selected"))
        self.assertTrue((self.xml.parent / "media/abyss/HeartFilled.png").is_file())

    def test_no_resume_moves_the_glass_sample_with_the_action(self):
        from abyss.header_metrics import FILM_SHORT, FILM_SHIFT, FILM_TOOLS
        page = ET.parse(self.xml / "DialogVideoInfo.xml")
        textures = {t.text for t in page.iter("texture")}
        for cid in (5251, 5252):
            x, y, width = FILM_TOOLS[cid]
            self.assertEqual(FILM_SHORT[f"{cid}.short"], (x-FILM_SHIFT, y, width))
            for variant in ("", ".short"):
                self.assertIn(f"$INFO[Window(Home).Property(Abyss.DetailGlass),,.{cid}{variant}.png]", textures)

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

    def test_pvr_and_addon_lists_keep_focus_and_animate_the_incoming_view(self):
        for name, grid in (("MyPVRChannels", 51), ("MyPVRRecordings", 51), ("AddonBrowser", 52)):
            doc = ET.parse(self.xml / (name + ".xml"))
            self.assertEqual(doc.findtext("views"), f"50,{grid}")
            for cid in (50, grid):
                view, = doc.findall(f".//control[@id='{cid}']")
                self.assertEqual(view.findtext("onup"), "8370")
                self.assertEqual(view.findtext("onleft"), "9000")
                motion = view.find("animation[@type='Conditional']")
                self.assertIn("!Skin.HasSetting(Abyss.Reduce)", motion.get("condition"))
                self.assertIn(f"Control.IsVisible({cid})", motion.get("condition"))
                self.assertEqual(motion.find("effect[@type='slide']").get("time"), "440")
                self.assertIsNone(view.find("content"))
                self.assertIsNotNone(doc.find(f".//onclick[.='Container.SetViewMode({cid})']"))
        recording = ET.parse(self.xml / "MyPVRRecordings.xml")
        self.assertNotIn("SendClick(7)", [a.text for a in recording.iter("onclick")])
        self.assertEqual([a.text for a in recording.findall(".//control[@id='8371']/onclick")],
                         ["SetFocus(7)", "Action(Select)", "SetFocus(50)"])

    def test_provider_setup_returns_to_the_right_search_button(self):
        for wid, key, tab, base in ((1131, "TV", 3, 8100), (1132, "DVR", 4, 8100), (1133, "Guide", 9, 8100),
                                    (1134, "Radio", 10, 8600), (1135, "Weather", 16, 8100)):
            doc = ET.parse(self.xml / f"Custom_{wid}_{key}.xml")
            self.assertIsNotNone(doc.find(f".//include[.='AbyssTabs{tab}']"))
            self.assertEqual(doc.findtext("defaultcontrol"), "9510")
            for cid in (9510, 9511):
                self.assertEqual(doc.findtext(f".//control[@id='{cid}']/onup"), str(base+1))
            self.assertEqual(doc.findtext(f".//control[@id='{base+1}']/ondown"), "9510")
            actions = self.includes.findall(f"./include[@name='AbyssTab0{key}']/control/onclick")
            self.assertEqual(actions[0].text, f"ActivateWindow({wid})")
            self.assertEqual(actions[1].get("condition"), f"![{actions[0].get('condition')}]")

    def test_pvr_shortcuts_return_to_the_same_view_as_the_outer_drawer(self):
        menu = self.includes.find("include[@name='AbyssNativePVRSideBar']")
        for cid in (9000, 6056):
            self.assertEqual(menu.findtext(f".//control[@id='{cid}']/onback"), "50")

    def test_guide_uses_native_paging_date_search_and_dialog_controls(self):
        doc = ET.parse(self.xml / "MyPVRGuide.xml")
        grid = doc.find(".//control[@type='epggrid'][@id='50']")
        self.assertEqual(grid.findtext("onup"), "8370")
        self.assertEqual(grid.findtext("pagecontrol"), "60")
        self.assertEqual(grid.findtext("itemlayout/control[@type='label']/label"), "$INFO[ListItem.Label]")
        self.assertEqual(grid.find("itemlayout").get("height"), grid.find("channellayout").get("height"))
        actions = {a.text for a in doc.findall(".//onclick")}
        self.assertTrue({"SendClick(28)", "PVR.EpgGridControl(selectdate)",
                         "PVR.EpgGridControl(currentprogramme)", "ActivateWindow(TVSearch,return)"} <= actions)
        self.assertIn("ActivateWindow(RadioSearch,return)", actions)
        dvr = ET.parse(self.xml / "MyPVRRecordings.xml")
        for mode, condition in (("TV", "!"), ("Radio", "")):
            button = dvr.find(f".//onclick[.='ActivateWindow({mode}Timers,return)']")
            self.assertEqual(button.get("condition"), condition + "Window.IsActive(10706)")
        guide = ET.parse(self.xml / "DialogPVRChannelGuide.xml")
        self.assertEqual(guide.findtext("defaultcontrol"), "11")
        detail = ET.parse(self.xml / "DialogPVRInfo.xml")
        ids = {p.get("value") for p in detail.findall(".//control[@id='5000']//param[@name='id']")}
        self.assertTrue({"4", "5", "6", "8", "9", "11"} <= ids)

    def test_weather_tables_return_to_the_summary_and_use_provider_data(self):
        page = ET.parse(self.xml / "MyWeather.xml")
        self.assertIsNotNone(page.find(".//onclick[.='Weather.Refresh']"))
        self.assertIsNotNone(page.find(".//onclick[.='RunScript(skin.abyss.classic,location)']"))
        timers = ET.parse(self.xml / "Timers.xml")
        ready = timers.find(".//timer[name='AbyssHomeFocus510']")
        self.assertIn("Integer.IsGreater(Container(510).NumItems,0)", ready.findtext("start"))
        empty = timers.find(".//timer[name='AbyssWeatherEmpty']")
        self.assertIn("ControlGroup(9599).HasFocus", empty.findtext("start"))
        self.assertEqual(empty.findtext("onstart"), "SetFocus(9510)")
        reset = timers.find(".//timer[name='AbyssWeatherReset']")
        self.assertEqual(reset.findtext("onstart"), "SetFocus(8370)")
        for cid in (15100, 15200, 70000):
            self.assertIn(f"Control.HasFocus({cid})", reset.findtext("start"))
            timer = timers.find(f".//timer[name='AbyssWeather{cid}']")
            self.assertIn(f"Control.IsVisible({cid+1})", timer.findtext("start"))
            self.assertIn(f"Integer.IsGreater(Container({cid}).NumItems,0)", timer.findtext("start"))
            self.assertEqual(timer.findtext("onstart"), f"SetFocus({cid})")
        for cid, source in ((15100, "Day0.Title"), (15200, "Hourly.1.Time"), (70000, "Map.1.Area")):
            table = page.find(f".//control[@id='{cid}']")
            self.assertEqual(table.findtext("onback"), "8370")
            self.assertIn(source, table.findtext("content/item/visible"))
        self.assertIn("ClearProperty", page.findtext(".//control[@id='8370']/onfocus"))

    def test_broadcast_translations_are_complete_and_unique(self):
        import broadcast
        for lang in (*broadcast.TEXT, "fr_ca"):
            rel = f"language/resource.language.{lang}/strings.po"
            po = (self.xml.parent / rel).read_text(encoding="utf-8")
            for key, original in enumerate(broadcast.TEXT["en_gb"], 31784):
                msg = f'msgctxt "#{key}"'
                self.assertEqual(po.count(msg), 1, (lang, key))
                value = broadcast.TEXT["fr_fr" if lang == "fr_ca" else lang][key-31784]
                self.assertTrue(value)
                self.assertIn(f'{msg}\nmsgid "{original}"\nmsgstr "{"" if lang == "en_gb" else value}"', po)
