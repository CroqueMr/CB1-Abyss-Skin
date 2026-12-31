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


class PreviewTests(unittest.TestCase):
    def test_complete_locales(self):
        translations = customise.catalog()
        self.assertEqual(len(translations), 19)
        for locale, strings in translations.items():
            with self.subTest(locale=locale):
                self.assertEqual(strings.keys(), translations["en_gb"].keys())
                self.assertTrue(all(t.strip() for t in strings.values()))
                for age in views.WEEKS:
                    if age > 1:
                        self.assertIn(str(age), views.label_age(age, strings.get))
        for locale, small, large in (("ru_ru", "недели", "недель"), ("pl_pl", "tygodnie", "tygodni")):
            for n in (2, 4, 12, 52):
                suffix = large if n == 12 else small
                self.assertEqual(views.label_age(n, translations[locale].get), f"{n} {suffix}")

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

    def test_apply_defers_persistence_until_window_close_has_finished(self):
        module = self.module
        dlg = self.dialog
        dlg.reset = False
        dlg.commit = True
        module.Editor = Mock(return_value=dlg)
        module.options = Mock(return_value={"palette": "Ink", "tabs": [], "rows": {"Home": []}})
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

    def test_long_titles_use_an_icon_only_in_the_miniature(self):
        with patch.dict(sys.modules, {"excerpt": excerpt}):
            self.assertEqual(self.module.preview_tab("Home", "Home"), ("Home", ""))
            self.assertEqual(self.module.preview_tab("Home", "Schermata principale"), ("", "abyss/House.png"))
            self.assertEqual(self.module.preview_tab("Shows", "Émissions de télévision"), ("", "abyss/Tv.png"))

    def test_editor_focus_uses_the_mockup_mix_on_all_themes(self):
        tree = ET.fromstring("<vars>" + customise.editor_variables() + "</vars>")
        for role in ("Surface", "Spot", "Rim"):
            data = tree.findall(f'variable[@name="Editor{role}"]/value')
            self.assertEqual(len(data), len(customise.NAMES))
        self.assertEqual(tree.findtext('variable[@name="EditorSpot"]/value'), "FF1A3C5E")

    def test_only_the_focused_list_draws_the_selection(self):
        tree = ET.fromstring(customise.editor())
        for cid in (90, 91):
            focus = tree.find(f'.//control[@id="{cid}"]/focusedlayout')
            highlights = focus.findall('.//control[texture="abyss/ed-r14.png"]')
            self.assertTrue(highlights)
            for visible in focus.findall('./control[@type="group"]/visible'):
                self.assertIn(f"Control.HasFocus({cid})", visible.text)
        for cid in range(81, 86):
            self.assertEqual(tree.findtext(f'.//control[@id="{cid}"]/width'), "auto")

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
        self.assertEqual(
            events, [("fill", 0), ("fill", 1), "reset", ("bind", 2), ("select", 1), ("focus", 90)]
        )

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
