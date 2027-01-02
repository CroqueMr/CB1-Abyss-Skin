# SPDX-License-Identifier: GPL-2.0-or-later
"""Abyss library sheets, in the same 1080p coordinates as the home strip."""
from xml.etree import ElementTree as ET

import broadcast
import library
import scene
from cinema import RAIL_MS
from layout import btn, control, divider, glass, group, header_button, header_clock, img, label, motion, nav, tag, visible, window

FG, DIM, FOCUS = "CB1Text", "CB1Muted", "CB1FocusText"


def text(value, x, y, w, h, size=21, ink=FG, align="left", test="", bold=False):
    return label("[B]" + value + "[/B]" if bold else value, x, y, w, h, size, ink, align, test)


def row(w, h, focus, cid=None):
    if not focus:
        return ""
    return img("corner", 0, 0, w, h, "CB1Focus", f"Control.HasFocus({cid})" if cid else "", border=10)


def layouts(width, height, render):
    return "".join(f'<{kind} width="{width}" height="{height}">{render(active)}</{kind}>'
                   for kind, active in (("itemlayout", False), ("focusedlayout", True)))


def header(title, x, y, w, h, first, last, caption=""):
    result = img("$INFO[Window.Property(backdrop)]", 0, 0, "100%", "100%")
    result += img("colors/white.png", 0, 0, "100%", "100%", "9201040A")
    result += glass(x, y, w, h)
    result += text(title, x+46, y+28, w-148, 59, 34, bold=True)
    if caption:
        result += text(caption, x+280, y+33, w-428, 50, 20, DIM)
    result += btn(21, "", x+w-90, y+37, 42, 42, "", nav(first, first, last, first),
                  icon="X", color=DIM)
    return result + divider(x+46, y+103, w-92)


def search():
    body = header("$LOCALIZE[137]", 246, 211, 1428, 658, 101, 153)
    body += img("Search", 292, 357, 27, 27, DIM)
    body += text("$INFO[Window.Property(query)]", 340, 335, 625, 64, 30)
    body += btn(20, "", 986, 349, 43, 43, "", nav(21, 200, 21, 112), icon="X", color=DIM)
    body += img("colors/white.png",292,408,738,2,"CB1Track") + divider(1078, 341, 1, 485)
    body += text("$LOCALIZE[31744]", 1126, 344, 336, 50, 24, bold=True)
    body += text("$INFO[Container(200).NumItems]", 1492, 344, 123, 50, 20, DIM, "right")
    for pos in range(53):
        line,col=divmod(pos,12)
        span=1
        if line==4:
            col,span=[(0,2),(2,2),(4,4),(8,2),(10,2)][col]
        cid=101+pos
        x=292+col*62
        up=cid-12 if line else (20 if col>=10 else 21)
        if line==4:
            up=137+col
        down=cid+12 if line<3 else 149+(col//2 if col<4 else 2 if col<8 else col//2-1)
        if line==4:
            down=101+col
        left=cid-1 if col else cid
        right=cid+1 if col+span<12 else 200
        link=nav(left,right,up,down)
        width=span*62-7
        body+=control("button",x,437+line*64,width,57,link+
            f'<font>abyss{20 if line==4 else 25}</font><align>center</align><aligny>center</aligny>'
            '<textcolor>CB1Text</textcolor><focusedcolor>CB1FocusText</focusedcolor>'
            '<texturenofocus border="7" colordiffuse="CB1Active">abyss/corner.png</texturenofocus>'
            '<texturefocus border="8" colordiffuse="CB1Focus">abyss/corner.png</texturefocus>',cid)
    body += img("Keyboard",292,773,22,22,DIM)
    body += img("ArrowBigUp",309,711,22,22,FOCUS,"Control.HasFocus(149)")
    body += img("ArrowBigUp",309,711,22,22,FG,"!Control.HasFocus(149)")
    body += img("Delete",837,709,26,26,FOCUS,"Control.HasFocus(152)")
    body += img("Delete",837,709,26,26,FG,"!Control.HasFocus(152)")
    body += text("$INFO[Window.Property(layout)]",325,756,716,56,18,DIM)
    def hit(f):
        ink=FG
        active=img("corner",0,0,516,95,"CB1Active","!Control.HasFocus(200)",border=9) if f else ""
        return (active+row(516,95,f,200)+img("$INFO[ListItem.Art(thumb)]",15,13,121,68,test="String.IsEmpty(ListItem.Property(music))",aspect="scale",mask="still")
                +img("$INFO[ListItem.Art(thumb)]",41,13,68,68,test="!String.IsEmpty(ListItem.Property(music))",aspect="keep",mask="round-mask")
                +text("$INFO[ListItem.Label]",153,11,330,38,22,ink,bold=True)
                +text("$INFO[ListItem.Label2]",153,49,330,30,18,DIM)
                +img("ChevronRight",482,37,20,20,DIM))
    body+=control("list",1112,415,517,408,nav(112,21,21,21)+motion(210)+layouts(516,102,hit),200)
    body+=text("$LOCALIZE[284]",1126,422,485,50,21,DIM,test="Integer.IsEqual(Container(200).NumItems,0)")
    return window(101,body)


def cast():
    body=header("$LOCALIZE[31732]",300,176,1320,728,201,201,"$INFO[Window.Property(film)]")
    def actor(f):
        return (row(532,109,f,201)+img("$INFO[ListItem.Art(thumb)]",15,12,65,85,aspect="scale",mask="poster")
                +text("$INFO[ListItem.Label]",101,13,386,45,24,FOCUS if f else FG,bold=True)
                +text("$INFO[ListItem.Label2]",101,58,386,38,19,DIM)
                +img("ChevronRight",492,44,21,21,DIM))
    body+=control("list",347,312,532,545,nav(21,202,21,21)+motion(210)+layouts(532,109,actor),201)
    body+=divider(921,312,1,549)
    body+=img("$INFO[Container(201).ListItem.Art(thumb)]",969,312,154,207,aspect="scale",mask="poster")
    body+=text("$INFO[Container(201).ListItem.Label]",1155,355,419,77,32,bold=True)
    body+=text("$INFO[Container(201).ListItem.Label2]",1155,413,419,56,22,DIM)
    body+=text("$LOCALIZE[31745]",969,548,600,48,22,DIM,bold=True)
    def film(f):
        return (row(160,232,f,202)+img("$INFO[ListItem.Art(poster)]",5,5,150,222,aspect="scale",mask="poster")
                +text("$INFO[ListItem.Label2]",5,232,150,38,18,DIM,"center"))
    body+=control("list",964,601,516,301,nav(201,21,201,201)+'<orientation>horizontal</orientation>'
                  +motion(210)+layouts(172,300,film),202)
    return window(21,body)


def top(target):
    return (header_button(31, "ArrowLeft", 46, "", nav(32, 32, target, target))
            + header_button(32, "House", 104, "", nav(31, 31, target, target))
            + header_clock())


def collection():
    body=img("colors/white.png",0,0,"100%","100%","FF070A0F")
    body+=img("$INFO[Container(203).ListItem.Art(fanart)]",352,0,1568,882,aspect="scale",mask="detail-photo")
    body+=img("hero-shade",0,0,1920,1080)+img("floor",0,438,1920,642)+top(203)
    body+=img("$INFO[Container(203).ListItem.Art(clearlogo)]",99,456,493,119,aspect="keep")
    body+=text("$INFO[Container(203).ListItem.Label]",99,456,1020,119,42,
               test="String.IsEmpty(Container(203).ListItem.Art(clearlogo))",bold=True)
    from cinema import badge, format_badges, rating_badge, tile_art
    p="Container(203).ListItem"
    facts=badge("[UPPERCASE]$LOCALIZE[20338][/UPPERCASE]",62,"true",True)
    facts+=text(f"$INFO[{p}.Year]$INFO[{p}.Duration(hh:mm),    ]",0,0,"auto",46,18)
    facts+=text(f"$INFO[{p}.Genre]",0,0,"auto",46,18)
    body+=control("grouplist",99,572,1550,46,'<orientation>horizontal</orientation><itemgap>12</itemgap>'+
                  facts+rating_badge(p)+format_badges(p))
    body+=control("textbox",99,621,936,54,"<label>$INFO[Container(203).ListItem.Plot]</label><font>abyss19</font>")
    heading=text("$INFO[Window.Property(film)]",0,0,"auto",54,27,bold=True)
    heading+=text("$LOCALIZE[31746]    /    $INFO[Container(203).NumItems] $LOCALIZE[342]",0,0,"auto",54,18,DIM)
    body+=control("grouplist",99,715,1520,54,'<orientation>horizontal</orientation><itemgap>22</itemgap>'+heading)
    def movie(f):
        return ((img("corner",4,0,335,191,"F0FFFFFF","Control.HasFocus(203)",border=11) if f else "")
                +group(tile_art(),x=7,y=3,w=329,h=185)
                +text("$INFO[ListItem.Label]",7,194,329,41,18,FG if f else DIM,bold=f))
    body+=control("list",100,788,1725,240,nav(0,0,31,31)+"<orientation>horizontal</orientation>"
                  +motion(RAIL_MS,rail=True)+layouts(345,240,movie),203)
    return window(31,body)


def album():
    # Keep the header and the list in place while the sleeve settles.
    body = img("colors/white.png", 0, 0, 1920, 1080, "CB1Base")
    body += img("sheet-wash", 0, 0, 1920, 1080, "CB1Top")
    body += img("disc-light", 0, 0, 1920, 1080, "B0FFFFFF") + top(204)
    art = "$INFO[Window.Property(cover)]"
    missing = "String.IsEmpty(Window.Property(cover))"
    sleeve = img("corner", 148, 153, 582, 582, "CB1Panel", missing, border=14)
    sleeve += img("Disc3", 311, 316, 256, 256, "CB1Muted", missing)
    sleeve += img(art, 148, 153, 582, 582, aspect="keep", mask="sleeve-mask")
    sleeve += label("[B]$INFO[Window.Property(film)][/B]", 148, 754, 647, 65, 36, FG,
                    extra="<scroll>true</scroll>")
    sleeve += text("$INFO[Window.Property(artist)]", 148, 822, 647, 47, 22, DIM)
    def enter(x, delay):
        return (f'<animation type="WindowOpen" condition="!Skin.HasSetting(Abyss.Reduce)">'
                f'<effect type="slide" start="{x},0" end="0,0" time="204" delay="{delay}" tween="cubic" easing="out"/>'
                f'<effect type="fade" start="0" end="100" time="145" delay="{delay}"/></animation>')
    body += group(enter(-19, 0) + sleeve)
    buttons = [(301, 148, 247, 22083, "Play", 204, 302),
               (302, 407, 243, 15019, "ListPlus", 301, 303),
               (303, 662, 68, "", "ListOrdered", 302, 204)]
    for cid, x, w, caption, glyph, left, right in buttons:
        body += img("corner", x, 904, w, 62, "CB1Focus", f"Control.HasFocus({cid})", border=12)
        body += btn(cid, caption, x, 904, w, 62, "", nav(left, right, 31, 204),
                    icon=glyph, icon_x=21, offset=59, surface="16FFFFFF", size=19, focus=FOCUS)
    tracks = text("$LOCALIZE[182]", 828, 154, 460, 51, 32, bold=True)
    tracks += text("$INFO[Window.Property(style)]", 1300, 154, 492, 51, 19, DIM, "right")
    tracks += text("$LOCALIZE[134]    $INFO[Window.Property(summary)]", 828, 210, 900, 42, 19, DIM)
    def track(selected):
        ink = FOCUS if selected else FG
        playing = "Player.HasAudio + String.IsEqual(ListItem.Property(songpath),Player.Filenameandpath)"
        number = text("$INFO[ListItem.Property(number)]", 20, 0, 72, 64, 18, DIM, test=f"![{playing}]")
        wave = img("AudioWaveform", 24, 19, 26, 26, "CB1Tool", playing)
        title = label("$INFO[ListItem.Label]", 97, 0, 730, 64, 22, ink,
                      extra="<scroll>true</scroll>" if selected else "")
        stamp = text("$INFO[ListItem.Label2]", 838, 0, 101, 64, 19, DIM, "right")
        return row(964, 64, selected, 204) + number + wave + title + stamp + divider(10, 65, 944)
    tracks += control("list", 828, 265, 964, 660, nav(301, 303, 31, 301) + motion(180)
                      + layouts(964, 66, track), 204)
    tracks += img("AudioWaveform", 831, 944, 24, 24, "CB1Tool")
    tracks += text("$INFO[Container(204).ListItem.Property(audio)]", 875, 930, 752, 51, 18, DIM)
    tracks += text("$INFO[Container(204).CurrentItem] / $INFO[Container(204).NumItems]",
                   1612, 930, 180, 51, 18, DIM, "right")
    body += group(enter(28, 42) + tracks)
    return window(31, body, extra='<animation effect="fade" start="100" end="0" time="108" '
                                   'condition="!Skin.HasSetting(Abyss.Reduce)">WindowClose</animation>')


def versions():
    body=header("$LOCALIZE[31748]",401,281,1118,518,205,205)
    body+=img("$INFO[Window.Property(cover)]",446,415,178,100,aspect="scale",mask="still")
    body+=text("$INFO[Window.Property(film)]",648,415,812,56,29,bold=True)
    body+=text("$INFO[Window.Property(meta)]",648,471,812,43,20,DIM)
    for x,w,title in ((463,241,31749),(704,231,169),(935,221,31750),(1156,258,292)):
        body+=text("$LOCALIZE["+str(title)+"]",x,545,w,52,19,DIM)
    def line(f):
        res=row(1036,81,f,205)+img("Disc3",21,29,23,23,FOCUS if f else FG)
        for x,w,key in ((59,187,"Label"),(262,213,"Label2"),(493,204,"Property(hdr)"),(714,257,"Property(audio)")):
            res+=text("$INFO[ListItem."+key+"]",x,0,w,81,21,FOCUS if f else FG,bold=x==59)
        return res+img("ChevronRight",990,31,20,20,DIM)+divider(0,80,1036)
    body+=control("list",442,598,1036,166,nav(21,21,21,21)+motion(210)+layouts(1036,83,line),205)
    return window(21,body)



def guide(xml, topbar):
    """Style only the default grid. Kodi owns dates, groups, cells and playback."""
    path = xml / "MyPVRGuide.xml"
    doc = ET.parse(path)
    ET.SubElement(doc.getroot(), "onload").text = "RunScript(skin.abyss,glass)"
    outer = doc.find("controls/control")
    timeline = outer.find("control")
    frames, details = timeline.findall("control")
    group63 = frames.find("control[@id='63']")
    old = next(i for i in group63.findall("include") if i.find("param[@name='control_id']").get("value") == "50")
    group63.remove(old)

    def alternate(node):
        cond = node.find("visible")
        if cond is None:
            ET.SubElement(node,"visible").text = "!Control.IsVisible(50)"
        else:
            cond.text = "!Control.IsVisible(50) + [" + cond.text + "]"

    alternate(details)
    for sibling in frames.findall("control"):
        if sibling != group63:
            alternate(sibling)
    for child in list(outer.findall("include")):
        if child.get("content","").endswith(("TopBar","BottomBar")):
            holder = ET.Element("control", type="group")
            alternate(holder)
            outer.insert(list(outer).index(child),holder)
            outer.remove(child)
            holder.append(child)

    show = "Control.IsVisible(50)"
    bg = library.backdrop() + topbar
    bg += broadcast.title(31721)
    bg += broadcast.toolbar([("$INFO[Control.GetLabel(30)]", "ListFilter", 267, "SendClick(28)"),
                             (552, "Calendar", 186, "PVR.EpgGridControl(selectdate)"),
                             (19030, "Clock3", 182, ["PVR.EpgGridControl(currentprogramme)", "SetFocus(50)"]),
                             ("", "Search", 56, "ActivateWindow(TVSearch,return)")])
    bg += divider(99, 823, 1722)
    info = broadcast.visual("guide", 99, 849, 334, 188)
    info += text("$INFO[ListItem.Title]", 464, 842, 1300, 51, 30, bold=True)
    info += text("$INFO[ListItem.ChannelName]    $INFO[ListItem.StartTime]$INFO[ListItem.EndTime, – ]"
                 "    $INFO[ListItem.Duration]", 464, 895, 1345, 37, 19, DIM)
    info += broadcast.plot(464, 942, 1330, 98)
    bg += group(info, "Integer.IsGreater(Container(50).NumItems,0)")
    bg += group(broadcast.state(*broadcast.MISSING[9], ((19279, broadcast.PVR_CLIENTS),
                                                         (14204, broadcast.PVR_SETTINGS))),
                "!Integer.IsGreater(Container(50).NumItems,0)")
    outer.insert(1, ET.fromstring(group(bg, show)))
    epg = (nav(9000, 60, 8370, 8370) + '<orientation>vertical</orientation><pagecontrol>60</pagecontrol>'
           '<scrolltime tween="cubic" easing="out">197</scrolltime><timeblocks>180</timeblocks>'
           '<minspertimeblock>1</minspertimeblock><rulerunit>6</rulerunit>'
           '<viewtype label="19298">list</viewtype><progresstexture border="0,12,16,2" '
           'colordiffuse="CB1Track">abyss/guide-time.png</progresstexture>')
    epg += '<rulerdatelayout width="264" height="58" condition="false"/>'
    epg += '<rulerlayout height="58" width="1458">'+text("$INFO[ListItem.Label]",0,0,255,58,18,DIM)+'</rulerlayout>'
    for prefix in ("", "focused"):
        channel = text("$INFO[ListItem.ChannelNumberLabel]", 0, 0, 43, 68, 17, DIM)
        channel += img("$INFO[ListItem.ChannelLogo]", 48, 11, 48, 46, aspect="keep", mask="round-mask")
        channel += text("$INFO[ListItem.ChannelName]", 103, 0, 152, 68, 19, FG, bold=True)
        epg += f'<{prefix}channellayout height="68" width="264">{channel}{divider(0,67,260)}</{prefix}channellayout>'
    for kind, ink, fill in (("itemlayout",FG,"CB1Active"), ("focusedlayout",scene.BUTTON_INK,scene.PAPER)):
        epg += f'<{kind} height="68" width="60"><control type="image" id="2"><left>0</left><top>3</top>' \
               f'<right>5</right><height>62</height><texture colordiffuse="{fill}" border="9">abyss/corner.png</texture></control>'
        epg += f'<control type="label" id="1"><left>15</left><top>0</top><right>15</right><height>68</height>' \
               f'<font>abyss20</font><label>$INFO[ListItem.Label]</label><textcolor>{ink}</textcolor><aligny>center</aligny></control>'
        epg += f'</{kind}>'
    # Estuary places group 63 inside the channel group strip.
    top = 207 - int(frames.findtext("top", "0"))
    group63.insert(0, ET.fromstring(control("epggrid", 99, top, 1722, 602, epg, 50)))
    group63.insert(1, ET.fromstring(control("scrollbar", 1840, top+58, 6, 544, visible(show)+nav(50,50,0,0)+
                                           '<orientation>vertical</orientation>', 60)))
    ET.indent(doc, space="  ")
    doc.write(path, encoding="utf-8", xml_declaration=True)
