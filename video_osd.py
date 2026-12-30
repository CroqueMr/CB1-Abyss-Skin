# SPDX-License-Identifier: GPL-2.0-only
"""Abyss transport for standard Kodi, adapted from LibreELEC × CB1 R3.0.0."""
from xml.etree import ElementTree as ET

from layout import btn, control, group, img, label, nav, tab_type, window


def osd(base):
    src = ET.parse(base / "VideoOSD.xml")
    bar = src.find(".//control[@id='200']/..")
    timeline = bar.find("control[@id='6000']")
    # Native timeshift uses the full-width track defined by DialogSeekBar.
    timeline.find("top").text = "960"
    # The complete overlay now enters as a unit. Retain the native PVR actions.
    for animation in timeline.findall("animation"):
        timeline.remove(animation)
    for slider in timeline.findall("control[@type='slider']"):
        if slider.findtext("action") != "seek":
            continue
        slider.find("left").text = "211"
        slider.find("width").text = "1498"
        selected = slider.findtext("visible").startswith("Control.HasFocus(87)")
        slider.find("top").text = "-53" if selected else "-47"
        slider.find("height").text = "38" if selected else "26"
        for key in ("textureslidernib", "textureslidernibfocus"):
            slider.find(key).set("colordiffuse", "CB1Track" if selected else "CB1Text")
            slider.find(key).text = "abyss/nub.png"
    body = img("floor", 0, 478, 1920, 602)
    meta = "[B]$INFO[VideoPlayer.Title][/B]"
    has_logo = "!String.IsEmpty(Player.Art(clearlogo))"
    caption = img("$INFO[Player.Art(clearlogo)]", 0, 0, 296, 80, test=has_logo, aspect="keep")
    caption += label(meta, 0, 0, "auto", 72, 45, test="String.IsEmpty(Player.Art(clearlogo))",
                     extra="<scroll>true</scroll>")
    caption += label("$LOCALIZE[21396] $INFO[Player.Chapter] / $INFO[Player.ChapterCount]",
                     0,10,430,72,21,"CB1Muted",test="Player.ChapterCount")
    body += control("grouplist",86,831,1210,86,"<orientation>horizontal</orientation><itemgap>22</itemgap>"+caption)
    body += img("Pause",86,57,28,28,"CB1Text","Player.Paused")
    body += label(112,127,45,732,53,23,"CB1Text",test="Player.Paused")
    body += label("$INFO[Player.FinishTime(hh:mm),$LOCALIZE[31080] ]",1310,846,522,67,22,
                  "CB1Muted","right",test="!VideoPlayer.Content(livetv)")
    body += label("$INFO[Player.SeekTime]", 86, 900, 118, 52, 21, "CB1Text")
    body += label("$INFO[Player.Duration]", 1716, 900, 118, 52, 21, "CB1Text", "right")
    # Kodi supplies both the progress and the pointer position.
    body += control("progress", 211, 923, 1498, 6,
                    "<visible>Player.SeekEnabled</visible><info>Player.Progress</info>"
                    '<texturebg colordiffuse="60FFFFFF">colors/white.png</texturebg>'
                    '<midtexture colordiffuse="CB1Track">colors/white.png</midtexture>')
    body = group(body, "!VideoPlayer.Content(livetv)") + ET.tostring(timeline, encoding="unicode")
    icons = {600: "SkipBack", 601: "RotateCcw", 603: "Square", 606: "RotateCw", 607: "SkipForward",
             804: "Grid3X3", 70040: "Tv", 70041: "Calendar", 70042: "ListVideo", 70043: "Info", 70044: "History",
             70045: "BookOpen", 70046: "Captions", 70047: "Images", 70048: "Settings"}

    def transport(*args, **kwargs):
        button = ET.fromstring(btn(*args, **kwargs, surface="CB1Active"))
        button.find("texturefocus").set("colordiffuse", "CB1Track")
        button.find("focusedcolor").text = "FF07121F"
        if button.get("type") == "radiobutton":
            button.find("radiowidth").text = button.find("radioheight").text = "30"
            button.find("radioposy").text = "16"
            if not button.findtext("label"):
                button.find("radioposx").text = str((int(button.findtext("width")) - 30) // 2)
            for state in ("on", "off"):
                button.find(f"textureradio{state}focus").set("colordiffuse", "FF07121F")
        button.append(ET.fromstring('<animation effect="zoom" start="100" end="105" '
                                    'center="auto" time="135" tween="cubic" easing="out" '
                                    'condition="!Skin.HasSetting(Abyss.Reduce)">Focus</animation>'))
        return ET.tostring(button, encoding="unicode")

    def native(cid):
        item = src.find(f".//control[@id='{cid}']")
        actions = "".join(ET.tostring(elem, encoding="unicode") for elem in item
                          if elem.tag in ("onclick", "visible", "enable"))
        return transport(cid, "", 0, 0, 62, 62, "", "", icon=icons[cid], extra=actions)

    play = transport(602, "", 0, 0, 62, 62, "PlayerControl(Play)", nav(601, 606, 87, 0))
    for condition, icon in (("Player.Paused | Player.Forwarding | Player.Rewinding", "Play"),
                            ("!Player.Paused + !Player.Forwarding + !Player.Rewinding", "Pause")):
        play += img(icon, 16, 16, 30, 30, "FF07121F", f"[{condition}] + Control.HasFocus(602)")
        play += img(icon, 16, 16, 30, 30, "CB1Text", f"[{condition}] + !Control.HasFocus(602)")
    left = native(600) + native(601) + group(play, "Player.PauseEnabled", w=62, h=62, cid=698)
    left += native(606) + native(607) + native(603)
    record = src.find(".//control[@id='608']")
    for key, value in (("width", "62"), ("height", "62"), ("radiowidth", "54"),
                       ("radioheight", "54"), ("radioposx", "4"), ("radioposy", "4")):
        record.find(key).text = value
    record.find("animation").set("center", "31,31")
    record.find("texturenofocus").attrib.update(border="12", colordiffuse="CB1Active")
    record.find("texturenofocus").text = "abyss/corner.png"
    left += ET.tostring(record, encoding="unicode")
    right = "".join(native(i) for i in [804, 70040, 70041, 70042, 70043, 70044, 70045, 70046, 70047, 70048])
    strips = ""
    for cid, x, width, prev, nxt, items, align in (
            (201, 86, 458, 70048, 804, left, "left"),
            (202, 1178, 656, 608, 600, right, "right")):
        strips += control("grouplist", x, 985, width, 62, nav(prev, nxt, 87, 0) +
                          f"<orientation>horizontal</orientation><align>{align}</align><itemgap>4</itemgap>" + items, cid)
    body += group(strips, cid=200)
    motion = ('<animation type="WindowOpen" condition="!Skin.HasSetting(Abyss.Reduce)">'
              '<effect type="slide" start="0,15" end="0,0" time="152" tween="cubic" easing="out"/>'
              '<effect type="fade" start="0" end="100" time="152"/></animation>'
              '<animation type="WindowClose" condition="!Skin.HasSetting(Abyss.Reduce)">'
              '<effect type="slide" start="0,0" end="0,10" time="123"/>'
              '<effect type="fade" start="100" end="0" time="123"/></animation>')
    body = group(motion + tab_type(body), bar.findtext("visible"))
    return window(602, ET.tostring(src.find("controls/control"), encoding="unicode") +
                  '<include condition="Skin.HasSetting(touchmode)">TouchBackOSDButton</include>' + body,
                  extra='<onload condition="!Player.PauseEnabled">SetFocus(603)</onload><depth>DepthOSD</depth>')
