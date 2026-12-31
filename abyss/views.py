# SPDX-License-Identifier: GPL-2.0-or-later
"""One description for the layout editor, home and independent library rails."""

PAGES = ("Home", "Movies", "Shows", "Favourites", "Sets")
WINDOWS = {"Movies": 1141, "Shows": 1142, "Favourites": 1143, "Sets": 1144}
MODES = ("Grid", "List", "Carousel", "Scroller")
ART = ("5", "6", "7")
WEEKS = (1, 2, 4, 8, 12, 16, 26, 52, 0)
FORMATS = {5: (329, 185, 345), 6: (271, 152, 287), 7: (229, 343, 245)}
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
    return get(31822) if not age else str(age) + " " + get(31820 if age == 1 else 31821)


def base_mode(page):
    return "Carousel" if page == "Home" else "Grid"


def columns(value):
    return int(value) if value in ART else 6
