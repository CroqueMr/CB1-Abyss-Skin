# SPDX-License-Identifier: GPL-2.0-or-later
import runpy
import sys
import unittest
from unittest.mock import Mock, patch
from urllib.parse import unquote
from xml.etree import ElementTree as ET

from abyss import episodes, genres
import cinema


def episode(show, number, date="", position=0, season=1):
    return dict(tvshowid=show, episodeid=show*100+number, season=season, episode=number,
                lastplayed=date, resume=dict(position=position, total=1000),
                file=f"plugin://plugin.video.jellyfin/{show}/{number}", label="Title",
                title="Title", showtitle="Series", playcount=0, art={"tvshow.fanart": "fanart"})


class HomeEpisodes(unittest.TestCase):
    def test_one_pick_per_started_show_in_activity_order(self):
        shows = [dict(tvshowid=i, episode=5, watchedepisodes=1, lastplayed=f"2026-03-0{i}")
                 for i in range(1, 6)]
        shows[2]["watchedepisodes"] = 5
        shows[4]["watchedepisodes"] = 5
        shows.append(dict(tvshowid=6, episode=5, watchedepisodes=0, lastplayed="", dateadded="2026-12-01"))
        resumes = [episode(1, 4, "2026-02-25", 300), episode(1, 3, "2026-03-01", 100),
                   episode(2, 1, "2026-03-02", 60, season=0),
                   dict(episode(5, 2, "2026-03-05", 200), playcount=1),
                   episode(7, 1, position=50)]
        fetch = Mock(side_effect=lambda show: episode(show, 2))
        items = list(episodes.select(shows, resumes, fetch))
        self.assertEqual([502, 402, 202, 103, 701], [e["episodeid"] for e in items])
        self.assertEqual([4, 2], [call.args[0] for call in fetch.call_args_list])

    def test_no_truncation_or_holes_when_one_series_has_only_specials_left(self):
        shows = [dict(tvshowid=i, episode=10, watchedepisodes=2, lastplayed="") for i in range(1, 46)]
        items = list(episodes.select(shows, [], lambda i: episode(i, 3) if i != 7 else None))
        self.assertEqual(set(range(1, 46)) - {7}, {i["tvshowid"] for i in items})
        self.assertEqual(len(items), 44)
        self.assertEqual([], list(episodes.select([], [], None)))

    def test_native_episode_preserves_jellyfin_path_and_bookmark(self):
        data = episode(5, 7, "2026-02-01 03:00:00", 238)
        gui = Mock()
        with patch.dict("sys.modules", {"xbmcgui": gui, "xbmc": Mock()}):
            path, item, folder = episodes.entry(data)
        self.assertFalse(folder)
        self.assertEqual(path, data["file"])
        item.setArt.assert_called_once_with(data["art"])
        tag = item.getVideoInfoTag()
        tag.setDbId.assert_called_once_with(507)
        tag.setMediaType.assert_called_once_with("episode")
        tag.setFilenameAndPath.assert_called_once_with(data["file"])
        tag.setResumePoint.assert_called_once_with(238, 1000)

    def test_home_dispatch_uses_library_paths_and_skips_unstarted_series(self):
        shows = [dict(tvshowid=i, episode=6, watchedepisodes=0, lastplayed="") for i in range(1, 4)]
        shows[0].update(watchedepisodes=1, lastplayed="2026-01-01")
        resume, unwatched = episode(2, 4, "2026-02-01", 200), episode(1, 2)
        runtime = Mock()
        runtime.rpc.side_effect = [{"tvshows": shows}, {"episodes": [resume]}, {"episodes": [unwatched]}]
        plugin = Mock()
        modules = dict(xbmc=Mock(), xbmcgui=Mock(), xbmcplugin=plugin, xbmcvfs=Mock(),
                       sheets_runtime=runtime, excerpt=Mock(), episodes=episodes)
        with patch.dict(sys.modules, modules), patch.object(sys, "argv", ["plugin://skin.abyss/next/", "23", ""]):
            runpy.run_module("abyss.favourite_items", run_name="__main__")
        handle, rows = plugin.addDirectoryItems.call_args.args
        self.assertEqual(handle, 23)
        self.assertEqual([row[0] for row in rows], [resume["file"], unwatched["file"]])
        plugin.endOfDirectory.assert_called_once_with(23, cacheToDisc=False)
        first = runtime.rpc.call_args.kwargs
        self.assertEqual(first["tvshowid"], 1)
        self.assertEqual(first["limits"], {"end": 1})
        self.assertEqual(first["sort"], {"method": "episode", "order": "ascending"})

    def test_first_sync_wakes_empty_shelves_and_does_not_reload_filled_ones(self):
        props = {"Abyss.ResumeReload": "detach"}
        home, xbmc = Mock(), Mock()
        home.getProperty.side_effect = lambda key: props.get(key, "")
        home.setProperty.side_effect = props.__setitem__
        home.clearProperty.side_effect = props.pop
        shelves = genres.Shelves(home)
        self.assertFalse(props)
        with patch.dict(sys.modules, {"xbmc": xbmc}), patch.object(genres, "_query") as query:
            query.return_value = {"episodes": [episode(1, 2, position=120)]}
            xbmc.getCondVisibility.return_value = False
            shelves.refill()
            shelves.reconnect()
            self.assertEqual(props, {"Abyss.ResumeReload": "detach", "Abyss.EpisodesReload": "detach"})
            self.assertEqual(query.call_count, 3)
            xbmc.getCondVisibility.side_effect = lambda condition: "Control.IsVisible" in condition
            shelves.reconnect()
            self.assertEqual(set(props.values()), {"attach"})
            shelves.reconnect()
            self.assertFalse(props)
            self.assertFalse(shelves.pending)
            query.reset_mock()
            shelves.refill()
            query.assert_not_called()
            xbmc.getCondVisibility.side_effect = lambda condition: condition.startswith("Skin.HasSetting")
            shelves.refill()
            query.assert_not_called()

    def test_first_sync_is_isolated_across_rail_windows(self):
        props = {}
        home, xbmc = Mock(), Mock()
        home.getProperty.side_effect = lambda key: props.get(key, "")
        home.setProperty.side_effect = props.__setitem__
        home.clearProperty.side_effect = props.pop
        shelves = genres.Shelves(home)
        xbmc.getCondVisibility.return_value = False
        xbmc.getInfoLabel.return_value = ""
        with patch.dict(sys.modules, {"xbmc": xbmc}), patch.object(genres, "_query") as query, \
                patch.object(genres, "discover", return_value={}):
            query.return_value = {"episodes": [episode(1, 2, position=120)]}
            shelves.update(5108, 11142)
            self.assertEqual(set(props), {"Abyss.ShowsResumeReload", "Abyss.ShowsEpisodesReload"})
            query.reset_mock()
            shelves.update(5108, 11143)
            shelves.update(5108, 11144)
            query.assert_not_called()
            self.assertFalse(props)
            shelves.update(5108, 10000)
            self.assertEqual(set(props), {"Abyss.ResumeReload", "Abyss.EpisodesReload"})
            shelves.update(5108, 11141)
            self.assertFalse(props)
            self.assertEqual(query.call_args.args[0], "VideoLibrary.GetMovies")
            shelves.update(5108, 11142)
            self.assertIn("Abyss.ShowsEpisodesReload", props)
            shelves.invalidate()
            xbmc.getCondVisibility.return_value = True
            shelves.update(5108, 11142)
            self.assertFalse(props)

    def test_mixed_home_uses_the_same_age_in_both_paths(self):
        variables = ET.fromstring("<vars>" + cinema.neighbors() + "</vars>")
        values = variables.find("./variable[@name='AbyssResumeURL']")
        self.assertEqual(values[-2].text.count("_12w.xsp"), 2)
        self.assertIsNone(values[-1].text)
        for weeks in cinema.WEEKS:
            value = next(v for v in values if f"Weeks),{weeks})" in v.get("condition",""))
            self.assertEqual(value.text.count(f"_{weeks}w.xsp"), 2 if weeks else 0)

    def test_continue_watching_has_one_global_sort(self):
        defs = {}
        cinema.home(defs)
        resume = ET.fromstring(defs["RowResume"]).findall(".//control[@id='5100']/content")
        self.assertEqual(len(resume), 1)
        self.assertEqual((resume[0].get("sortby"), resume[0].get("sortorder")), ("lastplayed", "descending"))
        variables = ET.fromstring("<variables>" + cinema.neighbors() + "</variables>")
        self.assertEqual(resume[0].text, "$VAR[AbyssResumeURL]")
        path = variables.findtext("./variable[@name='AbyssResumeURL']/value")
        self.assertEqual([unquote(p) for p in path.removeprefix("multipath://").strip("/").split("/")],
                         ["special://skin/playlists/inprogress_movies.xsp",
                          "special://skin/playlists/abyss_resume_episodes.xsp"])
        rail = ET.fromstring(defs["RowEpisodes"]).find(".//control[@id='5101']")
        self.assertIsNone(rail.find("onclick"))
        self.assertEqual(rail.findtext("content"), "$VAR[AbyssEpisodesURL]")
        self.assertEqual(variables.findtext("./variable[@name='AbyssEpisodesURL']/value"), "plugin://skin.abyss/next/")
        self.assertIsNone(rail.find("content").get("sortby"))
