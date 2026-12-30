# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
from xml.etree import ElementTree as ET

import library


class VideoRows(unittest.TestCase):
    def setUp(self):
        self.view = ET.fromstring(library.listing())

    def test_watched_and_resume_share_one_slot_without_overlapping(self):
        for kind in ("itemlayout", "focusedlayout"):
            movies, generic = self.view.findall(kind)
            checks = movies.findall(".//control[texture='abyss/CircleCheck.png']")
            self.assertTrue(checks)
            for check in checks:
                self.assertEqual(check.findtext("visible"), "Integer.IsGreater(ListItem.PlayCount,0)")
            play = generic.find("control[texture='abyss/CirclePlay.png']")
            check = generic.find("control[texture='abyss/CircleCheck.png']")
            self.assertEqual(play.findtext("visible"), "ListItem.IsResumable")
            self.assertEqual(check.findtext("visible"), "Integer.IsGreater(ListItem.PlayCount,0) + !ListItem.IsResumable")

    def test_list_separates_title_rating_counts_and_playback_state(self):
        for kind in ("itemlayout", "focusedlayout"):
            movies, generic = self.view.findall(kind)
            counts = movies.findall(".//control[label='$VAR[WatchedStatusVar]']")
            durations = movies.findall(".//control[label='$INFO[ListItem.Duration(hh:mm)]']")
            self.assertTrue(counts)
            self.assertEqual(len(counts), len(durations))
            for count, duration in zip(counts, durations):
                self.assertEqual(duration.findtext("visible"), "!" + count.findtext("visible"))
            count = generic.find("control[label='$VAR[WatchedStatusVar]']")
            for name in ("season", "set", "TotalEpisodes", "Total"):
                self.assertIn(name, count.findtext("visible"))
            rating = generic.find("control[label='$INFO[ListItem.Rating]']")
            star = generic.find("control[texture='abyss/Star.png']")
            self.assertEqual(star.findtext("visible"), rating.findtext("visible"))
            self.assertIn("episode", rating.findtext("visible"))
            self.assertIn("!String.IsEmpty(ListItem.Rating)", rating.findtext("visible"))
            titles = generic.findall("control[label='$INFO[ListItem.Label]']")
            self.assertEqual(len(titles), 2)
            compact, wide = sorted(int(t.findtext("left")) + int(t.findtext("width")) for t in titles)
            check = generic.find("control[texture='abyss/CircleCheck.png']")
            self.assertLess(wide, int(check.findtext("left")))
            for item in (count, rating, star):
                left = int(item.findtext("left"))
                self.assertLess(compact, left)
                self.assertLess(left + int(item.findtext("width")), int(check.findtext("left")))
