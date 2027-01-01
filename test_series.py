# SPDX-License-Identifier: GPL-2.0-or-later
"""Series navigation uses Kodi's own directory order and episode identifiers."""
import sys
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

from abyss import series
import scene
import series_view


def row(dbid, season, episode, playcount=0, position=0, date=""):
    return {"season": season, "episode": episode, "episodeid": dbid, "lastplayed": date,
            "playcount": playcount, "resume": {"position": position, "total": 90}}


class Series(unittest.TestCase):
    def test_bookmarks_rewatches_and_specials(self):
        episodes = [row(100, 0, 1, position=12), row(230, 2, 4, position=90), row(127, 1, 2),
                    row(205, 2, 1, 1, 14, "2026-03-05"), row(108, 1, 1, 0, 9, "2026-03-02")]
        self.assertEqual(series.suggestions(episodes), ("2", {"0": "100", "1": "108", "2": "205"}))
        self.assertEqual(series.suggestions(episodes[:1]), ("0", {"0": "100"}))
        self.assertEqual(series.suggestions(episodes[:3])[0], "1")
        self.assertEqual(series.suggestions([]), ("", {}))
        self.assertEqual(series.suggestions([row(22, 1, 1, 1), row(99, 2, 1)])[0], "2")

    def test_provider_changes_do_not_steal_focus(self):
        rpc = Mock(return_value={"episodes": [row(70, 2, 1), row(88, 2, 5, position=9), row(12, 1, 1)]})
        kodi, win = Mock(), Mock()
        labels = {"Container(5106).ListItem.Season": "1", "Container(5106).NumItems": "2",
                  "Container(5106).ListItemAbsolute(1).Season": "2", "Container(5104).ListItem.Season": "1",
                  "Container(5104).NumItems": "2", "Container(5104).ListItem.DBID": "12",
                  "Container(5104).ListItemAbsolute(1).DBID": "88"}
        states = {"Control.HasFocus(5300)"}
        kodi.getInfoLabel.side_effect = labels.get
        kodi.getCondVisibility.side_effect = states.__contains__
        with patch.dict(sys.modules, xbmc=kodi, sheets_runtime=Mock(rpc=rpc)):
            cursor = series.Cursor("71")
            cursor.update(win)
            win.getControl.assert_called_once_with(5106)
            win.getControl.return_value.selectItem.assert_called_once_with(1)
            win.reset_mock()
            labels["Container(5106).ListItem.Season"] = "2"
            cursor.update(win)
            win.getControl.assert_not_called()
            labels.update({"Container(5104).ListItem.Season": "2", "Container(5104).ListItem.DBID": "70"})
            states.add("Container(5104).IsUpdating")
            cursor.update(win)
            win.getControl.assert_not_called()
            states.clear()
            cursor.update(win)
            win.getControl.assert_called_once_with(5104)
            win.getControl.return_value.selectItem.assert_called_once_with(1)
            win.reset_mock()
            states.add("Control.HasFocus(5104)")
            cursor.update(win)
            self.assertEqual(cursor.saved["2"], "70")
            win.setFocus.assert_not_called()
            win.getControl.assert_not_called()
        rpc.assert_called_once()

    def test_one_jacket_and_six_cards(self):
        xml = ET.fromstring("<controls>" + scene.artwork() + series_view.episodes() + "</controls>")
        self.assertEqual(len(xml.findall(".//texture[.='$VAR[AbyssSeasonPoster]']")), 1)
        self.assertNotIn("Container(5104).ListItem.Art(thumb)", scene.artwork())
        self.assertFalse(xml.findall(".//animation[@type='Visible']/effect[@type='zoom']"))
        rail = xml.find("control[@id='5104']")
        self.assertEqual(int(rail.findtext("width")), 6 * int(rail.find("itemlayout").get("width")))
        self.assertEqual("0", rail.find("content").get("limit"))
        self.assertEqual("5106", rail.findtext("onback"))
        self.assertEqual("5106", rail.findtext("onup"))
        self.assertNotIn("Container(5104)", scene.jacket(False))
        self.assertIn("Abyss.PreviewSeason", scene.PREVIEW)

    def test_native_all_seasons_uses_episodes_and_preserves_specials(self):
        tree = ET.fromstring("<vars>" + scene.variables() + "</vars>")
        cases = tree.find("variable[@name='AbyssSeasonKey']").findall("value")
        self.assertIn("String.IsEmpty(ListItem.Season)", cases[0].get("condition"))
        self.assertEqual("-1", cases[0].text)
        self.assertEqual("$INFO[ListItem.Season]", cases[1].text)
        self.assertIn("ListItem.DBType,episode", series_view.AVAILABLE)
        rpc = Mock(return_value={"episodes": [row(3, 0, 1), row(91, 2, 1, position=25)]})
        kodi, win = Mock(), Mock()
        labels = {"Container(5104).ListItem.DBType": "season", "Container(5104).ListItem.DBID": "3",
                  "Container(5104).ListItemAbsolute(0).DBID": "3",
                  "Container(5104).ListItemAbsolute(1).DBID": "91", "Container(5104).NumItems": "2"}
        kodi.getInfoLabel.side_effect = labels.get
        kodi.getCondVisibility.side_effect = lambda value: value == "Control.HasFocus(5300)"
        with patch.dict(sys.modules, xbmc=kodi, sheets_runtime=Mock(rpc=rpc), xbmcgui=Mock()):
            cursor = series.Cursor("8", "")
            cursor.update(win)
            win.getControl.assert_not_called()
            series.command("seriesplay", "3")
            rpc.assert_called_once()
            labels["Container(5104).ListItem.DBType"] = "episode"
            cursor.update(win)
            win.getControl.return_value.selectItem.assert_called_once_with(1)
            win.reset_mock()
            series.Cursor("8", "0").update(win)
            win.getControl.return_value.selectItem.assert_called_once_with(0)

    def test_no_playback_on_cancel_or_replaced_item(self):
        episode = dict(row(42, 1, 3, position=48), title="Three")
        rpc = Mock(return_value={"episodedetails": episode})
        kodi, gui = Mock(), Mock()
        kodi.getLocalizedString.side_effect = str
        kodi.getCondVisibility.side_effect = lambda value: value == "Window.IsActive(movieinformation)"
        labels = {"Container(5104).ListItem.DBType": "episode", "Container(5104).ListItem.DBID": "42"}
        kodi.getInfoLabel.side_effect = labels.get
        with patch.dict(sys.modules, xbmc=kodi, xbmcgui=gui, sheets_runtime=Mock(rpc=rpc)):
            series.command("seriesplay", "43")
            rpc.assert_not_called()
            gui.Dialog.return_value.select.return_value = -1
            series.command("seriesplay", "42")
            kodi.executebuiltin.assert_not_called()
            self.assertEqual(rpc.call_count, 1)

            def leave(*args):
                labels["Container(5104).ListItem.DBID"] = "43"
                return 0

            gui.Dialog.return_value.select.side_effect = leave
            series.command("seriesplay", "42")
            kodi.executebuiltin.assert_not_called()
            self.assertEqual(rpc.call_count, 2)
