# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared 1080p coordinates for the skin XML and its cached glass textures."""

# Expanded shelves move the image towards the upper right. Its bottom
# left stays pinned, so neither the screen nor the glass samples a gap.
SCROLL_ZOOM = 105
FLAT_ALPHA = {"none": "FF", "low": "CC", "high": "7A"}


def flat_tint(color, level):
    return FLAT_ALPHA.get(level, FLAT_ALPHA["low"]) + color[2:]


DOCK_ENTRY_MS = 406
DOCK_SHIFT = 112
DOCK_WIDTH = 256
DOCK_END_INSET = 19
DOCK_GAP = 16
DOCK_STEP = 8
FOLDER_HEADERS = (9300, 9340, 9380, 9420, 9460)
CLOCK_RIGHT = 1874
CLOCK_12H = 138
CLOCK_24H = 96
# A custom 12-hour format can omit the meridiem too.
HAS_MERIDIEM = "!String.IsEmpty(System.Time(xx)) + String.Contains(System.Time,System.Time(xx))"
CLOCK_FORMATS = ((CLOCK_12H, HAS_MERIDIEM), (CLOCK_24H, f"![{HAS_MERIDIEM}]"))
PROFILE_GAP = 12
PROFILE_MIN = 98
PROFILE_MAX = 332
PROFILE_PADDING = 80  # Inset, name-to-icon gap, icon and trailing inset
# Kodi's RGB modulation uses 8-bit channels. Sample the identical value
# under the glass, without dimming labels, posters or the glass reflection.
LUEUR_GAIN = round(255 * .69)


def dock_button_lefts(width, height, diameter):
    """Keep the live pill and the animated settings preview in proportion."""
    offset = round(43 * height / 58)
    left = (width - diameter) // 2
    return left - offset, left + offset


def dock_left(width, page):
    # Allow for the previous-page chevron. Skin animation coordinates are
    # constants, so round down to the next 8 px and never eat into the gap.
    x = (1921 - width)//2 + DOCK_SHIFT - DOCK_WIDTH - DOCK_GAP - (32 if page else 0)
    return x // DOCK_STEP * DOCK_STEP


def home_glass_parts(clock_width):
    # Split between surfaces, after compositing their overlapping shadows.
    split = CLOCK_RIGHT - clock_width - PROFILE_GAP // 2
    return {"menu": (31, 99), "search": (99, 167),
            "profile": (CLOCK_RIGHT - CLOCK_12H - PROFILE_GAP - PROFILE_MAX - 15, split),
            "clock": (split, CLOCK_RIGHT + 15)}

VIDEO_TOOLS = {
    # control: (left, top, width)
    8370: (84, 137, 48),
    8374: (1236, 137, 48),  # Music queue
    8375: (1294, 137, 48),  # Music search
    8373: (1352, 137, 170),
    8371: (1532, 137, 230),
    8372: (1772, 137, 48),
}
SHOW_TOOLS = {8370: (1562, 137, 200), 8372: (1772, 137, 48)}

# CSS backdrop-filter: blur(16px) saturate(165%). Kodi blends the last
# fifth with the live background, including transitions and subtle art.
FILTER_ALPHA = 204
SATURATION = 1.65
MATRIX = tuple((1-SATURATION)*v + (SATURATION if i == j else 0)
               for i in range(3) for j, v in enumerate((.213, .715, .072, 0)))

# The movie actions use the same height, backdrop sampling and highlight as Home.
SERIES_ACTIONS = {5300: (454, 566, 292), 5301: (760, 566, 48), 5302: (822, 566, 48)}
SERIES_TOOLS = {5000: (640, 451, 198), 5001: (850, 451, 48), 5002: (910, 451, 48)}
FILM_TOOLS = {5200:(453,558,192),5201:(657,558,200),5251:(869,558,48),5252:(929,558,48)}

# Kodi resolves resume asynchronously. Both locations must already have
# the correct glass when it hides the Start over button.
FILM_SHIFT = FILM_TOOLS[5251][0] - FILM_TOOLS[5201][0]
FILM_SHORT = {f"{i}.short": (x-FILM_SHIFT, y, w)
              for i, (x, y, w) in FILM_TOOLS.items() if i in (5251, 5252)}
FILM_FLOOR = 845
FILM_TINT = "43010711"
DETAIL_FALLBACK = "660F1821"
SHOW_ART = 2592, 1458
SHOW_FLOOR = 940
SHOW_SHADE = -32, -32, 1984, 1144
