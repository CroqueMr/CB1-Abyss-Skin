# SPDX-License-Identifier: GPL-2.0-or-later
"""Build different artwork layouts from the same native fixed list."""

from xml.etree import ElementTree as ET
from abyss.views import slots, POSTERS, EXTRA, WINDOWS, FORMATS, WEEKS, setting, default_art
from layout import group, tag
from abyss.views import mixed_height, tile_width

TILE_TOP = 20
FOCUS_INSET = 7


def rail_mode(page):
    key = setting(page, "View")
    return f"[String.IsEqual(Skin.String({key}),Carousel) | String.IsEqual(Skin.String({key}),Scroller)]"


def scroller(page):
    return (
        "Skin.HasSetting(Abyss.Scroller)"
        if page == "Home"
        else f"String.IsEqual(Skin.String({setting(page, 'View')}),Scroller)"
    )


def art_test(page, n, row=None):
    if page == "Home" and row:
        key = f"Skin.String(Abyss.Rail{row})"
        return f"[String.IsEqual({key},{n}) | [String.IsEmpty({key}) + {art_test(page,n)}]]"
    key = setting(page, "Artwork")
    test = lambda v: f"String.IsEqual(Skin.String({key}),{v})"
    if str(n) != default_art(page):
        return test(n)
    return "[" + " + ".join("!" + test(v) for v in FORMATS if v != n) + "]"


def portrait_view(page):
    return "[" + " | ".join(viewport(page,n) for n in POSTERS) + "]"


def current_art(page, n):
    if page != "Home":
        return art_test(page, n)
    columns = "Window(Home).Property(Abyss.Columns)"
    return (f"[String.IsEqual({columns},{n}) | "
            f"[String.IsEmpty({columns}) + {art_test(page,n)}]]")


def viewport(page, n):
    if page != "Home":
        return art_test(page,n)
    # A mixed grouplist has one native index per provider. Give every slot
    # the tallest requested stride so even a short row can scroll on its own.
    value = "Skin.String(Abyss.Stride)"
    return f"[String.IsEqual({value},{n}) | [String.IsEmpty({value}) + {art_test(page,n)}]]"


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
    # providers and their focus IDs are shared across all presets.
    out = ""
    for n, (w, h, step) in FORMATS.items():
        name = f"{page}{n}{mode}"
        defs[name] = entries(n, w, h, step)
        out += f'<include condition="{viewport(page, n)}">Abyss{name}</include>'
    return out


def mixed_test(row, shape):
    # The same expression selects both the painted control and the native step.
    key = f"Skin.String(Abyss.Mix{row})"
    video = {t: f"[String.IsEqual(ListItem.DBType,{db}) | String.IsEqual(ListItem.Property(kind),{t})]"
             for t, db in (("movie","movie"), ("show","tvshow"), ("episode","episode"))}
    episode = "String.IsEqual(ListItem.Property(episode),1)"
    video["episode"] = f"[{video['episode']} | {episode}]"
    video["show"] = f"[{video['show']} + !{episode}]"
    tests = dict(video, other="![" + " | ".join(video.values()) + "]")
    if shape == "square":
        return f"[{tests['other']} + String.Contains({key},q)]"
    portrait = "[" + " | ".join(f"[{cond} + String.Contains({key},{kind[0]})]"
                                for kind, cond in tests.items()) + "]"
    return portrait if shape == "poster" else f"![{portrait} | {mixed_test(row,'square')}]"


def steps(row, n):
    h = FORMATS[n][1]
    result = f'<variable name="AbyssStep{row}{n}">'
    loose = f"String.Contains(Skin.String(Abyss.Mix{row}),u)"
    for shape in ("square", "card"):
        width = tile_width(mixed_height(h, shape, True), shape)
        result += f'<value condition="{loose} + {mixed_test(row,shape)}">{width+16}</value>'
    for shape in ("poster", "square"):
        result += f'<value condition="{mixed_test(row,shape)}">{tile_width(h,shape)+16}</value>'
    return result + f'<value>{tile_width(h,"card")+16}</value></variable>'


def mixed_layout(n, tile, free=False):
    h = FORMATS[n][1]
    # The smallest slot bounds the cache. Kodi uses the measured advances
    # when positioning, scrolling, hit testing and stopping at the tail.
    step = tile_width(h,"poster") + 16
    # Mixed rows draw the ring inside Kodi's fixed-list clip. Extend the
    # clip upwards and offset both layouts equally to keep the tile baseline.
    extent = h + 53 + FOCUS_INSET
    out = (tag("left",107-step) + tag("top", TILE_TOP - FOCUS_INSET) + tag("width",1726+2*step) +
           tag("height",extent) + tag("endmovement",16) +
           tag("itemwidth",f"$VAR[AbyssStep$PARAM[shape]{n}]"))
    for role in ("itemlayout", "focusedlayout"):
        cells = ""
        for shape in ("poster","card","square"):
            actual = mixed_height(h, shape, free)
            width = tile_width(actual, shape)
            body = tile(role=="focusedlayout", "$PARAM[rail]", n, True, shape, actual)
            cells += group(body, mixed_test("$PARAM[shape]",shape), y=FOCUS_INSET + h - actual, w=width,h=actual+53)
        out += f'<{role} width="{step}" height="{extent}">{cells}</{role}>'
    return out


def list_layout(defs, page, cid, body, edges, favourites=False, row=None):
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
                        tag("top", TILE_TOP),
                        tag("width", 1920 + 2 * (step - 107)),
                        tag("height", h + 53),
                        tag("endmovement", slots(n) - 1),
                    )
                )
                + f'<include content="Abyss{kind}Artwork{n}"><param name="rail" value="$PARAM[rail]"/></include>'
            )
        when = art_test(page,n,row)
        if row:
            normal = f"String.IsEmpty(Skin.String(Abyss.Mix{row}))"
            loose = f"String.Contains(Skin.String(Abyss.Mix{row}),u)"
            for variant, test in (("Mixed", "!"+loose), ("Free", loose)):
                out += (f'<include condition="{when} + !{normal} + {test}" content="Abyss{variant}{n}">'
                        f'<param name="shape" value="{row}"/><param name="rail" value="{cid}"/></include>')
            when += " + " + normal
        if row and row.startswith("Genre"):
            user = f"String.IsEqual(Skin.String(Abyss.User{row}),1)"
            out += f'<include condition="{when} + {user}" content="Abyss{prefix}"><param name="rail" value="{cid}"/></include>'
            prefix = "List" + str(n)
            when += " + !" + user
        out += f'<include condition="{when}" content="Abyss{prefix}"><param name="rail" value="{cid}"/></include>'
    defs["PageScroll"] = "<pagescroll>true</pagescroll>"
    out += '<include condition="Skin.HasSetting(Abyss.PageScroll)">AbyssPageScroll</include>'
    if row:
        out += tag("hidewatched", f"$INFO[Skin.String(Abyss.Seen{row})]")
        out += tag("excludepaths", f"$INFO[Skin.String(Abyss.Skip{row})]")
    return f'<control type="fixedlist" id="{cid}">{out}{body}</control>' + "".join(
        group(edges(cid, n), art_test(page, n, row) + (" + " + normal if row else "")) for n in FORMATS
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
