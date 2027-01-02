# SPDX-License-Identifier: GPL-2.0-or-later
"""Backdrop-filter for the header. Only read art already cached by Kodi."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache, partial
import json
import os
from pathlib import Path
import tempfile
import time

import xbmc
import xbmcgui
import xbmcvfs

from excerpt import advance, episode_cast, publish
from header_metrics import (FOLDER_HEADERS, dock_left, DOCK_WIDTH, FILM_TOOLS, FILM_SHORT, FILM_FLOOR, FILM_TINT,
                            SERIES_ACTIONS, SERIES_TOOLS, SHOW_ART, SHOW_FLOOR, SHOW_SHADE,
                            CLOCK_12H, CLOCK_24H, CLOCK_RIGHT, FILTER_ALPHA, HAS_MERIDIEM, LUEUR_GAIN, MATRIX,
                            PROFILE_GAP, PROFILE_MAX, PROFILE_MIN, PROFILE_PADDING, SHOW_TOOLS,
                            SCROLL_ZOOM, VIDEO_TOOLS, home_glass_parts)

HOME, VIDEOS, NO_DIALOG, VIDEO_INFO, DRAWER = 10000, 10025, 9999, 12003, 11120
SHOWS, GUIDE, FAVOURITES, ADDONS = 11126, 10702, 10060, 10040
FAVOURITE_TAB, CONTEXT_MENU = 11129, 10106
BROWSERS = (10001, 10002, 10502, 10821, 10700, 10701, 10703, 10704, 10705, 10706, 10707,
            10708, 10709, 10710, 10711, 12600, 11131, 11132, 11133, 11134, 11135)
SURFACES = {**dict.fromkeys(BROWSERS, "Abyss.LibraryGlass"),
            HOME: "Abyss.Glass", SHOWS: "Abyss.ShowsGlass", GUIDE: "Abyss.GuideGlass",
            VIDEOS: "Abyss.LibraryGlass", FAVOURITE_TAB: "Abyss.LibraryGlass",
            FAVOURITES: "Abyss.LibraryGlass", ADDONS: "Abyss.LibraryGlass"}
HEADERS = {**dict.fromkeys(BROWSERS, (8100,)),
           10705: (8600,), 11134: (8600,), HOME: (8100,), SHOWS: (8600,), GUIDE: (8100,), FAVOURITE_TAB: (8100,),
           FAVOURITES: (8100,), ADDONS: (8500,),
           VIDEOS: (8100, 8500, 8600, 8700, 8800, 8900, *FOLDER_HEADERS)}


RAILS = {11141:8100, 11142:8600, 11143:8100, 11144:8800}
SURFACES.update(dict.fromkeys(RAILS, "Abyss.Glass"))
HEADERS.update({wid:(base,) for wid,base in RAILS.items()})


def worker_limit(cpus, pixels, dedicated):
    # On a shared-memory GPU the 4K compositor needs the bandwidth for itself.
    return 2 if cpus >= 6 and (pixels <= 2560*1440 or dedicated) else 1


def capacity():
    cpus = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    width, height = (xbmc.getInfoLabel("System.Screen" + dim) for dim in ("Width", "Height"))
    pixels = int(width)*int(height) if width.isdigit() and height.isdigit() else 3840*2160
    dedicated = False
    for connector in Path("/sys/class/drm").glob("card[0-9]*-*/enabled"):
        try:
            if connector.read_text().strip() != "enabled":
                continue
            gpu = connector.parent / "device/device"
            dedicated = (gpu.joinpath("vendor").read_text().strip() == "0x10de" or
                         int(gpu.joinpath("mem_info_vram_total").read_text()) >= 2**31)
            break
        except (OSError, ValueError):
            continue
    return worker_limit(cpus, pixels, dedicated)


def cached(url):
    # The shortcut backdrop ships in the skin. It is not a library
    # thumbnail and will never appear in Kodi's textures database.
    if url.startswith("abyss/lueur-") and url.endswith(".jpg"):
        return ART / Path(url).name
    request = {"jsonrpc": "2.0", "id": 1, "method": "Textures.GetTextures",
               "params": {"properties": ["cachedurl"],
                          "filter": {"field": "url", "operator": "is", "value": url}}}
    textures = json.loads(xbmc.executeJSONRPC(json.dumps(request))).get("result", {}).get("textures")
    if textures and textures[0].get("cachedurl"):
        return Path(xbmcvfs.translatePath("special://thumbnails/")) / textures[0]["cachedurl"]
    return None


@lru_cache(maxsize=12)
def glass_mask(width, height):
    from PIL import Image, ImageDraw
    mask = Image.new("L", (width*4, height*4))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width-1, mask.height-1), height*2, fill=255)
    return mask.resize((width, height), Image.Resampling.LANCZOS)


def tab_pages(tabs, limit=820, max_tabs=None):
    """Keep whole buttons together. Minimize the widest page, then fit each glass to its own tabs."""
    def pack(cap):
        pages = [[]]
        widths = [0]
        for i, size in tabs:
            # Kodi truncates advances. Reserve one pixel per label to avoid
            # triggering the grouplist's own scroll at the hard limit.
            size += 1
            if widths[-1] and (widths[-1] + 6 + size > cap or (max_tabs and len(pages[-1]) >= max_tabs)):
                pages.append([])
                widths.append(0)
            widths[-1] += size + (6 if pages[-1] else 0)
            pages[-1].append(i)
        return pages, max(widths)

    pages, width = pack(limit)
    if len(pages) > 1:
        low = max(size for _, size in tabs)
        while low < width:
            mid = (low + width) // 2
            candidate, span = pack(mid)
            if len(candidate) > len(pages):
                low = mid + 1
            else:
                pages, width = candidate, span
    sizes = dict(tabs)
    # Leave five pixels on both sides, including rows with an odd width.
    widths = tuple(sum(sizes[i] for i in page) + (len(page)-1)*6 + 10 for page in pages)
    return pages, widths


def folded(label):
    """Only for translations which hit the width cap. Kodi remeasures both lines."""
    text = label.replace("[CR]", " ").replace("\n", " ").rstrip("…")
    if text != label:
        text = text[:max(1, len(text)*4//5)].rstrip()
    gaps = [i for i, char in enumerate(text) if char.isspace()]
    mid = len(text)/2
    cut = min(gaps, key=lambda x: abs(mid-x)) if gaps else 0
    if not len(text)/4 <= cut <= 3*len(text)/4:
        cut = int(mid)
    return text[:cut].rstrip() + "[CR]" + text[cut:].lstrip() + ("…" if text != label else "")


def control_labels(*ids):
    # A language/theme switch can destroy controls on the GUI thread while this
    # worker is running. XBMC.GetInfoLabels uses Kodi's TMSG_GUI_INFOLABEL,
    # so the entire snapshot is evaluated there, never against a torn-down skin.
    from sheets_runtime import rpc

    labels = [f"Control.GetLabel({cid})" if isinstance(cid, int) else cid for cid in ids]
    result = rpc("XBMC.GetInfoLabels", labels=labels)
    return tuple(result.get(label, "") for label in labels)


def arrange(home, window, entries):
    # Kodi measures the translated labels at the active font size. Read once
    # after layout, never while the user is moving along the row.
    view = xbmcgui.Window(window)
    base = HEADERS[window][0]
    if window == VIDEOS:
        # MyVideoNav has alternative headers. Hidden ones have not
        # laid out their text yet. Query visibility only on reconfiguration.
        base = next((b for b in HEADERS[window] if xbmc.getCondVisibility(f"Control.IsVisible({b+9})")), base)
    tabs = [(i, view.getControl(base + 10 + i).getWidth()) for i in entries]
    if not tabs or any(w < 80 for _, w in tabs):
        return None
    if any(w >= 220 for _, w in tabs):
        for i, w in tabs:
            if w >= 220:
                prop = f"Abyss.NavTitle{i}"
                text = home.getProperty(prop) or control_labels(base + 10 + i)[0]
                if text:
                    home.setProperty(prop, folded(text))
        return None
    return tab_pages(tabs, max_tabs=3 if profile_size() else None)


def publish_tabs(home, entries, pages, widths):
    # A library opened outside the strip can be hidden from the user's tabs.
    for i in set(range(22)).difference(entries):
        home.setProperty(f"Abyss.Page{i}", "0")
    for page, indices in enumerate(pages):
        home.setProperty(f"Abyss.Dock{page}", str(dock_left(widths[page], page)))
        for i in indices:
            home.setProperty(f"Abyss.Page{i}", str(page))
    home.setProperty("Abyss.NavReady", "/" + "/".join(map(str, entries)) + "/")


@lru_cache(maxsize=12)
def shine(width):
    from PIL import Image, ImageChops, ImageFilter
    # 135 degree white reflection, from 14% to 4.5%, plus the inset rim.
    ramp = Image.linear_gradient("L").rotate(90).resize((width, 58))
    vertical = Image.linear_gradient("L").resize((width, 58))
    wash = Image.blend(ramp, vertical, 58/(width+58)).point(lambda n: 255*.14 - .095*n)
    inside = Image.new("L", wash.size)
    inside.paste(glass_mask(width, 58), (0, 1))
    shadow = Image.new("L", (width+36, 97))
    shadow.paste(glass_mask(width, 58), (18, 21))
    # CSS 0 3px 12px black at 10%, inset 0 1px white at 18%.
    return (ImageChops.screen(wash, ImageChops.invert(inside).point(lambda n: n*.18)),
            shadow.filter(ImageFilter.GaussianBlur(6)).point(lambda n: n*.10))


@lru_cache(maxsize=8)
def side_shine(width):
    # Scale the same rim and shadow as the 58px rail to the 48px controls.
    wash, shadow = shine(round(width * 58/48))
    return wash.resize((width, 48)), shadow.resize((width+30, 80))


ART = Path(__file__).parent / "media" / "abyss"


@lru_cache(maxsize=1)
def page_colors():
    return json.loads((ART.parents[1] / "sections.json").read_text(encoding="utf-8"))


def page_backdrop(palette, kind):
    """Describe the page painted under the header. No selected artwork."""
    palettes = page_colors()["Backdrop"]
    if palette not in palettes:
        palette = "Ink"
    if kind == "guide":
        colors = palettes[palette]
        return (kind, colors["Base"], colors["SurfaceTint"])
    return (kind, f"lueur-{palette}.jpg")


def window_backdrop(window):
    kind = {SHOWS: "sheet", GUIDE: "guide"}.get(window, "video")
    # @palette_backdrop


def page_strip(page):
    from PIL import Image, ImageChops

    # Sample the same stretched background as the XML, just down to the
    # last row the glass filter needs.
    size = 1920, 233
    if page[0] != "guide":
        with Image.open(ART / page[1]) as picture:
            box = (0, 0, picture.width, picture.height * size[1]/1080)
            strip = picture.resize(size, Image.Resampling.BILINEAR, box)
            return strip.point(lambda value: value * LUEUR_GAIN / 255)
    layer = Image.new("RGB", size, "#" + page[1][2:])
    with Image.open(ART / "hero-shade.png") as shade:
        tint = Image.new("RGB", size, "#" + page[2][2:])
        pixels = shade.crop((0, 0, *size))
        layer.paste(ImageChops.multiply(pixels.convert("RGB"), tint), mask=pixels.getchannel("A"))
    return layer


@lru_cache(maxsize=1)
def playing_corners():
    from PIL import Image
    with Image.open(ART / "playing-corners.png") as mask:
        return mask.getchannel("A")


def detail_backdrop(strip, series):
    """Match scene.backdrop before sampling the button row, not the unshaded artwork."""
    from PIL import Image

    def layer(name, x, y, width, height):
        with Image.open(ART / (name + ".png")) as image:
            sx, sy = image.width / width, image.height / height
            box = (-x*sx, -y*sy, (strip.width-x)*sx, (strip.height-y)*sy)
            return image.convert("RGBA").resize(strip.size, Image.Resampling.BILINEAR, box)

    floor = layer("floor", 0, 0, 1920, SHOW_FLOOR if series else FILM_FLOOR)
    if series:
        shade = layer("detail-gradient", *SHOW_SHADE)
        strip.paste(shade, mask=shade.getchannel("A"))
        strip.paste(floor, mask=floor.getchannel("A"))
    else:
        strip.paste((0, 0, 0), (0, 0, *strip.size), floor.getchannel("A"))
        strip.paste("#" + FILM_TINT[2:], (0, 0, *strip.size),
                    Image.new("L", strip.size, int(FILM_TINT[:2], 16)))


def finishes():
    bar, buttons = (xbmc.getCondVisibility(f"Skin.HasSetting(Abyss.Flat{part})")
                    for part in ("Bar", "Buttons"))
    if not (bar or buttons):
        return None, None
    from sheets_runtime import current_theme
    colors = page_colors()["Flat"]
    name = current_theme()
    color = colors.get("Vert" if name == "Slate" else name, colors["Ink"])

    def shade(enabled, part):
        if not enabled:
            return None
        from header_metrics import flat_tint
        base = colors["Grey"] if xbmc.getCondVisibility(f"Skin.HasSetting(Abyss.Grey{part})") else color
        return flat_tint(base, xbmc.getInfoLabel(f"Skin.String(Abyss.Alpha{part})"))

    return shade(bar, "Bar"), shade(buttons, "Buttons")


def render(picture, profile_width, widths, offset, clock_width, path, *, series=False,
           finishes=(None, None)):
    from PIL import Image, ImageChops, ImageFilter

    bar_color, button_color = finishes
    page = picture if isinstance(picture, tuple) else None
    strip = None
    translucent_dock = widths and bar_color and bar_color[:2] != "FF"
    sample = not (bar_color and button_color) or translucent_dock
    if page and sample:
        strip = page_strip(page)
    elif not page and picture is not None and sample:
        height = 125 if widths else 675
        with Image.open(picture) as src:
            if bar_color and button_color:
                # Both surfaces are Flat. Only the tiny corner mask needs colour.
                src.draft("RGB", (480, 270))
            w, h = src.size
            view_w, view_h = SHOW_ART if series else (1920, 1080)
            unit = min(w / view_w, h / view_h)
            x = 0 if widths else (w - unit*view_w)/2
            y = (h - unit*view_h)/2
            if widths and offset:
                # Match the skin's bottom-left zoom in the cached glass.
                scaled = unit * 100 / offset
                y += (unit - scaled) * 1080
                unit = scaled
            crop = src.crop((round(x), round(y), round(x+unit*1920), round(y+unit*height)))
            strip = crop.convert("RGB").resize((1920, height), Image.Resampling.BILINEAR)
            if not widths:
                detail_backdrop(strip, series)

    def blur(x, y, width, height):
        if strip is None:
            return None
        radius = 16
        left, top = max(0, x-3*radius), max(0, y-3*radius)
        area = strip.crop((left, top, min(strip.width, x+width+3*radius), min(strip.height, y+height+3*radius)))
        area = area.filter(ImageFilter.GaussianBlur(radius)).convert("RGB", MATRIX)
        return area.crop((x-left, y-top, x-left+width, y-top+height))

    def flat(size, argb):
        alpha, *rgb = bytes.fromhex(argb)
        tile = Image.new("RGBA", size, tuple(rgb))
        tile.putalpha(glass_mask(*size).point(lambda k: k*alpha/255))
        return tile

    def surface(fill, wash):
        mask = glass_mask(*wash.size)
        if fill is None:
            fill = Image.new("RGBA", wash.size)
        else:
            fill.putalpha(FILTER_ALPHA)
            # Only Home samples raw artwork. Library and details already
            # include the actual backdrop under the buttons.
            if widths and not page:
                fill.alpha_composite(Image.new("RGBA", wash.size, (9, 12, 14, 87)))
        reflection = Image.new("RGBA", wash.size, "white")
        reflection.putalpha(wash)
        fill.alpha_composite(reflection)
        fill.putalpha(ImageChops.multiply(fill.getchannel("A"), mask))
        return fill

    def button(x, y, width):
        if button_color:
            tile = Image.new("RGBA", (width+30, 80))
            tile.paste(flat((width, 48), button_color), (15, 15))
            return tile
        wash, shadow = side_shine(width)
        tile = Image.new("RGBA", shadow.size)
        tile.putalpha(shadow)
        tile.alpha_composite(surface(blur(x, y, width, 48), wash), (15, 15))
        return tile

    def bar(canvas, x, width, fill):
        if bar_color:
            canvas.alpha_composite(flat((width, 58), bar_color), (x, 18))
        else:
            wash, shadow = shine(width)
            canvas.paste((0, 0, 0, 255), (x-18, 0, x+width+18, 97), shadow)
            canvas.alpha_composite(surface(fill, wash), (x, 18))

    base = Image.new("RGBA", (1920, 125))
    clock_left = CLOCK_RIGHT - clock_width
    for x, width in ((46, 48), (104, 48), (clock_left, clock_width)):
        base.alpha_composite(button(x, 23, width), (x-15, 8))
    if profile_width:
        x = clock_left - PROFILE_GAP - profile_width
        base.alpha_composite(button(x, 23, profile_width), (x-15, 8))
    if not widths:
        if offset:
            x=(1921-offset)//2
            bar(base, x, offset, None if bar_color else blur(x, 18, offset, 58))
        controls = SERIES_ACTIONS if series else {**FILM_TOOLS, **FILM_SHORT, **SERIES_TOOLS}
        for cid, (x, y, width) in controls.items():
            button(x, y, width).save(f"{path}.{cid}.png", compress_level=1)
        base.save(path, compress_level=1)
        return

    if not page:
        # Home moves the controls independently. Reuse these strips across
        # all tab pages, with no second blur or per-frame image processing.
        for key, (start, end) in home_glass_parts(clock_width).items():
            base.crop((start, 0, end, 125)).save(f"{path}.{key}.png", compress_level=1)
        base = Image.new("RGBA", base.size)

    else:
        # Keep the clock, account and shortcuts fixed when the tab strip
        # slides over to make room for a background video.
        base.save(f"{path}.sides.png", compress_level=1)
        base = Image.new("RGBA", base.size)

    if page and page[0] != "guide":
        tools = SHOW_TOOLS if page[0] == "sheet" else VIDEO_TOOLS
        for cid, (x, y, width) in tools.items():
            button(x, y, width).save(f"{path}.{cid}.png", compress_level=1)

    widest = max(widths)
    left = (1921-widest)//2
    # All docked pages share the same blur pass, regardless of tab count.
    start = min(dock_left(w, i) for i, w in enumerate(widths))
    band = None if bar_color else blur(start, 18, left + widest - start, 58)
    for index, width in enumerate(widths):
        x = (1921-width)//2
        canvas = base.copy()
        fill = band.crop((x-start, 0, x-start+width, 58)) if band is not None else None
        bar(canvas, x, width, fill)
        for show, icon, edge in ((index, "Left", x-32), (index+1 < len(widths), "Right", x+width+10)):
            if show:
                with Image.open(ART / f"Chevron{icon}.png") as arrow:
                    canvas.alpha_composite(arrow.convert("RGBA").resize((22, 22)), (edge, 36))
        ribbon = path if not index else f"{path}.{index}.png"
        canvas.save(ribbon, compress_level=1)
        # Reuse the artwork filter. No frame grabs or polling the player.
        film = dock_left(width, index)
        inset = film - start
        area = band.crop((inset, 0, inset + DOCK_WIDTH, 58)) if band is not None else None
        glass = (flat((DOCK_WIDTH, 58), bar_color) if bar_color else
                 surface(area, shine(DOCK_WIDTH)[0]))
        glass.save(f"{ribbon}.dock.png", compress_level=1)
        inset = glass.crop((8, 7, 86, 51))
        if translucent_dock and strip is not None:
            # The opaque video occupies the entire rectangle. Reconstruct
            # the Flat surface behind its corners before applying the mask.
            back = strip.crop((film + 8, 25, film + 86, 69))
            if not page:
                back = back.point(lambda value: value * 0xE6 / 255)  # Home artwork tint
            inset = Image.alpha_composite(back.convert("RGBA"), inset)
        inset.putalpha(playing_corners())
        inset.save(f"{ribbon}.corners.png", compress_level=1)


def drawer_art(picture, tiles, output):
    """Build the defocused backdrop from local artwork only, never from a screenshot."""
    from PIL import Image, ImageFilter, ImageOps

    size = (480, 270)
    with Image.open(picture) as src:
        canvas = ImageOps.fit(src.convert("RGB"), size, centering=(0, .5))
    # Match cinema.backdrop: full-width artwork with only the bottom fade.
    with Image.open(ART / "floor.png") as floor:
        part = floor.convert("RGBA").resize((480, 310))
        canvas.paste(part, (0, -40), part)
    for i, path in enumerate(tiles):
        if not path or not path.is_file():
            continue
        with Image.open(path) as src:
            canvas.paste(ImageOps.fit(src.convert("RGB"), (82, 46)), (27+86*i, 198))
    with Image.open(ART / "ribbon.png") as header:
        ribbon = header.convert("RGBA").resize((480, 31))
        canvas.paste(ribbon, mask=ribbon.getchannel("A"))
    canvas.filter(ImageFilter.GaussianBlur(2.69)).save(output, compress_level=1)


def drawer_tiles(home):
    row = home.getProperty("Abyss.Row")
    if not row.isdigit():
        return []
    return [next((url for art in ("landscape", "fanart", "thumb", "poster")
                  if (url := xbmc.getInfoLabel(f"Container({row}).ListItem({i}).Art({art})"))), "")
            for i in range(6)]


class Frames:
    """Bound work to the requests still visible, with immutable texture paths."""

    def __init__(self, folder, pool, limit):
        self.folder = Path(folder)
        self.pool = pool
        self.limit = limit
        self.serial = 0
        self.pending = {}
        self.ready = OrderedDict()
        self.published = {}
        self.finishes = (None, None)

    def pin(self, prop, path):
        # A hidden window still holds the path and its numbered tab pages.
        self.published[prop] = path

    @staticmethod
    def discard(path):
        path.unlink(missing_ok=True)
        for extra in path.parent.glob(path.name + ".*.png"):
            extra.unlink(missing_ok=True)

    def poll(self):
        for key in list(self.pending):
            job, output = self.pending[key]
            if not job.done():
                continue
            del self.pending[key]
            try:
                job.result()
            except (OSError, ValueError, ImportError) as error:
                xbmc.log("CB1 Abyss artwork unavailable: " + type(error).__name__, xbmc.LOGWARNING)
                self.discard(output)
                output = None
            self.ready[key] = output
            if len(self.ready) > 12:
                oldest = next(k for k, path in self.ready.items() if path not in self.published.values())
                expired = self.ready.pop(oldest)
                if expired:
                    self.discard(expired)

    def get(self, key, build, *args):
        if build is render or getattr(build, "func", None) is render:
            build = partial(build, finishes=self.finishes)
        if key in self.ready:
            self.ready.move_to_end(key)
            return self.ready[key]
        if key not in self.pending and len(self.pending) < self.limit:
            self.serial += 1
            path = self.folder / f"{self.serial}.png"
            self.pending[key] = (self.pool.submit(build, *args, path), path)
        return None


def profile_size():
    profile = xbmc.getInfoLabel("Skin.String(Abyss.ProfileName)")
    if profile == "no" or (profile != "yes" and not xbmc.getCondVisibility(
            "System.HasLoginScreen | Integer.IsGreater(System.ProfileCount,1)")):
        return 0
    name = xbmc.getInfoLabel("System.ProfileName")
    return min(PROFILE_MAX, max(PROFILE_MIN, round(advance(name, 19)) + PROFILE_PADDING))


def detail_origin(home, window):
    """Prime the selected tab before the first frame of DialogVideoInfo."""
    tab = {HOME: 0, 11141: 1, SHOWS: 2, 11142: 2, FAVOURITE_TAB: 6, 11143: 6, 11144: 8}.get(window, 1)
    if window == VIDEOS:
        if xbmc.getCondVisibility("Control.IsVisible(8809)"):
            tab = 8
        elif xbmc.getCondVisibility("Control.IsVisible(8609)"):
            tab = 2
    page = int(home.getProperty(f"Abyss.Page{tab}") or 0)
    home.setProperty("Abyss.DetailTab", str(tab))
    home.setProperty("Abyss.DetailPage", str(page))
    return page


class DetailGlass:
    """Kodi can still be populating the artwork cache on the first visit."""

    def __init__(self, panel):
        self.panel = panel
        self.picture = None
        self.retry_at = 0
        self.attempts = 0

    def resolve(self, frames, series, profile_width, clock_width):
        if not self.picture:
            now = time.monotonic()
            if now < self.retry_at or self.attempts >= 8:
                return None
            self.attempts += 1
            self.retry_at = now + min(.55, .045 * 2**(self.attempts-1))
            for key in ("fanart", "tvshow.fanart", "landscape", "thumb", "poster"):
                url = xbmc.getInfoLabel(f"ListItem.Art({key})")
                if url:
                    path = cached(url)
                    if path and path.is_file():
                        self.picture = path
                    break
            if not self.picture:
                return None
        key = ("detail", frames.finishes, self.picture, series, profile_width, clock_width, self.panel)
        return frames.get(key, partial(render, series=series), self.picture, profile_width, (), self.panel, clock_width)


def follow(home, library, monitor, frames, first_genre, tab_order):
    frames.finishes = finishes()
    previous = picture = video = drawer = layout = current_row = detail = None
    cursor = None
    warm = []
    profile_width = profile_size()
    clock_format = None
    measure_at = 0
    measured = None
    offset = 0
    widths = ()
    retry = 0
    busy_until = 0
    favourites = None
    while not monitor.waitForAbort(.018 if frames.pending or time.monotonic() < busy_until else .060):
        frames.poll()
        # getCondVisibility enters Kodi's frame-move guard. Polling it can
        # extend the external-call window on every frame during navigation.
        window = xbmcgui.getCurrentWindowId()
        # Sample the original video before the Home aperture is applied. A
        # header refresh must never measure a picture that is already cropped.
        if monitor.measure_inset:
            monitor.measure_inset = False
            monitor.inset.reset()
            home.clearProperty("Abyss.Inset")
        if window == 12005:  # Fullscreen video keeps the last Home ribbon cached.
            monitor.inset.update(xbmc, home)
            if monitor.waitForAbort(.35):
                break
            continue
        if window not in HEADERS:
            # TV and settings temporarily hide the strip. Its textures must
            # already exist when Kodi draws the first frame on return.
            if xbmc.getSkinDir() != "skin.abyss" or not home.getProperty("Abyss.Worker"):
                break
            if monitor.waitForAbort(.15):
                break
            continue
        # Surface changes have no geometry cost. Keep focus and the old
        # texture until the replacement for this exact artwork is ready.
        if home.getProperty("Abyss.FinishChanged"):
            home.clearProperty("Abyss.FinishChanged")
            frames.finishes = finishes()
            detail = None
        # A regional setting can change without reopening the current page.
        # Only enter Kodi's visibility guard when the format actually changes.
        current_format = xbmc.getRegion("timeraw")
        if current_format != clock_format:
            clock_format = current_format
            clock_width = CLOCK_12H if xbmc.getCondVisibility(HAS_MERIDIEM) else CLOCK_24H
            detail = None
        gallery = window != HOME and window not in RAILS
        dialog = xbmcgui.getCurrentWindowDialogId()
        if window != FAVOURITE_TAB:
            favourites = None
        elif dialog in (CONTEXT_MENU, VIDEO_INFO) and not favourites:
            from favourite_items import Changes
            favourites = Changes()
        elif favourites and favourites.complete(dialog == NO_DIALOG):
            favourites = None
        if dialog != NO_DIALOG:
            if dialog == VIDEO_INFO:
                kind = xbmc.getInfoLabel("ListItem.DBType")
                series = kind in ("tvshow", "season")
                if detail is None:
                    page = detail_origin(home, window)
                    detail = DetailGlass(widths[page] if page < len(widths) else 0)
                if detail:
                    output = detail.resolve(frames, series, profile_width, clock_width)
                    if output:
                        home.setProperty("Abyss.DetailGlass", str(output))
                        detail = False
                if series:
                    key = "ListItem.TVShowDBID" if kind == "season" else "ListItem.DBID"
                    show = xbmc.getInfoLabel(key)
                    direct = xbmc.getInfoLabel("ListItem.Season") if kind == "season" else None
                    if show.isdigit():
                        from series import Cursor
                        if cursor is None or (cursor.show, cursor.direct) != (show, direct):
                            cursor = Cursor(show, direct)
                        # The dialog may close during the library query.
                        if (xbmcgui.getCurrentWindowDialogId() == VIDEO_INFO and
                                xbmc.getInfoLabel(key) == show):
                            cursor.update(xbmcgui.Window(VIDEO_INFO))
                if xbmc.getInfoLabel("Window(movieinformation).Property(Abyss.Preview)") == "episode":
                    episode = xbmc.getInfoLabel("Container(5104).ListItem.DBID")
                    if episode.isdigit() and home.getProperty("Abyss.EpisodeCastId") != episode:
                        names = episode_cast(episode)
                        home.setProperty("Abyss.EpisodeCast", names)
                        home.setProperty("Abyss.EpisodeCastId", episode)
            elif (not gallery and picture and dialog == DRAWER
                  and not home.getProperty("Abyss.DrawerArt")):
                if drawer is None:
                    drawer = tuple(cached(url) if url else None for url in drawer_tiles(home))
                output = frames.get(("drawer", picture, drawer), drawer_art, picture, drawer)
                if output:
                    home.setProperty("Abyss.DrawerArt", str(output))
            continue
        cursor = None
        if detail is not None:
            home.clearProperty("Abyss.DetailGlass")
            detail = None
        refresh = home.getProperty("Abyss.RefreshGenres")
        if refresh:
            home.clearProperty("Abyss.RefreshGenres")
            monitor.genres.invalidate()
        # Hidden buttons on a new page only expose their minimum width.
        # Measure the full strip once and keep its geometry across windows.
        reflow = refresh or home.getProperty("Abyss.Reflow")
        if home.getProperty("Abyss.InsetChanged"):
            home.clearProperty("Abyss.InsetChanged")
            monitor.inset.reset()
        # A player launched into a window has no fullscreen sample.
        monitor.inset.update(xbmc, home)
        if layout is None or layout[2] != window or reflow:
            home.clearProperty("Abyss.Reflow")
            style = finishes()
            if style != frames.finishes:
                frames.finishes = style
                layout = previous = detail = None
                retry = 0
            profile_width = profile_size()
            current = (tab_order(), xbmc.getInfoLabel("System.Language"), window, profile_width)
            ready = home.getProperty("Abyss.NavReady")
            if reflow or not layout or current[:2] != layout[:2] or profile_width != layout[3] or (not measure_at and ready in ("", "native")):
                # Keep the native strip usable during a retry.
                if ready != "native":
                    home.clearProperty("Abyss.NavReady")
                measured = None
                for i in current[0]:
                    home.clearProperty(f"Abyss.NavTitle{i}")
                measure_at = time.monotonic() + .10
                measure_deadline = measure_at + 1.5
            layout = current
            current_row = None
            if not measure_at:
                detail_origin(home, window)
        if measure_at and time.monotonic() >= measure_at:
            if not measured:
                try:
                    measured = arrange(home, window, layout[0])
                except (RuntimeError, ValueError):
                    measured = None
            if measured:
                pages, sizes = measured
                # Prepare all pages once, independently of the artwork cache.
                # The first click must not wait for a fanart download or blur.
                key = (HOME, None, sizes, 0, clock_width, profile_width, frames.finishes)
                neutral = frames.get(key, render, None, profile_width, sizes, 0, clock_width)
                if neutral or key in frames.ready or time.monotonic() > measure_deadline:
                    if sizes != widths:
                        for prop in SURFACES.values():
                            home.clearProperty(prop)
                    widths = sizes
                    if neutral:
                        frames.pin("Abyss.NavGlass", neutral)
                        home.setProperty("Abyss.NavGlass", str(neutral))
                    else:
                        home.clearProperty("Abyss.NavGlass")
                    publish_tabs(home, layout[0], pages, widths)
                    detail_origin(home, window)
                    measure_at = 0
            if measure_at and time.monotonic() > measure_deadline:
                # A partially loaded library may not have a visible header.
                # Never block the shelf worker or leave the tabs transparent.
                widths = (830,)
                previous = None
                measure_at = 0
                for prop in SURFACES.values():
                    home.clearProperty(prop)
                home.clearProperty("Abyss.NavGlass")
                home.setProperty("Abyss.NavReady", "native")
            elif measure_at and not measured:
                measure_at = time.monotonic() + .075
        if measure_at:
            continue
        if window in (GUIDE, FAVOURITES, ADDONS, FAVOURITE_TAB, *BROWSERS):
            video = current_row = None
            offset = 0
        elif gallery:
            offset = 0
            current_row = None
            if video is None:
                video = library()
            focused = xbmc.getInfoLabel("System.CurrentControlID")
            video.update(focused)
            if window == SHOWS and xbmc.getCondVisibility("String.IsEqual(Window.Property(Abyss.Rows),1)"):
                publish(home, "Table", xbmc.getInfoLabel("Container(51).ListItem.Plot"))
            elif focused == "50":
                view = "Table" if xbmc.getInfoLabel("Container.Content") in ("movies", "tvshows") else "Video"
                publish(home, view, xbmc.getInfoLabel("ListItem.Plot"))
        else:
            video = None
            row = home.getProperty("Abyss.Row")
            # Switch between two independent rails with the same control id.
            # Kodi can restore focus without firing onfocus on a cached list.
            focus = xbmc.getInfoLabel("System.CurrentControlId")
            moved = focus != row and focus.isdigit() and 5100 <= int(focus) < 5140
            extra = (int(focus) + 400,) if moved else ()
            active = focus if moved else row
            fields = ("Container(510).Position", f"Container({active}).Position") if active.isdigit() else ()
            first, url, plot, *selection = control_labels(5190, 5192, 5193, *extra, *fields)
            if moved:
                position = selection[0]
                if position.isdecimal():
                    home.setProperty("Abyss.Slot",position)
                    home.setProperty("Abyss.Row",focus)
                    row = focus
            # DialogVideoInfo has its own control namespace. Publish the
            # actual depth, including hidden/empty providers before row one.
            depth = SCROLL_ZOOM if first and home.getProperty("Abyss.ScrollLayout") == "true" else 0
            if depth != offset or current_row != row:
                current_row = row
                offset = depth
                if offset:
                    home.setProperty("Abyss.Expanded", "1")
                else:
                    home.clearProperty("Abyss.Expanded")
            if fields:
                vertical, slot = selection[-2:]
                upper = "1" if offset and vertical == "0" else ""
                if home.getProperty("Abyss.Upper") != upper:
                    home.setProperty("Abyss.Upper", upper)
                if slot.isdecimal() and int(slot) > 0 and home.getProperty("Abyss.HomeSlot") != slot:
                    home.setProperty("Abyss.HomeSlot", slot)
            publish(home, "Home", plot)
            monitor.genres.update(first_genre, window)
        # Never use the selected item's fanart as a substitute for the
        # library background, even while the home window is fading out.
        prop = SURFACES[window]
        # A palette change updates the background without resizing the tabs.
        page = window_backdrop(window) if gallery else None
        if gallery:
            url = ""
        now = time.monotonic()
        if previous != (window, page or url, widths, offset, clock_width, profile_width, frames.finishes):
            previous = (window, page or url, widths, offset, clock_width, profile_width, frames.finishes)
            picture, drawer = page, None
            home.clearProperty("Abyss.DrawerArt")
            warm = [SHOWS, VIDEOS] if window == HOME else []
            retry = now
            busy_until = now + .45
            deadline = now + 1.4
        if now < retry:
            # Prime the two library ribbons only after the Home art is
            # ready. The first tab switch must not wait for a blur job.
            if warm and retry == float("inf") and not frames.pending:
                dest = warm[-1]
                page = window_backdrop(dest)
                key = (dest, page, widths, 0, clock_width, profile_width, frames.finishes)
                output = frames.get(key, render, page, profile_width, widths, 0, clock_width)
                if output:
                    frames.pin(SURFACES[dest], output)
                    home.setProperty(SURFACES[dest], str(output))
                if key in frames.ready:
                    warm.pop()
            continue
        if url and not picture and now < deadline:
            picture = cached(url)
            if not picture or not picture.is_file():
                picture = None
                retry = now + (.06 if now < busy_until else .22)
                continue
        frame = previous if picture else (window, None, widths, 0, clock_width, profile_width, frames.finishes)
        output = frames.get(frame, render, picture, profile_width, widths, offset, clock_width)
        if output and (gallery or control_labels(5192)[0] == url):
            frames.pin(prop, output)
            home.setProperty(prop, str(output))
            retry = float("inf")
        elif frame in frames.ready:
            # Keep the last complete surface if the new artwork is unreadable.
            retry = float("inf")


def run(library, first_genre, tab_order):
    from genres import Shelves
    from inset import Probe

    class Watch(xbmc.Monitor):
        def onNotification(self, sender, method, data):
            if method in ("Player.OnAVStart", "Player.OnStop"):
                self.measure_inset = True
            if method in ("Favourites.OnUpdated", "VideoLibrary.OnScanFinished", "VideoLibrary.OnCleanFinished",
                          "VideoLibrary.OnUpdate", "VideoLibrary.OnRemove"):
                self.genres.invalidate(time.monotonic() + 1)

    home = xbmcgui.Window(10000)
    if home.getProperty("Abyss.Worker"):
        # Kodi can reload the XML (locale or tab order) without stopping the worker.
        home.setProperty("Abyss.Reflow", "1")
        return
    monitor = Watch()
    monitor.measure_inset = True
    monitor.inset = Probe()
    monitor.genres = Shelves(home)
    home.setProperty("Abyss.Worker", "1")
    try:
        # Keep Kodi API calls on the script thread. Only cached files reach workers.
        limit = capacity()
        with tempfile.TemporaryDirectory(dir=xbmcvfs.translatePath("special://temp/")) as folder:
            with ThreadPoolExecutor(max_workers=limit, thread_name_prefix="Abyss") as pool:
                follow(home, library, monitor, Frames(folder, pool, limit), first_genre, tab_order)
    except (OSError, ImportError, ValueError) as error:
        xbmc.log("CB1 Abyss glass unavailable: " + type(error).__name__, xbmc.LOGWARNING)
    finally:
        for prop in SURFACES.values():
            home.clearProperty(prop)
        home.clearProperty("Abyss.NavGlass")
        home.setProperty("Abyss.NavReady", "native")
        home.clearProperty("Abyss.DetailGlass")
        home.clearProperty("Abyss.DrawerArt")
        home.clearProperty("Abyss.Worker")
