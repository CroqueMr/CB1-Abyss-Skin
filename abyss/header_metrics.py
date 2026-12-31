# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared 1080p coordinates for the skin XML and its cached glass textures."""

# Expanded shelves move the image towards the upper right. Its bottom
# left stays pinned, so neither the screen nor the glass samples a gap.
SCROLL_ZOOM = 105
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


def home_glass_parts(clock_width):
    # Split between surfaces, after compositing their overlapping shadows.
    split = CLOCK_RIGHT - clock_width - PROFILE_GAP // 2
    return {"menu": (31, 99), "search": (99, 167),
            "profile": (CLOCK_RIGHT - CLOCK_12H - PROFILE_GAP - PROFILE_MAX - 15, split),
            "clock": (split, CLOCK_RIGHT + 15)}

VIDEO_TOOLS = {
    # control: (left, top, width)
    8370: (84, 137, 48),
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
SERIES_TOOLS = {5000: (640, 451, 198), 5001: (850, 451, 48), 5002: (910, 451, 48)}
FILM_TOOLS = {5200:(453,558,192),5201:(657,558,200),5251:(869,558,48),5252:(929,558,48)}
