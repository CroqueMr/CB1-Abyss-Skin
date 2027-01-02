# SPDX-License-Identifier: GPL-2.0-or-later
"""Native playback controls shared by the fullscreen window and the navigation strip."""

from xml.etree import ElementTree as ET

from layout import control, group, img, label, nav
from abyss.header_metrics import DOCK_ENTRY_MS, DOCK_SHIFT, DOCK_WIDTH, DOCK_STEP, DOCK_END_INSET, dock_button_lefts, dock_left

VIDEO = "Player.HasVideo + !Player.IsRemote + !VideoPlayer.Content(LiveTV)"
AUDIO = "[Player.HasAudio + !Player.IsRemote + !MusicPlayer.Content(LiveTV) + !Skin.HasSetting(Abyss.HideMusicPill)]"
NO_ALBUM = "Skin.HasSetting(Abyss.NoAlbum)"
POSTER = "String.IsEqual(Skin.String(Abyss.Thumbnail),poster)"
NO_IMAGE = "String.IsEqual(Skin.String(Abyss.Thumbnail),none)"
LIVE = f"Player.HasVideo + !{POSTER} + !{NO_IMAGE}"
DOCK = f"[[!Skin.HasSetting(Abyss.PauseOnExit) + {VIDEO}] | {AUDIO}]"


def install(xml, timers):
    path = xml / "VideoFullScreen.xml"
    doc = ET.parse(path)
    player = doc.getroot()
    key = "Abyss.Parked"
    saved = f"Window(Home).Property({key})"
    video = VIDEO
    park = (
        f"{video} + Player.Playing + !Player.Paused + Player.PauseEnabled + Skin.HasSetting(Abyss.PauseOnExit)"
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


def _stopping(base):
    return f"String.IsEqual(Window(Home).Property(Abyss.StopDock{base}),1)"


def _shown(base):
    return f"{DOCK} + !{_stopping(base)}"


def header_timers(timers, bases):
    # Kodi force-closes the previous window when going fullscreen. Finish
    # the native zoom in that window before invoking its FullScreen action.
    # A skin animation, not a blocking sleep, provides the completion signal.
    for base in sorted(set(bases)):
        key = f"Abyss.Expand{base}"
        requested = f"String.IsEqual(Window(Home).Property({key}),1)"
        valid = f"{VIDEO} + !Skin.HasSetting(Abyss.PauseOnExit) + Control.HasFocus({base+5}) + !System.HasActiveModalDialog"
        timer = ET.SubElement(timers, "timer")
        ET.SubElement(timer, "name").text = key
        ET.SubElement(timer, "start").text = (
            f"{requested} + [![{valid}] | !Control.IsVisible({base+32})]")
        ET.SubElement(timer, "onstart", condition=valid).text = "Action(FullScreen)"
        ET.SubElement(timer, "onstart").text = f"ClearProperty({key},home)"
        ET.SubElement(timer, "stop").text = f"!{requested}"

        # Only the on-screen Stop button waits for the closing animation.
        # An external stop is immediate. Discard a pending request on a
        # different page instead of stopping a replacement player there.
        closing = _stopping(base)
        local = f"{VIDEO} + !String.IsEmpty(Control.GetLabel({base+8}))"
        stop = ET.SubElement(timers, "timer")
        ET.SubElement(stop, "name").text = f"Abyss.StopDock{base}"
        ET.SubElement(stop, "start").text = (
            f"{closing} + [![{local}] | !Control.IsVisible({base+33})]")
        ET.SubElement(stop, "onstart", condition=local).text = "PlayerControl(Stop)"
        ET.SubElement(stop, "onstart").text = f"ClearProperty(Abyss.StopDock{base},home)"
        ET.SubElement(stop, "stop").text = f"!{closing}"

        # Kodi can move focus to the first shelf before it reports that
        # playback ended. Remember ownership while the user is in the pill,
        # and release it silently on normal navigation or a window change.
        focused = " | ".join(f"Control.HasFocus({base+i})" for i in (5, 6, 7))
        owned = f"[{focused}] + {DOCK}"
        restore = f"![{DOCK}] + !String.IsEmpty(Control.GetLabel({base+8})) + !System.HasActiveModalDialog"
        reset = ET.SubElement(timers, "timer")
        ET.SubElement(reset, "name").text = f"AbyssDockExit{base}"
        ET.SubElement(reset, "start").text = owned
        ET.SubElement(reset, "stop").text = f"![{owned}]"
        ET.SubElement(reset, "onstop", condition=restore).text = f"SetFocus({base+3})"


def link(direction, base):
    return f'<on{direction} condition="{_shown(base)}">{base+5}</on{direction}>'


def shift(base):
    return (f'<animation effect="slide" end="{DOCK_SHIFT},0" time="268" '
            f'tween="sine" easing="inout" condition="{_shown(base)}">Conditional</animation>')


def variables(headers, page_count):
    xml = ('<variable name="AbyssPlayingTitle">'
           '<value condition="Player.HasAudio + !String.IsEmpty(MusicPlayer.Title)">$INFO[MusicPlayer.Title]</value>'
           '<value condition="!String.IsEmpty(VideoPlayer.Title)">$INFO[VideoPlayer.Title]</value>'
           '<value>$INFO[Player.Title]</value></variable>')
    for active, base in headers.items():
        xml += f'<variable name="AbyssDockX{active}">'
        for page in range(page_count):
            xml += (f'<value condition="String.IsEqual(Control.GetLabel({base+4}),{page}) + '
                    f'!String.IsEmpty(Window(Home).Property(Abyss.Dock{page}))">'
                    f'$INFO[Window(Home).Property(Abyss.Dock{page})]</value>')
        xml += f'<value>{dock_left(830, 1)}</value></variable>'
    for base in sorted(set(headers.values())):
        xml += (f'<variable name="AbyssViewZoom{base}">'
                f'<value condition="String.IsEqual(Window(Home).Property(Abyss.Expand{base}),1)">100</value>'
                '<value>$INFO[Window(Home).Property(Abyss.Inset)]</value></variable>')
    return xml + _motion()


def _motion():
    position, expand = "$PARAM[position]", "$PARAM[expand]"
    # The rail is measured once for each page by the glass worker. Keep the
    # actual playback viewport in Kodi, including both fullscreen transitions.
    anchor = ''
    motion = ''
    album = ''
    for x in range(dock_left(830, 1), dock_left(90, 0) + 1, DOCK_STEP):
        at = f"Integer.IsEqual(Control.GetLabel({position}),{x})"
        anchor += f'<animation effect="slide" end="{x},0" time="0" condition="{at}">Conditional</animation>'
        full = f'{-x},0,1920,1080'
        motion += (f'<animation effect="zoom" start="{full}" end="8,25,78,44" time="{DOCK_ENTRY_MS}" '
                   f'tween="sine" easing="inout" condition="Window.Previous(fullscreenvideo) + !Skin.HasSetting(Abyss.Reduce) + {at}">WindowOpen</animation>'
                   f'<animation effect="zoom" start="8,25,78,44" end="{full}" time="460" '
                   f'tween="cubic" easing="inout" condition="{expand} + {at}">Conditional</animation>')
        # The visualisation window draws the album at (135,218), 650px square.
        # Resolve the source relative to the measured dock on every tab page.
        album += (f'<animation effect="zoom" start="{135-x},218,650,650" end="7,25,44,44" '
                  f'time="{DOCK_ENTRY_MS}" tween="sine" easing="inout" '
                  f'condition="Window.Previous(visualisation) + !Skin.HasSetting(Abyss.Reduce) + {at}">'
                  'WindowOpen</animation>')
    return (f'<include name="AbyssPlayingAnchor">{anchor}</include>'
            f'<include name="AbyssPlayingAlbum">{album}</include>'
            f'<include name="AbyssPlayingViewport">{motion}</include>')


def viewport(motion, base):
    # Older Kodi ignores viewzoom and safely fits the same single video control.
    return control("videowindow", 8, 25, 78, 44, f"<visible>{LIVE}</visible>" +
                   f"<viewzoom>$VAR[AbyssViewZoom{base}]</viewzoom>" + motion)


def caption(focused):
    ink, shadow = ("FF121619", "00000000") if focused else ("FFF5F6F7", "77000000")
    # Native truncation measures the actual font, including CJK and fallback.
    rail = "40101824" if focused else "68FFFFFF"
    text = ""
    right = DOCK_WIDTH - DOCK_END_INSET
    beat_center = right - 8
    clock_width = 60
    plain = f"[[Player.HasVideo + {NO_IMAGE}] | [Player.HasAudio + {NO_ALBUM}]]"
    for x, condition in ((96, LIVE), (61, f"Player.HasAudio + !{NO_ALBUM}"),
                         (70, f"Player.HasVideo + {POSTER}"), (20, plain)):
        title = label("[B]$VAR[AbyssPlayingTitle][/B]", x, 23, beat_center - 15 - x, 25, 17, ink,
                 extra="<scroll>false</scroll><wrapmultiline>false</wrapmultiline>", shadow=shadow)
        title += control("progress", x+1, 57, right - clock_width - 4 - x, 4,
                    f'<texturebg colordiffuse="{rail}">colors/white.png</texturebg>'
                    f'<midtexture colordiffuse="{ink}">colors/white.png</midtexture>'
                    '<lefttexture/><righttexture/><overlaytexture/><info>Player.Progress</info>')
        text += group(title, condition)
    text += label("$INFO[Player.Time]", right - clock_width, 47, clock_width, 23, 15, ink, "right",
                  extra="<scroll>false</scroll>", shadow=shadow)
    # Five centred bars from 1A. The native pulse is decorative and does
    # not read the audio stream. Pause replaces it with two static strokes.
    bars = ""
    for i, size in enumerate((3, 5, 8, 5, 3)):
        low = 2 * .88 * (2.5 + .19 * size)
        high = 2 * .88 * (2.5 + .99 * size)
        x = beat_center + (i-2) * 4.7 * .88
        duration = round(3142 / (8 + .55 * i))
        pulse = ('<animation type="Conditional" condition="!Player.Paused" pulse="true">'
                 f'<effect type="zoom" start="100,{low/high*100:.1f}" end="100,100" '
                 f'center="{x:.2f},35" time="{duration}" delay="{(i*129)%322}" '
                 'tween="sine" easing="inout"/></animation>')
        bars += img("round", f"{x-1.08:.2f}", f"{35-high/2:.2f}", 2.16, f"{high:.2f}", ink,
                    border="0,1,0,1", extra=pulse)
    return (text + group(bars, "!Player.Paused") +
            group("".join(img("ed-r2", x, 28, 4, 14, ink, border=2) for x in (beat_center - 6, beat_center + 2)), "Player.Paused"))


def _glide(away, direction, *, artwork=False):
    """Both faces translate along the same vertical axis on a reversible timeline."""
    # A round cover touches the left arc after seven pixels of travel.
    # Dissolve it inside the inset while the lettering keeps moving.
    distance, duration, delay = (6, 175, 0) if artwork else (60, 320, 70)
    return (f'<animation type="Conditional" condition="{away} + !Skin.HasSetting(Abyss.Reduce)">'
            f'<effect type="slide" start="0,0" end="0,{direction*distance}" time="{duration}" tween="sine" easing="inout"/>'
            f'<effect type="fade" start="100" end="0" delay="{delay}" time="175" '
            'tween="sine" easing="inout"/></animation>'
            f'<animation effect="fade" start="100" end="0" time="0" '
            f'condition="{away} + Skin.HasSetting(Abyss.Reduce)">Conditional</animation>')


def _track(body):
    # Clip after child transforms. Hit targets stay outside the animated strip.
    return group("<clipchildren>true</clipchildren>" + group(body, y=-18),
                 y=18, w=DOCK_WIDTH, h=58)


def _hint(up, show):
    texture, y = ("ChevronUp", -2) if up else ("ChevronDown", 74)
    fade = '<animation effect="fade" time="96">VisibleChange</animation>'
    return group(fade + img(texture, 117, y+1, 22, 22, "B009111C") +
                 img(texture, 117, y, 22, 22, "E8FFFFFF"), show)


def _command_icon(icon, x, selected):
    def glyph(tint):
        if icon != "Pause":
            return img("ed-r2", x+13, 40, 14, 14, tint, border=2)
        # A fade from zero would leave the selected disk empty for a frame.
        change = ('<animation effect="zoom" condition="!Skin.HasSetting(Abyss.Reduce)" '
                  'center="auto" start="80" end="100" time="148" '
                  'tween="cubic" easing="out">Visible</animation>')
        return (img("Play", x+10, 36, 22, 22, tint, "Player.Paused", extra=change)
                + group(img("ed-r2", x+13, 40, 5, 14, tint, border=2) +
                        img("ed-r2", x+22, 40, 5, 14, tint, border=2), "!Player.Paused"))

    ring = img("round", x, 27, 40, 40, "1FFFFFFF") + glyph("FFFFFFFF")
    focus = ('<animation effect="fade" time="105">VisibleChange</animation>' +
             img("round", x, 27, 40, 40, "FFF5F5F7") + glyph("FF101417"))
    return ring + group(focus, selected)


def pill(base, down, ribbon, tab):
    item, play, stop, position = range(base+5, base+9)
    active = f"Control.HasFocus({item})"
    expand = f"String.IsEqual(Window(Home).Property(Abyss.Expand{base}),1)"
    controls = f"[Control.HasFocus({play}) | Control.HasFocus({stop}) | {_stopping(base)}]"
    body = control("label", 0, 0, 1, 1,
                   f'<visible>false</visible><label>$VAR[AbyssDockX{tab}]</label><font>abyss18</font>',
                   position)
    def effect(name):
        return (f'<include content="AbyssPlaying{name}"><param name="position" value="{position}"/>'
                f'<param name="expand" value="{expand}"/></include>')

    face = img(f"$VAR[AbyssRibbon{ribbon},,.dock.png]", 0, 18, DOCK_WIDTH, 58)
    highlight = '<animation effect="fade" time="106">VisibleChange</animation>'
    face += img("playing-pill", 0, 18, DOCK_WIDTH, 58, "FFF5F5F7", active, extra=highlight)
    title = group(caption(False), "!" + active) + group(highlight + caption(True), active)
    face += _hint(True, f"{active} + !{expand}") + _hint(False, controls)
    up = (f'<onup condition="Player.PauseEnabled">{play}</onup>'
          f'<onup condition="!Player.PauseEnabled">{stop}</onup>')
    blank = '<texturefocus/><texturenofocus/><textcolor>00000000</textcolor><focusedcolor>00000000</focusedcolor>'
    face += control("button", 0, 18, DOCK_WIDTH, 58,
                    blank + f"<visible>{DOCK}</visible>" + nav(base+1, base+3, 0, down) + up +
                    f'<onback>{base+3}</onback><onclick condition="Player.HasAudio | {NO_IMAGE} | {POSTER}">Action(FullScreen)</onclick>'
                    f'<onclick condition="{LIVE}">SetProperty(Abyss.Expand{base},1,home)</onclick>'
                    '<label>$VAR[AbyssPlayingTitle]</label>', item)
    commands = ""
    play_x, stop_x = dock_button_lefts(DOCK_WIDTH, 58, 40)
    for cid, x, name, action, icon in (
            (play, play_x, 35224, "PlayerControl(Play)", "Pause"),
            (stop, stop_x, 36044, f"SetProperty(Abyss.StopDock{base},1,home)", "Square")):
        sel = f"Control.HasFocus({cid})"
        if cid == stop:
            sel = f"[{sel} | {_stopping(base)}]"
        show = f'{controls} + Player.PauseEnabled' if cid == play else controls
        links = nav(play if cid == stop else base+1, stop if cid == play else base+3, 0, item)
        close = f'<onclick>SetFocus({base+3})</onclick>' if cid == stop else ""
        # Audio can advance to a different song during the closing animation.
        # Dispatch now and let the existing exit animation follow playback.
        click = (f'<onclick condition="Player.HasAudio">PlayerControl(Stop)</onclick>'
                 f'<onclick condition="Player.HasVideo">{action}</onclick>'
                 if cid == stop else f'<onclick>{action}</onclick>')
        face += control("button", x-9, 23, 58, 48, blank + links +
                        f'<visible allowhiddenfocus="{DOCK}">{show}</visible>'
                        f'<enable>{"Player.PauseEnabled" if cid == play else "true"}</enable>'
                        f'<label>$LOCALIZE[{name}]</label><onback>{item}</onback>'
                        f'{close}{click}', cid)
        commands += group(_command_icon(icon, x, sel), "Player.PauseEnabled" if cid == play else "")
    video = viewport("", base)
    art = "$INFO[VideoPlayer.Art(poster)]"
    episode = "$INFO[VideoPlayer.Art(tvshow.poster)]"
    photo = img("corner", 24, 25, 32, 44, "FF172536", border=6)
    for texture, visible in ((art, "!String.IsEmpty(VideoPlayer.Art(poster))"),
                             (episode, "String.IsEmpty(VideoPlayer.Art(poster)) + !String.IsEmpty(VideoPlayer.Art(tvshow.poster))"),
                             ("$INFO[VideoPlayer.Cover]", "String.IsEmpty(VideoPlayer.Art(poster)) + String.IsEmpty(VideoPlayer.Art(tvshow.poster))")):
        photo += img(texture, 24, 25, 32, 44, test=visible, aspect="scale",
                     mask="round-mask").replace('align="left"', 'align="center"')
    artwork = group(photo, f"Player.HasVideo + {POSTER}")
    cover = ("!String.IsEmpty(MusicPlayer.Cover) + "
             "!String.EndsWith(MusicPlayer.Cover,DefaultAlbumCover.png)")
    sleeve = img("round", 7, 25, 44, 44, "FF172536")
    sleeve += img("Disc3", 15, 33, 28, 28, "E8FFFFFF")
    sleeve += img("$INFO[MusicPlayer.Cover]", 7, 25, 44, 44, test=cover, aspect="scale",
                  mask="circle-mask", extra="<fadetime>146</fadetime>").replace('align="left"', 'align="center"')
    # Keep the sleeve outside the strip clip during its journey from the player.
    # Its control transition stays within the inset, like the video mask.
    album = group(effect("Album") + group(_glide(controls, -1, artwork=True) + sleeve, x=-7, y=-25),
                  f"{AUDIO} + !{NO_ALBUM}", x=7, y=25, w=44, h=44)
    face += _track(group(_glide(controls, -1) + title)
                   + group(_glide(controls, -1, artwork=True) + artwork))
    # The left control crosses the bottom right corner of the inset.
    actions = _track(group(_glide("!" + controls, 1) + commands))
    # The thumbnail is the only viewport. The rounded inset is a small
    # overlay pulled from the same cached glass as the pill.
    corners = (img(f"$VAR[AbyssRibbon{ribbon},,.corners.png]", 8, 25, 78, 44)
               + img("playing-corners", 8, 25, 78, 44, "FFF5F5F7", active, extra=highlight))
    # The mask belongs to the aperture, not the moving video. Hide it
    # after the video clears the clip to expose the underlying flat tint.
    corners += (f'<animation effect="fade" condition="{controls} + !Skin.HasSetting(Abyss.Reduce)" '
                'start="100" end="0" delay="218" time="22">Conditional</animation>'
                f'<animation effect="fade" condition="{controls} + Skin.HasSetting(Abyss.Reduce)" '
                'start="100" end="0" time="0">Conditional</animation>')
    gate = group('<animation effect="fade" time="460" start="100" end="0">Hidden</animation>' +
                 '<animation effect="fade" condition="Window.Previous(fullscreenvideo) + !Skin.HasSetting(Abyss.Reduce)" '
                 f'delay="{DOCK_ENTRY_MS-48}" time="48">WindowOpen</animation>' + group(corners, LIVE + " + !" + expand),
                 "!" + expand, cid=base+32)
    # The tab strip returns on the same frame the dock starts to retract.
    # Anchor near the thumbnail so the trailing edge clears the moving tabs.
    exit_motion = ('<animation type="Hidden" condition="!Skin.HasSetting(Abyss.Reduce)">'
                   '<effect type="zoom" start="100" end="7" center="72,47" time="195" '
                   'tween="sine" easing="inout"/>'
                   '<effect type="fade" start="100" end="0" delay="25" time="168" tween="sine" easing="inout"/>'
                   '</animation>')
    window = group("<clipchildren>true</clipchildren>" + effect("Viewport") +
                   group(group(_glide(controls, -1) + video) + gate, x=-8, y=-25), x=8, y=25, w=78, h=44)
    return body + group(effect("Anchor") + exit_motion + face + album + window + actions, _shown(base), cid=base+33)
