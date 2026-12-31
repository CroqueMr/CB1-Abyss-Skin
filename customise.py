# SPDX-License-Identifier: GPL-2.0-or-later
"""Native skin editor. The right pane uses the onboarding artwork."""

import json
from layout import WHITE, MUTED, btn, control, divider, glass, group, img, label, motion, nav, tag, window

TEXT = """Layout|Disposition
Customise tabs|Personnaliser les onglets
Customise rows|Personnaliser les lignes
Appearance|Apparence
Advanced features|Options avancées
Default tab|Onglet principal
Show Home|Afficher l’accueil
Grid|Grille
List|Liste
Carousel|Carrousel
Scroller|Défilement
5 landscape|5 horizontales
6 landscape|6 horizontales
7 portrait|7 verticales
Artwork|Affiches
Show profile name|Afficher le nom du profil
Sound pack|Jeu de sons
Continue playback in background|Continuer la vidéo en arrière-plan
Keep watching for|Délai de reprise
No rows to display|Aucune ligne à afficher
week|semaine
weeks|semaines
No limit|Sans limite
Apply|Appliquer
Cancel|Annuler
Select|Choisir
Reorder|Déplacer
All movies|Tous les films
All TV shows|Toutes les séries
All favourites|Tous les favoris
Movies in collections|Films des sagas
Move this tab to the first position and open it at startup or with the Home key.|Ouvre cet onglet en premier au démarrage ou avec la touche Accueil.
Choose another startup tab to hide Home. Your rows and their order are saved.|Choisissez un autre onglet principal pour masquer l’accueil. Vos lignes sont conservées.
Browse one row at a time. Press Up on the first row to return to the tabs.|Une ligne à la fois. Appuyez sur Haut depuis la première ligne pour retrouver les onglets.
Move down to keep two rows in view. Up on the first row returns to the tabs.|Descendez pour garder deux lignes à l’écran. Haut depuis la première ligne ramène aux onglets.
Use the arrows to move between posters. Open a title for details.|Déplacez-vous entre les affiches puis ouvrez une fiche avec OK.
Browse titles in a list with details for the selected item.|Parcourez la liste et consultez les détails du titre sélectionné.
Choose which tabs to show. The first tab is your startup tab.|Choisissez les onglets visibles. L’onglet principal reste en première position.
Show or hide a row with OK. Empty rows disappear automatically.|OK affiche ou masque la ligne. Les lignes vides disparaissent automatiquement.
Filter films and episodes by their last playback. Older resume points stay in your library.|Filtre les films et épisodes par date de lecture. Les points de reprise sont conservés.
Display the Kodi profile beside the clock. Three tabs fit in the centre.|Affiche le profil Kodi près de l’heure et trois onglets au centre.
Leaving the player normally pauses the video. Background playback can drop frames.|Quitter le lecteur met la vidéo en pause. En arrière-plan, la lecture peut perdre des images.
Choose when navigation sounds play. This is the same setting as in Kodi.|Choisissez quand jouer les sons de navigation. Ce réglage est partagé avec Kodi.
Short, soft clicks for navigation and selection. The original Kodi sounds remain available.|Sons courts et discrets pour la navigation. Les sons Kodi restent disponibles.
Choose the artwork separately for each tab. Use Left and Right to switch columns.|Choisissez un format par onglet. Gauche et Droite changent de colonne.
Rows|Lignes
Switch column|Changer de colonne
Show or hide|Afficher ou masquer
The default tab must remain visible.|L’onglet principal doit rester visible.
Last played|Dernière lecture
Choose a tab to organise its rows.|Choisissez un onglet pour organiser ses lignes.
Restore the original layout for this Kodi profile.|Rétablit la disposition d’origine pour ce profil Kodi.
Change the colour across all CB1 screens.|Change la couleur sur tous les écrans CB1.
Playback history|Historique de lecture
Open the list to change the order.|Ouvrez la liste pour modifier l’ordre.
No artwork|Aucune affiche
Resume|Reprendre
Start over|Du début
Audio|Audio
Subtitles|Sous-titres
Source|Source
Interface sounds|Sons de l’interface
Only when stopped|Hors lecture
""".strip().splitlines()


def translations(dest):
    for lang in ("en_gb", "fr_fr", "fr_ca"):
        po = dest / "language" / ("resource.language." + lang) / "strings.po"
        if po.exists():
            with po.open("a", encoding="utf-8") as file:
                for i, line in enumerate(TEXT, 31800):
                    en, fr = line.split("|")
                    value = json.dumps(fr if lang.startswith("fr") else "", ensure_ascii=False)
                    file.write(f'\nmsgctxt "#{i}"\nmsgid "{en}"\nmsgstr {value}\n')


def prop(name):
    return f"$INFO[Window.Property({name})]"


def is_value(name, value="1"):
    return f"String.IsEqual(Window.Property({name}),{value})"


def appear(delay=0, x=0, y=12):
    return (
        '<animation type="Visible" reversible="false">'
        f'<effect type="slide" start="{x},{y}" end="0,0" time="190" delay="{delay}" tween="cubic" easing="out"/>'
        f'<effect type="fade" start="0" end="100" time="145" delay="{delay}"/></animation>'
    )


def art(i, x, y, w, h):
    scenes = (
        "summit",
        "racing",
        "orbit",
        "detective",
        "sail",
        "city",
        "lighthouse",
        "flight",
        "arch",
        "moon",
        "trees",
        "stage",
        "waves",
        "valley",
        "balloon",
    )
    return img(
        "abyss/films/" + scenes[i % len(scenes)] + ".png", x, y, w, h, mask="demo-mask", aspect="scale"
    ).replace('align="left"', 'align="center"')


def illustration():
    content = art(0, 0, 0, 716, 402) + img("floor", 0, 0, 716, 402, mask="demo-mask")
    content += img("corner", 0, 0, 716, 402, "AB070E1B", is_value("dark"), border=18)
    content += img("kodi-white", 32, 142, 128, 35, aspect="keep", test="!" + is_value("dark"))
    for i, w in enumerate((220, 112)):
        content += img("corner", 36, 189 + i * 12, w, 5, "85FFFFFF", "!" + is_value("dark"), border=2)
    for i, name in enumerate(("Menu", "Search")):
        content += img("round", 21 + i * 35, 18, 30, 30, "33030811") + img(name, 28 + i * 35, 25, 16, 16, WHITE)
    content += img("corner", 621, 18, 72, 30, "66000000", border=19)
    content += label("$INFO[System.Time]", 621, 18, 72, 30, 15, WHITE, "center")
    content += label("$INFO[System.ProfileName]", 502, 17, 110, 32, 16, WHITE, "right", is_value("name"))
    for n in (3, 5):
        width = 100 if n == 5 else 91
        x = (716 - n*width - 6) // 2
        tabs = img("corner", x, 16, width * n + 6, 34, "B9000816", border=17)
        for i in range(n):
            on = is_value("highlight", i)
            tabs += img("corner", x + 3 + width * i, 19, width, 28, WHITE, on, border=18)
            for test, color in ((on, "FF10131A"), ("!" + on, WHITE)):
                tabs += label(
                    prop("tab" + str(i)), x + 6 + width * i, 18, width - 6, 30, 15, color, "center", test
                )
        content += group(tabs, ("" if n == 3 else "!") + is_value("name"))
    for fmt in ("grid", "list", "5", "6", "7", "rows", "scroll5", "scroll6", "scroll7"):
        body = ""
        if fmt == "list":
            body = art(3, 33, 87, 190, 275)
            for i in range(6):
                top = 86 + i * 47
                body += img("corner", 244, top, 442, 43, "41FFFFFF" if not i else "13000000", border=8)
                body += art(i + 3, 251, top + 5, 58, 33)
                body += img("corner", 321, top + 18, 106 + (i * 53) % 173, 6, "A5FFFFFF", border=3)
        else:
            grid = fmt == "grid"
            count = 6 if grid or fmt == "rows" else int(fmt[-1])
            rows = 3 if fmt == "rows" else 2 if grid or fmt.startswith("scroll") else 1
            w = (650 - 7 * (count - 1)) // count
            h = (
                139
                if grid
                else 65
                if fmt == "rows"
                else (148 if rows == 1 else 118)
                if count == 7
                else round(w * 9 / 16)
            )
            for j in range(rows):
                y = 369 - h - (rows - 1 - j) * (h + (9 if grid else 38))
                row = ""
                if not grid:
                    row += label(prop("row" + str(j)), 34, y - 31, 610, 28, 17, WHITE)
                for i in range(count):
                    x = 33 + (w + 7) * i
                    if not i and j == rows - 1:
                        row += img("corner", x - 3, y - 3, w + 6, h + 6, WHITE, border=8)
                    row += group(appear(14 * i, 9, 0) + art(i + j * count + int(grid), x, y, w, h))
                if fmt == "rows":
                    row = "".join(group(appear(j * 24) + row, is_value("pulse" + str(j), p)) for p in (0, 1))
                    row = group(row, "!String.IsEmpty(Window.Property(row" + str(j) + "))")
                body += row
        content += group(appear() + body, is_value("preview", fmt))
    return group(content, x=999, y=303, w=716, h=402)


def entry(focus):
    def flag(name, value="1"):
        return f"String.IsEqual(ListItem.Property({name}),{value})"

    row = ""
    if focus:
        row += img("corner", 0, 3, 748, 61, "CB1Focus", "Control.HasFocus(90)", border=18)
    color = "CB1FocusText" if focus else "CB1Text"
    art = "!String.IsEmpty(ListItem.Property(art))"
    has_icon = "!String.IsEmpty(ListItem.Property(symbol))"
    row += img("$INFO[ListItem.Property(symbol)]", 17, 21, 24, 24, "CB1Muted", has_icon)
    for check, x, width in (
        (art, 55, 277),
        ("!" + art + " + " + has_icon, 55, 416),
        ("!" + art + " + !" + has_icon, 19, 456),
    ):
        row += label("[B]$INFO[ListItem.Label][/B]", x, 0, width, 66, 21, color, test=check)
    for col, field, x, w, cond in (
        (0, "value", 334, 190, art),
        (1, "art", 534, 206, art),
        (0, "value", 465, 275, "!" + art),
    ):
        if focus:
            row += img(
                "corner",
                x,
                10,
                w,
                46,
                "26FFFFFF",
                cond + " + Control.HasFocus(90) + " + is_value("column", col) + " + " + art,
                border=10,
            )
        value = f"$INFO[ListItem.Property({field})]"
        row += label(value, x + 3, 0, w - 40, 66, 19, color, "right", cond)
        row += img(
            "ChevronDown",
            x + w - 31,
            24,
            19,
            19,
            MUTED,
            cond + f" + !String.IsEmpty(ListItem.Property({field}))",
        )
    row += img("Check", 690, 20, 25, 25, "CB1Track", flag("picked"))
    row += img("Lock", 684, 21, 23, 23, MUTED, flag("fixed"))
    row += label("$INFO[ListItem.Property(age)]", 381, 0, 174, 66, 19, color, "right")
    for state, fill, thumb, offset in (("on", "CB1Track", "CB1Base", 27), ("off", "FF45536A", "CB1Text", 4)):
        row += img("corner", 575, 19, 52, 28, fill, flag("toggle", state), border=18)
        row += img("round", 575 + offset, 23, 20, 20, thumb, flag("toggle", state))
    for direction, x in (("Up", 661), ("Down", 710)):
        row += img("Chevron" + direction, x, 23, 19, 19, MUTED, flag(direction))
    kind = "focusedlayout" if focus else "itemlayout"
    return f'<{kind} width="752" height="67">' + row + f"</{kind}>"


def editor():
    bg = img("colors/white.png", 0, 0, 1920, 1080, "97040A12")
    body = glass(143, 87, 1634, 906)
    body += label("[B]$LOCALIZE[31705][/B]", 198, 111, 950, 72, 36)
    body += label("$INFO[System.ProfileName]", 1274, 120, 444, 60, 21, MUTED, "right")
    body += divider(197, 254, 1526)
    widths = (188, 337, 318, 297, 386)
    x = 197
    for i, w in enumerate(widths):
        cid = 81 + i
        active = is_value("page", i)
        links = nav(81 + (i - 1) % 5, 81 + (i + 1) % 5, 94, 90)
        body += btn(cid, "", x + 3, 190, w - 6, 58, "", links)
        for condition, colour in ((active, "CB1Accent"), ("!" + active, MUTED)):
            body += label(f"[B]$LOCALIZE[{31800 + i}][/B]", x, 190, w, 58, 22, colour, "center", condition)
        body += img("colors/white.png", x + 13, 252, w - 26, 3, "CB1Track", active, border=2)
        x += w
    links = (
        nav(0, 0, 81, 94) + motion(180) + "<orientation>vertical</orientation><preloaditems>3</preloaditems>"
    )
    body += control("list", 197, 297, 754, 540, links + entry(False) + entry(True), 90)
    body += img("ChevronDown", 556, 840, 24, 24, MUTED, "Container(90).HasNext")
    body += img("ChevronUp", 556, 265, 24, 24, MUTED, "Container(90).HasPrevious")
    body += illustration()
    body += label("[B]" + prop("summary") + "[/B]", 999, 717, 482, 52, 24)
    body += label(prop("status"), 1492, 717, 222, 52, 19, "CB1Track", "right")
    body += control(
        "textbox",
        999,
        778,
        708,
        102,
        "<font>abyss20</font><textcolor>CB1Muted</textcolor>" + tag("label", prop("hint")),
    )
    body += divider(197, 888, 1526)
    body += label(prop("legend"), 201, 897, 1020, 72, 19, MUTED)
    for i, (cid, title) in enumerate(((93, 31824), (94, 31823))):
        x = 1320 + i * 207
        body += img("corner", x, 909, 194, 53, "CB1Focus", f"Control.HasFocus({cid})", border=26)
        body += btn(
            cid,
            f"[B]$LOCALIZE[{title}][/B]",
            x,
            909,
            194,
            53,
            "",
            nav(187 - cid, 187 - cid, 90, 81),
            size=21,
            align="center",
            surface="0EFFFFFF",
        )
    effects = (
        '<animation type="WindowOpen"><effect type="zoom" start="98" end="100" center="960,540" time="155" tween="cubic" easing="out"/>'
        '<effect type="fade" start="0" end="100" time="120"/></animation>'
        '<animation effect="fade" start="100" end="0" time="105">WindowClose</animation>'
    )
    return window(81, bg + group(effects + body))
