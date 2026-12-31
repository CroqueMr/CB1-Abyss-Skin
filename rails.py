# SPDX-License-Identifier: GPL-2.0-or-later
"""Build different artwork layouts from the same native fixed list."""

from xml.etree import ElementTree as ET
from abyss.views import EXTRA, WINDOWS, FORMATS, WEEKS, setting
from layout import group, tag


def rail_mode(page):
    key = setting(page, "View")
    return f"[String.IsEqual(Skin.String({key}),Carousel) | String.IsEqual(Skin.String({key}),Scroller)]"


def scroller(page):
    return (
        "Skin.HasSetting(Abyss.Scroller)"
        if page == "Home"
        else f"String.IsEqual(Skin.String({setting(page, 'View')}),Scroller)"
    )


def art_test(page, n):
    key = setting(page, "Artwork")

    def test(value):
        return f"String.IsEqual(Skin.String({key}),{value})"

    return test(n) if n != 6 else f"!{test(5)} + !{test(7)}"


def providers(page):
    movies = "videodb://movies/titles/"
    series = "videodb://tvshows/titles/"
    paths = dict(
        Resume="$VAR[AbyssResumeSeries]" if page == "Shows" else "$VAR[AbyssResumeFilms]",
        Episodes="$VAR[AbyssShowsEpisodesURL]",
        Shows="special://skin/playlists/abyss_recent_shows.xsp",
        Movies="special://skin/playlists/abyss_collected.xsp" if page == "Sets" else movies,
        All={"Sets": "videodb://movies/sets/", "Shows": series}.get(page, movies),
    )
    for k, title in EXTRA[page]:
        if page == "Favourites":
            yield (k, title, "$VAR[AbyssFavouriteRail" + k + "]", "favouritesbrowser")
        else:
            yield (k, title, paths[k], "videos")


def history(playlists):
    # Kodi evaluates these rules at query time in the active profile.
    # An empty setting is the 12-week default; zero explicitly removes the limit.
    out = ""
    for kind, filename in (("Films", "inprogress_movies"), ("Series", "abyss_resume_episodes")):
        name = f"AbyssResume{kind}"
        out += f'<variable name="{name}">'
        page = "Shows" if kind == "Series" else "Movies"
        out += (f'<value condition="Skin.HasSetting(Abyss.{page}RowResume) | '
                f'String.IsEqual(Window(Home).Property(Abyss.{page}ResumeReload),detach)"></value>')
        for weeks in WEEKS:
            path = filename
            if weeks:
                path += f"_{weeks}w"
                doc = ET.parse(playlists / (filename + ".xsp"))
                rule = ET.Element("rule", field="lastplayed", operator="inthelast")
                ET.SubElement(rule, "value").text = f"{7 * weeks} days"
                doc.getroot().insert(3, rule)
                doc.write(playlists / (path + ".xsp"), encoding="utf-8")
            out += f'<value condition="String.IsEqual(Skin.String(Abyss.Weeks),{weeks})">special://skin/playlists/{path}.xsp</value>'
        out += f"<value>special://skin/playlists/{filename}_12w.xsp</value></variable>"
    # Kodi omits rules with an empty value. A single LIKE wildcard matches
    # any non-empty collection name, excluding movies with no set.
    (playlists / "abyss_collected.xsp").write_text(
        '<smartplaylist type="movies"><name>Collections</name><match>all</match>'
        '<rule field="set" operator="contains"><value>_</value></rule>'
        '<order direction="ascending">sorttitle</order></smartplaylist>',
        encoding="utf-8",
    )
    return out


def layouts(defs, n, tile, favourites=False):
    w, h, step = FORMATS[n]
    out = ""
    for role in ("itemlayout", "focusedlayout"):
        body = tile(role == "focusedlayout", "$PARAM[rail]", n, favourites)
        out += f'<{role} width="{step}" height="{h + 53}">{body}</{role}>'
    defs[("Favourite" if favourites else "") + "Artwork" + str(n)] = out


def geometry(defs, page, entries, mode):
    # Only the selected geometry is expanded by Kodi. All the film/episode
    # providers and their focus IDs are shared across the three formats.
    out = ""
    for n, (w, h, step) in FORMATS.items():
        name = f"{page}{n}{mode}"
        defs[name] = entries(n, w, h, step)
        out += f'<include condition="{art_test(page, n)}">Abyss{name}</include>'
    return out


def list_layout(defs, page, cid, body, edges, favourites=False):
    # Define a template per page instead of duplicating every provider three times.
    out = ""
    kind = "Favourite" if favourites else ""
    for n, (w, h, step) in FORMATS.items():
        prefix = kind + "List" + str(n)
        if prefix not in defs:
            defs[prefix] = (
                "".join(
                    (
                        tag("left", 107 - step),
                        tag("top", 20),
                        tag("width", 1920 + 2 * (step - 107)),
                        tag("height", h + 53),
                        tag("endmovement", n - 1),
                    )
                )
                + f'<include content="Abyss{kind}Artwork{n}"><param name="rail" value="$PARAM[rail]"/></include>'
            )
        out += f'<include condition="{art_test(page, n)}" content="Abyss{prefix}"><param name="rail" value="{cid}"/></include>'
    return f'<control type="fixedlist" id="{cid}">{out}{body}</control>' + "".join(
        group(edges(cid, n), art_test(page, n)) for n in FORMATS
    )


def shortcuts(page, normal):
    if page not in WINDOWS:
        return normal
    test = rail_mode(page)
    return f'<onclick condition="{test}">ActivateWindow({WINDOWS[page]})</onclick>' + normal.replace(
        "<onclick>", '<onclick condition="true">'
    ).replace('<onclick condition="', f'<onclick condition="!{test} + ')


def startup():
    out = ""
    for p, target in (
        ("Movies", "Videos,videodb://movies/titles/,return"),
        ("Shows", "1126"),
        ("Favourites", "1129"),
    ):
        active = f"String.IsEqual(Skin.String(Abyss.Start),{p})"
        # Selecting the visible Home tab bypasses the startup redirect once.
        guard = active + " + !String.IsEqual(Window(Home).Property(Abyss.ExplicitHome),1)"
        guard += " + !String.IsEqual(Window(Home).Property(CB1.FirstRun),1)"
        for cond, action in (("", WINDOWS[p]), ("!", target)):
            out += f'<onload condition="{guard} + {cond}{rail_mode(p)}">ActivateWindow({action})</onload>'
    return out + "<onload>ClearProperty(Abyss.ExplicitHome,home)</onload>"
