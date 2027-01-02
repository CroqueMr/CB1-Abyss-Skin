# SPDX-License-Identifier: GPL-2.0-or-later
"""One description for the layout editor, home and independent library rails."""

def selected_folder(path, entries):
    # Preserve the selected tab in child folders. The longest path wins.
    match = ""
    length = 0
    for name, (_, root) in entries.items():
        key = root.rstrip("/\\") + "/"
        if len(key) > length and (path.rstrip("/\\") + "/").startswith(key):
            match, length = name, len(key)
    return match


# Keep page IDs stable across translations, focus targets and saved positions.
TRANSPARENCY = {"none": 31928, "low": 31929, "high": 31930}
ADVANCE = {"item": 31932, "page": 31933}


def mixed_height(height, shape, free):
    """Align the foot of the image across formats, even with separate heights."""
    if not free or shape == "poster":
        return height
    return round(height * (.82 if shape == "square" else .70))


CHAPTERS = (3, 0, 1, 2, 5, 4)  # Appearance, layout, tabs, rows, now playing, advanced
FOLDERS = tuple(f"Folder{i}" for i in range(1, 6))


def chapter_id(i):
    return 31871 if i == 5 else 31800 + i


def default_art(page):
    return "5" if page == "Home" else "6"

PAGES = ("Home", "Movies", "Shows", "Favourites", "Sets")
WINDOWS = {"Movies": 1141, "Shows": 1142, "Favourites": 1143, "Sets": 1144}
MODES = ("Grid", "List", "Carousel", "Scroller")
# "7" has always meant seven *posters*. Keep that preference readable
# and a separate, stable id for seven landscape cards.
SEVEN_CARDS = 17
POSTERS = (7, 8)
ART_LABELS = {"5":31811, "6":31812, str(SEVEN_CARDS):31924, "7":31813, "8":31925}
ART = tuple(ART_LABELS)
def slots(preset):
    return 7 if preset == SEVEN_CARDS else preset

WEEKS = (1, 2, 4, 8, 12, 16, 26, 52, 0)
FORMATS = {5: (329, 185, 345), 6: (271, 152, 287), SEVEN_CARDS: (232, 130, 246),
           7: (229, 343, 245), 8: (201, 301, 215)}
# The original Home keys remain readable by the wizard and older versions.
EXTRA = {
    "Movies": (("Resume", 31700), ("Movies", 31702), ("All", 31827)),
    "Shows": (("Resume", 31700), ("Episodes", 31701), ("Shows", 31717), ("All", 31828)),
    "Favourites": (
        ("All", 31829),
        ("movie", 342),
        ("show", 20343),
        ("addon", 24001),
        ("folder", 19076),
        ("other", 29921),
    ),
    "Sets": (("All", 31722), ("Movies", 31830)),
}


def setting(page, what):
    return "Abyss." + ("" if page == "Home" else page) + what


def pages_of(tabs, principal):
    first = next((r for r in tabs if r[0] == principal), tabs[0])
    first[2] = True
    return [first] + [r for r in tabs if r is not first]


def label_age(age, get):
    if not age or age == 1:
        return get(31822 if not age else 31820)
    # Russian and Polish distinguish 2, 4 and 52 from 12, 16, 26, etc.
    return get(31866 if age in (2, 4, 52) else 31821).format(age)


def base_mode(page):
    return "Carousel" if page == "Home" else "Grid"


def columns(value, page="Home"):
    return slots(int(value if value in ART else default_art(page)))


def pack(data):
    # Kodi builtins split arguments at commas and evaluate formatting syntax.
    # Only ever pass one URL-safe token to Skin.SetString.
    from base64 import urlsafe_b64encode
    import json
    if not data:
        return ""
    return urlsafe_b64encode(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()).decode()


def unpack(data):
    from base64 import urlsafe_b64decode
    import json
    try:
        values = json.loads(urlsafe_b64decode(data))
    except (ValueError, TypeError):
        return {}
    return values if isinstance(values, dict) else {}


def folders(data):
    return {k: v for k, v in unpack(data).items()
            if k in FOLDERS and isinstance(v, list) and len(v) == 2 and
            all(isinstance(s, str) and s.strip() for s in v)}



ROWS = (
    ("summit", "racing", "orbit", "detective", "sail", "city", "lighthouse", "moon"),
    ("balloon", "city", "flight", "lighthouse", "stage", "moon", "valley", "racing"),
    ("trees", "moon", "waves", "valley", "arch", "sail", "stage", "city"),
    ("lighthouse", "sail", "racing", "orbit", "city", "arch", "flight", "trees"),
    ("flight", "stage", "trees", "city", "arch", "detective", "balloon", "summit"),
)

# A mixed row has a common *height*. The native list measures the width of
# each slot, including its gutter. This also keeps the preview and TV in sync.
TYPE_NAMES = {"movie": 342, "show": 20343, "episode": 20360, "other": 31891}
SHAPES = {"inherit": 31892, "card": 31893, "poster": 31876, "square": 31894}
SIZES = {"6": 31895, "5": 31896, "7": 31897}
USER_ROW = "g:"  # ':' is escaped in a real genre key


def kinds(key):
    if key in ("*", "Favourites") or key.startswith(USER_ROW):
        return tuple(TYPE_NAMES)
    if key.startswith(("g", "Genre")):
        return ("movie", "show")
    return {"Resume": ("movie", "episode"), "Episodes": ("episode",),
            "Movies": ("movie",), "Shows": ("show",)}.get(key, ("other",))


def type_rules(value):
    out = {}
    for key, rules in unpack(value).items():
        if isinstance(rules, dict):
            row = {t: v for t, v in rules.items() if t in kinds(key)
                   and (v in ("poster", "card") or (v == "square" and t == "other"))}
            if row:
                out[key] = row
    return out


def row_style(data, key):
    """Return height preset and the compact poster/square mask for Kodi."""
    base = data["art"]["Home"]
    art = data["rowArt"].get(key, base)
    by_type = data.get("typeArt", {})
    defaults = by_type.get("*", {}) if key not in data["rowArt"] else {}
    row = by_type.get(key, {})
    portrait = int(art) in POSTERS
    fallback = "poster" if portrait else "card"
    shapes = {t: row.get(t, defaults.get(t, fallback)) for t in kinds(key)}
    # User shelves can gain other kinds as a feed grows. Keep the chosen
    # height even while the returned items happen to share the same shape.
    if not key.startswith(USER_ROW) and len(set(shapes.values())) == 1 and "square" not in shapes.values():
        if "poster" in shapes.values():
            return (art if portrait else "7"), ""
        return ("5" if portrait else art), ""
    mask = "".join(t[0] for t,v in shapes.items() if v == "poster")
    if shapes.get("other") == "square":
        mask += "q"
    # Mixed shelves use a height, never a fixed slot count.
    default_size = art if art in SIZES else "7" if portrait else "6"
    if key in data.get("freeRows", ()):
        mask += "u"
    return data.get("sizes", {}).get(key, default_size), mask or "-"


def shape_for(mask, kind):
    if kind == "other" and "q" in mask:
        return "square"
    return "poster" if kind[0] in mask else "card"


def tile_width(height, shape):
    return round(height * {"poster": 2/3, "card": 16/9, "square": 1}[shape])
