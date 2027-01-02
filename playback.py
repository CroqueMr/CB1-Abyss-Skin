# SPDX-License-Identifier: GPL-2.0-or-later
"""Skin the music OSD using Kodi's native controls."""
from xml.etree import ElementTree as ET

from layout import GREEN, WHITE, btn, control, group, header_clock, img, label, nav, tab_type, tag, window


def music(xml):
    """Reuse the OSD and its focus graph, including the radio and timeshift controls."""
    standard = "!MusicPlayer.Content(LiveTV)"
    canvas = img("colors/white.png", 0, 0, 1920, 1080, "CB1Bottom")
    canvas += img("sheet-wash", 0, 0, 1920, 1080, "CB1Top")
    canvas += img("disc-light", 0, 0, 1920, 1080, "91FFFFFF")
    canvas += img("kodi-white", 94, 70, 142, 36, aspect="keep")
    canvas += img("ChevronRight", 250, 79, 19, 19, "CB1Muted")
    canvas += label(2, 294, 58, 1100, 60, 25)
    canvas += header_clock(right=1820, y=64)
    # A panel-sized (2:1) diffuse mask stretches the four corners on an LP.
    # A real cover owns its whole silhouette, including transparent pixels.
    missing = "[String.IsEmpty(MusicPlayer.Cover) | String.EndsWith(MusicPlayer.Cover,DefaultAlbumCover.png)]"
    canvas += img("corner", 135, 218, 650, 650, "CB1Panel", missing, border=16)
    canvas += img("Disc3", 348, 431, 224, 224, "CB1Muted", missing)
    canvas += control("image", 135, 218, 650, 650,
                      f'<visible>!{missing}</visible>'
                      '<texture diffuse="abyss/sleeve-mask.png">$INFO[MusicPlayer.Cover]</texture>'
                      '<aspectratio align="center" aligny="center">keep</aspectratio><fadetime>178</fadetime>'
                      '<animation type="WindowOpen" condition="!Skin.HasSetting(Abyss.Reduce)">'
                      '<effect type="slide" start="-18,0" end="0,0" time="216" tween="cubic" easing="out"/>'
                      '<effect type="fade" start="0" end="100" time="135"/></animation>')
    canvas += img("AudioWaveform", 892, 259, 30, 30, "CB1Tool")
    queued = "Integer.IsGreater(Playlist.Position(music),0) + Integer.IsGreater(Playlist.Length(music),0)"
    canvas += label("$LOCALIZE[559]    $INFO[Playlist.Position(music)]$INFO[Playlist.Length(music), / ]",
                    940, 243, 830, 64, 22, "CB1Muted", test=queued)
    canvas += label(2, 940, 243, 830, 64, 22, "CB1Muted", test=f"![{queued}]")
    canvas += label("[B]$INFO[MusicPlayer.Title][/B]", 892, 310, 888, 98, 55, extra="<scroll>true</scroll>")
    canvas += label("$INFO[MusicPlayer.Artist]", 892, 416, 888, 69, 34)
    canvas += label("$INFO[MusicPlayer.Album]$INFO[MusicPlayer.Year,    ·    ]", 892, 480, 888, 62, 25, "CB1Muted")
    track_left, track_y, track_width, track_height = 897, 591, 882, 6
    canvas += control("progress", track_left, track_y, track_width, track_height, '<texturebg colordiffuse="44FFFFFF">colors/white.png</texturebg>'
                      '<midtexture colordiffuse="CB1Track">colors/white.png</midtexture>'
                      '<lefttexture/><righttexture/><overlaytexture/><info>Player.Progress</info>')
    canvas += label("$INFO[Player.Time]", 897, 603, 250, 48, 21)
    canvas += label("$INFO[Player.Duration]", 1529, 603, 250, 48, 21, "CB1Text", "right")
    canvas += img("colors/white.png", 892, 761, 894, 1, "CB1Rule")
    following = label(209, 892, 775, 797, 42, 19, "CB1Muted")
    for offset, x in ((1, 892), (2, 1342)):
        prefix = f"MusicPlayer.Offset({offset})."
        art = img("Disc3", x+14, 845, 54, 54, "CB1Muted")
        art += img(f"$INFO[{prefix}Cover]", x, 831, 82, 82, aspect="keep", mask="round-mask",
                   extra="<fadetime>146</fadetime>")
        art += label(f"$INFO[{prefix}Title]", x+103, 829, 327, 43, 22)
        art += label(f"$INFO[{prefix}Artist]", x+103, 873, 327, 39, 19, "CB1Muted")
        following += group(art, f"!String.IsEmpty({prefix}Title)")
    canvas += group(following, "!String.IsEmpty(MusicPlayer.Offset(1).Title)")
    canvas += img("Disc3", 135, 981, 27, 27, "CB1Muted")
    canvas += label("$INFO[MusicPlayer.Genre]", 181, 962, 580, 65, 20, "CB1Muted")
    canvas += label("[UPPERCASE]$INFO[MusicPlayer.Codec][/UPPERCASE]$INFO[MusicPlayer.BitsPerSample,   ·   , bit]"
                    "$INFO[MusicPlayer.SampleRate,   ·   , kHz]$INFO[MusicPlayer.Channels,   ·   ]",
                    890, 962, 895, 65, 20, "CB1Muted", "right")
    includes = xml / "Includes.xml"
    doc = ET.parse(includes)
    layout = ET.SubElement(doc.getroot(), "include", name="AbyssRecord")
    layout.append(ET.fromstring(group(canvas, standard)))
    visualisation = xml / "MusicVisualisation.xml"
    view = ET.parse(visualisation)
    # The native metadata group already carries the original transitions.
    info = view.find("controls/control[last()]")
    if info.find("height") is None or info.find("bottom") is None:
        raise ValueError("Unexpected music window")
    info.find("height").text = "1080"
    for old in info.findall("control"):
        ET.SubElement(old, "visible").text = "MusicPlayer.Content(LiveTV)"
    # The native metadata drawer slides off the left before the destination
    # window opens. Keep it for radio and present the album on a steady layer.
    record = ET.SubElement(view.find("controls"), "control", type="group")
    ET.SubElement(record, "visible").text = standard
    ET.SubElement(record, "include").text = "AbyssRecord"
    view.write(visualisation, encoding="utf-8", xml_declaration=True)

    music_osd = xml / "MusicOSD.xml"
    osd = ET.parse(music_osd)
    # Keep Kodi's original coordinates for radio and add no focusable control.
    def place(node, prop, value):
        old = node.find(prop)
        position = list(node).index(old)
        node.remove(old)
        name = "AbyssMusic" + node.get("id") + prop.title()
        for suffix, condition, size in (("Radio", "MusicPlayer.Content(LiveTV)", old.text),
                                        ("Music", standard, str(value))):
            template = ET.SubElement(doc.getroot(), "include", name=name + suffix)
            ET.SubElement(template, prop).text = size
            node.insert(position, ET.fromstring(f'<include condition="{condition}">{name+suffix}</include>'))
    bar = osd.find(".//control[@id='200']")
    # Six native 76px slots per bank. Preserve every action and effect.
    for cid in (201, 202):
        place(bar.find(f"control[@id='{cid}']"), "itemgap", 0)
    place(bar, "bottom", 331)
    place(bar.find("control[@id='201']"), "left", 864)
    place(bar.find("control[@id='201']"), "width", 456)
    place(bar.find("control[@id='202']"), "right", 126)
    place(bar.find("control[@id='202']"), "width", 456)
    ET.SubElement(bar.find("control[@type='label']"), "visible").text = "MusicPlayer.Content(LiveTV)"
    # The progress bar is in the full-screen window. The thumb lives in
    # a bottom-anchored OSD group and Kodi scales it by the bar texture.
    seek_group = osd.find(".//control[@type='slider'][action='seek']/..")
    origin = 1080 - int(seek_group.findtext("bottom")) - int(seek_group.findtext("height"))
    for slider in seek_group.findall("control[@type='slider'][action='seek']"):
        if "!Control.HasFocus(87)" in slider.findtext("visible"):
            slider.find("height").text = "16"
            nib = slider.find("textureslidernib")
            nib.text = "abyss/nub.png"
            nib.set("colordiffuse", "CB1Track")
            slider.find("texturesliderbar").text = nib.text
        height = int(slider.findtext("height"))
        slider.find("top").text = str(track_y + (track_height - height) // 2 - origin)
        slider.find("left").text = str(track_left)
        slider.find("width").text = str(track_width)
    osd.write(music_osd, encoding="utf-8", xml_declaration=True)
    doc.write(includes, encoding="utf-8", xml_declaration=True)
    seek = xml / "DialogSeekBar.xml"
    doc = ET.parse(seek)
    ET.SubElement(doc.getroot(),"visible").text = "![Window.IsActive(visualisation) + !MusicPlayer.Content(LiveTV) + [Window.IsActive(musicosd) | Player.ShowInfo]]"
    doc.write(seek, encoding="utf-8", xml_declaration=True)
