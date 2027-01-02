# SPDX-License-Identifier: GPL-2.0-or-later
"""Offline checks for the Kodi layout dialog and its localized previews."""

import importlib.util
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import customise
from abyss import excerpt, header_metrics, views


class LanguageReloadTests(unittest.TestCase):
    def test_detail_glass_retries_cold_art_and_stops_polling_once_cached(self):
        stubs = {"xbmc": Mock(), "xbmcgui": Mock(), "xbmcvfs": Mock(),
                 "excerpt": excerpt, "header_metrics": header_metrics}
        spec = importlib.util.spec_from_file_location("glass", Path(__file__).parent / "abyss/glass.py")
        glass = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, stubs):
            spec.loader.exec_module(glass)
        target = Path(__file__)
        frames = Mock()
        detail = glass.DetailGlass(712)
        with patch.object(glass, "cached", side_effect=[None, target]) as cache, patch.object(
            glass.time, "monotonic", side_effect=[1.0, 1.01, 1.25]
        ):
            self.assertIsNone(detail.resolve(frames, False, 0, 96))
            self.assertIsNone(detail.resolve(frames, False, 0, 96))
            frames.get.assert_not_called()
            self.assertEqual(cache.call_count, 1)
            detail.resolve(frames, False, 0, 96)
            detail.resolve(frames, True, 0, 96)
            self.assertEqual(cache.call_count, 2)
            film, show = frames.get.call_args_list
            self.assertNotEqual(film.args[0], show.args[0])

    def test_control_labels_use_one_gui_snapshot_even_during_skin_reload(self):
        rpc = Mock(return_value={"Control.GetLabel(5192)": "art", "Control.GetLabel(5193)": "plot"})
        stubs = {
            "xbmc": Mock(),
            "xbmcgui": Mock(),
            "xbmcvfs": Mock(),
            "excerpt": excerpt,
            "header_metrics": header_metrics,
            "sheets_runtime": SimpleNamespace(rpc=rpc),
        }
        spec = importlib.util.spec_from_file_location("glass", Path(__file__).parent / "abyss/glass.py")
        glass = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, stubs):
            spec.loader.exec_module(glass)
            self.assertEqual(glass.control_labels(5190, 5192, 5193), ("", "art", "plot"))
            rpc.assert_called_once_with(
                "XBMC.GetInfoLabels",
                labels=["Control.GetLabel(5190)", "Control.GetLabel(5192)", "Control.GetLabel(5193)"],
            )
            stubs["xbmc"].getInfoLabel.assert_not_called()
            self.assertEqual(glass.cached("abyss/lueur-Boreal.jpg"), glass.ART / "lueur-Boreal.jpg")
            stubs["xbmc"].executeJSONRPC.assert_not_called()
            rpc.return_value = {"Container(510).Position": "0", "Container(5102).Position": "3"}
            self.assertEqual(glass.control_labels(5190, "Container(510).Position",
                                                 "Container(5102).Position"), ("", "0", "3"))

    def test_selected_tab_is_known_before_loading_detail_art(self):
        stubs = {"xbmc": Mock(), "xbmcgui": Mock(), "xbmcvfs": Mock(),
                 "excerpt": excerpt, "header_metrics": header_metrics}
        spec = importlib.util.spec_from_file_location("glass", Path(__file__).parent / "abyss/glass.py")
        glass = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, stubs):
            spec.loader.exec_module(glass)
            home = Mock()
            home.getProperty.return_value = "1"
            for window, tab in ((10000, 0), (11141, 1), (11142, 2), (11143, 6), (11144, 8)):
                self.assertEqual(glass.detail_origin(home, window), 1)
                home.getProperty.assert_called_with(f"Abyss.Page{tab}")
                home.setProperty.assert_any_call("Abyss.DetailTab", str(tab))
                home.setProperty.assert_called_with("Abyss.DetailPage", "1")



class PreviewTests(unittest.TestCase):
    def test_complete_locales(self):
        translations = customise.catalog()
        self.assertEqual(len(translations), 19)
        for locale, strings in translations.items():
            with self.subTest(locale=locale):
                self.assertEqual(strings.keys(), translations["en_gb"].keys())
                self.assertTrue(all(t.strip() for t in strings.values()))
                for preset, label in views.ART_LABELS.items():
                    self.assertIn(str(views.columns(preset)), strings[label])
                for msg in range(31918,31924):
                    self.assertTrue(strings[msg].strip())
                for age in views.WEEKS:
                    if age > 1:
                        self.assertIn(str(age), views.label_age(age, strings.get))
        for locale, small, large in (("ru_ru", "недели", "недель"), ("pl_pl", "tygodnie", "tygodni")):
            for n in (2, 4, 12, 52):
                suffix = large if n == 12 else small
                self.assertEqual(views.label_age(n, translations[locale].get), f"{n} {suffix}")

    def test_theme_preview_has_its_own_backdrop(self):
        from layout_preview import illustration, is_value

        preview = ET.fromstring(illustration())
        paint = is_value("preview", "paint")

        def background(visible):
            layer = preview.find(f"./control[visible='{visible}']")
            self.assertIsNotNone(layer)
            scene = layer.findtext("./control/texture")
            self.assertTrue(scene)
            return scene

        self.assertNotEqual(background(paint), background("!" + paint))

    def test_theme_preview_demonstrates_controls_without_changing_settings(self):
        from layout_preview import appearance
        from palettes import NAMES, colors

        previews = ET.fromstring("<previews>" + appearance() + "</previews>")
        self.assertEqual(len(previews), 5)
        for name, card in zip(NAMES, previews):
            with self.subTest(theme=name):
                self.assertIn("Slate" if name == "Vert" else name, card.findtext("visible"))
                labels = {node.text for node in card.findall(".//label")}
                for text in (342, 20343, 287, 13376):
                    self.assertIn(f"$LOCALIZE[{text}]", labels)
                palette = colors(name)
                self.assertNotEqual(palette["Top"], palette["Bottom"])
                for role in ("Track", "Focus", "Accent", "Bottom", "Top"):
                    self.assertIn(palette[role], ET.tostring(card, encoding="unicode"))
                self.assertIsNotNone(card.find('.//animation[@pulse="true"]/effect[@type="zoom"]'))
                self.assertIsNotNone(card.find('.//animation[@pulse="true"]/effect[@type="slide"]'))
                self.assertFalse(card.findall(".//onclick"))
                self.assertTrue(all(c.get("type") in ("group", "image", "label")
                                    for c in card.iter("control")))

    def test_all_preview_loops_can_be_disabled(self):
        tree = ET.fromstring(customise.editor())
        pulses = tree.findall('.//animation[@pulse="true"]')
        self.assertTrue(pulses)
        for pulse in pulses:
            self.assertIn("!Skin.HasSetting(Abyss.Reduce)", pulse.attrib["condition"])

    def setUp(self):
        spec = importlib.util.spec_from_file_location("editor", Path(__file__).parent / "abyss/configure.py")
        module = importlib.util.module_from_spec(spec)
        stubs = {
            "xbmc": Mock(),
            "xbmcgui": SimpleNamespace(WindowXMLDialog=object, ListItem=object),
            "views": views,
            "sheets_runtime": Mock(),
        }
        with patch.dict(sys.modules, stubs):
            spec.loader.exec_module(module)
        self.module = module
        self.dialog = module.Editor()

    def test_surface_choice_is_independent_and_backwards_compatible(self):
        for bar in ("glass", "theme", "grey"):
            for buttons in ("glass", "theme", "grey"):
                active = set()
                for key, value in (("Bar", bar), ("Buttons", buttons)):
                    if value != "glass":
                        active.add(f"Skin.HasSetting(Abyss.Flat{key})")
                    if value == "grey":
                        active.add(f"Skin.HasSetting(Abyss.Grey{key})")
                self.module.xbmc.getCondVisibility.side_effect = active.__contains__
                self.assertEqual(self.module.finish("Bar"), bar)
                self.assertEqual(self.module.finish("Buttons"), buttons)
        self.module.xbmc.getCondVisibility.side_effect = {"Skin.HasSetting(Abyss.GreyBar)"}.__contains__
        self.assertEqual(self.module.finish("Bar"), "glass")

    def test_grey_is_neutral_translucent_and_localised(self):
        import palettes
        from layout_preview import finish
        alpha, r, g, b = bytes.fromhex(palettes.FLAT_GREY)
        self.assertEqual(r, g)
        self.assertEqual(g, b)
        self.assertTrue(0 < alpha < 255)
        self.assertIn(palettes.FLAT_GREY, finish())
        self.assertIn(palettes.FLAT_GREY, palettes.header_colors())
        for lang, values in customise.catalog().items():
            self.assertNotEqual(values[31889], values[31890], lang)
            self.assertTrue(all(values[n].startswith("Flat") for n in (31889, 31890)), lang)

    def test_pill_switches_keep_both_formats_independently(self):
        for video, music in ((True,True),(False,True),(True,False),(False,False)):
            data = dict(background=video, mini="poster", musicPill=music, musicArt="none")
            editor = SimpleNamespace(data=data,page=5,choice=None)
            keys = [r[0] for r in self.module.Editor.items(editor)]
            self.assertIn("background",keys)
            self.assertIn("musicPill",keys)
            self.assertEqual(video, "mini" in keys)
            self.assertEqual(music, "musicArt" in keys)
            self.assertEqual(("poster","none"),(data["mini"],data["musicArt"]))

    def test_flat_transparency_and_motion_are_independent(self):
        from abyss.header_metrics import flat_tint
        self.assertEqual([flat_tint("C4123456", alpha) for alpha in ("none","low","high","invalid")],
                         ["FF123456","CC123456","7A123456","CC123456"])
        m = self.module
        active = {"Skin.HasSetting(Abyss.FlatBar)", "Skin.HasSetting(Abyss.PageScroll)"}
        m.xbmc.getCondVisibility.side_effect = active.__contains__
        m.xbmc.getInfoLabel.side_effect = lambda tag: {"Skin.String(Abyss.AlphaBar)": "high",
            "Skin.String(Abyss.AlphaButtons)": "invalid"}.get(tag, "")
        data = m.options(lambda k: [["Home", "Home", True]] if k=="Tab" else [])
        self.assertEqual((data["alphaBar"], data["alphaButtons"], data["advance"]), ("high","low","page"))
        data["audio"] = 1
        rows = [r[0] for r in m.Editor.items(SimpleNamespace(data=data,page=3,choice=None))]
        self.assertIn("alphaBar", rows)
        self.assertNotIn("alphaButtons", rows)

    def test_profile_defaults_and_explicit_choices(self):
        module = self.module
        module.xbmc.getCondVisibility.return_value = False
        module.xbmc.getInfoLabel.return_value = ""
        read = lambda zone: [["Home", "Home", True]] if zone == "Tab" else []
        d = module.options(read)
        self.assertEqual((d["background"], d["mini"], d["flatBar"], d["flatButtons"]),
                         (True, "video", "glass", "glass"))
        self.assertEqual((d["view"]["Home"], d["art"]["Home"], d["rowArt"]), ("Carousel", "5", {}))
        self.assertEqual((True, "album"), (d["musicPill"], d["musicArt"]))
        self.assertEqual(("item", "low", "low"), (d["advance"],d["alphaBar"],d["alphaButtons"]))
        values = {"Abyss.Thumbnail": "none", "Abyss.Artwork": "6",
                  "Abyss.RowArt": views.pack({"Resume": "7", "Movies": "99"})}
        module.xbmc.getInfoLabel.side_effect = lambda v: values.get(v[12:-1], "")
        module.xbmc.getCondVisibility.side_effect = lambda v: v in (
            "Skin.HasSetting(Abyss.PauseOnExit)", "Skin.HasSetting(Abyss.FlatButtons)")
        d = module.options(read)
        self.assertEqual((d["background"], d["mini"], d["flatBar"], d["flatButtons"]),
                         (False, "none", "glass", "theme"))
        self.assertEqual((d["art"]["Home"], d["rowArt"]), ("6", {"Resume": "7"}))
        self.assertEqual((True, "album"), (d["musicPill"], d["musicArt"]))
        module.xbmc.getCondVisibility.side_effect = lambda v: v in (
            "Skin.HasSetting(Abyss.HideMusicPill)", "Skin.HasSetting(Abyss.NoAlbum)")
        d = module.options(read)
        self.assertEqual((False, "none"), (d["musicPill"], d["musicArt"]))
        self.assertEqual((True, "none"), (d["background"], d["mini"]))

    @patch.dict(sys.modules, {"excerpt": excerpt})
    def test_five_folders_reorder_and_reuse_a_slot(self):
        dlg = self.dialog
        dlg.data = {"folders": {}, "tabs": [["Home", "Home", True]]}
        dlg.page, dlg.positions, dlg.choice = 1, {1: 1}, None
        dlg.names, dlg.ribbon = {}, SimpleNamespace(widths={})
        dlg.render = Mock()
        dialog = Mock()
        self.module.xbmcgui.Dialog = lambda: dialog
        for i, key in enumerate(views.FOLDERS):
            self.assertEqual(list(dlg.items())[-1][0], "addFolder")
            dialog.browseSingle.return_value = f"/media/Cin%C3%A9ma%20{i}/"
            self.assertTrue(dlg.folder(key))
        self.assertNotIn("addFolder", [k for k,*_ in dlg.items()])
        self.assertEqual(dlg.names["Folder1"], "Cinéma 0")
        dialog.input.return_value = "New name"
        self.assertTrue(dlg.folder("Folder1", rename=True))
        self.assertEqual(dlg.data["tabs"][1][1], "New name")
        dlg.data["tabs"].reverse()
        dlg.origin = "Folder3"
        dlg.accept("toggle")
        self.assertFalse(dlg.data["tabs"][2][-1])
        dlg.accept("remove")
        self.assertNotIn("Folder3", dlg.data["folders"])
        self.assertEqual(list(dlg.items())[-1][0], "addFolder")
        self.assertEqual(len(dlg.data["folders"]), 4)
        dialog.browseSingle.return_value = ""
        self.assertFalse(dlg.folder("Folder3"))
        self.assertEqual(len(dlg.data["folders"]), 4)
        dialog.browseSingle.return_value = "/media/Fifth/"
        dlg.entries = list(dlg.items())
        dlg.position = lambda: len(dlg.entries) - 1
        dlg.activate()
        self.assertEqual(dlg.data["folders"]["Folder3"][0], "Fifth")
        self.assertEqual(len(dlg.data["folders"]), 5)

    def test_row_format_follows_genre_after_reordering(self):
        rows = [["g23", "", False], ["g42", "", True], ["Movies", "", True]]
        d = {"rows":{"Home": rows}, "art":{"Home":"5"}, "rowArt":{"g23":"7", "g42":"6"}}
        values = {}
        with patch.dict(sys.modules, {"genres": SimpleNamespace(SLOTS=3)}):
            self.module.save_rows(d, values.__setitem__)
            self.assertEqual(values["Abyss.RailGenre0"], "6")
            self.assertEqual(values["Abyss.RailGenre1"], "")
            self.assertEqual(values["Abyss.Stride"], "5")
            rows[0][2] = True
            self.module.save_rows(d, values.__setitem__)
            self.assertEqual(values["Abyss.RailGenre0"], "7")
            self.assertEqual(values["Abyss.RailGenre1"], "6")
            self.assertEqual(values["Abyss.Stride"], "7")
            d["rowArt"].clear()
            self.module.save_rows(d, values.__setitem__)
            self.assertEqual(values["Abyss.RailGenre0"], "")
            self.assertEqual(values["Abyss.Stride"], "")

    def test_ink_sounds_enabled_only_on_explicit_selection(self):
        pack = "resource.uisounds.ink"
        self.module.rpc = Mock(side_effect=[{"addon": {"enabled": False}}, "OK", True, {"value": pack}])
        self.assertTrue(self.module.activate_sounds(pack))
        self.assertEqual(self.module.rpc.call_args_list[1].args[0], "Addons.SetAddonEnabled")
        self.assertEqual(self.module.rpc.call_args_list[2].kwargs["value"], pack)
        self.module.rpc = Mock(side_effect=[{"addon": {"enabled": True}}, True, {"value": pack}])
        self.assertTrue(self.module.activate_sounds(pack))
        self.assertEqual(self.module.rpc.call_count, 3)

    def test_failed_sound_activation_aborts_before_setting_a_disabled_pack(self):
        self.module.rpc = Mock(side_effect=[{"addon": {"enabled": False}}, "Failed"])
        self.assertFalse(self.module.activate_sounds("unknown"))
        self.module.rpc.assert_not_called()
        self.assertFalse(self.module.activate_sounds("resource.uisounds.ink"))
        self.assertEqual(self.module.rpc.call_count, 2)

    def test_apply_defers_persistence_until_window_close_has_finished(self):
        module = self.module
        dlg = self.dialog
        dlg.reset = False
        dlg.commit = True
        module.Editor = Mock(return_value=dlg)
        module.options = Mock(return_value={"palette": "Ink", "tabs": [], "rows": {"Home": []},
                                            "borders": None, **dict.fromkeys(module.APP_KEYS, -1)})
        dlg.doModal = lambda: dlg.data.update(palette="Boreal")
        events = []
        module.xbmc.getCondVisibility.side_effect = [True, True, False]
        monitor = module.xbmc.Monitor.return_value
        monitor.waitForAbort.side_effect = lambda _: events.append("frame")
        module.apply_theme = lambda name: events.append(name)
        save, store = Mock(), Mock()
        module.open_editor(None, save, store, ".")
        self.assertEqual(events, ["frame", "frame", "Boreal"])
        module.xbmc.getCondVisibility.assert_called_with("Window.IsVisible(InkConfigure.xml)")
        save.assert_not_called()
        store.assert_not_called()
        module.xbmc.executebuiltin.assert_not_called()

    def test_reorder_preserves_native_controls_and_avoids_repainting(self):
        dlg = self.dialog
        dlg.properties = {}
        dlg.owners = {"line": {}, "nav": {}}
        dlg.setProperty = Mock()
        original = dlg.bind("line", ["a", "b", "c"], "b").copy()
        self.assertEqual(dlg.bind("line", ["a", "c", "b"], "b"), original)
        self.assertEqual(dlg.properties["rowSelected"], str(original["b"]))
        dlg.setProperty.reset_mock()
        dlg.bind("line", ["a", "c", "b"], "b")
        dlg.setProperty.assert_not_called()
        changed = dlg.bind("line", ["a", "b", "d"], "d")
        self.assertNotEqual(original["c"], changed["d"])

    def test_layout_keeps_one_selection_across_sections_and_choice_lists(self):
        dlg = self.dialog
        dlg.page, dlg.choice = 0, None
        dlg.items = lambda: [(n,) for n in range(7)]
        dlg.rows, dlg.sections = Mock(), Mock()
        dlg.put, dlg.fill, dlg.preview, dlg.setFocusId = Mock(), Mock(), Mock(), Mock()
        dlg.render(4)
        self.assertEqual(len(dlg.rows.addItems.call_args.args[0]), 2)
        self.assertEqual(len(dlg.sections.addItems.call_args.args[0]), 5)
        dlg.rows.selectItem.assert_called_with(1)
        dlg.sections.selectItem.assert_called_with(2)
        dlg.setFocusId.assert_called_with(91)
        dlg.getFocusId = lambda: 91
        dlg.sections.getSelectedPosition.return_value = 2
        self.assertEqual(dlg.position(), 4)
        dlg.choice = [("a", "A")]
        dlg.render(1)
        dlg.put.assert_called_with("split", 0)
        dlg.rows.selectItem.assert_called_with(1)
        dlg.setFocusId.assert_called_with(90)
        dlg.sections.addItems.assert_called_once()

    def test_miniature_measures_titles_before_compacting_them(self):
        names = {"Home": "Home", "Movies": "Movies", "Shows": "TV shows", "TV": "TV", "DVR": "DVR"}
        widths = {"Home": 64, "Movies": 72, "Shows": 88, "TV": 43, "DVR": 53}
        tabs = self.module.preview_tabs(list(names), names, False, widths)
        self.assertGreater(tabs["Shows"][2], tabs["Movies"][2])
        self.assertLess(tabs["TV"][2], tabs["Home"][2])
        names["Home"] = "Schermata principale"
        widths["Home"] = 164
        full = self.module.preview_tabs(list(names)[:3], names, False, widths)
        self.assertEqual(full["Home"][0], names["Home"])
        compact = self.module.preview_tabs(list(names)[:3], names, True, widths)
        self.assertLessEqual(sum(t[2] for t in compact.values()), 282)
        self.assertEqual(compact["Home"][1], "abyss/House.png")

    def test_appearance_is_the_initial_page(self):
        dlg = self.dialog
        dlg.getControl = Mock()
        dlg.setProperty = Mock()
        dlg.data = {"tabs": [], "rows": {}}
        dlg.show_page = Mock()
        with patch.object(self.module, "Ribbon"):
            dlg.onInit()
        dlg.show_page.assert_called_once_with(3)

    def test_first_run_secondary_action_is_explicit_and_never_saves(self):
        dlg = self.dialog
        dlg.welcome = True
        dlg.data = dlg.original = {}
        dlg.choice = [("Ink", "Ink")]
        dlg.commit = dlg.deferred = False
        dlg.close = Mock()
        dlg.onClick(93)
        self.assertTrue(dlg.deferred)
        self.assertFalse(dlg.commit)
        dlg.close.assert_called_once()
        names = customise.catalog()
        self.assertEqual(names['fr_fr'][31868], 'Plus tard')
        for loc, messages in names.items():
            self.assertNotEqual(messages[31868], messages[31824], loc)
            self.assertTrue(messages[31869] and messages[31870], loc)

    def test_interrupted_first_run_is_not_a_later_choice(self):
        module, dlg = self.module, self.dialog
        dlg.commit = dlg.reset = dlg.deferred = False
        dlg.doModal = Mock()
        module.options = Mock(return_value={})
        module.xbmc.getCondVisibility.return_value = False
        with patch.object(module, "Editor", return_value=dlg):
            self.assertFalse(module.open_editor(None, None, None, ".", welcome=True))

    def test_tab_arrows_change_pages_without_stealing_focus(self):
        dlg = self.dialog
        dlg.entries, dlg.choice, dlg.page = [], None, 0
        dlg.show_page = Mock()
        dlg.onFocus(82)
        dlg.show_page.assert_called_once_with(1, enter=False)
        dlg.setFocusId = Mock()
        dlg.page = 1
        dlg.onClick(82)
        dlg.setFocusId.assert_called_once_with(90)

    def test_strips_move_only_on_new_targets_and_preserve_end_caps(self):
        dlg = self.dialog
        controls = {cid: Mock() for cid in [*range(81, 87), *range(210, 213), *range(310, 313)]}
        dlg.setProperty = Mock()
        dlg.names = {"TV": "TV"}
        dlg.getControl = controls.__getitem__
        self.module.xbmc.getCondVisibility.return_value = False
        measure = iter([121.4, 268.5, 252.5, 118.3, 193.4, 125.0])
        with patch.object(self.module, "text_metrics", return_value=(lambda s: next(measure), len)):
            bar = self.module.Ribbon(dlg)
        self.assertEqual([x for x, _ in bar.chapters], [0, 171, 490, 792, 961, 1204])
        for page, (_, width) in zip(views.CHAPTERS, bar.chapters):
            controls[81 + page].setWidth.assert_called_once_with(width)
        bar.pill(210, 50, 180, 36)
        bar.pill(210, 50, 180, 36)
        for cid in range(210, 213):
            controls[cid].setAnimations.assert_called_once()
        bar.pill(210, 30, 220, 36)
        self.assertEqual([bar.targets[c][1] for c in range(210, 213)], [30, 184, 184])
        dlg.setProperty.assert_called_with("strip210", "1")
        self.assertEqual(len({bar.targets[c][2] for c in range(210, 213)}), 1)
        self.assertIn("effect=zoom", controls[311].setAnimations.call_args.args[0][0][1])
        self.assertIn("effect=slide", controls[312].setAnimations.call_args.args[0][0][1])

    def test_interrupted_strip_starts_where_the_previous_one_was_painted(self):
        dlg = self.dialog
        dlg.getControl = Mock()
        dlg.setProperty = Mock()
        dlg.names = {}
        with patch.object(self.module, "text_metrics", return_value=(lambda s: 100, len)):
            bar = self.module.Ribbon(dlg)
        bar.reduced = False
        with patch.object(self.module, "monotonic", side_effect=[1.0, 2.0, 2.11, 3.0]):
            bar.pill(202, 0, 140, 22, 220)
            bar.pill(202, 172, 280, 22, 220)
            bar.pill(202, 0, 140, 22, 220)
            self.assertAlmostEqual(bar.targets[202][0], 86)
            self.assertAlmostEqual(bar.targets[203][0], 188)
            self.assertEqual(bar.targets[203], bar.targets[204])
            bar.reduced = True
            bar.pill(202, 172, 280, 22, 220)
            for cid in (202, 203, 204):
                origin, dest, *_ = bar.targets[cid]
                self.assertEqual(origin, dest)

    def test_editor_focus_uses_the_live_palette_and_meets_the_underline(self):
        tree = ET.fromstring("<vars>" + customise.editor_variables() + "</vars>")
        surfaces = tree.findall('variable[@name="EditorSurface"]/value')
        self.assertEqual(len(surfaces), len(customise.NAMES))
        for cid in (90, 91):
            colors = tree.findall(f'variable[@name="EditorFocus{cid}"]/value')
            self.assertEqual(colors[0].get("condition"), f"Control.HasFocus({cid})")
            self.assertEqual([v.text for v in colors], ["CB1FocusText", "CB1Text"])
        strip = ET.fromstring("<strip>" + customise.chapter_strip() + "</strip>")
        self.assertEqual(strip.findtext('.//control[@id="80"]/itemgap'), "18")
        for cid in (202, 203, 204):
            part = strip.find(f'.//control[@id="{cid}"]')
            face = part.find('./control/texture[@colordiffuse="CB1Focus"]/..')
            rule = part.find('./control/texture[@colordiffuse="CB1Track"]/..')
            self.assertEqual(face.findtext("height"), rule.findtext("top"))
            self.assertIn("Control.HasFocus(81)", face.findtext("visible"))
            self.assertEqual(rule.findtext("height"), "3")
            self.assertIsNone(rule.find("visible"))

    def test_only_the_focused_list_draws_the_selection(self):
        tree = ET.fromstring(customise.editor())
        for cid in (90, 91):
            focus = tree.find(f'.//control[@id="{cid}"]/focusedlayout')
            highlights = focus.findall('.//control[texture="abyss/ed-r14.png"]')
            self.assertTrue(highlights)
            for visible in focus.findall('./control[@type="group"]/visible'):
                self.assertIn(f"Control.HasFocus({cid})", visible.text)
        for cid in range(81, 87):
            self.assertEqual(tree.findtext(f'.//control[@id="{cid}"]/height'), "49")

    def test_choice_rebuild_restores_focus_after_selection(self):
        dlg = self.dialog
        dlg.getFocusId = lambda: 90  # stale until Kodi processes the queued reset
        dlg.page = 3
        dlg.put = Mock()
        dlg.items = lambda: [("a",), ("b",)]
        events = []
        dlg.fill = lambda item, i: events.append(("fill", i))
        dlg.rows = SimpleNamespace(
            setHeight=Mock(),
            reset=lambda: events.append("reset"),
            addItems=lambda items: events.append(("bind", len(items))),
            selectItem=lambda i: events.append(("select", i)),
        )
        dlg.setFocusId = lambda cid: events.append(("focus", cid))
        dlg.preview = Mock()
        dlg.render(1)
        self.assertEqual(events, [("fill", 0), ("fill", 1), "reset", ("bind", 2), ("select", 1), ("focus", 90)])

    def test_layout_sections_remain_visible_until_the_picker_has_focus(self):
        tree = ET.fromstring(customise.editor())
        visible = tree.findtext('.//control[@id="91"]/visible')
        self.assertIn("String.IsEqual(Window.Property(split),1)", visible)
        self.assertIn("| Control.HasFocus(91)", visible)

    def test_move_does_not_read_old_selection_after_async_select(self):
        dlg = self.dialog
        dlg.getFocusId = lambda: 90
        dlg.rows = SimpleNamespace(getSelectedPosition=lambda: 1)
        dlg.choice = None
        dlg.page = 1
        dlg.entries = [("Home",), ("Movies",), ("Shows",)]
        dlg.data = {"tabs": dlg.entries.copy()}
        dlg.preview = Mock()
        dlg.render = Mock()
        dlg.onAction(SimpleNamespace(getId=lambda: 2))
        self.assertEqual(dlg.data["tabs"], [("Home",), ("Shows",), ("Movies",)])
        dlg.render.assert_called_once_with(2, reload=False, previous=1)
        dlg.preview.assert_not_called()
