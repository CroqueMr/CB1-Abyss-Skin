# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a self-contained, illustrated Kodi preview. No player or library actions."""

import variant
from abyss.views import ROWS
from layout import MUTED, WHITE, group, img, label
from palettes import NAMES, colors, swatches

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


def appear(delay=0, x=0, y=8, hide=False):
    enter = (
        f'<animation type="Visible" condition="{MOTION}" reversible="false">'
        f'<effect type="slide" start="{x},{y}" end="0,0" time="232" delay="{delay}" tween="cubic" easing="out"/>'
        f'<effect type="fade" start="0" end="100" time="165" delay="{delay}"/></animation>'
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
        texture, x, y, w, h, mask="round-mask" if large else "demo-mask", aspect="scale", extra=extra
    ).replace('align="left"', 'align="center"')


def backdrop():
    result = art("summit", 0, 0, 704, 396, True)
    for i in (1, 2):
        result += group(
            art(ROWS[i][0], 0, 0, 704, 396, True) + cycle("fade", 0, 100, i - 1),
            is_value("tour") + " + " + MOTION,
            w=704,
            h=396,
        )
    result += img("row-veil", 0, 0, 704, 396, mask="round-mask")
    result += img("corner", 0, 0, 704, 396, "D505101E", is_value("dark"), border=18)
    logo = img("kodi-white", 35, 155, 126, 36, aspect="keep")
    for j, width in enumerate((158, 95)):
        logo += img("corner", 36, 206 + j * 11, width, 4, "90FFFFFF", border=2)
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


def navigation():
    out = ""
    for i, icon in enumerate(("Menu", "Search")):
        out += img("round", 19 + i * 35, 17, 29, 29, "4A030811") + img(icon, 26 + i * 35, 24, 15, 15, WHITE)
    out += capsule(606, 18, 82, 26, "8807101E")
    out += label("$INFO[System.Time]", 609, 16, 76, 30, 15, WHITE, "center")
    out += capsule(502, 18, 99, 26, "8807101E", is_value("name"))
    out += label("$INFO[System.ProfileName]", 507, 16, 89, 30, 15, WHITE, "center", is_value("name"))
    # Always centre the actual number of tabs, even if only one is enabled.
    for n in range(1, 6):
        x = (704 - n * 96) // 2
        out += capsule(x - 4, 14, n * 96 + 8, 34, "E809182B", is_value("nTabs", n))
    offset = glide("tabMargin", 5, 48, 0)
    pills = capsule(0, 1, 96, 26, WHITE) + glide("highlight", 5, 96, 0)
    tabs = group(pills, w=96, h=28)
    for i in range(6):
        key = f"nav{i}"
        active = is_value("selected", i)
        words = "".join(
            label("[B]" + prop(key) + "[/B]", 3, -1, 90, 30, 15, color, "center", test)
            for test, color in ((active, "FF10131A"), ("!" + active, WHITE))
        )
        tabs += group(words + appear(35, 0, 4) + glide(key + "Pos", 5, 96, 0), is_value(key + "On"), w=96, h=28)
    return out + group(tabs + offset, x=112, y=17, w=480, h=28)


def cards(count, idx, h, *, live="", progress=False):
    gap = 8
    width = (634 - (count - 1) * gap) // count
    out = ""
    for i in range(count):
        x = i * (width + gap)
        name = prop(f"{live}Art{i}") if live else ROWS[idx][i]
        tile = art(name, 0, 0, width, h)
        if progress:
            tile += img(PLAIN, 10, h - 9, width - 20, 2, "50FFFFFF")
            tile += img(PLAIN, 10, h - 9, round((width - 20) * (0.23 + 0.09 * i)), 2)
        out += group(appear(18 * i, 7, 0) + tile, x=x, w=width, h=h)
    return out


def rails(count, scroll):
    portrait = count == 7
    h = (128 if scroll else 145) if portrait else round(((634 - (count - 1) * 8) // count) * 9 / 16)
    width = (634 - (count - 1) * 8) // count
    block = h + 35
    result = ""
    for i in range(3):
        layer = img("corner", 0, 0, (74, 105, 94)[i], 5, "D7FFFFFF", border=2)
        layer += group(cards(count, i, h, progress=i == 0), y=20, w=634, h=h)
        ring = img("demo-ring", -4, 16, width + 8, h + 8)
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
        result += group(layer, test, x=35, y=345 - h, w=634, h=h + 25)
    return result


def row_overview(count):
    h = {5: 68, 6: 56, 7: 122}[count]
    rows = 2 if count == 7 else 3
    spacing = h + (39 if count == 7 else 35)
    body = label(31819, 30, 134, 644, 120, 21, MUTED, "center", is_value("empty"))
    for i in range(4):
        k = f"line{i}"
        caption = "[B]" + prop(k) + "[/B]"
        active = is_value("rowSelected", i)
        block = label(caption, 0, 0, 626, 25, 16, WHITE, test=active)
        block += label(caption, 0, 0, 626, 25, 16, MUTED, test="!" + active)
        block += group(cards(count, 0, h, live=k), y=28, w=634, h=h)
        block += glide(k + "Pos", rows, 0, spacing) + appear(42, 4, 6, hide=True)
        body += group(block, is_value(k + "On"), 35, 58, 634, spacing)
    return body


def library(as_list):
    body = label("[B]" + prop("library") + "[/B]", 35, 61, 626, 32, 21)
    if as_list:
        body += art("summit", 35, 101, 178, 262)
        for i in range(6):
            tile = img("corner", 0, 0, 430, 40, "41FFFFFF" if not i else "13000000", border=8)
            tile += art(ROWS[0][i], 6, 4, 56, 32)
            tile += img("corner", 75, 17, 103 + (i * 37) % 140, 6, "A5FFFFFF", border=3)
            tile += img("corner", 372, 17, 44, 5, "6EFFFFFF", border=2)
            body += group(appear(i * 20) + tile, x=237, y=100 + i * 45, w=430, h=40)
    else:
        for i in range(12):
            x, y = 35 + (i % 6) * 107, 101 + (i // 6) * 136
            tile = art(ROWS[i // 6][i % 6], 0, 0, 99, 128)
            if not i:
                tile += img("demo-ring", -4, -4, 107, 136)
            body += group(appear(i * 13) + tile, x=x, y=y, w=99, h=128)
    return body


def appearance():
    result = ""
    for name in NAMES:
        c = colors(name)
        card = img("corner", 0, 0, 264, 208, c["Bottom"], border=20)
        card += img("sheet-wash", 0, 0, 264, 208, c["Top"], mask="round-mask")
        card += label("[B]" + prop("palette") + "[/B]", 20, 7, 210, 48, 21, c["Text"])
        for j, v in enumerate(swatches(c)):
            card += img("round", 178 + j * 22, 23, 16, 16, v)
        for i, (icon, caption) in enumerate((("House", 10000), ("ListVideo", 342), ("Tv", 20343))):
            line = img("corner", 0, 0, 235, 42, c["Focus"], border=10) if not i else ""
            ink = c["Text"] if i else c["FocusText"]
            line += img(icon, 11, 12, 19, 19, ink)
            line += label(caption, 42, 0, 184, 42, 16, ink)
            card += group(appear(25 * i, 9, 0) + line, x=14, y=59 + i * 46, w=235, h=42)
        title = "Slate" if name == "Vert" else name
        result += group(card + appear(0, 11, 0), is_value("palette", title), 397, 100, 264, 208)
    return result


def playback():
    # A reversible transition illustrates leaving playback. It never issues
    # play/pause commands, even when the real player is running underneath.
    body = art("flight", 0, 0, 704, 396, True) + img("floor", 0, 0, 704, 396, mask="round-mask")
    cover = img("corner", 0, 0, 704, 396, "BE081427", border=16)
    cover += label("[B]$LOCALIZE[31700][/B]", 35, 258, 633, 32, 19)
    cover += group(cards(6, 0, 56, progress=True), x=35, y=298, w=634, h=56)
    body += group(cover + cycle("fade", 0, 100, playback=True), w=704, h=396)
    body += capsule(35, 192, 273, 40, "ED041021")
    for i, (icon, word) in enumerate((("Play", 31864), ("Pause", 31865))):
        text = img(icon, 53, 203, 19, 19, WHITE)
        text += label(word, 85, 190, 217, 45, 19)
        fx = cycle("fade", (1 - i) * 100, i * 100, playback=True)
        body += group(text + fx, "!" + is_value("playing") + " + " + MOTION, w=704, h=396)
        if i == 0:
            body += group(text, is_value("playing"), w=704, h=396)
        else:
            body += group(text, "Skin.HasSetting(Abyss.Reduce) + " + is_value("playing", 0))
    return body


def illustration():
    content = backdrop()
    for n in (5, 6, 7):
        for scroller in (False, True):
            mode = ("scroll" if scroller else "") + str(n)
            content += group(rails(n, scroller) + appear(), is_value("preview", mode), w=704, h=396)
        content += group(row_overview(n), is_value("preview", "rows" + str(n)), w=704, h=396)
    for mode, body in (
        ("list", library(True)),
        ("grid", library(False)),
        ("paint", appearance()),
        ("play", playback()),
    ):
        content += group(body + appear(), is_value("preview", mode), w=704, h=396)
    content += navigation()
    content += img("ink-preview-rim", 0, 0, 704, 396, "7FAFC8E7") if variant.ID == "skin.abyss" else ""
    return group(content, x=1009, y=304, w=704, h=396)
