# SPDX-License-Identifier: GPL-2.0-or-later
"""Native skin editor. The right pane uses the onboarding artwork."""

import json
from pathlib import Path

from layout import MUTED, btn, control, divider, glass, group, img, label, motion, nav, tag, window
from layout_preview import capsule, illustration, is_value, prop
from palettes import NAMES, colors, swatches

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
1 week|1 semaine
{0} weeks|{0} semaines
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
Press OK to show or hide a tab. Move it with Left and Right.|OK affiche ou masque un onglet. Déplacez-le avec Gauche et Droite.
Press OK to show or hide a row. Move it with Left and Right. Empty rows stay hidden.|OK affiche ou masque une ligne. Déplacez-la avec Gauche et Droite. Les lignes vides sont masquées.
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
Back|Retour
Playing|En lecture
Paused|En pause
{0} weeks|{0} semaines
Choose Carousel or Scroller on a visible tab to organise its rows.|Choisissez Carrousel ou Défilement sur un onglet visible pour organiser ses lignes.
""".strip().splitlines()


# The native and the Classic build share the same editor and catalog.
ALIASES = {"fr_ca": "fr_fr", "es_ar": "es_es", "es_mx": "es_es"}


def catalog():
    from generate import STRINGS

    data = json.loads(Path(__file__).with_name("layout-strings.json").read_text(encoding="utf-8"))
    data = {loc: {int(k): value for k, value in rows.items()} for loc, rows in data.items()}
    for column, loc in enumerate(("en_gb", "fr_fr")):
        data[loc] = {
            i: row.split("|")[column]
            for i, row in enumerate(TEXT, 31800)
            if i not in (31849, 31853, 31854, 31855)
        }
        for key in (31712, 31739, 31742):
            data[loc][key] = STRINGS[key - 31700][column]
    for loc, base in ALIASES.items():
        data[loc] = data[base]
    return data


def translations(dest):
    data = catalog()
    for lang, values in data.items():
        po = dest / "language" / ("resource.language." + lang) / "strings.po"
        if not po.exists():
            continue
        existing = po.read_text(encoding="utf-8")
        with po.open("a", encoding="utf-8") as file:
            for i, source in data["en_gb"].items():
                if f'msgctxt "#{i}"' in existing:
                    continue
                text = "" if lang == "en_gb" else values[i]
                msg = json.dumps(source, ensure_ascii=False)
                value = json.dumps(text, ensure_ascii=False)
                file.write(f'\nmsgctxt "#{i}"\nmsgid {msg}\nmsgstr {value}\n')


def entry(focus):
    def flag(name, value="1"):
        return f"String.IsEqual(ListItem.Property({name}),{value})"

    row = ""
    if focus:
        highlight = img("corner", 0, 3, 748, 61, "CB1Track", border=17)
        highlight += img("corner", 1, 4, 746, 59, "CB1Focus", border=16)
        row += group(highlight, "Control.HasFocus(90)", w=748, h=67)
    color = "CB1FocusText" if focus else "CB1Text"
    art = "!String.IsEmpty(ListItem.Property(art))"
    has_icon = "!String.IsEmpty(ListItem.Property(symbol))"
    value = "!String.IsEmpty(ListItem.Property(value))"
    row += img("$INFO[ListItem.Property(symbol)]", 20, 21, 24, 24, color if focus else "CB1Muted", has_icon)
    for check, x, width in (
        (art, 61, 230),
        ("!" + art + " + " + has_icon + " + " + value, 61, 405),
        ("!" + has_icon + " + !String.IsEmpty(ListItem.Property(age))", 19, 350),
        ("!" + has_icon + " + String.IsEmpty(ListItem.Property(age)) + " + flag("move"), 19, 510),
        (has_icon + " + !" + value, 61, 584),
        ("!" + has_icon + " + !" + flag("move"), 19, 629),
    ):
        row += label("[B]$INFO[ListItem.Label][/B]", x, 0, width, 66, 22, color, test=check)
    row += img("colors/white.png", 507, 20, 1, 27, "25FFFFFF", art)
    for col, field, x, w, cond in (
        (0, "value", 300, 204, art),
        (1, "art", 511, 229, art),
        (0, "value", 470, 270, "!" + art),
    ):
        if focus and cond == art:
            row += img(
                "corner",
                x,
                11,
                w,
                44,
                "20FFFFFF",
                cond + " + Control.HasFocus(90) + " + is_value("column", col),
                border=11,
            )
        val = f"$INFO[ListItem.Property({field})]"
        row += label(
            "[B]" + val + "[/B]", x + 2, 0, w - 42, 66, 19, color if focus else "CB1Muted", "right", cond
        )
        row += img(
            "ChevronDown",
            x + w - 31,
            24,
            19,
            19,
            "CB1Muted",
            cond + f" + !String.IsEmpty(ListItem.Property({field}))",
        )
    for title in NAMES:
        test = flag("palette", "Slate" if title == "Vert" else title)
        for i, col in enumerate(swatches(colors(title))):
            row += img("round", 525 + i * 27, 22, 22, 22, col, test)
    row += img("Check", 695, 20, 25, 25, "CB1Track", flag("picked"))
    row += img("Lock", 592, 21, 23, 23, MUTED, flag("fixed"))
    row += label("$INFO[ListItem.Property(age)]", 374, 0, 181, 66, 19, color, "right")
    for state, fill, thumb, offset in (("on", "CB1Track", "CB1Base", 27), ("off", "FF45536A", "CB1Text", 4)):
        for anywhere, x in ((flag("move"), 575), ("!" + flag("move"), 677)):
            cond = flag("toggle", state) + " + " + anywhere
            row += capsule(x, 20, 52, 26, fill, cond)
            row += img("round", x + offset, 23, 20, 20, thumb, cond)
    for direction, x in (("Up", 661), ("Down", 710)):
        row += img("Chevron" + direction, x, 23, 19, 19, MUTED, flag(direction))
    kind = "focusedlayout" if focus else "itemlayout"
    return f'<{kind} width="752" height="67">' + row + f"</{kind}>"


def legend():
    def auto(text, limit):
        return label(text, 0, 0, "auto", 50, 18, "CB1Muted").replace(
            "<width>auto", f'<width min="1" max="{limit}">auto'
        )

    row = "<orientation>horizontal</orientation><itemgap>12</itemgap>"
    for key, value, width in (("OK", "ok", 46), ("←  →", "arrows", 68)):
        cond = "!String.IsEmpty(Window.Property(" + value + "))"
        cap = img("corner", 0, 8, width, 34, "548DA0B7", border=8)
        cap += img("corner", 1, 9, width - 2, 32, "CB1Panel", border=7)
        cap += label("[B]" + key + "[/B]", 0, 0, width, 50, 17, "CB1Text", "center")
        row += group(cap, cond, w=width, h=50)
        row += auto(prop(value), 286).replace("<label>", f"<visible>{cond}</visible><label>")
    row += img("ArrowLeft", 0, 0, 21, 50, "CB1Muted", aspect="keep")
    row += auto("$LOCALIZE[31863]", 181)
    return control("grouplist", 201, 911, 1020, 50, row)


def editor():
    bg = img("$INFO[Window(Home).Property(Abyss.DrawerArt)]", 0, 0, 1920, 1080)
    bg += img("colors/white.png", 0, 0, 1920, 1080, "92040A12")
    body = glass(143, 87, 1634, 906)
    body += label("[B]$LOCALIZE[31705][/B]", 198, 112, 950, 72, 39, "CB1Text")
    name = "<orientation>horizontal</orientation><align>right</align><itemgap>11</itemgap>"
    name += img("Users", 0, 0, 21, 60, "CB1Muted", aspect="keep")
    name += label("[B]$INFO[System.ProfileName][/B]", 0, 0, "auto", 60, 20, "CB1Muted").replace(
        "<width>auto", '<width min="1" max="402">auto'
    )
    body += control("grouplist", 1274, 120, 444, 60, name)
    body += divider(197, 257, 1526)
    widths = (181, 352, 315, 285, 359)
    x = 195
    for i, w in enumerate(widths):
        cid = 81 + i
        active = is_value("page", i)
        links = nav(81 + (i - 1) % 5, 81 + (i + 1) % 5, 94, 90)
        body += btn(cid, "", x + 4, 191, w - 8, 57, "", links)
        for condition, colour in ((active, "CB1Accent"), ("!" + active, "CB1Muted")):
            body += label(
                f"[B]$LOCALIZE[{31800 + i}][/B]", x + 6, 191, w - 12, 57, 23, colour, "center", condition
            )
        body += img("colors/white.png", x + 13, 255, w - 26, 3, "CB1Track", active)
        x += w + 8
    links = (
        nav(0, 0, 81, 94) + motion(180) + "<orientation>vertical</orientation><preloaditems>3</preloaditems>"
    )
    body += control("list", 197, 297, 754, 540, links + entry(False) + entry(True), 90)
    body += img("ChevronDown", 556, 840, 24, 24, MUTED, "Container(90).HasNext")
    body += img("ChevronUp", 556, 265, 24, 24, MUTED, "Container(90).HasPrevious")
    body += illustration()
    for condition, width in (
        ("!String.IsEmpty(Window.Property(status))", 470),
        ("String.IsEmpty(Window.Property(status))", 704),
    ):
        body += label("[B]" + prop("summary") + "[/B]", 1009, 716, width, 54, 24, "CB1Text", test=condition)
    body += label("[B]" + prop("status") + "[/B]", 1490, 716, 223, 54, 19, "CB1Track", "right")
    body += control(
        "textbox",
        1009,
        777,
        704,
        102,
        "<font>abyss21</font><textcolor>CB1Muted</textcolor>" + tag("label", prop("hint")),
    )
    body += divider(197, 886, 1526) + legend()
    for i, (cid, title) in enumerate(((93, 31824), (94, 31823))):
        x = 1320 + i * 207
        body += capsule(x, 908, 194, 56, "CB1Active" if i else "13FFFFFF")
        body += capsule(x, 908, 194, 56, "CB1Focus", f"Control.HasFocus({cid})")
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
            color="CB1Text",
            focus="CB1Accent",
        )
    effects = (
        '<animation type="WindowOpen" condition="!Skin.HasSetting(Abyss.Reduce)">'
        '<effect type="zoom" start="98.2" end="100" center="960,540" time="232" tween="cubic" easing="out"/>'
        '<effect type="slide" start="0,10" end="0,0" time="232" tween="cubic" easing="out"/>'
        '<effect type="fade" start="22" end="100" time="173"/></animation>'
        '<animation effect="fade" condition="!Skin.HasSetting(Abyss.Reduce)" start="100" end="0" time="154">WindowClose</animation>'
    )
    return window(81, bg + group(effects + body))
