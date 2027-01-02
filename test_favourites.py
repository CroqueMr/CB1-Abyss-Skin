# SPDX-License-Identifier: GPL-2.0-or-later
"""Contract between Kodi's favourites directory and the two Abyss layouts."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
from urllib.parse import quote

import favourites


def shortcut(command):
    return "favourites://" + quote(command, safe="()")


class FavouriteItems(unittest.TestCase):
    def setUp(self):
        spec = spec_from_file_location("favourite_items", Path(__file__).parent / "abyss/favourite_items.py")
        self.items = module_from_spec(spec)
        names = ("xbmc", "xbmcgui", "xbmcplugin", "xbmcvfs", "sheets_runtime", "excerpt")
        with patch.dict(sys.modules, {name: Mock() for name in names}):
            spec.loader.exec_module(self.items)

    def test_targets_without_rewriting_the_command(self):
        for command, expected in (
            ('PlayMedia("videodb://movies/titles/10")', ("movie", 10)),
            ('ActivateWindow(10025, "videodb://tvshows/titles/4/?season=0",return)', ("show", 4)),
            ('ActivateWindow(Videos,"smb://nas/4K, UHD/",return)', ("folder", "")),
            ('PlayMedia("plugin://plugin.video.demo/?id=4")', ("addon", "")),
            ('RunAddon(plugin.video.demo)', ("addon", "")),
            ('RunScript(script.demo,play)', ("addon", "")),
            ('PlayMedia("smb://nas/A+B, 2025.mkv")', ("other", "smb://nas/A+B, 2025.mkv")),
            ('ActivateWindow(Weather)', ("other", "")),
            ('PlayMedia(', ("other", "")),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.items.target(shortcut(command)), expected)

    def test_native_poster_does_not_replace_the_landscape_thumbnail(self):
        items = self.items
        self.assertEqual(items.artwork_path("image://%2ffilms%2fa%2bb.jpg/"), "/films/a+b.jpg")
        self.assertEqual(items.artwork_path("/films/a+b.jpg"), "/films/a+b.jpg")
        self.assertNotEqual(items.artwork_path("image://%2ffilms%2fb.jpg/"), "/films/a.jpg")

    def test_only_exact_library_file_matches_are_enriched(self):
        path = "smb://nas/clips/1917.mkv"
        movie = {"file": "smb://nas/movies/1917.mkv", "movieid": 7}
        self.items.rpc.return_value = {"movies": [movie]}
        self.assertEqual(self.items.details("other", path), ("other", {}))
        self.items.rpc.side_effect = [{"movies": [movie]}, {"moviedetails": {"label": "1917"}}]
        self.assertEqual(self.items.details("other", movie["file"]), ("movie", {"label": "1917"}))
        self.assertEqual(self.items.rpc.call_args.kwargs["movieid"], 7)

    def test_episode_is_not_a_square_shortcut(self):
        path = "/media/library/S01E02.mkv"
        self.items.rpc.side_effect = [{"movies":[]},{"episodes":[{"file":path,"episodeid":2}]},
                                      {"episodedetails":{"file":path,"episode":2}}]
        kind, entry = self.items.entry(shortcut('PlayMedia("'+path+'")'),"Episode 2","")
        self.assertEqual("show",kind)
        entry.setProperty.assert_any_call("episode","1")
        entry.setProperty.assert_any_call("librarypath",path)
        self.assertEqual(("episode",2),self.items.target(shortcut('PlayMedia("videodb://tvshows/titles/3/1/2")')))

    def test_native_paths_preserve_order_and_drop_only_the_gui_slash(self):
        paths = [shortcut('RunAddon(addon.%d)' % i) for i in range(65)]
        self.items.xbmc.getInfoLabel.return_value = str(len(paths))
        def labels(method, labels):
            self.assertEqual(method, "XBMC.GetInfoLabels")
            return {key: paths[int(key.split("Absolute(")[1].split(")")[0])] + "/"
                    for key in labels if key.endswith("FileNameAndPath")}
        self.items.rpc.side_effect = labels
        self.assertEqual([url for url, _, _ in self.items.sources()], paths)

    def test_filter_reset_only_if_last_item_of_its_kind_was_removed(self):
        items = self.items
        item = Mock()
        path = shortcut('RunAddon(addon.demo)')
        items.sources = lambda: [(path, "My shortcut", "icon")]
        items.entry = Mock(return_value=("addon", item))
        window = items.xbmcgui.Window.return_value
        window.getProperty.return_value = "addon"
        items.listing(2)
        window.clearProperty.assert_not_called()
        items.xbmcplugin.addDirectoryItems.assert_called_once_with(2, [(path, item, False)])
        window.getProperty.return_value = "movie"
        items.listing(2)
        window.clearProperty.assert_called_once_with("Abyss.Kind")

    def test_types_and_translations(self):
        self.assertEqual(set(self.items.LABELS), {key for key, _, _ in favourites.TYPES if key})
        for language, texts in favourites.TEXT.items():
            self.assertEqual(len(texts), 5, language)
            self.assertTrue(all(texts), language)
