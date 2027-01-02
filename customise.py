# SPDX-License-Identifier: GPL-2.0-or-later
"""Native skin editor. The right pane uses the onboarding artwork."""

import json
from pathlib import Path

from abyss.views import CHAPTERS, chapter_id
from layout import MUTED, btn, control, divider, group, img, label, motion, nav, tag, window
from layout_preview import illustration, is_value, prop, stretch_strip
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
Later|Plus tard
Change these settings at any time|Retrouvez ces réglages à tout moment
Kodi menu|Menu Kodi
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
    for loc, rows in json.loads(Path(__file__).with_name("personalisation.json").read_text(encoding="utf-8")).items():
        data[loc].update(enumerate(rows[:53], 31871))
        data[loc].update(enumerate(rows[53:], 31926))
        # The existing labels already use the natural plural in every locale.
        data[loc][31924] = data[loc][31812].replace("6","7",1)
        data[loc][31925] = data[loc][31813].replace("7","8",1)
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


def editor_fonts():
    # Use the same Latin face as the home strip. Keep the system's full
    # character coverage for languages outside the shipped Latin subset.
    languages = ("English", "French", "German", "Spanish", "Dutch", "Italian", "Portuguese")
    latin = " | ".join(f"String.StartsWith(System.Language,{lang})" for lang in languages)
    cjk = (
        "String.StartsWith(System.Language,Chinese) | String.IsEqual(System.Language,Japanese)"
        " | String.IsEqual(System.Language,Korean)"
    )
    defs = uses = ""
    for key, file, cond in (
        ("Latin", "AbyssTabs.ttf", latin),
        ("CJK", "arial.ttf", cjk),
        ("Default", "NotoSans-Regular.ttf", f"![{latin} | {cjk}]"),
    ):
        style = "" if key == "Latin" else "<style>bold</style>"
        title = "<aspect>0.95</aspect>" if key == "Latin" else ""
        faces = "".join(
            f"<font><name>editor{size}</name><filename>{file}</filename><size>{size}</size>{title if size == 39 else ''}{style}</font>"
            for size in (14, 19, 21, 22, 23, 26, 39)
        )
        # Approximate the mockup's -0.2 px tracking at 23 px for these
        # labels only. Kodi does not support a per-label tracking override.
        tracking = "<aspect>0.98</aspect>" if key == "Latin" else ""
        faces += f"<font><name>editorChapter</name><filename>{file}</filename><size>23</size>{tracking}{style}</font>"
        defs += f'<include name="Editor{key}">{faces}</include>'
        uses += f'<include condition="{cond}">Editor{key}</include>'
    return defs, uses


def editor_variables():
    import variant

    surfaces = "".join(
        (f'<value condition="{variant.palette_active(name)} + ![{variant.EDGE_VISIBLE}]">abyss/ed-flat-{name}.png</value>'
         if variant.EDGE_VISIBLE else "")
        + f'<value condition="{variant.palette_active(name)}">abyss/ed-{name}.png</value>'
        for name in NAMES
    )
    result = f'<variable name="EditorSurface">{surfaces}</variable>'
    # Kodi keeps a focusedlayout on the last row after leaving a list.
    for cid in (90, 91):
        result += (
            f'<variable name="EditorFocus{cid}"><value condition="Control.HasFocus({cid})">CB1FocusText</value>'
            "<value>CB1Text</value></variable>"
        )
    result += (
        f'<variable name="EditorCancelLabel"><value condition="{is_value("welcome")}">$LOCALIZE[31868]</value>'
        "<value>$LOCALIZE[31824]</value></variable>"
        '<variable name="EditorApplyLabel"><value condition="Control.HasFocus(93)">CB1Text</value>'
        "<value>CB1Accent</value></variable>"
    )
    for i in CHAPTERS:
        result += (
            f'<variable name="EditorLabel{i}"><value condition="{is_value("page", i)}">CB1Accent</value>'
            "<value>CB1Muted</value></variable>"
        )
    return result


def chapter_strip():
    # The 49px hit box floats in a 63px lane. The rule sits on its baseline.
    tabs = "<orientation>horizontal</orientation><itemgap>18</itemgap><measurebuttons>true</measurebuttons>"
    for pos, i in enumerate(CHAPTERS):
        cid = 81 + i
        links = nav(81 + CHAPTERS[pos - 1], 81 + CHAPTERS[(pos + 1) % len(CHAPTERS)], 94, 90)
        tab = btn(
            cid,
            f"$LOCALIZE[{chapter_id(i)}]",
            0,
            0,
            160,
            49,
            "",
            links,
            size=23,
            color=f"$VAR[EditorLabel{i}]",
            focus="CB1Accent",
            align="center",
            extra="<textoffsetx>0</textoffsetx>",
        )
        tabs += tab.replace("<font>abyss23</font>", "<font>editorChapter</font>")

    # Both the focus surface and the 3px underline ride the same indicator.
    # Leaving the strip hides just the focus surface.
    on_strip = " | ".join(f"Control.HasFocus({cid})" for cid in range(81, 81 + len(CHAPTERS)))
    cap = img("ed-r11", 0, 0, 22, 53, "CB1Focus", on_strip, border=11)
    cap += img("colors/white.png", 0, 40, 22, 13, "CB1Focus", on_strip)
    ends = [cap + img("colors/white.png", x, 53, 11, 3, "CB1Track") for x in (0, 11)]
    fill = img("colors/white.png", 0, 0, 100, 53, "CB1Focus", on_strip)
    fill += img("colors/white.png", 0, 53, 100, 3, "CB1Track")
    bar = stretch_strip(202, 203, 56, 11, ends, fill, x=185)
    return bar + control("grouplist", 185, 203, 1536, 49, tabs, 80)


def to_chapter(direction):
    return "".join(f'<{direction} condition="{is_value("page", i)}">{81 + i}</{direction}>' for i in CHAPTERS)


def lists():
    split = is_value("split")
    appearance = motion(180) + "<orientation>vertical</orientation><preloaditems>3</preloaditems>"
    upper = appearance + entry(False, 90) + entry(True, 90)
    lower = appearance + entry(False, 91) + entry(True, 91)
    links = (
        to_chapter("onup") + f'<ondown condition="{split}">91</ondown><ondown condition="!{split}">94</ondown>'
    )
    body = control("list", 199, 296, 752, 553, links + upper, 90)
    body += label("$LOCALIZE[31063]", 217, 444, 710, 46, 19, "CB1Muted", test=split)
    # setFocusId(90) is queued. Hiding the focused list first makes Kodi
    # focus the default chapter and dismiss the picker before it opens.
    sections = tag("visible", split + " | Control.HasFocus(91)")
    body += control("list", 199, 492, 752, 346, sections + nav(0, 0, 90, 94) + lower, 91)
    body += img("ChevronDown", 562, 852, 22, 22, MUTED, "Container(90).HasNext")
    body += img("ChevronUp", 562, 267, 22, 22, MUTED, "Container(90).HasPrevious")
    return body


def entry(focus, cid):
    def flag(name, value="1"):
        return f"String.IsEqual(ListItem.Property({name}),{value})"

    row = ""
    art = "!String.IsEmpty(ListItem.Property(art))"
    # The focus and the two value fields share a single divider.
    split = 505
    focused = f"Control.HasFocus({cid})"
    if focus:
        for x, w, test in (
            (0, 751, "!" + art),
            (0, split - 1, art + " + " + is_value("column", 0)),
            (split + 4, 747 - split, art + " + " + is_value("column", 1)),
        ):
            highlight = img("ed-r14", x, 4, w, 62, "CB1Focus", border=14)
            row += group(highlight, focused + " + " + test, w=751, h=69)
    color = f"$VAR[EditorFocus{cid}]" if focus else "CB1Text"
    has_icon = "!String.IsEmpty(ListItem.Property(symbol))"
    value = "!String.IsEmpty(ListItem.Property(value))"
    row += img("$INFO[ListItem.Property(symbol)]", 20, 22, 25, 25, color if focus else "CB1Muted", has_icon)
    for check, x, width in (
        (art, 61, 252),
        ("!" + art + " + " + has_icon + " + " + value, 61, 405),
        ("!" + has_icon + " + !String.IsEmpty(ListItem.Property(age))", 19, 350),
        ("!" + has_icon + " + String.IsEmpty(ListItem.Property(age)) + " + flag("move"), 19, 510),
        (has_icon + " + !" + value, 61, 584),
        ("!" + has_icon + " + !" + flag("move"), 19, 629),
    ):
        row += label("$INFO[ListItem.Label]", x, -2, width, 69, 23, color, test=check)
    row += img("colors/white.png", split, 21, 1, 27, "25FFFFFF", art)
    for col, field, x, w, cond in (
        (0, "value", split - 217, 211, art),
        (1, "art", split + 5, 741 - split, art),
        (0, "value", 465, 280, "!" + art),
    ):
        val = f"$INFO[ListItem.Property({field})]"
        row += label(val, x + 2, -1, w - 44, 69, 21, color if focus else "CB1Muted", "right", cond)
        row += img(
            "ChevronDown",
            x + w - 33,
            25,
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
    row += label("$INFO[ListItem.Property(age)]", 374, 0, 181, 69, 19, color, "right")
    for state, fill, thumb, offset in (("on", "CB1Track", "CB1Panel", 28), ("off", "667D93AB", "CB1Muted", 5)):
        for anywhere, x in ((flag("move"), 575), ("!" + flag("move"), 679)):
            cond = flag("toggle", state) + " + " + anywhere
            row += img("ed-r14", x, 20, 52, 29, fill, cond, border=14)
            if state == "off":
                row += img("ed-r14", x + 1, 21, 50, 27, "CB1Base", cond, border=13)
            row += img("round", x + offset, 25, 19, 19, thumb, cond)
    for direction, x in (("Up", 661), ("Down", 710)):
        row += img("Chevron" + direction, x, 24, 21, 21, MUTED, flag(direction))
    kind = "focusedlayout" if focus else "itemlayout"
    return f'<{kind} width="752" height="69">' + row + f"</{kind}>"


def legend():
    def auto(text, limit):
        return label(text, 0, 0, "auto", 50, 18, "CB1Muted").replace(
            "<width>auto", f'<width min="1" max="{limit}">auto'
        )

    row = "<orientation>horizontal</orientation><itemgap>12</itemgap>"
    for key, value, width in (("OK", "ok", 46), ("←  →", "arrows", 68)):
        cond = "!String.IsEmpty(Window.Property(" + value + "))"
        cap = img("ed-r8", 0, 8, width, 34, "548DA0B7", border=8)
        cap += img("ed-r8", 1, 9, width - 2, 32, "CB1Panel", border=7)
        cap += label(key, 0, 0, width, 50, 17, "CB1Text", "center")
        row += group(cap, cond, w=width, h=50)
        row += auto(prop(value), 286).replace("<label>", f"<visible>{cond}</visible><label>")
    row += group(
        img("ed-r8", 0, 8, 41, 34, "548DA0B7", border=8)
        + img("ed-r8", 1, 9, 39, 32, "CB1Panel", border=8)
        + img("ArrowLeft", 10, 0, 21, 50, "CB1Text", aspect="keep"),
        w=41,
        h=50,
    )
    row += auto("$LOCALIZE[31863]", 181)
    return control("grouplist", 201, 911, 1020, 50, row)


def editor():
    bg = img("$INFO[Window(Home).Property(Abyss.DrawerArt)]", 0, 0, 1920, 1080)
    bg += img("colors/white.png", 0, 0, 1920, 1080, "7501060E")
    body = img("$VAR[EditorSurface]", 0, 0, 1920, 1080)
    body += label("$LOCALIZE[31705]", 199, 115, 950, 72, 39, "CB1Text")
    name = "<orientation>horizontal</orientation><align>right</align><itemgap>11</itemgap>"
    name += img("ed-user", 0, 0, 23, 60, "CB1Muted", aspect="keep")
    name += label("$INFO[System.ProfileName]", 0, 0, "auto", 60, 22, "CB1Muted").replace(
        "<width>auto", '<width min="1" max="402">auto'
    )
    welcome = is_value("welcome")
    body += control("grouplist", 1277, 122, 444, 60, f"<visible>!{welcome}</visible>" + name)
    body += label(31869, 964, 119, 757, 30, 19, "CB1Muted", "right", welcome)
    path = f"<visible>{welcome}</visible><orientation>horizontal</orientation><align>right</align><itemgap>10</itemgap>"
    path += img("Menu", 0, 0, 21, 33, "CB1Track", aspect="keep")
    path += label("$LOCALIZE[31870]  ›  $LOCALIZE[31705]", 0, 0, "auto", 33, 21, "CB1Text")
    body += control("grouplist", 964, 149, 757, 33, path)
    body += divider(199, 258, 1522)
    body += chapter_strip() + lists()
    body += illustration()
    for condition, width in (
        ("!String.IsEmpty(Window.Property(status))", 470),
        ("String.IsEmpty(Window.Property(status))", 704),
    ):
        body += label(prop("summary"), 1009, 720, width, 51, 26, "CB1Text", test=condition)
    body += label(prop("status"), 1496, 720, 223, 51, 20, "CB1Track", "right")
    body += control(
        "textbox",
        1009,
        778,
        685,
        101,
        "<font>abyss20</font><textcolor>CB1Muted</textcolor>" + tag("label", prop("hint")),
    )
    body += divider(199, 886, 1522) + legend()
    actions = "<orientation>horizontal</orientation><align>right</align><itemgap>16</itemgap>"
    for cid, title, tint in ((93, "$VAR[EditorCancelLabel]", "0BFFFFFF"), (94, 31823, "CB1Active")):
        button = btn(
            cid,
            title,
            0,
            0,
            "auto",
            53,
            "",
            nav(187 - cid, 187 - cid, 90, 0) + to_chapter("ondown"),
            size=21,
            align="center",
            color="$VAR[EditorApplyLabel]" if cid == 94 else "CB1Text",
            focus="CB1Accent",
            extra="<textoffsetx>30</textoffsetx>",
        )
        button = button.replace("<width>auto", '<width min="128" max="245">auto')
        for state, ink in (("focus", "CB1Focus"), ("nofocus", tint)):
            button = button.replace(
                f"<texture{state}/>",
                f'<texture{state} border="26" colordiffuse="{ink}">abyss/ed-r26.png</texture{state}>',
            )
        actions += button
    body += control("grouplist", 1205, 910, 516, 53, actions, 92)
    effects = (
        '<animation type="WindowOpen" condition="!Skin.HasSetting(Abyss.Reduce)">'
        '<effect type="zoom" start="98.2" end="100" center="960,540" time="232" tween="cubic" easing="out"/>'
        '<effect type="slide" start="0,10" end="0,0" time="232" tween="cubic" easing="out"/>'
        '<effect type="fade" start="22" end="100" time="173"/></animation>'
        '<animation effect="fade" condition="!Skin.HasSetting(Abyss.Reduce)" start="100" end="0" time="154">WindowClose</animation>'
    )
    for size in (14, 19, 21, 22, 23, 26, 39):
        body = body.replace(f"<font>abyss{size}</font>", f"<font>editor{size}</font>")
    return window(81 + CHAPTERS[0], bg + group(effects + body))


def first_layout():
    """A first-run decision, with the same animated Home as the layout editor."""
    from layout_preview import backdrop, rails, appear, capsule
    bg = img("colors/white.png", 0, 0, 1920, 1080, "C2030912")
    face = img("ed-r26",0,0,1510,580,"CB1Panel",border=26)
    face += label(31705,62,69,672,76,39,"CB1Text")
    face += label("$LOCALIZE[31809]    ·    $LOCALIZE[31811]",64,157,622,45,23,"CB1Track")
    face += label(31869,64,237,626,42,21,"CB1Muted")
    face += img("Menu",65,285,23,36,"CB1Text",aspect="keep")
    face += label("$LOCALIZE[31870]   ›   $LOCALIZE[31705]",103,282,585,46,22,"CB1Text")
    sample = backdrop()+rails(5,False)
    sample += capsule(226,15,260,32,"44FFFFFF")+capsule(230,19,80,24,"F2FFFFFF")
    for x in (320,398):
        sample += capsule(x,28,63,5,"DFFFFFFF")
    sample += img("ed-rim",0,0,712,401)
    face += group(sample+appear(30),x=742,y=89,w=712,h=401)
    for cid, title, y in ((80,31913,371),(81,31914,450)):
        button = btn(cid,title,64,y,594,66,"",nav(161-cid,161-cid,161-cid,161-cid),
                     align="center",size=23,color="CB1Text",focus="CB1FocusText")
        for state, tint in (("focus","CB1Focus"),("nofocus","12FFFFFF")):
            button = button.replace(f"<texture{state}/>",
                f'<texture{state} border="18" colordiffuse="{tint}">abyss/ed-r18.png</texture{state}>')
        face += button
    face += ('<animation type="WindowOpen" condition="!Skin.HasSetting(Abyss.Reduce)">'
             '<effect type="slide" start="0,14" end="0,0" time="226" tween="cubic" easing="out"/>'
             '<effect type="fade" start="0" end="100" time="165"/></animation>'
             '<animation effect="fade" start="100" end="0" time="114">WindowClose</animation>')
    return window(80,bg+group(face,x=205,y=250,w=1510,h=580))
