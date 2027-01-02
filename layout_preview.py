# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a self-contained, illustrated Kodi preview. No player or library actions."""

import variant
from abyss.header_metrics import DOCK_ENTRY_MS, DOCK_END_INSET, DOCK_WIDTH, FLAT_ALPHA, dock_button_lefts, flat_tint
from abyss.views import mixed_height, FORMATS, POSTERS, ROWS, slots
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
            for n,base in ((5,68),(6,56),(7,122)):
                for key in ("card","poster","square","cardFree","squareFree"):
                    shape = key.removesuffix("Free")
                    h = mixed_height(base, shape, key != shape)
                    width=tile_width(h,shape)
                    if shape=="square":
                        inner=img("ed-r11",0,0,width,h,"CB1Focus",border=11)
                        inner+=img(("Folder","Puzzle","Settings")[j%3],width//4,h//4,width//2,h//2,"CB1Tool")
                    else:
                        mask="demo-mask-83x122" if shape=="poster" else "demo-mask"
                        inner=img(prop(f"{k}Art{j%7}"),0,0,width,h,mask=mask,aspect="scale")
                    layers += group(inner+appear(14*j,0,6,hide=True,duration=193,fade=129),
                                    is_value(k+"Size",n)+" + "+is_value(cell,key), y=base-h,w=width,h=h)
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
    for level in FLAT_ALPHA:
        alpha = is_value(flat_key.replace("flat","alpha"), level)
        out += fill(flat_tint(FLAT_GREY, level), is_value(flat_key, "grey") + " + " + alpha)
        for name in NAMES:
            test = is_value(flat_key, "theme") + " + " + is_value("palette", "Slate" if name == "Vert" else name)
            out += fill(flat_tint(flat(name), level), test + " + " + alpha)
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


def travel(effect, start, end, delay, duration, trigger="playDemo", span=4380):
    """Use one reversible clock for the preview, incl. pause at both ends."""
    return (
        f'<animation type="Conditional" condition="{MOTION} + {is_value(trigger)}" pulse="true">'
        f'<effect type="{effect}" start="{start}" end="{end}" delay="{delay}" time="{duration}" '
        'tween="sine" easing="inout"/>'
        f'<effect type="slide" start="0,0" end="0,0" time="{span}"/></animation>'
    )


def advance():
    # Keep the first four tiles stationary when paging. When the highlight
    # reaches the edge, the next set arrives as one strip without a counter.
    body = label("[B]$LOCALIZE[31700][/B]", 35, 198, 634, 38, 21)
    for paged in (True, False):
        strip = ""
        for i in range(10):
            tile = art(ROWS[i // 5][i % 5], i * 128 + 6, 6, 120, 68)
            strip += tile
        pos = img("demo-ring", 2, 2, 128, 76)
        for i in range(5):
            delay = 540 + i * 560
            if paged:
                if i < 4:
                    pos += travel("slide", "0,0", "128,0", delay, 175, "paging", 3780)
                else:
                    pos += travel("slide", "0,0", "-512,0", delay, 300, "paging", 3780)
                    strip += travel("slide", "0,0", "-640,0", delay, 300, "paging", 3780)
            else:
                strip += travel("slide", "0,0", "-128,0", delay, 235, "paging", 3780)
        # No animation is allowed to escape the preview or to cross the tabs.
        body += group("<clipchildren>true</clipchildren>" + group(strip, w=1280,h=80)
                      + group(pos, w=646,h=80), is_value("paged",int(paged)), 29,239,646,80)
    return body


def playback():
    on, off = is_value("playing"), is_value("playing", 0)
    live, poster, plain = (is_value("mini", key) for key in ("video", "poster", "none"))
    music, album = is_value("musicDemo"), is_value("mini", "album")
    video = "!" + music
    films = art("city", 0, 0, 712, 401, True)
    films += img("floor", 0, 0, 712, 401, mask="ed-sample")
    films += label("[B]$LOCALIZE[31700][/B]", 35, 229, 633, 32, 19)
    films += group(cards(5, 0, 68, progress=True), x=35, y=271, w=634, h=68)
    body = group(films + appear())
    # Mimic the header at 40/58 scale, with no media actions or file access.
    body += group(preview_tabs() + travel("slide", "-106,0", "0,0", 760, 268),
                  f"{on} + {video}", 302, 22, 320, 40)
    body += group(preview_tabs() + appear(0, -106, 0), f"{on} + {music}", 302, 22, 320, 40)
    body += group(preview_tabs(), off, 196, 22, 320, 40)
    right = 204 - round(204 * DOCK_END_INSET / DOCK_WIDTH)
    shell = preview_bar(0,0,204,"flatBar","B23D5060")
    artwork = art("flight", 14, 4, 22, 32).replace("demo-mask-22x32", "round-mask")
    cover = img("abyss/films/orbit.png", 5, 5, 30, 30, aspect="scale", mask="circle-mask")
    pictures = group(artwork, poster)
    pictures += group(cover.replace('align="left"', 'align="center"'), album)
    pictures += group(art("flight", 5, 5, 53, 30).replace("demo-mask","dock-mask"), live)
    pictures += travel("slide", "0,0", "0,-4", 2630, 175)
    pictures += travel("fade", 100, 0, 2630, 175)
    details = ""
    for test, x in ((live, 66), (poster, 43), (plain, 16), (album, 44)):
        text = label("[B]$LOCALIZE[31864][/B]", x, 1, right-22-x, 22, 15, WHITE)
        text += img(PLAIN, x, 27, right-46-x, 3, "60FFFFFF")
        text += img(PLAIN, x, 27, round((right-46-x)*.46), 3, WHITE)
        details += group(text + appear(0, 0, 0), test)
    details += label("37:11", right-45, 18, 45, 20, 15, WHITE, "right", video)
    details += label("1:19", right-45, 18, 45, 20, 15, WHITE, "right", music)
    for i, size in enumerate((5, 10, 14, 10, 5)):
        center = right - 9 + (i-2)*3
        beat = (f'<animation type="Conditional" condition="{MOTION} + {on}" pulse="true">'
                f'<effect type="zoom" start="100,38" end="100,100" time="{310+i*38}" '
                f'center="{center},12" tween="sine" easing="inout"/></animation>')
        details += img(PLAIN, center-1, 12-size//2, 2, size, WHITE, extra=beat)
    details += travel("slide", "0,0", "0,-42", 2630, 320)
    details += travel("fade", 100, 0, 2700, 175)
    play_x, stop_x = dock_button_lefts(204, 40, 28)
    controls = img("round", play_x, 6, 28, 28) + img("round", stop_x, 6, 28, 28, "25FFFFFF")
    controls += img("ed-r2", play_x + 9, 15, 3, 10, "FF101417", border=1)
    controls += img("ed-r2", play_x + 16, 15, 3, 10, "FF101417", border=1)
    controls += img("ed-r2", stop_x + 9, 15, 10, 10, WHITE, border=2)
    controls += travel("slide", "0,42", "0,0", 2630, 320)
    controls += travel("fade", 0, 100, 2705, 175)
    shell += group("<clipchildren>true</clipchildren>" + group(details, w=204, h=40)
                   + group(pictures, w=204, h=40) + group(controls, MOTION, w=204, h=40), w=204, h=40)
    shell += img("ChevronUp",94,-14,16,16,WHITE,extra=travel("fade",100,0,2620,155))
    shell += img("ChevronDown",94,38,16,16,WHITE,MOTION,extra=travel("fade",0,100,2794,155))
    reveal = travel("fade", 0, 100, 760 + DOCK_ENTRY_MS - 180, 130)
    body += group(shell + reveal, f"{on} + {video}", 84, 22, 204, 40)
    body += group(shell + appear(760 + DOCK_ENTRY_MS - 180, 0, 0, fade=130), f"{on} + {music}", 84, 22, 204, 40)
    sleeve = img("abyss/films/orbit.png", 50, 81, 241, 241, aspect="scale", mask="circle-mask")
    sleeve += travel("zoom", "50,81,241,241", "89,27,30,30", 760, DOCK_ENTRY_MS)
    sleeve += travel("fade", 100, 0, 760 + DOCK_ENTRY_MS - 75, 75)
    body += group(sleeve, f"{on} + {music} + {album} + {MOTION}", w=712, h=401)
    frame = art("flight", 0, 0, 712, 401, True)
    moving = frame + travel("zoom", "0,0,712,401", "89,27,53,30", 760, DOCK_ENTRY_MS)
    moving += travel("fade", 100, 0, 760 + DOCK_ENTRY_MS - 75, 75)
    body += group(moving, f"{on} + {live} + {MOTION}", w=712, h=401)
    body += group(frame + travel("fade", 100, 0, 820, 310), f"{video} + [{off} | !{live}] + {MOTION}")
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
        ("advance", advance()),
    ):
        content += group(body + appear(), is_value("preview", mode), w=704, h=396)
    regular = "!" + is_value("preview", "play") + " + !" + is_value("preview", "finish")
    content += group(navigation(), regular, w=712, h=401)
    content += img("ed-rim", 0, 0, 712, 401)
    return group(content, x=1009, y=304, w=712, h=401)
