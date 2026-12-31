# SPDX-License-Identifier: GPL-2.0-or-later
"""Native playback controls shared by the fullscreen window and the navigation strip."""

from xml.etree import ElementTree as ET

from layout import control, group, img, label, nav
from abyss.header_metrics import DOCK_SHIFT, DOCK_WIDTH, DOCK_STEP, dock_left

VIDEO = "Player.HasVideo + !Player.IsRemote + !VideoPlayer.Content(LiveTV)"
DOCK = f"Skin.HasSetting(Abyss.Background) + {VIDEO}"


def install(xml, timers):
    path = xml / "VideoFullScreen.xml"
    doc = ET.parse(path)
    player = doc.getroot()
    key = "Abyss.Parked"
    saved = f"Window(Home).Property({key})"
    video = VIDEO
    park = (
        f"{video} + Player.Playing + !Player.Paused + Player.PauseEnabled + !Skin.HasSetting(Abyss.Background)"
    )
    # The fullscreen *window* stays active while the OSD or a modal is shown.
    # A manually paused movie never gets this property.
    ET.SubElement(player, "onunload", condition=park).text = f"SetProperty({key},1,home)"
    ET.SubElement(player, "onunload", condition=park).text = "PlayerControl(Play)"
    resume = f"{video} + Player.Paused + String.IsEqual({saved},1)"
    ET.SubElement(player, "onload", condition=resume).text = "PlayerControl(Play)"
    ET.SubElement(player, "onload").text = f"ClearProperty({key},home)"
    doc.write(path, encoding="utf-8", xml_declaration=True)
    clear = ET.SubElement(timers, "timer")
    ET.SubElement(clear, "name").text = "abyssparked"
    ET.SubElement(clear, "start").text = f"String.IsEqual({saved},1) + !Player.HasVideo"
    ET.SubElement(clear, "onstart").text = f"ClearProperty({key},home)"
    ET.SubElement(clear, "stop").text = f"String.IsEmpty({saved})"


def header_timers(timers, bases):
    # Kodi force-closes the previous window when going fullscreen. Finish
    # the native zoom in that window before invoking its FullScreen action.
    # A skin animation, not a blocking sleep, provides the completion signal.
    for base in sorted(set(bases)):
        key = f"Abyss.Expand{base}"
        requested = f"String.IsEqual(Window(Home).Property({key}),1)"
        valid = f"{DOCK} + Control.HasFocus({base+5}) + !System.HasActiveModalDialog"
        timer = ET.SubElement(timers, "timer")
        ET.SubElement(timer, "name").text = key
        ET.SubElement(timer, "start").text = (
            f"{requested} + [![{valid}] | !Control.IsVisible({base+28})]")
        ET.SubElement(timer, "onstart", condition=valid).text = "Action(FullScreen)"
        ET.SubElement(timer, "onstart").text = f"ClearProperty({key},home)"
        ET.SubElement(timer, "stop").text = f"!{requested}"

        # An external stop or the end of the movie can leave focus on
        # an invisible transport button. Only reclaim it in this header.
        focused = " | ".join(f"Control.HasFocus({base+i})" for i in (5, 6, 7))
        orphan = f"[{focused}] + ![{DOCK}] + !String.IsEmpty(Control.GetLabel({base+8}))"
        reset = ET.SubElement(timers, "timer")
        ET.SubElement(reset, "name").text = f"AbyssDockExit{base}"
        ET.SubElement(reset, "start").text = orphan
        ET.SubElement(reset, "onstart").text = f"SetFocus({base+3})"
        ET.SubElement(reset, "stop").text = f"![{orphan}]"



def link(direction, target):
    return f'<on{direction} condition="{DOCK}">{target}</on{direction}>'


def shift():
    return (f'<animation effect="slide" end="{DOCK_SHIFT},0" time="260" '
            f'tween="cubic" easing="out" condition="{DOCK}">Conditional</animation>')


def variables(headers, page_count):
    xml = ('<variable name="AbyssPlayingTitle">'
           '<value condition="!String.IsEmpty(VideoPlayer.Title)">$INFO[VideoPlayer.Title]</value>'
           '<value>$INFO[Player.Title]</value></variable>')
    for active, base in headers.items():
        xml += f'<variable name="AbyssDockX{active}">'
        for page in range(page_count):
            xml += (f'<value condition="String.IsEqual(Control.GetLabel({base+4}),{page}) + '
                    f'!String.IsEmpty(Window(Home).Property(Abyss.Dock{page}))">'
                    f'$INFO[Window(Home).Property(Abyss.Dock{page})]</value>')
        xml += f'<value>{dock_left(830, 1)}</value></variable>'
    return xml + _motion()


def _motion():
    position, expand = "$PARAM[position]", "$PARAM[expand]"
    # The rail is measured once for each page by the glass worker. Keep the
    # actual playback viewport in Kodi, including both fullscreen transitions.
    anchor = ''
    motion = ''
    for x in range(dock_left(830, 1), dock_left(90, 0) + 1, DOCK_STEP):
        at = f"Integer.IsEqual(Control.GetLabel({position}),{x})"
        anchor += f'<animation effect="slide" end="{x},0" time="0" condition="{at}">Conditional</animation>'
        full = f'{-x},0,1920,1080'
        motion += (f'<animation effect="zoom" start="{full}" end="8,25,78,44" time="560" '
                   f'tween="sine" easing="inout" condition="Window.Previous(fullscreenvideo) + {at}">WindowOpen</animation>'
                   f'<animation effect="zoom" start="8,25,78,44" end="{full}" time="460" '
                   f'tween="cubic" easing="inout" condition="{expand} + {at}">Conditional</animation>')
    return (f'<include name="AbyssPlayingAnchor">{anchor}</include>'
            f'<include name="AbyssPlayingViewport">{motion}</include>')


def caption(focused):
    ink, shadow = ("FF121619", "00000000") if focused else ("FFF5F6F7", "77000000")
    # Native truncation measures the actual font, including CJK and fallback.
    text = label("[B]$VAR[AbyssPlayingTitle][/B]", 98, 27, 122, 24, 17, ink,
                 extra="<scroll>false</scroll><wrapmultiline>false</wrapmultiline>", shadow=shadow)
    rail = "40101824" if focused else "68FFFFFF"
    text += control("progress", 99, 55, 120, 4,
                    f'<texturebg colordiffuse="{rail}">colors/white.png</texturebg>'
                    f'<midtexture colordiffuse="{ink}">colors/white.png</midtexture>'
                    '<lefttexture/><righttexture/><overlaytexture/><info>Player.Progress</info>')
    # Five centred bars from 1A. The native pulse is decorative and does
    # not read the audio stream. Pause replaces it with two static strokes.
    bars = ""
    for i, size in enumerate((3, 5, 8, 5, 3)):
        low = 2 * .88 * (2.5 + .19 * size)
        high = 2 * .88 * (2.5 + .99 * size)
        x = 234 + (i-2) * 4.7 * .88
        duration = round(3142 / (8 + .55 * i))
        pulse = ('<animation type="Conditional" condition="!Player.Paused" pulse="true">'
                 f'<effect type="zoom" start="100,{low/high*100:.1f}" end="100,100" '
                 f'center="{x:.2f},47" time="{duration}" delay="{(i*129)%322}" '
                 'tween="sine" easing="inout"/></animation>')
        bars += img("round", f"{x-1.08:.2f}", f"{47-high/2:.2f}", 2.16, f"{high:.2f}", ink,
                    border="0,1,0,1", extra=pulse)
    return (text + group(bars, "!Player.Paused") +
            group("".join(img("ed-r2", x, 40, 4, 14, ink, border=2) for x in (228, 236)), "Player.Paused"))


def pill(base, down, ribbon, tab):
    item, play, stop, position = range(base+5, base+9)
    active = f"Control.HasFocus({item})"
    expand = f"String.IsEqual(Window(Home).Property(Abyss.Expand{base}),1)"
    controls = f"[Control.HasFocus({play}) | Control.HasFocus({stop})]"
    body = control("label", 0, 0, 1, 1,
                   f'<visible>false</visible><label>$VAR[AbyssDockX{tab}]</label><font>abyss18</font>',
                   position)
    def effect(name):
        return (f'<include content="AbyssPlaying{name}"><param name="position" value="{position}"/>'
                f'<param name="expand" value="{expand}"/></include>')

    face = img("playing-pill", 0, 18, DOCK_WIDTH, 58, "70131A22")
    face += img(f"$VAR[AbyssRibbon{ribbon},,.dock.png]", 0, 18, DOCK_WIDTH, 58)
    highlight = '<animation effect="fade" time="106">VisibleChange</animation>'
    face += img("playing-pill", 0, 18, DOCK_WIDTH, 58, "FFF5F5F7", active, extra=highlight)
    face += group(caption(False), f"!{active} + !{controls}")
    face += group(caption(True), active)
    up = (f'<onup condition="Player.PauseEnabled">{play}</onup>'
          f'<onup condition="!Player.PauseEnabled">{stop}</onup>')
    blank = '<texturefocus/><texturenofocus/><textcolor>00000000</textcolor><focusedcolor>00000000</focusedcolor>'
    face += control("button", 0, 18, DOCK_WIDTH, 58,
                    blank + f"<visible>{DOCK}</visible>" + nav(base+1, base+3, 0, down) + up +
                    f'<onback>{base+3}</onback><onclick>SetProperty(Abyss.Expand{base},1,home)</onclick>'
                    '<label>$VAR[AbyssPlayingTitle]</label>', item)
    for cid, x, name, action, icon in (
            (play, 117, 35224, "PlayerControl(Play)", "Pause"),
            (stop, 185, 36044, "PlayerControl(Stop)", "Square")):
        sel = f"Control.HasFocus({cid})"
        show = f'{controls} + Player.PauseEnabled' if cid == play else controls
        links = nav(play if cid == stop else item, stop if cid == play else base+3, 0, item)
        close = f'<onclick>SetFocus({base+3})</onclick>' if cid == stop else ""
        face += control("button", x-7, 23, 58, 48, blank + links +
                        f'<visible allowhiddenfocus="{DOCK}">{show}</visible>'
                        f'<enable>{"Player.PauseEnabled" if cid == play else "true"}</enable>'
                        f'<label>$LOCALIZE[{name}]</label><onback>{item}</onback>'
                        f'{close}<onclick>{action}</onclick>', cid)
        actions = img("round", x, 25, 44, 44, "FFF5F5F7", sel)
        actions += img("round", x, 25, 44, 44, "1FFFFFFF", "!"+sel)
        for cond, tint in ((sel, "FF101417"), ("!"+sel, "FFFFFFFF")):
            if cid == play:
                actions += img("Play", x+12, 36, 22, 22, tint, cond+" + Player.Paused")
                cond += " + !Player.Paused"
            actions += img(icon, x+11, 36, 22, 22, tint, cond)
        face += group('<animation effect="fade" time="100">Visible</animation>'+actions, show)
    video = control("videowindow", 8, 25, 78, 44, effect("Viewport"))
    # The thumbnail is the only viewport. The rounded inset is a small
    # overlay pulled from the same cached glass as the pill.
    corners = (img(f"$VAR[AbyssRibbon{ribbon},,.corners.png]", 8, 25, 78, 44)
               + img("playing-corners", 8, 25, 78, 44, "FFF5F5F7", active, extra=highlight))
    # Clear the corner mask as soon as the video leaves the inset. The empty
    # group still serves as the completion signal for the fullscreen action.
    gate = group('<animation effect="fade" time="460" start="100" end="0">Hidden</animation>' +
                 '<animation effect="fade" condition="Window.Previous(fullscreenvideo)" '
                 'delay="512" time="48">WindowOpen</animation>' + group(corners, "!" + expand),
                 "!" + expand, cid=base+28)
    return body + group(effect("Anchor") + face + video + gate, DOCK)
