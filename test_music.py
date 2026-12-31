# SPDX-License-Identifier: GPL-2.0-or-later
"""Album actions in the same service as Kodi's music library."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


def _runtime():
    spec = spec_from_file_location("sheets_runtime", Path(__file__).parent / "abyss/sheets_runtime.py")
    module = module_from_spec(spec)
    with patch.dict("sys.modules", {
        "xbmc": SimpleNamespace(), "xbmcvfs": SimpleNamespace(),
        "xbmcgui": SimpleNamespace(WindowXMLDialog=object)
    }):
        spec.loader.exec_module(module)
    return module


class AlbumActions(unittest.TestCase):
    def setUp(self):
        self.runtime = _runtime()
        self.runtime.rpc = self.call
        self.songs = [{"songid": i, "file": f"volume/{i}.flac"} for i in [3, 5, 2]]
        self.queue = [12, 14]
        self.mutations = []
        self.failure = None

    def call(self, cmd, **p):
        if cmd == "AudioLibrary.GetSongs":
            return {"songs": self.songs}
        if cmd == "Playlist.GetItems":
            return {"limits": {"total": len(self.queue)},
                    "items": [{"type": "song", "id": i} for i in self.queue]}
        self.mutations.append((cmd, p))
        if cmd == "Player.Open":
            if self.failure == "another":
                self.queue = [99]
            if self.failure:
                return {}
        elif cmd == "Playlist.Clear":
            self.queue = []
        elif cmd == "Playlist.Add":
            self.queue.extend(i["songid"] for i in p["item"])
            if self.queue == [3, 5, 2]:
                self.queue = [5, 2, 3]  # Kodi shuffle
        else:
            self.fail(cmd)
        return "OK"

    def test_first_song_is_not_play_all_when_shuffled(self):
        self.assertTrue(self.runtime.play_record(2, self.songs, 3))
        self.assertEqual(self.mutations[-1], ("Player.Open", {"item": {"playlistid": 0, "position": 2}}))

    def test_play_all_keeps_kodi_album_behaviour(self):
        self.assertTrue(self.runtime.play_record(2, self.songs, 3, play_all=True))
        self.assertEqual(self.mutations, [("Player.Open", {"item": {"albumid": 2}})])

    def test_uses_actual_position_in_shuffled_multidisc_album(self):
        self.assertTrue(self.runtime.play_record(2, self.songs, 2))
        self.assertEqual(self.mutations[-1], ("Player.Open", {"item": {"playlistid": 0, "position": 1}}))

    def test_library_changes_and_partial_items_do_not_clear_queue(self):
        for invalid in [[], self.songs[:-1], self.songs + self.songs[:1],
                        self.songs[:2]+[dict(songid=2)], self.songs[:2]+[dict(songid=2,file="other")]]:
            self.assertFalse(self.runtime.play_record(2, invalid, 5))
        self.assertFalse(self.mutations)

    def test_restore_when_open_fails_after_queue_change(self):
        self.failure = "open"
        self.assertFalse(self.runtime.play_record(2, self.songs, 5))
        self.assertEqual(self.queue, [12, 14])

    def test_do_not_restore_over_a_new_queue(self):
        self.failure = "another"
        self.assertFalse(self.runtime.play_record(2, self.songs, 5))
        self.assertEqual(self.queue, [99])
