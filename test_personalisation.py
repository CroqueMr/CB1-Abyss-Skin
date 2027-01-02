# SPDX-License-Identifier: GPL-2.0-or-later
"""Settings round trips and thumbnail geometry without a running Kodi."""
import sys
import unittest
from unittest.mock import Mock, patch

import cinema
import rails
from abyss import inset, views


class PersonalisationTests(unittest.TestCase):
    def test_translucent_video_corners_match_the_bar_over_the_page(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from PIL import Image
        from abyss import header_metrics

        with patch.dict(sys.modules, xbmc=Mock(), xbmcgui=Mock(), xbmcvfs=Mock(),
                        excerpt=Mock(), header_metrics=header_metrics):
            from abyss import glass
        with TemporaryDirectory() as temp:
            path = Path(temp) / "bar.png"
            backdrop = Path(temp) / "back.jpg"
            for value, buttons in ((220, "CC112233"), (70, None)):
                with self.subTest(value=value):
                    Image.new("RGB", (480, 270), (value,) * 3).save(backdrop)
                    glass.render(backdrop, 0, (620,), 0, 96, path, finishes=("7A112233", buttons))
                    with Image.open(str(path) + ".corners.png") as corners:
                        # The aperture must hide the square video, never expose
                        # a solid slab of the Flat colour or cover the movie.
                        self.assertEqual(corners.getpixel((40, 23))[3], 0)
                        red, _, _, alpha = corners.getpixel((3, 3))
                        self.assertEqual(alpha, 255)
                        self.assertAlmostEqual(red, (0x11 * 122 + value * 0.9 * 133) / 255, delta=2)

    def test_preview_has_no_separate_command_row(self):
        import layout_preview
        import xml.etree.ElementTree as ET
        tree = ET.fromstring("<sample>" + layout_preview.playback() + "</sample>")
        faces = tree.findall("./control[left='84'][top='22'][width='204']")
        self.assertEqual(len(faces), 2)
        # A track can be playing even when no albums were added to Home.
        self.assertNotIn("$LOCALIZE[132]", layout_preview.playback())
        music = faces[1]
        self.assertIsNone(music.find("./animation[@pulse='true']"))
        self.assertIsNotNone(music.find(".//control[left='5'][top='5'][width='30'][height='30']"))
        for face in faces:
            self.assertTrue(face.findall(".//clipchildren"))
            self.assertIsNotNone(face.find(".//effect[@end='0,-42'][@time='320']"))
            self.assertIsNotNone(face.find(".//effect[@start='0,42'][@time='320']"))
            self.assertFalse(face.findall(".//effect[@type='rotatex']"))
            self.assertEqual(face.findtext("height"), "40")
            discs = face.findall(".//control[top='6'][width='28'][height='28']")
            self.assertEqual([int(c.findtext("left")) + 14 for c in discs], [72, 132])
            for texture in face.iter("texture"):
                self.assertNotIn((texture.text or "").split("/")[-1], ("Pause.png", "Square.png"))
            self.assertFalse(any(int(child.findtext("top", "0")) >= 40
                                 for child in face.findall("./control")))

    def test_first_boot(self):
        self.assertEqual((views.base_mode("Home"), views.columns("")), ("Carousel", 5))
        self.assertEqual(views.columns("", "Movies"), 6)
        self.assertNotIn("Abyss.Rail", rails.art_test("Movies", 5, "Resume"))
        self.assertIn("Abyss.RailResume", rails.art_test("Home", 7, "Resume"))
        self.assertEqual(views.CHAPTERS, (3, 0, 1, 2, 5, 4))
        self.assertEqual(len(set(views.chapter_id(i) for i in views.CHAPTERS)), 6)

    def test_settings_strings_round_trip_without_builtin_delimiters(self):
        data = {k: [f"Été, 库 ({i})", f"smb://cinema/Télé ({i})/"] for i, k in enumerate(views.FOLDERS)}
        value = views.pack(data)
        self.assertNotRegex(value, r"[\[\](),\s]")
        self.assertEqual(views.folders(value), data)
        for bad in (None, "??", views.pack(["text"]), views.pack({"Folder1": None, "Folder2": ["", ""]})):
            self.assertEqual(views.folders(bad), {})
        self.assertEqual(views.folders(views.pack({**data, "Folder6": ["Extra", "/extra"]})), data)
        self.assertEqual(len(data), 5)

    def test_nested_shortcuts_and_sibling_prefixes(self):
        items = {"Folder3": ["TV", "/TV/"], "Folder1": ["HD", "/TV/HD"]}
        for path, key in [("/TV", "Folder3"), ("/TV/HD/a/", "Folder1"), ("/TV/HDR/", "Folder3"),
                          ("/TVs", ""), ("", "")]:
            self.assertEqual(views.selected_folder(path, items), key)

    def test_restored_row_uses_its_own_layout_even_when_header_has_focus(self):
        xml = cinema.neighbors()
        self.assertIn('name="AbyssHomeColumns"', xml)
        for key, *_ in cinema.ROWS:
            for n in views.FORMATS:
                self.assertIn(rails.art_test("Home", n, key), xml)


class ShelfTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(sys.modules, {"views": views}):
            from abyss import shelves
        self.s = shelves
        self.key = "g:5ad938fae045"
        self.data = {"art":{"Home":"5"}, "rowArt":{}, "typeArt":{}, "sizes":{}}

    def test_free_height_is_saved_per_shelf_and_preserves_shape_and_baseline(self):
        self.data.update(freeRows={self.key},typeArt={self.key:{"movie":"poster","other":"square"}})
        self.assertEqual(("5", "mqu"), views.row_style(self.data,self.key))
        self.assertEqual(("5", ""), views.row_style(self.data,"Movies"))
        for size in views.SIZES:
            h = views.FORMATS[int(size)][1]
            heights = [views.mixed_height(h, shape, True) for shape in ("card","square","poster")]
            self.assertLess(heights[0], heights[1])
            self.assertLess(heights[1], heights[2])
            self.assertEqual(heights[2], h)
            for shape in ("card","square","poster"):
                self.assertEqual(views.mixed_height(h, shape, False), h)
                span = views.tile_width(views.mixed_height(h, shape, True),shape)
                self.assertGreaterEqual(span, views.tile_width(h,"poster"))
        self.data["freeRows"].clear()
        self.assertEqual(("5", "mq"), views.row_style(self.data,self.key))

    def test_new_densities_preserve_seven_posters_and_mixed_heights(self):
        for preset, count, portrait in (("5",5,False),("6",6,False),("17",7,False),("7",7,True),("8",8,True)):
            self.data["art"]["Home"] = preset
            self.assertEqual((preset,""),views.row_style(self.data,"Movies"))
            self.assertEqual(count,views.columns(preset))
            width, height, step = views.FORMATS[int(preset)]
            self.assertEqual(portrait,height>width)
            self.assertLessEqual(abs(width / height - (2/3 if portrait else 16/9)),0.012)
            self.assertGreaterEqual(step-width,14)
            self.assertLessEqual(abs(width+step*(count-1)-1706),7)
            self.assertIn(views.row_style(self.data,self.key)[0],views.SIZES)

    def test_mix_keeps_height_even_with_one_shape(self):
        d, key = self.data, self.key
        self.assertEqual(("5", ""), views.row_style(d, "Movies"))
        self.assertEqual(("5", "-"), views.row_style(d, key))
        self.s.apply_choice(d, "layout", key, "-", "6")
        self.s.apply_choice(d, "type", key, "movie", "poster")
        self.s.apply_choice(d, "type", key, "other", "square")
        self.assertEqual(("6", "mq"), views.row_style(d, key))
        self.assertEqual(("5", ""), views.row_style(d, "Movies"))
        h = views.FORMATS[6][1]
        self.assertEqual(h, views.tile_width(h, "square"))
        self.assertLess(views.tile_width(h, "poster"), h)
        self.assertGreater(views.tile_width(h, "card"), h)
        for t in views.TYPE_NAMES:
            self.s.apply_choice(d, "type", key, t, "inherit")
        self.assertEqual(("6", "-"), views.row_style(d, key))
        self.assertNotIn(key, d["typeArt"])

    def test_square_only_on_shortcuts_and_scoped_overrides(self):
        d = self.data
        d["typeArt"] = views.type_rules(views.pack({
            "*":{"movie":"poster","show":"square","episode":"square","other":"square"},
            "Movies":{"movie":"square","other":"square"}}))
        self.assertEqual({"*":{"movie":"poster","other":"square"}}, d["typeArt"])
        self.assertEqual(("7",""), views.row_style(d,"Movies"))
        self.assertEqual(("5","mq"), views.row_style(d,"Favourites"))
        self.assertEqual(("5","m"), views.row_style(d,"Resume"))
        self.assertEqual(["poster","card","card","square"],
                         [views.shape_for("mq",t) for t in views.TYPE_NAMES])
        d["rowArt"]["Movies"]="6"
        self.assertEqual(("6",""), views.row_style(d,"Movies"))

    def test_user_shelf_roundtrip_drops_broken_shortcuts(self):
        good = [["movie","22","X"],["addon","plugin.video.test","Demo"],
                ["setting","settings",""],["feed","resume",""],["folder","/Films/","Films"]]
        bad = [["movie","NaN",""],["addon","a,b",""],["setting","missing",""],["feed","?", ""],None]
        token = views.pack({self.key:{"name":"  Soirée  多   ","items":good+bad},
                            "not a row":{"name":"x","items":[]}})
        self.assertEqual({self.key:{"name":"Soirée 多","items":good}},self.s.decode(token))
        self.assertEqual({},self.s.decode("???"))

    def test_feeds_refresh_in_place_and_keep_explicit_order(self):
        db = Mock()
        db.rpc.side_effect = [{"movies":[{"movieid":2},{"movieid":1}]},
                              {"movies":[{"movieid":3},{"movieid":1}]}]
        pins = [["movie","1","Pinned"],["feed","movies",""],["setting","settings",""]]
        with patch.dict(sys.modules, {"sheets_runtime":db, "favourite_items":Mock()}):
            for expected in ("2","3"):
                self.assertEqual([("movie","1","Pinned"), ("movie",expected,""), ("setting","settings","")],
                                 list(self.s.expand(pins)))

    def test_resume_merges_movie_and_episode_age_windows(self):
        db, xbmc = Mock(), Mock()
        xbmc.getInfoLabel.return_value=""
        db.rpc.side_effect = [{"movies":[{"movieid":1,"lastplayed":"2025-01-08"}]},
                              {"episodes":[{"episodeid":1,"lastplayed":"2025-01-12"}]}]
        with patch.dict(sys.modules, {"sheets_runtime":db,"favourite_items":Mock(),
                                     "xbmc":xbmc,"views":views}):
            items = list(self.s.expand([["feed","resume",""]]))
        self.assertEqual([("episode","1",""),("movie","1","")], items)
        for c in db.rpc.call_args_list:
            self.assertEqual("84",c.kwargs["filter"]["and"][1]["value"])


def frame(top=0, bottom=0, left=0, right=0, y=184):
    w, h = inset.WIDTH, inset.HEIGHT
    black = bytes(4)
    content = bytes([y, y, y, 255])
    line = black*left + content*(w-left-right) + black*right
    return black*(top*w) + line*(h-top-bottom) + black*(bottom*w)


class InsetTests(unittest.TestCase):
    def test_natural_aspect_and_embedded_mattes(self):
        self.assertEqual(inset.scale(16/9), 100)
        self.assertEqual(inset.scale(2.4), 139)
        for aspect in (0, float("inf"), float("nan")):
            self.assertEqual(inset.scale(aspect), 100)
        self.assertGreaterEqual(inset.scale(4/3), 132)
        self.assertGreaterEqual(inset.scale(16/9, inset.bars(frame(12,12))), 136)
        self.assertGreaterEqual(inset.scale(16/9, inset.bars(frame(left=20,right=20))), 134)

    def test_scope_and_letterboxed_edges_have_safety_margin(self):
        for black in (5, 9, 10, 11, 12, 16, 20):
            with self.subTest(black=black):
                margins = inset.bars(frame(black,black))
                scale = inset.scale(16 / 9, margins) / 100
                self.assertGreater((1 - margins[1]) * scale, 1.02)
        self.assertEqual(inset.scale(16 / 9, inset.bars(frame())), 100)

    def test_incomplete_dim_and_asymmetrical_frames_do_not_zoom(self):
        for pixels in (b"", frame(y=0), frame(11,11,y=32)):
            self.assertIsNone(inset.bars(pixels))
        for pixels in (frame(11,0), frame(2,9), frame(left=25), frame()):
            self.assertEqual(inset.bars(pixels), (0,0))

    def test_first_frame_handoff_and_probe_stops(self):
        kodi, home = Mock(), Mock()
        kodi.getCondVisibility.side_effect = lambda v: v.startswith("Player.HasVideo")
        capture = kodi.RenderCapture.return_value
        capture.getAspectRatio.return_value = 16/9
        capture.getImage.side_effect = [frame(), frame(12,12)]
        probe = inset.Probe()
        with patch.object(inset, "monotonic", side_effect=range(100)):
            for _ in range(10):
                probe.update(kodi, home)
        self.assertEqual(capture.getImage.call_count, 2)
        home.setProperty.assert_called_with("Abyss.Inset", "143")
        capture.getImage.side_effect = RuntimeError()
        capture.reset_mock()
        probe.reset()
        with patch.object(inset, "monotonic", side_effect=range(100)):
            for _ in range(10):
                probe.update(kodi, home)
        self.assertEqual(capture.getImage.call_count, 3)
        home.setProperty.assert_called_with("Abyss.Inset", "100")

    def test_never_capture_a_hidden_inset(self):
        for has_video, pause, thumb in [(False,False,""), (True,True,""), (True,False,"poster"),
                                        (True,False,"none")]:
            kodi, home = Mock(), Mock()
            kodi.getCondVisibility.side_effect = [has_video, pause]
            kodi.getInfoLabel.return_value = thumb
            inset.Probe().update(kodi, home)
            kodi.RenderCapture.assert_not_called()
