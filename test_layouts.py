# SPDX-License-Identifier: GPL-2.0-or-later
"""Contracts shared by the standalone skin and the LibreELEC overlay."""
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree as ET
import tempfile

import cinema
import customise
import rails
import scene
import transport
from abyss.views import ART, slots, PAGES, WINDOWS, WEEKS, base_mode, columns, pages_of, setting


class Layouts(TestCase):
    def test_tv_home_programme_and_channel_fallback(self):
        cid = 5100 + next(i for i, row in enumerate(cinema.ROWS) if row[3] == "tvchannels")
        _, titles, facts, _ = cinema.hero(cid, "true", "compact", live_tv=True)
        item = f"Container({cid}).ListItem"
        labels = ET.fromstring(titles).findall(".//control[@type='label']")
        self.assertEqual(len(labels), 4)
        for programme, station in zip(labels[::2], labels[1::2]):
            self.assertIn(item + ".Title", programme.findtext("label"))
            self.assertIn(item + ".Label", station.findtext("label"))
            condition = programme.findtext("visible")
            self.assertIn(item + ".StartTime", condition)
            self.assertIn("$LOCALIZE[19055]", condition)
            self.assertEqual(station.findtext("visible"), "!" + condition)
        self.assertIn(item + ".Label", facts)
        self.assertNotIn(".Title]", cinema.hero(cid, "true", "compact")[1])

    def test_sleeve_does_not_stretch_the_wide_panel_mask(self):
        import struct
        import sheets
        path = Path(__file__).parent / "abyss/media/abyss/sleeve-mask.png"
        self.assertEqual(struct.unpack(">II", path.read_bytes()[16:24]), (650, 650))
        self.assertIn('diffuse="abyss/sleeve-mask.png"', sheets.album())

    def test_move_default_does_not_forget_hidden_tabs(self):
        tabs = [["Home", "", False], ["Music", "", False], ["Shows", "", False], ["Movies", "", True]]
        ordered = pages_of(tabs, "Shows")
        self.assertEqual([x[0] for x in ordered], ["Shows", "Home", "Music", "Movies"])
        self.assertEqual([x[2] for x in ordered], [True, False, False, True])
        self.assertEqual(pages_of(ordered, "Shows"), ordered)

    def test_unique_keys_and_defaults(self):
        self.assertEqual(base_mode("Home"), "Carousel")
        self.assertTrue(all(base_mode(p) == "Grid" for p in WINDOWS))
        self.assertEqual(setting("Home", "Artwork"), "Abyss.Artwork")
        self.assertEqual(len({setting(p, "Artwork") for p in PAGES}), len(PAGES))
        self.assertEqual([columns(v) for v in ("", "bad", *ART)], [5, 5, 5, 6, 7, 7, 8])

    def test_editor_tabs_are_reachable_and_distinct(self):
        doc = ET.fromstring(customise.editor())
        tabs = doc.findall(".//control[@id='80']/control[@type='button']")
        self.assertEqual([x.findtext("label") for x in tabs],
                         [f"$LOCALIZE[{i}]" for i in (31803, 31800, 31801, 31802, 31871, 31804)])
        ids = [t.get("id") for t in tabs]
        self.assertEqual(doc.findtext("defaultcontrol"), ids[0])
        for i, control in enumerate(tabs):
            self.assertEqual(control.findtext("onleft"), ids[i-1])
            self.assertEqual(control.findtext("onright"), ids[(i+1) % len(ids)])
            self.assertEqual(control.findtext("ondown"), "90")
        self.assertIsNotNone(doc.find(".//control[@id='94']"))

    def test_filter_changes_only_visibility_for_both_providers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = ("inprogress_movies", "abyss_resume_episodes")
            original = '<smartplaylist><name>Test</name><match>all</match><rule field="inprogress" operator="true"/><order>lastplayed</order></smartplaylist>'
            for name in names:
                (root/(name+".xsp")).write_text(original)
            data = ET.fromstring("<vars>"+rails.history(root)+"</vars>")
            for v, name in zip(data, names, strict=True):
                self.assertEqual(v[-1].text, f"special://skin/playlists/{name}_12w.xsp")
                self.assertEqual(v[-2].text, f"special://skin/playlists/{name}.xsp")
                self.assertEqual((root/(name+".xsp")).read_text(), original)
                for w in WEEKS[:-1]:
                    filtered = ET.parse(root/f"{name}_{w}w.xsp")
                    self.assertEqual(filtered.findtext("rule[@field='lastplayed'][@operator='inthelast']/value"), f"{7*w} days")
                    self.assertEqual(filtered.find("rule[@field='inprogress']").get("operator"),"true")

    def test_only_loaded_shelves_reserve_space_during_playback_updates(self):
        for page in ("Home", "Movies", "Shows", "Favourites"):
            defs = {}
            root = ET.fromstring(cinema.home(defs, page))
            self.assertEqual(root.findtext(".//control[@id='510']/collapsedisabled"), "true")
            rows = [v for k, v in defs.items() if "Row" in k and v.startswith('<control type="group" id="54')]
            self.assertTrue(rows)
            for row in rows:
                self.assertIn(".NumItems,0)</enable>", row)

    def test_neighbor_labels_follow_only_populated_rows(self):
        for page in ("Home", "Movies", "Shows", "Favourites"):
            defs = {}
            cinema.home(defs, page)
            conditions = [v.get("condition", "") for v in
                          ET.fromstring("<vars>" + cinema.neighbors(page) + "</vars>").iter("value")]
            neighbors = [v for v in conditions if "Control.IsVisible(54" in v]
            self.assertTrue(neighbors)
            for condition in neighbors:
                group = condition.split("Control.IsVisible(", 1)[1].split(")", 1)[0]
                self.assertIn(f"Control.IsEnabled({group})", condition)
            for key, value in defs.items():
                if key.startswith("Roll51"):
                    self.assertIn(f"Control.IsEnabled({int(key[4:8])+300})", value)

    def test_favourites_are_subscribed_in_both_windows(self):
        defs = {}
        for page in ("Home", "Favourites"):
            root = ET.fromstring(cinema.home(defs,page))
            self.assertEqual(root.findtext(".//control[@id='8550']/content"), "favourites://")
            self.assertEqual(root.findtext("defaultcontrol"), "510")
        self.assertIn("$VAR[AbyssFavouriteRailAll]",defs["FavouritesRowAll"])
        self.assertIn("AbyssFavouriteRailaddon",defs["FavouritesRowaddon"])

    def test_shortcut_tiles_fit_the_icon_and_follow_the_theme(self):
        for count, (w, h, _) in cinema.FORMATS.items():
            for focus in (False, True):
                self.assertNotIn("Property(kind)", cinema.tile(focus, 5100, count))
                xml = ET.fromstring(cinema.tile(focus, 5100, count, favourites=True))
                icon = xml.find(".//control[texture='abyss/Puzzle.png']")
                parent = next(c for c in xml.iter("control") if icon in c)
                self.assertIn("Property(kind)", parent.findtext("visible"))
                self.assertIsNotNone(parent.find("./control[texture='abyss/Folder.png']"))
                self.assertIsNotNone(parent.find("./control[texture='abyss/Ellipsis.png']"))
                thumb = parent.find("./control[texture='$INFO[ListItem.Art(thumb)]']")
                self.assertEqual(thumb.findtext("aspectratio"), "keep")
                self.assertEqual(thumb.find("aspectratio").get("align"), "center")
                self.assertLess(int(thumb.findtext("height")), h)
                for c in (icon, thumb):
                    self.assertLessEqual(abs(int(c.findtext("left"))*2 + int(c.findtext("width")) - w), 1)
                    self.assertLessEqual(abs(int(c.findtext("top"))*2 + int(c.findtext("height")) - h), 1)
                self.assertEqual(icon.find("texture").get("colordiffuse"), "CB1Tool")
                self.assertIsNone(parent.find("./control[texture='$INFO[ListItem.Icon]']"))

    def test_scroll_rings_keep_preview_corners_and_equal_insets(self):
        for count, (w, h, step) in cinema.FORMATS.items():
            rings = ET.fromstring("<controls>"+cinema.edges(5100, count)+"</controls>")
            self.assertEqual(len(rings), slots(count))
            for i, image in enumerate(rings):
                self.assertEqual(image.findtext("texture"), "abyss/demo-ring.png")
                self.assertGreaterEqual(int(image.find("texture").get("border")), 22)
                self.assertEqual(int(image.findtext("left")) + 7, 107 + step*i)
                self.assertEqual(int(image.findtext("top")) + 7, 20)
                self.assertEqual(int(image.findtext("width")), w+14)
                self.assertEqual(int(image.findtext("height")), h+14)

    def test_mixed_focus_ring_fits_the_list_without_moving_the_artwork(self):
        for count, (_, height, _) in cinema.FORMATS.items():
            for free in (False, True):
                with self.subTest(count=count, free=free):
                    xml = rails.mixed_layout(count, cinema.tile, free)
                    row = ET.fromstring("<row>" + xml + "</row>")
                    top = int(row.findtext("top"))
                    bottom = top + int(row.findtext("height"))
                    for cell, normal in zip(row.find("focusedlayout"), row.find("itemlayout")):
                        self.assertEqual(cell.findtext("top"), normal.findtext("top"))
                        ring = cell.find(".//control[texture='abyss/demo-ring.png']")
                        y = top + int(cell.findtext("top")) + int(ring.findtext("top"))
                        self.assertGreaterEqual(y, top)
                        self.assertEqual(y + int(ring.findtext("height")), 20 + height + 7)
                        self.assertLessEqual(y + int(ring.findtext("height")), bottom)

    def test_shortcut_backdrop_precedes_thumbnail_for_home_and_favourites(self):
        import variant
        var = ET.fromstring("<vars>"+cinema.background_variable()+"</vars>")[0]
        for row in (5100, 5104, 5107):
            item = f"Container({row}).ListItem"
            values = [v for v in var if item in v.get("condition")]
            self.assertEqual(values[0].text, variant.LUEUR)
            self.assertIn("Property(kind)",values[0].get("condition"))
            self.assertTrue(any(v.text == f"$INFO[{item}.Art(thumb)]" for v in values))
        for page, row in (("Home",5107), ("Favourites",5100)):
            defs = {}
            self.assertIn(f"$INFO[Container({row}).ListItem.Property(typeLabel)]", cinema.home(defs, page))
            self.assertIn("AbyssFavouriteList", defs["RowFavourites" if page == "Home" else "FavouritesRowAll"])

    def test_scroller_copy_and_headers_keep_their_own_space(self):
        for page in PAGES:
            defs = {}
            root = ET.fromstring(cinema.home(defs, page))
            lines = root.findall(".//control[label='$INFO[Container(5100).ListItem.Plot]']")
            self.assertEqual(len(lines), 2)
            wide, compact = lines
            self.assertTrue(wide.findtext("visible").startswith(cinema.EXPANDED))
            for n in cinema.POSTERS:
                self.assertIn(rails.art_test(page, n), compact.findtext("visible"))
                if page == "Home":
                    for upper in (True, False):
                        self.assertIn(cinema.pair(n, upper), compact.findtext("visible"))
            anchors = root.findall(".//animation/effect[@end='311,0']/..")
            self.assertEqual(len(anchors), 2)
            y = cinema.logo_rect(7, True)[1]
            first, _, inset = cinema.scroll_shelf(7)
            for anim, slot, final in zip(anchors, (115, 162), (102, 140)):
                across, up = anim.findall("effect")
                self.assertLess(int(across.get("time")), cinema.POSTER_MS)
                self.assertEqual(int(up.get("delay")) + int(up.get("time")), cinema.POSTER_MS)
                self.assertEqual(y + slot + int(up.get("end").split(",")[1]), final)
            self.assertLessEqual(140 + int(compact.findtext("height")), first + inset - 30)
            for n in cinema.FORMATS.keys() - set(cinema.POSTERS):
                top, stride, inset = cinema.scroll_shelf(n)
                self.assertEqual(top + stride * 2, 1033)
                cond = cinema.EXPANDED + " + " + rails.current_art(page, n)
                slide = next(a for a in root.iter("animation") if a.get("effect") == "slide"
                             and a.get("condition", "").startswith(cond))
                dy = int(slide.get("end").split(",")[1])
                bottom = int(wide.findtext("top")) + int(wide.findtext("height")) + dy + 185 - cinema.FORMATS[n][1]
                self.assertEqual(top + inset - 42 - bottom, 34)
            zoom = [a for a in root.iter("animation") if a.get("center") == "0,1080"]
            self.assertEqual({a.get("end") for a in zoom}, {str(cinema.SCROLL_ZOOM)})
            self.assertEqual({a.get("time") for a in zoom}, {"238", "312", "0"})

    def test_detail_journeys_match_the_rendered_rails(self):
        for wide in (False, True):
            root = ET.fromstring(scene.jacket(wide))
            positions = {a.get("start") for a in root.findall(".//animation[@type='WindowOpen']/effect[@type='zoom']")}
            for w, h, bottom, top in ((329, 185, 791, 478), (271, 152, 824, 544), (229, 343, 676, 233)):
                for y in (top, bottom):
                    self.assertIn(f"107,{y},{w},{h}", positions)

    def test_first_visible_item_anchored_and_short_rows_selectable(self):
        defs={}
        for page in PAGES:
            cinema.home(defs,page)
        for n in cinema.FORMATS:
            self.assertIn(f"<endmovement>{slots(n)-1}</endmovement>",defs["List"+str(n)])
        for page in ("","Movies","Shows","Sets","Favourites"):
            key = page+"Row"+("Resume" if page in ("","Movies","Shows") else "All")
            self.assertIn("<focusposition>1</focusposition>",defs[key])
            self.assertIn("<onleft>5100</onleft>",defs[key])
            self.assertIn("<onright>5100</onright>",defs[key])

    def test_auto_resume_requires_an_automatic_pause(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/"VideoFullScreen.xml"
            target.write_text("<window/>")
            timers=ET.Element("timers")
            transport.install(target.parent,timers)
            player=ET.parse(target)
            guard=player.find('onunload').get('condition')
            for check in ('!Player.Paused','Player.PauseEnabled','!Player.IsRemote','!VideoPlayer.Content(LiveTV)','Skin.HasSetting(Abyss.PauseOnExit)'):
                self.assertIn(check,guard)
            self.assertIn("Abyss.Parked",player.find('onload').get('condition'))
            self.assertIn('!Player.HasVideo',timers.findtext('timer/start'))

    def test_video_pill_uses_one_player_and_one_progress_bar(self):
        for active in (0, 1, 2, 14):
            base = cinema.HEADER_IDS[active]
            root = ET.fromstring("<slot>" + cinema.header(active, 510) + "</slot>")
            view, = root.findall(".//control[@type='videowindow']")
            self.assertEqual(view.findtext("visible"), transport.LIVE)
            self.assertEqual(view.findtext("viewzoom"), f"$VAR[AbyssViewZoom{base}]")
            self.assertEqual((view.findtext("width"), view.findtext("height")), ("78", "44"))
            group = next(el for el in root.iter("control") if el.get("id") == str(base+33))
            self.assertEqual(group.findtext("visible"), transport._shown(base))
            # Only one of the light and dark states is visible at a time.
            bars = root.findall(".//control[@type='progress']")
            self.assertEqual(sorted(int(b.findtext("width")) for b in bars), [77,77,103,103,112,112,153,153])
            clocks = [c for c in root.iter("control") if c.findtext("label") == "$INFO[Player.Time]"]
            self.assertEqual(len(clocks), 2)
            for clock in clocks:
                self.assertEqual(int(clock.findtext("left")) + int(clock.findtext("width")), 237)
            for bar in bars:
                self.assertEqual(bar.findtext("info"), "Player.Progress")
                self.assertEqual(int(bar.findtext("left")) + int(bar.findtext("width")), 174)
            labels = [el for el in root.findall(".//control[@type='label']")
                      if "AbyssPlayingTitle" in el.findtext("label", "")]
            self.assertEqual(len(labels), 8)
            for caption in labels:
                self.assertEqual(caption.findtext("scroll"), "false")
                self.assertEqual(caption.findtext("wrapmultiline"), "false")
            self.assertIn("Player.Time", ET.tostring(root, encoding="unicode"))
            self.assertEqual(".sides.png" in ET.tostring(root, encoding="unicode"), active != 0)

    def test_album_transition_uses_the_sleeve_as_its_destination(self):
        for base in set(cinema.HEADER_IDS.values()):
            doc = ET.fromstring("<slot>" + transport.pill(base, 510, 0, 0) + "</slot>")
            frame, = doc.findall(".//include[@content='AbyssPlayingAlbum']/..")
            self.assertEqual([frame.findtext(k) for k in ("left", "top", "width", "height")],
                             ["7", "25", "44", "44"])
            self.assertEqual([frame.findtext("control/" + k) for k in ("left", "top")], ["-7", "-25"])

    def test_video_pill_remote_path_and_stop_restore_the_active_tab(self):
        for base in set(cinema.HEADER_IDS.values()):
            doc = ET.fromstring("<slot>" + transport.pill(base, 510, 0, 0) + "</slot>")
            item, play, stop = (doc.find(f".//control[@id='{base+i}']") for i in (5, 6, 7))
            self.assertEqual(item.findtext("onup[@condition='Player.PauseEnabled']"), str(base+6))
            self.assertEqual(item.findtext("onup[@condition='!Player.PauseEnabled']"), str(base+7))
            self.assertEqual(play.findtext("onright"), str(base+7))
            self.assertEqual(play.findtext("onclick"), "PlayerControl(Play)")
            face = doc.find(f".//control[@id='{base+5}']")
            self.assertEqual([(f"Player.HasAudio | {transport.NO_IMAGE} | {transport.POSTER}", "Action(FullScreen)"),
                              (transport.LIVE, f"SetProperty(Abyss.Expand{base},1,home)")],
                             [(x.get("condition"), x.text) for x in face.findall("onclick")])
            self.assertEqual([x.text for x in stop.findall("onclick")],
                             [f"SetFocus({base+3})", "PlayerControl(Stop)", f"SetProperty(Abyss.StopDock{base},1,home)"])
            self.assertEqual([x.get("condition") for x in stop.findall("onclick")][1:],
                             ["Player.HasAudio", "Player.HasVideo"])
            for button in (play, stop):
                self.assertEqual(button.findtext("ondown"), str(base+5))
                self.assertEqual(button.findtext("onback"), str(base+5))
            timers = ET.Element("timers")
            transport.header_timers(timers, [base, base])
            self.assertEqual(len(timers), 3)
            expand, closing, reset = timers
            self.assertIn(f"!Control.IsVisible({base+33})", closing.findtext("start"))
            self.assertIn(transport._stopping(base), closing.findtext("start"))
            self.assertIn(transport.VIDEO, closing.find("onstart").get("condition"))
            self.assertNotIn(transport.AUDIO, closing.find("onstart").get("condition"))
            self.assertEqual(closing.findtext("onstart"), "PlayerControl(Stop)")
            self.assertIn(transport._shown(base), transport.shift(base))
            self.assertIn(f"Control.HasFocus({base+5})", expand.find("onstart").get("condition"))
            self.assertEqual(expand.findtext("onstart"), "Action(FullScreen)")
            self.assertEqual(reset.findtext("onstop"), f"SetFocus({base+3})")
            self.assertIn(f"![{transport.DOCK}]", reset.find("onstop").get("condition"))
            self.assertEqual(reset.findtext("stop"), f"![{reset.findtext('start')}]")
            for i in (5, 6, 7):
                self.assertIn(f"Control.HasFocus({base+i})", reset.findtext("start"))

    def test_video_pill_faces_follow_focus_in_both_directions(self):
        for base in set(cinema.HEADER_IDS.values()):
            doc = ET.fromstring("<slot>" + transport.pill(base, 510, 0, 0) + "</slot>")
            play = doc.find(f".//control[@id='{base+6}']")
            stop = doc.find(f".//control[@id='{base+7}']")
            centres = [int(c.findtext("left")) + int(c.findtext("width")) // 2 for c in (play, stop)]
            self.assertEqual(centres, [85, 171])
            discs = doc.findall(".//control[top='27'][width='40'][height='40']")
            self.assertEqual({int(c.findtext("left")) + 20 for c in discs}, set(centres))
            self.assertEqual(play.findtext("onleft"), str(base+1))
            self.assertEqual(stop.findtext("onright"), str(base+3))
            self.assertFalse(doc.findall(".//effect[@type='rotatex']"))
            self.assertEqual(len(doc.findall(".//clipchildren")), 3)
            slides = [a for a in doc.iter("animation") if a.find("effect[@type='slide'][@time='320']") is not None]
            self.assertEqual([a.find("effect").get("end") for a in slides], ["0,-60","0,-60","0,60"])
            cover = doc.find(".//effect[@type='slide'][@time='175']")
            self.assertEqual(cover.get("end"), "0,-6")
            moving = next(node for node in doc.iter("control")
                          if node.find("control[@type='videowindow']") is not None)
            self.assertFalse(moving.findall(".//texture"))
            # Draw the control face after the clipped video frame and its mask.
            self.assertEqual(slides[0].get("condition"), slides[1].get("condition"))
            front, back = slides[0].get("condition"), slides[-1].get("condition")
            self.assertEqual(back, "!" + front)
            for i in (6, 7):
                self.assertIn(f"Control.HasFocus({base+i})", front)
            self.assertIn("Abyss.Reduce", front)
            textures = [img.text for img in doc.iter("texture")]
            for key in ("ChevronUp", "ChevronDown"):
                self.assertIn(f"abyss/{key}.png", textures)

    def test_video_pill_keeps_clear_of_tabs_and_page_arrows(self):
        from abyss.header_metrics import DOCK_GAP, DOCK_SHIFT, DOCK_STEP, DOCK_WIDTH, dock_left
        includes = ET.fromstring("<slot>" + transport.variables({0: 8100}, 6) + "</slot>")
        viewport = includes.find("include[@name='AbyssPlayingViewport']")
        album = includes.find("include[@name='AbyssPlayingAlbum']")
        for track in (album, viewport):
            opening = [a for a in track if a.text == "WindowOpen"]
            self.assertEqual({a.get("time") for a in opening}, {"406"})
            self.assertTrue(all("!Skin.HasSetting(Abyss.Reduce)" in a.get("condition") for a in opening))
        self.assertEqual({a.get("end") for a in album}, {"7,25,44,44"})
        starts = {a.get("start") for a in viewport if a.text == "WindowOpen"}
        ends = {a.get("end") for a in viewport if a.text == "Conditional"}
        self.assertEqual(starts, ends)
        for width in range(90, 831):
            for page in (0, 1):
                x = dock_left(width, page)
                self.assertGreater(x, 152)
                self.assertIn(f"{-x},0,1920,1080", starts)
                gap = (1921-width)//2 + DOCK_SHIFT - page*32 - x - DOCK_WIDTH
                self.assertTrue(DOCK_GAP <= gap < DOCK_GAP + DOCK_STEP)
