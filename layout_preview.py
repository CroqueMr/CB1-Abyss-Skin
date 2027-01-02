# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a self-contained, illustrated Kodi preview. No player or library actions."""

import variant
from abyss.views import FORMATS, POSTERS, ROWS, slots
from layout import MUTED, WHITE, group, img, label
from palettes import FLAT_GREY, NAMES, colors, flat, swatches

MOTION = "!Skin.HasSetting(Abyss.Reduce)"
PLAIN = "colors/white.png"


def capsule(x, y, width, height, colour, test=""):
    if variant.ID == "skin.abyss":
        r = height // 2
        return img(f"ink-cap-{height}", x, y, width, height, colour, test, border=f"{r},0,{r},0")
    return img("pill", x, y, width, height, colour, test, border="28,0,28,0")


def prop(name):
    return f"$INFO[Window.Property({name})]"


def is_value(name, value="1"):
    return f"String.IsEqual(Window.Property({name}),{value})"


def appear(delay=0, x=0, y=8, hide=False, *, duration=232, fade=165):
    enter = (
        f'<animation type="Visible" condition="{MOTION}" reversible="false">'
        f'<effect type="slide" start="{x},{y}" end="0,0" time="{duration}" delay="{delay}" tween="cubic" easing="out"/>'
        f'<effect type="fade" start="0" end="100" time="{fade}" delay="{delay}"/></animation>'
    )
    if hide:
        enter += (
            f'<animation type="Hidden" condition="{MOTION}" reversible="false">'
            '<effect type="fade" start="100" end="0" time="132"/>'
            '<effect type="slide" start="0,0" end="-10,-3" time="155" tween="cubic" easing="out"/></animation>'
        )
    return enter


def glide(key, count, dx, dy):
    # A row owns its controls. Turning the intervening steps on or off slides
    # the existing art to its new slot, even if an arrow is held down.
    out = ""
    for i in range(count - 1):
        test = f"Integer.IsGreater(Window.Property({key}),{i})"
        for enabled, ms in ((MOTION, 265), ("Skin.HasSetting(Abyss.Reduce)", 1)):
            out += (
                f'<animation effect="slide" start="0,0" end="{dx},{dy}" tween="cubic" '
                f'easing="inout" time="{ms}" condition="{test} + {enabled}">Conditional</animation>'
            )
    return out


def cycle(effect, start, end, step=0, *, playback=False, center=""):
    # The layers share the same pulse duration. A reversed pulse brings the
    # previous row and artwork back together without a cut at the loop point.
    delay = 1090 if playback else (1790, 3790)[step]
    duration = 2350 if playback else 4760
    on = "playDemo" if playback else "tour"
    pivot = f' center="{center}"' if center else ""
    return (
        f'<animation type="Conditional" condition="{MOTION} + {is_value(on)}" pulse="true">'
        f'<effect type="{effect}" start="{start}" end="{end}" delay="{delay}" time="345" '
        f'tween="cubic" easing="inout"{pivot}/>'
        f'<effect type="slide" start="0,0" end="0,0" time="{duration}"/></animation>'
    )


def art(scene, x, y, w, h, large=False, extra=""):
    texture = scene if scene.startswith("$") else f"abyss/films/{scene}.png"
    return img(
        texture, x, y, w, h, mask="ed-sample" if large else f"demo-mask-{w}x{h}" if h>w else "demo-mask", aspect="scale", extra=extra
    ).replace('align="left"', 'align="center"')


def backdrop():
    result = art("summit", 0, 0, 712, 401, True)
    for i in (1, 2):
        result += group(
            art(ROWS[i][0], 0, 0, 712, 401, True) + cycle("fade", 0, 100, i - 1),
            is_value("tour") + " + " + MOTION,
            w=704,
            h=396,
        )
    result += img("row-veil", 0, 0, 712, 401, mask="ed-sample")
    result += img("ed-r18", 0, 0, 712, 401, "D505101E", is_value("dark"), border=18)
    logo = img("kodi-white", 35, 155, 126, 36, aspect="keep")
    for j, width in enumerate((158, 95)):
        logo += img("ed-r2", 36, 206 + j * 11, width, 4, "90FFFFFF", border=2)
    result += group(
        logo + cycle("slide", "0,0", "0,-80") + cycle("zoom", 100, 79, center="35,155"),
        is_value("scroll") + " + !" + is_value("tall"),
        w=704,
        h=396,
    )
    result += group(
        logo + cycle("slide", "0,0", "0,-42") + cycle("fade", 100, 0),
        is_value("scroll") + " + " + is_value("tall"),
        y=-32,
        w=704,
        h=396,
    )
    for test, y in (("tall", -32), ("wide", 0)):
        result += group(logo, is_value(test) + " + !" + is_value("scroll"), y=y, w=704, h=396)
    return result


def stretch_strip(cid, top, height, radius, ends, centre, x=0):
    # Kodi scales groups around the parent origin. The inset must sit
    # outside the zoom so the two ends keep their radius at every width.
    # Prepare the inactive copy, then reveal all three pieces at the same
    # frame boundary. Kodi can paint between Python setAnimations calls.
    def layer(index):
        base = cid + index * 100
        inner = group(centre, w=100, h=height, cid=base + 1)
        right = group(ends[1], w=radius * 2, h=height, cid=base + 2)
        strip = group(ends[0] + right + group(inner, x=radius, w=100, h=height), w=712, h=height, cid=base)
        return group(strip, is_value(f"strip{cid}", index), x=x, y=top, w=712, h=height)

    return layer(0) + layer(1)


def fluid_pill(cid, top, height, ink):
    cap = img("round", 0, 0, height, height, ink)
    return stretch_strip(cid, top, height, height // 2, (cap, cap), img(PLAIN, 0, 0, 100, height, ink))


def navigation():
    out = ""
    for i, icon in enumerate(("Menu", "Search")):
        out += img("round", 21 + i * 31, 22, 24, 24, "23FFFFFF") + img(icon, 26 + i * 31, 27, 14, 14, WHITE)
    out += capsule(616, 20, 75, 26, "B0122540")
    out += label("$INFO[System.Time]", 617, 18, 73, 30, 14, WHITE, "center")
    out += capsule(506, 20, 103, 26, "B0122540", is_value("name"))
    out += label("$INFO[System.ProfileName]", 510, 18, 95, 30, 14, WHITE, "center", is_value("name"))
    out += fluid_pill(210, 16, 36, "FF102036")
    out += fluid_pill(214, 19, 30, "FFFBFBFB")
    for slot in range(6):
        key = f"nav{slot}"
        active = is_value("selected", slot)
        # Hand off text contrast as the pill crosses the gap. A regular
        # conditional colour would darken the destination a frame too early.
        words = ""
        for test, color in ((active, "FF0A101A"), ("!" + active, WHITE)):
            face = label(prop(key), 0, 0, 174, 30, 14, color, "center")
            face += img(prop(key + "Icon"), 78, 6, 18, 18, color)
            handoff = "".join(
                f'<animation effect="fade" start="{a}" end="{b}" delay="104" time="79" '
                f'condition="{MOTION}" reversible="false">{event}</animation>'
                for event, a, b in (("Visible", 0, 100), ("Hidden", 100, 0))
            )
            words += group(face + handoff, test, w=174, h=30)
        # Wait until the adjacent title has cleared the new slot.
        out += group(
            group(words + appear(185, 0, 0), is_value(key + "On"), w=174, h=30),
            y=19,
            w=174,
            h=30,
            cid=220 + slot,
        )
    return out


def cards(count, idx, h, *, live="", progress=False):
    portrait = count in POSTERS
    count = slots(count)
    gap = 8
    width = (634 - (count - 1) * gap) // count
    out = ""
    for i in range(count):
        x = i * (width + gap)
        name = prop(f"{live}Art{i}") if live else ROWS[idx][i]
        tile = art(name, 0, 0, width, h)
        if count == 8:
            tile = tile.replace(f"demo-mask-{width}x{h}", "demo-mask-83x122")
        if progress:
            tile += img(PLAIN, 10, h - 9, width - 20, 2, "50FFFFFF")
            tile += img(PLAIN, 10, h - 9, round((width - 20) * (0.23 + 0.09 * i)), 2)
        # Stagger the real cards, not the whole illustration. New rows use
        # shorter moves so their first cells don't pass through the title.
        if live:
            enter = appear(94 + i * 21, 10, 8)
        elif portrait:
            enter = appear(38 * i, 0, 29, duration=310, fade=209)
        else:
            enter = appear(29 * i, 14, 9, duration=238, fade=167)
        out += group(enter + tile, x=x, w=width, h=h)
    return out


def rails(count, scroll):
    portrait = count in POSTERS
    n = slots(count)
    width = (634 - (n - 1) * 8) // n
    h = (108 if count == 8 else 128 if scroll else 145) if portrait else round(width * 9 / 16)
    block = h + 35
    result = ""
    for i in range(3):
        layer = img("ed-r2", 0, 0, (74, 105, 94)[i], 5, "D7FFFFFF", border=2)
        layer += group(cards(count, i, h, progress=i == 0), y=20, w=634, h=h)
        texture = "demo-ring-83x128" if count == 8 else f"demo-ring-{width}x{h}" if portrait else "demo-ring"
        ring = img(texture, -4, 16, width + 8, h + 8)
        if i:
            layer += cycle("fade", 0, 100, i - 1) + cycle("slide", "0,12", "0,0", i - 1)
        if scroll and i < 2:
            layer += cycle("slide", "0,0", f"0,-{block}", i)
            ring += cycle("fade", 100, 0, i)
        exit_at = i + int(scroll)
        if exit_at < 2:
            layer += cycle("fade", 100, 0, exit_at) + cycle("slide", "0,0", "0,-14", exit_at)
        layer += group(ring, w=width + 8, h=h + 28)
        test = is_value("tour") + " + " + MOTION if i else ""
        result += group(layer, test, x=38, y=347 - h, w=634, h=h + 25)
    return result


def row_overview():
    body = label(31819, 30, 134, 644, 120, 21, MUTED, "center", is_value("empty"))
    for i in range(4):
        k = f"line{i}"
        caption = "[B]" + prop(k) + "[/B]"
        active = is_value("rowSelected", i)
        block = label(caption, 0, 0, 626, 25, 16, WHITE, test=active)
        block += label(caption, 0, 0, 626, 25, 16, MUTED, test="!" + active)
        for n, h in ((5, 68), (6, 56), (17, 47), (7, 122), (8, 108)):
            tiles = cards(n, 0, h, live=k) + appear(12, 0, 5, hide=True)
            block += group(tiles, is_value(k + "Size", n) + " + !" + is_value(k+"Mix"), 0, 28, 634, h)
        from abyss.views import tile_width
        for j in range(10):
            cell = k+"Cell"+str(j)
            layers = ""
            for n,h in ((5,68),(6,56),(7,122)):
                for shape in ("card","poster","square"):
                    width=tile_width(h,shape)
                    if shape=="square":
                        inner=img("ed-r11",0,0,width,h,"CB1Focus",border=11)
                        inner+=img(("Folder","Puzzle","Settings")[j%3],width//4,h//4,width//2,h//2,"CB1Tool")
                    else:
                        mask="demo-mask-83x122" if shape=="poster" else "demo-mask"
                        inner=img(prop(f"{k}Art{j%7}"),0,0,width,h,mask=mask,aspect="scale")
                    layers += group(inner+appear(14*j,0,6,hide=True,duration=193,fade=129),
                                    is_value(k+"Size",n)+" + "+is_value(cell,shape),w=width,h=h)
            block+=group(layers,is_value(k+"Mix"),0,28,226,122,cid=700+10*i+j)
        # Stack offsets so switching sizes moves the following rows together.
        block += glide(k + "Pos", 3, 0, 94)
        block += glide(k + "Wide", 3, 0, 12) + glide(k + "Tall", 3, 0, 66)
        block += glide(k + "Dense", 3, 0, -9) + glide(k + "Eight", 3, 0, 52)
        block += appear(72, 0, 13, hide=True, duration=284, fade=180)
        body += group(block, is_value(k + "On"), 35, 58, 634, 150)
    return body


def library(as_list):
    body = label("[B]" + prop("library") + "[/B]", 35, 61, 626, 32, 21)
    if as_list:
        body += art("summit", 35, 101, 178, 262)
        for i in range(6):
            tile = img("corner", 0, 0, 430, 40, "41FFFFFF" if not i else "13000000", border=8)
            tile += art(ROWS[0][i], 6, 4, 56, 32)
            tile += img("ed-r2", 75, 17, 103 + (i * 37) % 140, 6, "A5FFFFFF", border=3)
            tile += img("ed-r2", 372, 17, 44, 5, "6EFFFFFF", border=2)
            body += group(appear(i * 20) + tile, x=237, y=100 + i * 45, w=430, h=40)
    else:
        for i in range(12):
            x, y = 35 + (i % 6) * 107, 101 + (i // 6) * 136
            tile = art(ROWS[i // 6][i % 6], 0, 0, 99, 128)
            if not i:
                tile += img("demo-ring-99x128", -4, -4, 107, 136)
            body += group(appear(i * 13) + tile, x=x, y=y, w=99, h=128)
    return body


def theme_sample(title, c):
    selected = is_value("palette", title)
    playing = f"{MOTION} + {is_value('preview', 'paint')} + {selected}"

    def motion(effect, start, end, delay, duration, pivot=""):
        # A common end time keeps the thumb, fill and focus in phase on reversal.
        center = f' center="{pivot}"' if pivot else ""
        return (
            f'<animation type="Conditional" condition="{playing}" pulse="true" reversible="false">'
            f'<effect type="{effect}" start="{start}" end="{end}" delay="{delay}" '
            f'time="{duration}" tween="cubic" easing="inout"{center}/>'
            '<effect type="slide" start="0,0" end="0,0" time="3980"/></animation>'
        )

    card = img("ed-r18", 0, 0, 480, 276, c["Edge"], "!" + is_value("borders", 0), border=18)
    card += img("ed-r18", 1, 1, 478, 274, c["Bottom"], border=18)
    card += img("sheet-wash", 1, 1, 478, 274, c["Top"], mask="tile")
    card += img("Palette", 26, 22, 24, 24, c["Accent"])
    card += label("[B]" + title + "[/B]", 61, 11, 240, 46, 23, c["Text"])
    for j, tint in enumerate(swatches(c)):
        card += img("round", 377 + j * 28, 24, 19, 19, tint)

    card += img(PLAIN, 24, 111, 432, 1, c["Rule"])
    card += img("ed-r2", 24, 109, 210, 3, c["Track"], border=1,
                extra=motion("slide", "0,0", "222,0", 760, 340))
    for j, text in enumerate((342, 20343)):
        x = 24 + j * 222
        card += label(text, x, 63, 210, 45, 20, c["Muted"], "center")
        card += label(text, x, 63, 210, 45, 20, c["Accent"], "center", MOTION if j else "",
                      extra=motion("fade", 0 if j else 100, 100 if j else 0, 780, 300))

    card += img("ed-r11", 18, 127, 444, 56, c["Focus"], border=11,
                extra=motion("slide", "0,0", "0,60", 2050, 330))
    for y, icon, text, width in ((127, "Captions", 287, 300), (187, "AudioWaveform", 13376, 172)):
        card += img(icon, 34, y + 16, 24, 24, c["Text"])
        card += label(text, 71, y, width, 56, 20, c["Text"])

    # Use the same switch faces as the editor. Without motion the first tab
    # stays selected and the switch rests in its off position.
    toggle = motion("fade", 0, 100, 1480, 220)
    card += img("ed-r14", 394, 141, 52, 29, "667D93AB", border=14)
    card += img("ed-r14", 395, 142, 50, 27, c["Base"], border=13)
    card += img("ed-r14", 394, 141, 52, 29, c["Track"], MOTION, border=14, extra=toggle)
    thumb = img("round", 0, 0, 19, 19, c["Muted"])
    thumb += img("round", 0, 0, 19, 19, c["Panel"], MOTION, extra=toggle)
    card += group(thumb + motion("slide", "0,0", "23,0", 1480, 220), x=399, y=146, w=19, h=19)
    card += img("ed-r2", 250, 212, 188, 6, "40FFFFFF", border=2)
    card += img(PLAIN, 250, 212, 70, 6, c["Track"],
                extra=motion("zoom", "100,100", "210,100", 2570, 890, "250,215"))
    card += img("round", 310, 205, 20, 20, c["Track"],
                extra=motion("slide", "0,0", "77,0", 2570, 890))
    return group(card + appear(0, 8, 0), selected, 116, 87, 480, 276)


def appearance():
    return "".join(theme_sample("Slate" if name == "Vert" else name, colors(name)) for name in NAMES)


def preview_bar(x, y, width, flat_key, glass, height=40):
    # The editor samples the draft theme. Applying is the only persistent step.
    # Cross-fade fills in place, keeping glyphs, focus and hit areas fixed.
    fade = ('<animation effect="fade" start="0" end="100" time="155" '
            f'condition="{MOTION}">VisibleChange</animation>')

    def fill(tint, when):
        return group(capsule(x, y, width, height, tint) + fade, when)

    out = fill(glass, is_value(flat_key, "glass"))
    out += fill(FLAT_GREY, is_value(flat_key, "grey"))
    for name in NAMES:
        test = is_value(flat_key, "theme") + " + " + is_value("palette", "Slate" if name == "Vert" else name)
        out += fill(flat(name), test)
    return out


def preview_tabs():
    bar = preview_bar(0, 0, 320, "flatBar", "884A5461")
    bar += capsule(4, 3, 92, 34, WHITE)
    for x, width, msg, ink in ((6, 88, 10000, "FF101723"), (102, 98, 342, WHITE), (201, 111, 20343, WHITE)):
        bar += label(msg, x, 0, width, 40, 16, ink, "center")
    return bar


def finish():
    body = art("city", 0, 0, 712, 401, True)
    body += img("floor", 0, 0, 712, 401, mask="ed-sample")
    body += group(preview_tabs(), x=193, y=22, w=320, h=40)
    for x, icon in ((24, "Menu"), (72, "Search")):
        body += preview_bar(x, 22, 40, "flatButtons", "66455566")
        body += img(icon, x+9, 31, 22, 22)
    body += preview_bar(586, 22, 102, "flatButtons", "66455566")
    body += label("$INFO[System.Time]", 588, 22, 98, 40, 16, WHITE, "center")
    body += label("[B]$LOCALIZE[31700][/B]", 35, 213, 400, 36, 20)
    body += group(cards(5, 0, 68, progress=True), x=35, y=258, w=634, h=68)
    for x, icon in ((581, "ChevronLeft"), (627, "ChevronRight")):
        body += preview_bar(x, 210, 40, "flatButtons", "6639414E")
        body += img(icon, x+8, 218, 24, 24)
    return body


def playback():
    # The artwork and the tab strip share the same reversible timeline.
    on, off = is_value("playing"), is_value("playing", 0)
    live, poster, plain = (is_value("mini", key) for key in ("video", "poster", "none"))
    music, album = is_value("musicDemo"), is_value("mini", "album")
    video = "!" + music
    films = art("city", 0, 0, 712, 401, True)
    films += img("floor", 0, 0, 712, 401, mask="ed-sample")
    films += label("[B]$LOCALIZE[31700][/B]", 35, 229, 633, 32, 19)
    films += group(cards(5, 0, 68, progress=True), x=35, y=271, w=634, h=68)
    # Background playback never takes over the selected Home shelf.
    # Show the same five films for both previews, even with no music library.
    body = group(films + appear())
    # Music has no full-screen return to replay. Keep the sleeve visible
    # while choosing a preference, even when the video preview loops.
    body += group(preview_tabs() + cycle("slide", "-106,0", "0,0", playback=True),
                  f"{on} + {video}", 302, 22, 320, 40)
    body += group(preview_tabs() + appear(0, -106, 0), f"{on} + {music}", 302, 22, 320, 40)
    body += group(preview_tabs(), off, 196, 22, 320, 40)
    pill = capsule(0, 0, 223, 40, "DD142336")
    artwork = art("flight", 14, 4, 22, 32).replace("demo-mask-22x32", "round-mask")
    pill += group(artwork, poster)
    # Attach the sleeve to the same parent to keep it inside the pill.
    sleeve = img("abyss/films/orbit.png", 5, 4, 32, 32, aspect="scale", mask="circle-mask")
    pill += group(sleeve.replace('align="left"', 'align="center"'), album)
    for test, x in ((live, 74), (poster, 45), (plain, 18), (album, 47)):
        text = label("[B]$LOCALIZE[31864][/B]", x, 3, 186-x, 24, 15, WHITE)
        text += img(PLAIN, x, 28, 186-x, 3, "60FFFFFF")
        text += img(PLAIN, x, 28, (186-x)*.46, 3, WHITE)
        pill += group(text + appear(0, 0, 0), test)
    for i, size in enumerate((6, 12, 18, 12, 6)):
        beat = (f'<animation type="Conditional" condition="{MOTION} + {on}" pulse="true">'
                f'<effect type="zoom" start="100,38" end="100,100" time="{310+i*38}" '
                f'center="{195+i*4},{20}" tween="sine" easing="inout"/></animation>')
        pill += img(PLAIN, 194+i*4, 20-size//2, 2, size, WHITE, extra=beat)
    # This preview shows the return to Home. Only an explicit Up on
    # the real dock turns its caption into controls, inside the same face.
    show = f"{MOTION} + {is_value('playDemo')} + {on}"
    # The tab strip must clear the pill before its label becomes legible.
    # Run the same 2350 ms pulse backwards when the cover returns.
    reveal = (f'<animation type="Conditional" condition="{show}" pulse="true">'
              '<effect type="slide" start="0,-10" end="0,0" time="190" delay="1250" tween="sine" easing="out"/>'
              '<effect type="fade" start="0" end="100" time="128" delay="1290"/>'
              '<effect type="slide" start="0,0" end="0,0" time="2350"/></animation>')
    body += group(pill + reveal, f"{on} + {video}", 64, 22, 223, 40)
    body += group(pill + appear(125, 0, -8), f"{on} + {music}", 64, 22, 223, 40)
    frame = art("flight", 0, 0, 712, 401, True)
    # A reduced-motion user sees the settled thumbnail, never a frozen fullscreen overlay.
    moving = frame + cycle("zoom", "0,0,712,401", "72,26,57,32", playback=True)
    body += group(moving, f"{on} + {live} + {MOTION}", w=712, h=401)
    body += group(art("flight", 72, 26, 57, 32), f"{on} + {live} + !{MOTION}")
    body += group(frame + cycle("fade", 100, 0, playback=True), f"{video} + [{off} | !{live}] + {MOTION}")
    return body


def illustration():
    # Keep one warm scene behind all five palettes so only the controls
    # change while comparing themes. Other pages follow the previewed film.
    paint = is_value("preview", "paint")
    city = art("city", 0, 0, 712, 401, True)
    city += img("row-veil", 0, 0, 712, 401, "80FFFFFF", mask="ed-sample")
    content = group(city, paint, w=712, h=401)
    content += group(backdrop(), "!" + paint, w=712, h=401)
    for n in FORMATS:
        for scroller in (False, True):
            mode = ("scroll" if scroller else "") + str(n)
            content += group(rails(n, scroller) + appear(), is_value("preview", mode), w=704, h=396)
    content += group(row_overview(), is_value("preview", "rows"), w=704, h=396)
    for mode, body in (
        ("list", library(True)),
        ("grid", library(False)),
        ("paint", appearance()),
        ("finish", finish()),
        ("play", playback()),
    ):
        content += group(body + appear(), is_value("preview", mode), w=704, h=396)
    regular = "!" + is_value("preview", "play") + " + !" + is_value("preview", "finish")
    content += group(navigation(), regular, w=712, h=401)
    content += img("ed-rim", 0, 0, 712, 401)
    return group(content, x=1009, y=304, w=712, h=401)
