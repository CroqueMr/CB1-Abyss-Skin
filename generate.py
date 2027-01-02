# SPDX-License-Identifier: GPL-2.0-or-later
"""Build the common skin against the supplied Estuary source tree."""
import json
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

import broadcast
import forecast
import cinema
import customise
import rails
import transport
from abyss.views import PAGES, WINDOWS
import variant
import palettes
import layout
import preferences
import library
import favourites
import media
import playback
import scene
import series_view
import windows
import sheets
import surfaces

STRINGS = [
    ("Continue watching", "Reprendre la lecture"),
    ("Next episodes", "Prochains épisodes"),
    ("Recently added movies", "Films ajoutés récemment"),
    ("Discover", "À découvrir"),
    ("Recently added albums", "Albums ajoutés récemment"),
    ("Configure skin", "Configurer l’habillage"),
    ("All sections", "Toutes les rubriques"),
    ("Customise sections", "Personnaliser les rubriques"),
    ("Animations", "Animations"),
    ("Smooth", "Fluides"),
    ("Reduced", "Réduites"),
    ("Restore defaults", "Rétablir les réglages par défaut"),
    ("Reset CB1 Abyss settings?", "Réinitialiser les réglages de CB1 Abyss ?"),
    ("Apply", "Appliquer"),
    ("Top tabs", "Onglets du haut"),
    ("Playback rows", "Bandeau de lecture"),
    ("Fixed", "Fixe"),
    ("Recent TV shows", "Séries récentes"),
    ("OK   Show or hide       ← / →   Move", "OK   Afficher ou masquer       ← / →   Déplacer"),
    ("Discard pending changes?", "Abandonner les modifications ?"),
    ("CB1 Abyss options", "Options CB1 Abyss"),
    ("TV guide", "Guide TV"),
    ("Collections", "Collections"),
    ("Music videos", "Clips musicaux"),
    ("Photos", "Photos"),
    ("Power", "Éteindre"),
    ("Play queue", "File de lecture"),
    ("System information", "Informations système"),
    ("Power options", "Alimentation"),
    ("Reset skin?", "Réinitialiser l’habillage ?"),
    ("The top tabs and playback rows will return to their defaults. Your favourites and progress will be kept.",
     "Les onglets du haut et le bandeau de lecture retrouveront leurs réglages par défaut. Vos favoris et votre progression seront conservés."),
    ("Reset", "Réinitialiser"),
    ("Cast", "Distribution"),
    ("More like this", "À voir aussi"),
    ("More actions", "Autres actions"),
    ("TV shows", "Séries"),
    ("Sort by", "Trier par"),
    ("Genre", "Genre"),
    ("Back", "Retour"),
    ("Directed by", "Réalisation"),
    ("Seasons", "Saisons"),
    ("Synopsis", "Synopsis"),
    ("Hide a genre to make room for another.", "Masquez un genre pour en afficher un autre."),
    ("Animation", "Dessins animés"),
    ("Results", "Résultats"),
    ("In your library", "Dans la médiathèque"),
    ("Collection", "Collection"),
    ("Tracks", "Pistes"),
    ("Choose a version", "Choisir la version"),
    ("Source", "Source"),
    ("Video", "Vidéo"),
    ("CB1 theme", "Thème CB1"),
    ("Home rows", "Bandeau d’accueil"),
    ("Carousel", "Carrousel"),
    ("Scroller", "Scroller"),
    ("One row at a time. The artwork stays large.",
     "Une rangée à la fois. Le décor reste en grand."),
    ("Move down to shrink the artwork and see two rows.",
     "Descendez pour réduire le décor et voir deux rangées."),
    ("Choose how to browse your categories.", "Choisissez comment parcourir vos catégories."),
    ("In both modes, press Up on the first row or Back on any row to reach the tabs.",
     "Dans les deux modes, Haut depuis la première rangée ou Retour depuis n’importe quelle rangée ramène aux onglets."),
    ("Who’s watching?", "Qui regarde ?"),
    ("More", "Plus"),
    ("About", "À propos"),
]

# Home row picker, also shown by the first-run wizard.
ROW_STRINGS = {
    "de_de": ("Startseitenzeilen", "Karussell", "Scroller",
              "Jeweils eine Zeile. Das Hintergrundbild bleibt groß.",
              "Nach unten gehen, um zwei Zeilen anzuzeigen.",
              "Wie möchtest du deine Kategorien durchsuchen?",
              "In beiden Modi gelangst du mit Hoch in der ersten Zeile oder jederzeit mit Zurück zu den Tabs.", "Wer schaut zu?", "Mehr", "Über"),
    "es_es": ("Filas de inicio", "Carrusel", "Desplazamiento",
              "Una fila a la vez. La imagen se mantiene grande.",
              "Baja para reducir la imagen y ver dos filas.",
              "Elige cómo recorrer las categorías.",
              "En ambos modos, vuelve a las pestañas con Arriba en la primera fila o Atrás en cualquier fila.", "¿Quién está viendo?", "Más", "Acerca de"),
    "hu_hu": ("Kezdőlap sorai", "Körhinta", "Görgetés",
              "Egyszerre egy sor. A háttérkép nagy marad.",
              "Lefelé lépve a kép kisebb lesz, és két sor látszik.",
              "Válaszd ki, hogyan böngészel a kategóriák között.",
              "Mindkét módban az első sorból a Fel, bármelyik sorból a Vissza gombbal térhetsz vissza a fülekhez.", "Ki nézi?", "Továbbiak", "Névjegy"),
    "it_it": ("Righe della home", "Carosello", "Scorrimento",
              "Una riga alla volta. Lo sfondo resta grande.",
              "Scendi per ridurre lo sfondo e vedere due righe.",
              "Scegli come sfogliare le categorie.",
              "In entrambe le modalità, torna alle schede con Su dalla prima riga o Indietro da qualsiasi riga.", "Chi sta guardando?", "Altro", "Informazioni"),
    "nl_nl": ("Rijen op startscherm", "Carrousel", "Scrollen",
              "Eén rij tegelijk. De achtergrond blijft groot.",
              "Ga omlaag om het beeld te verkleinen en twee rijen te zien.",
              "Kies hoe je door de categorieën wilt bladeren.",
              "In beide modi ga je met Omhoog op de eerste rij of Terug op elke rij naar de tabbladen.", "Wie kijkt er?", "Meer", "Over"),
    "pl_pl": ("Wiersze na start", "Karuzela", "Przewijanie",
              "Jeden wiersz naraz. Tło pozostaje duże.",
              "Przejdź w dół, by zmniejszyć obraz i zobaczyć dwa wiersze.",
              "Wybierz sposób przeglądania kategorii.",
              "W obu trybach wrócisz do zakładek strzałką w górę w pierwszym wierszu lub przyciskiem Wstecz.", "Kto ogląda?", "Więcej", "Informacje"),
    "ru_ru": ("Ряды на главной", "Карусель", "Прокрутка",
              "Один ряд. Изображение остаётся крупным.",
              "Нажмите вниз, чтобы уменьшить фон и увидеть два ряда.",
              "Выберите способ просмотра категорий.",
              "В обоих режимах нажмите «Вверх» в первом ряду или «Назад» в любом ряду, чтобы вернуться к вкладкам.", "Кто смотрит?", "Ещё", "О программе"),
}


def write(folder, name, xml):
    doc = ET.fromstring(xml)
    ET.indent(doc, space="  ")
    ET.ElementTree(doc).write(folder / (name + ".xml"), encoding="UTF-8", xml_declaration=True)


def build(base, dest):
    if base.resolve() == dest.resolve() or dest.name != variant.ID:
        raise ValueError("Expected a separate destination named for this variant")
    shutil.copytree(base, dest, dirs_exist_ok=True)
    shutil.copytree(Path(__file__).parent / "abyss", dest, dirs_exist_ok=True)
    variant.prepare(dest)
    xml = dest / "xml"
    playlists = dest / "playlists"
    playlists.mkdir(exist_ok=True)
    (playlists / "abyss_recent_shows.xsp").write_text(
        '<smartplaylist type="tvshows"><name>CB1 Abyss</name><match>all</match>'
        '<order direction="descending">dateadded</order></smartplaylist>', encoding="utf-8")
    resume = ET.parse(playlists / "inprogress_movies.xsp")
    for limit in resume.findall("limit"):
        resume.getroot().remove(limit)
    resume.write(playlists / "inprogress_movies.xsp", encoding="utf-8")
    resume.getroot().set("type", "episodes")
    resume.find("name").text = "In-progress episodes"
    resume.write(playlists / "abyss_resume_episodes.xsp", encoding="utf-8")
    font = xml / "Font.xml"
    fonts = "".join(f"<font><name>abyss{size}</name><filename>NotoSans-Regular.ttf</filename>"
                    f"<size>{size}</size></font>" for size in (15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 34, 36, 39, 42, 43, 45, 46, 53, 55))
    fonts += "<font><name>abyssTab</name><filename>AbyssTabs.ttf</filename><size>18</size></font>"
    fonts += "<font><name>abyssSection</name><filename>AbyssTabs.ttf</filename><size>21</size></font>"
    fonts += "<font><name>abyssSectionIntl</name><filename>NotoSans-Regular.ttf</filename><size>21</size><style>bold</style></font>"
    # Kodi resolves font includes at skin load and after language changes.
    # Do not replace Latin faces or force a different user font setting.
    cjk = ("String.StartsWith(System.Language,Chinese) | String.IsEqual(System.Language,Japanese)"
           " | String.IsEqual(System.Language,Korean)")
    defs_font = ('<include name="AbyssNativeFonts">' + fonts + '</include>'
                 '<include name="AbyssCJKFonts">' + fonts.replace("NotoSans-Regular.ttf", "arial.ttf").replace("AbyssTabs.ttf", "arial.ttf") + '</include>')
    use_fonts = (f'<include condition="![{cjk}]">AbyssNativeFonts</include>'
                 f'<include condition="{cjk}">AbyssCJKFonts</include>')
    editor_defs, editor_use = customise.editor_fonts()
    defs_font += editor_defs
    use_fonts += editor_use
    # Explicit Arial also covers mixed-language titles in a Latin interface.
    tree = ET.parse(font, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    for group in tree.findall("fontset"):
        if group.get("id") == "Arial":
            for face in ("AbyssCJKFonts", "EditorCJK"):
                ET.SubElement(group, "include").text = face
        else:
            group.extend(ET.fromstring(f"<includes>{use_fonts}</includes>"))
    tree.write(font, encoding="utf-8", xml_declaration=True)
    for lang in ("en_gb", "fr_fr", "fr_ca", *ROW_STRINGS):
        po = dest / "language" / ("resource.language." + lang) / "strings.po"
        if not po.exists():
            continue
        if lang in ("fr_fr", "fr_ca"):
            # Fill the missing Estuary translation without overriding a later translation.
            empty = 'msgctxt "#31597"\nmsgid "Player info"\nmsgstr ""'
            catalog = po.read_text(encoding="utf-8")
            if empty in catalog:
                po.write_text(catalog.replace(empty, empty[:-1] + 'Informations de lecture"'), encoding="utf-8")
        with po.open("a", encoding="utf-8") as file:
            for i, (en, fr) in enumerate(STRINGS, 31700):
                if lang in ROW_STRINGS:
                    if not 31752 <= i <= 31761:
                        continue
                    text = ROW_STRINGS[lang][i - 31752]
                else:
                    text = fr if lang.startswith("fr") else ""
                tr = json.dumps(text, ensure_ascii=False)
                file.write(f'\nmsgctxt "#{i}"\nmsgid "{en}"\nmsgstr {tr}\n')
            translations = favourites.TEXT["fr_fr" if lang == "fr_ca" else lang]
            for i, en in enumerate(favourites.TEXT["en_gb"]):
                text = "" if lang == "en_gb" else translations[i]
                tr = json.dumps(text, ensure_ascii=False)
                file.write(f'\nmsgctxt "#{i + 31763}"\nmsgid "{en}"\nmsgstr {tr}\n')
            for i, en in enumerate(media.TEXT["en_gb"], 31768):
                tr = media.TEXT["fr_fr" if lang == "fr_ca" else lang][i-31768]
                text = json.dumps("" if lang == "en_gb" else tr, ensure_ascii=False)
                file.write(f'\nmsgctxt "#{i}"\nmsgid "{en}"\nmsgstr {text}\n')
            for i, en in enumerate(broadcast.TEXT["en_gb"], 31784):
                tr = broadcast.TEXT["fr_fr" if lang == "fr_ca" else lang][i-31784]
                text = json.dumps("" if lang == "en_gb" else tr, ensure_ascii=False)
                file.write(f'\nmsgctxt "#{i}"\nmsgid "{en}"\nmsgstr {text}\n')
    video = library.gallery(base / "xml")
    write(xml, "MyVideoNav", media.video(ET.fromstring(video)))
    write(xml, "Custom_1126_Shows", library.show_gallery(video))
    write(xml, "Custom_1129_Favourites", favourites.page())
    write(xml, "Custom_1130_FavouriteTypes", favourites.menu())
    write(xml, "DialogVideoInfo", library.details(base / "xml"))
    write(xml, "DialogSelect", library.select_dialog(base / "xml"))
    variant.video(base, dest, write)
    defs = {f"Time{ms}": f'<scrolltime tween="circle" easing="out">{ms}</scrolltime>'
            for ms in (58, 90, 105, 110, 113, 115, 130, cinema.ROW_MS, cinema.RAIL_MS)}
    defs.update({f"Fade{ms}": f"<fadetime>{ms}</fadetime>" for ms in (125, 220)})
    for active in sorted(cinema.HEADER_IDS.keys() - {0, 9}):
        ribbon = cinema.header(active, 8370, defs)
        if active in cinema.FOLDER_TABS:
            gate = f"String.IsEqual(Window.Property(Abyss.OpenShortcut),{cinema.FOLDER_TABS[active]})"
            down = ('<ondown condition="Control.IsVisible(51) | Control.IsVisible(50)">8370</ondown>'
                    '<ondown condition="!Control.IsVisible(51) + !Control.IsVisible(50)">8374</ondown>')
            defs[f"FolderHeader{active}"] = cinema.group(
                ribbon.replace("<ondown>8370</ondown>", down), gate, cid=cinema.HEADER_IDS[active]+9)
    guide_top = cinema.header(9, 8370, defs)
    defs["SortMenu"] = library.sort_menu()
    defs["PaletteMenu"] = library.palette_menu()
    defs["SectionLatin"] = "<font>abyssSection</font>"
    defs["SectionDefault"] = "<font>abyssSectionIntl</font>"
    defs["TabLatin"] = "<font>abyssTab</font>"
    defs["TabDefault"] = "<font>abyss18</font>"
    scene.detail_tabs(defs)
    write(xml, "Home", cinema.home(defs))
    for page, ident in WINDOWS.items():
        write(xml, f"Custom_{ident}_{page}Rails", cinema.home(defs,page))
    for name in ("DialogButtonMenu", "Custom_1107_SearchDialog"):
        write(xml, name, preferences.commands(base / "xml", name, "Search" in name))
    # Kodi's directory providers resolve asynchronously. Only repair missing
    # focus while a window with library rails owns input.
    timers = ET.parse(base / "xml/Timers.xml").getroot()
    transport.install(xml,timers)
    transport.header_timers(timers, cinema.HEADER_IDS.values())
    seek_includes = variant.seek(timers)
    timer = ET.SubElement(timers, "timer")
    ET.SubElement(timer, "name").text = "abyssnav"
    ET.SubElement(timer, "start").text = "String.IsEmpty(Window(Home).Property(Abyss.NavReady))"
    ET.SubElement(timer, "stop").text = "!String.IsEmpty(Window(Home).Property(Abyss.NavReady))"
    # A newly focused item must not replay the entrance during navigation.
    rail_windows = "[Window.IsActive(home) | " + " | ".join(f"Window.IsActive({wid})" for wid in WINDOWS.values()) + "]"
    entry = ET.SubElement(timers, "timer")
    ET.SubElement(entry, "name").text = "abyssentry"
    ET.SubElement(entry, "start").text = (
        "!String.IsEmpty(Window(Home).Property(Abyss.Entry)) + "
        "[Integer.IsGreater(ListItem.CurrentItem,0) | Control.IsVisible(515) | Control.HasFocus(8100) | "
        "Control.HasFocus(8101) | ControlGroup(8102).HasFocus | Control.HasFocus(8103)]")
    ET.SubElement(entry, "onstart").text = "SetProperty(Abyss.EntryIndex,$INFO[ListItem.CurrentItem],home)"
    ET.SubElement(entry, "stop").text = (
        f"!{rail_windows} | Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(abyssentry),1) | "
        "Control.HasFocus(8100) | Control.HasFocus(8101) | ControlGroup(8102).HasFocus | Control.HasFocus(8103) | "
        "Container(510).OnNext | Container(510).OnPrevious | "
        "[Integer.IsGreater(Window(Home).Property(Abyss.EntryIndex),0) + "
        "!Integer.IsEqual(ListItem.CurrentItem,Window(Home).Property(Abyss.EntryIndex))]")
    ET.SubElement(entry, "onstop").text = "ClearProperty(Abyss.Entry,home)"
    ET.SubElement(entry, "onstop").text = "ClearProperty(Abyss.EntryIndex,home)"
    for cid, check in [(516, "Control.IsVisible(515) + String.IsEmpty(System.CurrentControlID)"),
                       (510, "!Control.IsVisible(515) + Integer.IsGreater(Container(510).NumItems,0) + "
                             "[String.IsEmpty(System.CurrentControlID) | Control.HasFocus(516)]")]:
        timer = ET.SubElement(timers, "timer")
        ET.SubElement(timer, "name").text = f"AbyssHomeFocus{cid}"
        start = rail_windows + " + !System.HasActiveModalDialog + " + check
        ET.SubElement(timer, "start").text = start
        ET.SubElement(timer, "stop").text = f"![{start}]"
        ET.SubElement(timer, "onstart").text = f"SetFocus({cid})"
    media.focus_timer(timers)
    forecast.focus_timers(timers)
    if variant.HIDE_PENDING_PARENT:
        timer = ET.SubElement(timers, "timer")
        ET.SubElement(timer, "name").text = "abysslibraryparent"
        start = "Window.IsActive(videos) + !System.HasActiveModalDialog + Container.HasParent"
        ET.SubElement(timer, "start").text = start
        ET.SubElement(timer, "stop").text = f"![{start}]"
    timer = ET.SubElement(timers, "timer")
    # Kodi can replace the selected video inside the existing info dialog.
    ET.SubElement(timer, "name").text = "AbyssNewVideo"
    start = ("Window.IsActive(movieinformation) + !String.IsEmpty(ListItem.DBID) + "
             "[!String.IsEqual(Window(movieinformation).Property(Abyss.Kind),ListItem.DBType) | "
             "!String.IsEqual(Window(movieinformation).Property(Abyss.Media),ListItem.DBID)]")
    ET.SubElement(timer, "start").text = start
    ET.SubElement(timer, "stop").text = f"![{start}]"
    for action in scene.details_actions():
        ET.SubElement(timer, "onstart").text = action
    # The episode provider is asynchronous. Do not select an empty container
    # or steal focus back after the user has left the episodes tab.
    timer = ET.SubElement(timers, "timer")
    ET.SubElement(timer, "name").text = "AbyssOpenEpisodes"
    start = ("Window.IsActive(movieinformation) + Control.HasFocus(5106) + "
             "String.IsEqual(Window(movieinformation).Property(Abyss.OpenEpisodes),1) + "
             "Control.IsVisible(5104) + " + series_view.AVAILABLE)
    ET.SubElement(timer, "start").text = start
    ET.SubElement(timer, "stop").text = f"![{start}]"
    ET.SubElement(timer, "onstart").text = "ClearProperty(Abyss.OpenEpisodes,movieinformation)"
    ET.SubElement(timer, "onstart").text = "SetFocus(5104)"
    timer = ET.SubElement(timers, "timer")
    ET.SubElement(timer, "name").text = "AbyssRestoreTab"
    # MyVideoNav shares a window across tabs. Even a hidden ribbon can report
    # its children as visible, so check the group before focusing its anchor.
    # TV and radio also share a layout with two separate ribbon groups.
    shared = "[Window.IsActive(videos) | Window.IsActive(tvchannels) | Window.IsActive(radiochannels)]"
    anchors = {base + 3: f"[{shared} + Control.IsVisible({base+9})] | "
                         f"[!{shared} + Control.IsVisible({base+3})]"
               for base in sorted(set(cinema.HEADER_IDS.values()))}
    visible_tabs = " | ".join(anchors.values())
    start = ("String.IsEqual(Window(Home).Property(Abyss.ReturnSettings),true) + "
             f"!System.HasActiveModalDialog + [{visible_tabs}]")
    ET.SubElement(timer, "start").text = start
    ET.SubElement(timer, "stop").text = f"![{start}]"
    for cid, visible in anchors.items():
        ET.SubElement(timer, "onstart", condition=visible).text = f"SetFocus({cid})"
    ET.SubElement(timer, "onstart").text = "ClearProperty(Abyss.ReturnSettings,home)"
    write(xml, "Timers", ET.tostring(timers, encoding="unicode"))
    file = xml / "Includes.xml"
    includes = "".join(f'<include name="Abyss{key}">{body}</include>' for key, body in defs.items())
    includes += cinema.header_variables() + cinema.background_variable() + rails.history(playlists) + "".join(cinema.neighbors(p) for p in PAGES) + library.title_variable() + scene.variables() + series_view.variables()
    includes += defs_font + palettes.header_colors() + palettes.category_focus() + customise.editor_variables()
    includes += favourites.variables() + media.variables()
    includes += layout.plot_variables(len(cinema.ROWS)) + seek_includes
    file.write_text(file.read_text(encoding="utf-8").replace("</includes>", includes + "</includes>"), encoding="utf-8")
    config = {zone: {entry[0]: [entry[1], True] for entry in entries}
              for zone, entries in [("Tab", cinema.TABS), ("Row", cinema.STANDARD_ROWS)]}
    # Serialize the same drawing inputs used by the skin, not a second palette.
    config["Flat"] = {name: palettes.flat(name) for name in palettes.NAMES}
    config["Flat"]["Grey"] = palettes.FLAT_GREY
    config["Backdrop"] = {name: {k: v for k, v in palettes.colors(name).items()
                                 if k in ("Base", "SurfaceTint")} for name in palettes.NAMES}
    (dest / "sections.json").write_text(json.dumps(config), encoding="utf-8")
    editor = dest / "resources/skins/Default/1080i"
    editor.mkdir(parents=True, exist_ok=True)
    write(editor, "AbyssSections", preferences.editor())
    write(xml, "SkinSettings", preferences.skin())
    write(xml, "Custom_1125_Appearance", preferences.skin(dialog=True))
    write(xml, "Custom_1127_HomeRows", preferences.home_rows())
    write(xml, "Custom_1122_Reset", preferences.reset())
    preferences.accounts(xml)
    write(xml, "Settings", preferences.settings())
    write(xml, "SettingsCategory", preferences.categories())
    write(xml, "Custom_1120_Abyss", preferences.drawer())
    write(xml, "Custom_1121_Sections", preferences.all_sections())
    write(xml, "Custom_1123_Options", preferences.options(base / "xml"))
    windows.apply(xml, write)
    variant.system(xml, write)
    for view in (sheets.search, sheets.cast, sheets.versions, sheets.collection, sheets.album):
        write(editor, "Abyss" + view.__name__.title(), view())
    playback.music(xml)
    surfaces.apply(xml, editor)
    sheets.guide(xml, guide_top)
    customise.translations(dest)
    write(editor, "InkConfigure", customise.editor())
    write(editor, "InkStart", customise.first_layout())
    broadcast.apply(xml, write)
    write(xml, "MyWeather", forecast.page())
    # Only skip the drop if the outgoing page actually displayed our tabs.
    for name, ids in (("MyVideoNav", (8109, 8509, 8609, 8709, 8809, 8909)), ("MyFavourites", (8109,)),
                      ("Custom_1129_Favourites", (8109,)), ("AddonBrowser", (8509,)),
                      ("Custom_1126_Shows", (51,)), ("MyPVRGuide", (50,))):
        path = xml / (name + ".xml")
        doc = ET.parse(path)
        shown = " | ".join(f"Control.IsVisible({cid})" for cid in ids)
        ET.SubElement(doc.getroot(), "onunload", condition=f"Window.Next(home) + [{shown}]").text = (
            "SetProperty(Abyss.QuickHome,1,home)")
        doc.write(path, encoding="UTF-8", xml_declaration=True)
    variant.finish(dest)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
