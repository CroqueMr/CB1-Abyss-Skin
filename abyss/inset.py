# SPDX-License-Identifier: GPL-2.0-or-later
"""Measure a small windowed picture once. Never modify playback view mode."""
import math
from time import monotonic

TARGET = 78 / 44
WIDTH, HEIGHT = 160, 90


def bars(pixels, width=WIDTH, height=HEIGHT):
    """Count matching dark margins, rejecting fades, empty images and dark scenery."""
    if len(pixels) != width * height * 4:
        return None
    cols, rows = [0] * width, [0] * height
    bright = 0
    for y in range(height):
        for x in range(width):
            p = (y * width + x) * 4
            high = max(pixels[p], pixels[p+1], pixels[p+2])
            if high > 23:
                rows[y] += 1
                cols[x] += 1
                bright += high > 42
    if bright < width * height // 12:
        return None

    def margin(values, threshold):
        first = next((i for i, n in enumerate(values) if n >= threshold), 0)
        last = next((i for i, n in enumerate(reversed(values)) if n >= threshold), 0)
        if min(first, last) < 2 or abs(first - last) > 2 or max(first, last) * 3 > len(values):
            return 0
        return (first + last) / len(values)
    return margin(cols, height // 15), margin(rows, width // 15)


def scale(aspect, margins=(0, 0)):
    if not math.isfinite(aspect) or not 0.3 < aspect < 6:
        aspect = TARGET
    x, y = margins
    # The render capture is the source surface, before Kodi fits it to the inset.
    factor = max(max(1, TARGET / aspect) / (1 - x), max(1, aspect / TARGET) / (1 - y))
    if factor <= 1.014:
        return 100
    # Include the partially covered edge texel at each end of a sampled matte.
    if y:
        factor = max(factor, max(1, aspect / TARGET) / (1 - y - 1 / HEIGHT))
    if x:
        factor = max(factor, max(1, TARGET / aspect) / (1 - x - 1 / WIDTH))
    # A small overscan on the inset only. Leave an unmasked 16:9 frame
    # alone and avoid a one-pixel seam after output scaling.
    return min(400, math.ceil(factor * 102.5))


class Probe:
    """Bound retries on black leaders and drop the capture handle immediately."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.attempts = 0
        self.due = 0
        self.full_frames = 0

    def update(self, kodi, home):
        if self.attempts >= 3 or monotonic() < self.due:
            return
        if not kodi.getCondVisibility("Player.HasVideo + !Player.IsRemote + !VideoPlayer.Content(LiveTV)"):
            home.clearProperty("Abyss.Inset")
            self.attempts = 3
            return
        if kodi.getCondVisibility("Skin.HasSetting(Abyss.PauseOnExit)") or kodi.getInfoLabel(
                "Skin.String(Abyss.Thumbnail)") in ("poster", "none"):
            self.attempts = 3
            return
        self.attempts += 1
        self.due = monotonic() + .38
        aspect, margins = TARGET, None
        try:
            capture = kodi.RenderCapture()
            aspect = capture.getAspectRatio()
            if not math.isfinite(aspect) or not 0.3 < aspect < 6:
                return
            if abs(aspect - TARGET) < .04:
                capture.capture(WIDTH, HEIGHT)
                pixels = capture.getImage(90)
                del capture
                margins = bars(pixels)
            else:
                margins = (0, 0)
        except (RuntimeError, ValueError, TypeError, AttributeError):
            # Some video planes cannot be captured. Geometry still works.
            pass
        # A capture during the full-screen handoff may show an incomplete
        # first surface. Confirm a borderless 16:9 result before going idle.
        if margins == (0, 0):
            self.full_frames += 1
        if margins is not None and (any(margins) or abs(aspect - TARGET) >= .04 or self.full_frames >= 2):
            self.attempts = 3
        if margins is not None or self.attempts >= 3:
            home.setProperty("Abyss.Inset", str(scale(aspect, margins or (0, 0))))
