# SPDX-License-Identifier: GPL-2.0-only
"""Backdrop-filter for the header. Only read art already cached by Kodi."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import os
from pathlib import Path
import tempfile
import time

import xbmc
import xbmcgui
import xbmcvfs

from excerpt import episode_cast, publish

HOME, VIDEOS, NO_DIALOG, VIDEO_INFO, DRAWER = 10000, 10025, 9999, 12003, 11120
SHOWS = 11126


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
    request = {"jsonrpc": "2.0", "id": 1, "method": "Textures.GetTextures",
               "params": {"properties": ["cachedurl"],
                          "filter": {"field": "url", "operator": "is", "value": url}}}
    textures = json.loads(xbmc.executeJSONRPC(json.dumps(request))).get("result", {}).get("textures")
    if textures and textures[0].get("cachedurl"):
        return Path(xbmcvfs.translatePath("special://thumbnails/")) / textures[0]["cachedurl"]
    return None


@lru_cache(maxsize=2)
def glass_mask(width, height):
    from PIL import Image, ImageDraw
    mask = Image.new("L", (width*4, height*4))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width-1, mask.height-1), height*2, fill=255)
    return mask.resize((width, height), Image.Resampling.LANCZOS)


@lru_cache(maxsize=2)
def shade(header):
    from PIL import Image
    with Image.open(Path(__file__).parent / "media" / "abyss" / "hero-shade.png") as layer:
        if header:
            return layer.crop((0, 0, 1920, 125))
        return layer.resize((480, 270))


def render(picture, gallery, path):
    from PIL import Image, ImageFilter

    # Composite only the top strip. Match the left-aligned Kodi scale crop.
    strip = Image.new("RGB", (1920, 125), "#0b0e0e")
    with Image.open(picture) as src:
        w, h = src.size
        unit = min(w / 1920, h / 1080)
        y = (h - unit*1080)/2
        crop = src.crop((0, round(y), round(unit*1920), round(y+unit*125)))
        crop = crop.convert("RGB").resize(strip.size, Image.Resampling.BILINEAR)
    if gallery:
        # Match the library rather than borrowing the settings background.
        strip = Image.blend(Image.new("RGB", strip.size, "#0f1119"), crop, 9 / 255)
    else:
        strip.paste(crop, (294, 0))
        top = shade(header=True)
        strip.paste(top, mask=top)
    canvas = Image.new("RGBA", strip.size)
    for x, y, width, height, radius, s in ((546, 20, 829, 53, 16, 1.65),
                                          (46, 23, 47, 47, 13, 1.32),
                                          (104, 23, 47, 47, 13, 1.32)):
        # CSS saturate() uses the luminance coefficients of the filter matrix.
        matrix = tuple((1-s)*v + (s if i == j else 0)
                       for i in range(3) for j, v in enumerate((.213, .715, .072, 0)))
        start = max(0, x-3*radius)
        area = strip.crop((start, 0, x+width+3*radius, 125))
        area = area.filter(ImageFilter.GaussianBlur(radius)).convert("RGB", matrix)
        area = area.crop((x-start, y, x-start+width, y+height))
        canvas.paste(area, (x, y), glass_mask(width, height))
    canvas.save(path, compress_level=1)


def drawer_art(picture, tiles, output):
    """Build the defocused backdrop from local artwork only, never from a screenshot."""
    from PIL import Image, ImageFilter, ImageOps

    art = Path(__file__).parent / "media" / "abyss"
    size = (480, 270)
    canvas = Image.new("RGB", size, "#0b0e0e")
    with Image.open(picture) as src:
        canvas.paste(ImageOps.fit(src.convert("RGB"), size, centering=(0, .5)), (74, 0))
    part = shade(header=False)
    canvas.paste(part, mask=part)
    for i, path in enumerate(tiles):
        if not path or not path.is_file():
            continue
        with Image.open(path) as src:
            canvas.paste(ImageOps.fit(src.convert("RGB"), (82, 46)), (27+86*i, 198))
    with Image.open(art / "ribbon.png") as header:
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

    def poll(self):
        for key in list(self.pending):
            job, output = self.pending[key]
            if not job.done():
                continue
            del self.pending[key]
            try:
                job.result()
            except (OSError, ValueError, ImportError) as error:
                xbmc.log("CB1 Skins artwork unavailable: " + type(error).__name__, xbmc.LOGWARNING)
                output.unlink(missing_ok=True)
                output = None
            self.ready[key] = output
            if len(self.ready) > 12:
                _, expired = self.ready.popitem(last=False)
                if expired:
                    expired.unlink(missing_ok=True)

    def get(self, key, build, *args):
        if key in self.ready:
            self.ready.move_to_end(key)
            return self.ready[key]
        if key not in self.pending and len(self.pending) < self.limit:
            self.serial += 1
            path = self.folder / f"{self.serial}.png"
            self.pending[key] = (self.pool.submit(build, *args, path), path)
        return None


def follow(home, library, monitor, frames, first_genre):
    previous = picture = video = drawer = None
    retry = 0
    busy_until = 0
    while not monitor.waitForAbort(.018 if frames.pending or time.monotonic() < busy_until else .060):
        frames.poll()
        # getCondVisibility enters Kodi's frame-move guard. Polling it can
        # extend the external-call window on every frame during navigation.
        window = xbmcgui.getCurrentWindowId()
        if window not in (HOME, VIDEOS, SHOWS):
            break
        gallery = window in (VIDEOS, SHOWS)
        dialog = xbmcgui.getCurrentWindowDialogId()
        if dialog != NO_DIALOG:
            if dialog == VIDEO_INFO:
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
        if gallery:
            if video is None:
                video = library()
            focused = xbmc.getInfoLabel("System.CurrentControlID")
            video.update(focused)
            if focused == "50":
                view = "Table" if xbmc.getInfoLabel("Container.Content") in ("movies", "tvshows") else "Video"
                publish(home, view, xbmc.getInfoLabel("ListItem.Plot"))
        else:
            video = None
            row = home.getProperty("Abyss.Row")
            slot = xbmc.getInfoLabel(f"Container({row}).Position") if row.isdigit() else ""
            if slot in ("1", "2", "3", "4", "5") and home.getProperty("Abyss.HomeSlot") != slot:
                home.setProperty("Abyss.HomeSlot", slot)
            publish(home, "Home", xbmc.getInfoLabel("Control.GetLabel(5193)"))
            if home.getProperty("Abyss.RefreshGenres"):
                home.clearProperty("Abyss.RefreshGenres")
                monitor.genres.refresh = 0
            monitor.genres.update(first_genre)
        key = "ListItem.Art(fanart)" if gallery else "Control.GetLabel(5192)"
        url = xbmc.getInfoLabel(key)
        now = time.monotonic()
        if previous != (gallery, url):
            previous = (gallery, url)
            picture = drawer = None
            home.clearProperty("Abyss.DrawerArt")
            if not url:
                home.clearProperty("Abyss.Glass")
            retry = now
            busy_until = now + .45
            deadline = now + 1.4
        if not url or now < retry:
            continue
        if not picture:
            picture = cached(url)
            if not picture or not picture.is_file():
                picture = None
                if now > deadline:
                    home.clearProperty("Abyss.Glass")
                    retry = float("inf")
                else:
                    retry = now + (.06 if now < busy_until else .22)
                continue
        output = frames.get(previous, render, picture, gallery)
        if output and xbmc.getInfoLabel(key) == url:
            home.setProperty("Abyss.Glass", str(output))
            retry = float("inf")
        elif previous in frames.ready:
            home.clearProperty("Abyss.Glass")
            retry = float("inf")


def run(library, first_genre):
    from genres import Shelves

    class Watch(xbmc.Monitor):
        def onNotification(self, sender, method, data):
            if method in ("VideoLibrary.OnScanFinished", "VideoLibrary.OnCleanFinished",
                          "VideoLibrary.OnUpdate", "VideoLibrary.OnRemove"):
                self.genres.refresh = time.monotonic() + 1

    home = xbmcgui.Window(10000)
    if home.getProperty("Abyss.Worker"):
        return
    monitor = Watch()
    monitor.genres = Shelves(home)
    home.setProperty("Abyss.Worker", "1")
    try:
        # Keep Kodi API calls on the script thread. Only cached files reach workers.
        limit = capacity()
        with tempfile.TemporaryDirectory(dir=xbmcvfs.translatePath("special://temp/")) as folder:
            with ThreadPoolExecutor(max_workers=limit, thread_name_prefix="Abyss") as pool:
                follow(home, library, monitor, Frames(folder, pool, limit), first_genre)
    except (OSError, ImportError, ValueError) as error:
        xbmc.log("CB1 Skins glass unavailable: " + type(error).__name__, xbmc.LOGWARNING)
    finally:
        home.clearProperty("Abyss.Glass")
        home.clearProperty("Abyss.DrawerArt")
        home.clearProperty("Abyss.Worker")
