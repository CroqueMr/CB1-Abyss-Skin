# SPDX-License-Identifier: GPL-2.0-or-later
"""Shared skin controls. Coordinates are Kodi's 1920 x 1080 reference units."""
from xml.sax.saxutils import escape

from abyss.excerpt import BOXES
from abyss.header_metrics import (CLOCK_FORMATS, CLOCK_RIGHT, PROFILE_GAP, PROFILE_MAX, PROFILE_MIN,
                                  PROFILE_PADDING)

LIST_POSTER = (238, 266, 341, 512)

GREEN = "FF72E79D"
WHITE = "FFF5F6F7"
MUTED = "FFB5BFC1"
DARK = "FF101417"


def loc(key):
    return f"$LOCALIZE[{key}]" if isinstance(key, int) else key


def tag(name, value):
    return f"<{name}>{escape(str(value))}</{name}>"


def visible(test):
    return tag("visible", test) if test else ""


def control(kind, x, y, w, h, body, cid=None):
    ident = f' id="{cid}"' if cid else ''
    return (f'<control type="{kind}"{ident}><left>{x}</left><top>{y}</top>'
            f'<width>{w}</width><height>{h}</height>{body}</control>')


def group(body, test="", x=0, y=0, w=1920, h=1080, cid=None):
    return control("group", x, y, w, h, visible(test) + body, cid)


def img(texture, x, y, w, h, color="FFFFFFFF", test="", aspect="stretch", extra="", border=0, mask="", flipx=False):
    path = texture if "/" in texture or texture.startswith("$") else f"abyss/{texture}.png"
    diffuse = f' diffuse="abyss/{mask}.png"' if mask else ""
    # A fitted image can be smaller than its slot. Round the image itself.
    scale_mask = "true" if mask and aspect == "keep" else "false"
    flip = ' flipx="true"' if flipx else ""
    background = ' background="true"' if ".Art(" in texture or texture in ("$VAR[AbyssBackdrop]", "$VAR[AbyssClearLogo]") else ""
    return control("image", x, y, w, h, visible(test) +
                   f'<texture{background}{flip}{diffuse} border="{border}" colordiffuse="{color}">{path}</texture>'
                   f'<aspectratio align="left" scalediffuse="{scale_mask}">{aspect}</aspectratio>' + extra)


def glass(x, y, w, h, test="", *, flip=False):
    # Kodi only resolves $INFO on textures, not on bordertexture. The glass
    # covers all but one pixel of this nine-slice rim. Its light follows the wash.
    import variant
    mirror = "" if flip else ' flipx="true"'
    edge = (f'<texture border="20" infill="false"{mirror}>'
            f'{variant.EDGE}</texture>')
    return (control("image", x, y, w, h, visible(" + ".join(filter(None, (f"[{test}]" if test else "", variant.EDGE_VISIBLE)))) + edge)
            + img("corner", x+1, y+1, w-2, h-2, "CB1Bottom", test, border=20)
            + img("sheet-wash", x+1, y+1, w-2, h-2, "CB1Top", test, mask="round-mask", flipx=flip))


def rail_edge(x, height):
    # This line is painted over the gradient, including at the screen edges.
    import variant
    return img("colors/white.png", x, 0, 1, height, "1DA0C1EB", variant.EDGE_VISIBLE)


def label(text, x, y, w, h, size=21, color=WHITE, align="left", test="", extra="", shadow="00000000"):
    return control("label", x, y, w, h, visible(test) + tag("label", loc(text)) +
                   f"<font>abyss{size}</font><align>{align}</align><aligny>center</aligny>"
                   f"<textcolor>{color}</textcolor><shadowcolor>{shadow}</shadowcolor>" + extra)


def synopsis(view, x, y, color=WHITE, test="", auto_height=False, extra=""):
    width, height, size, _ = BOXES[view]
    body = (visible(test) + tag("label", f"$VAR[Abyss{view}Plot]") + tag("font", f"abyss{size}") +
            tag("textcolor", color))
    box = control("textbox", x, y, width, height, body + extra)
    if auto_height:
        box = box.replace(tag("height", height), f'<height min="1" max="{height}">auto</height>', 1)
    return box


def plot_variables(rows):
    out = '<variable name="AbyssActivePlot">'
    for cid in range(5100, 5100 + rows):
        current = f"String.IsEqual(Window(Home).Property(Abyss.Row),{cid})"
        item = f"Container({cid}).ListItem"
        out += (f'<value condition="{current} + !String.IsEmpty({item}.PlotOutline)">'
                f'$INFO[{item}.PlotOutline]</value>'
                f'<value condition="{current}">$INFO[{item}.Plot]</value>')
    out += '</variable>'
    for view in BOXES:
        detail = view in ("Film", "Story")
        source = {"Home": "Control.GetLabel(5193)", "Episode": "Container(5104).ListItem.Plot"}.get(
            view, "ListItem.Plot")
        native = "$VAR[VideoInfoPlotVar]" if detail else f"$INFO[{source}]"
        prefix = f"Window(Home).Property(Abyss.{view}"
        ready = f"String.IsEqual({prefix}Source),{source}) + !String.IsEmpty({source})"
        out += f'<variable name="Abyss{view}Plot">'
        if view == "Table":
            # The shows window has no default container while the toolbar has focus.
            plot = "Container(51).ListItem.Plot"
            out += (f'<value condition="Window.IsActive(11126) + String.IsEqual({prefix}Source),{plot})">'
                    f'$INFO[{prefix}Text)]</value><value condition="Window.IsActive(11126)">$INFO[{plot}]</value>')
        out += (f'<value condition="{ready}">$INFO[{prefix}Text)]</value>'
                f'<value>{native}</value></variable>')
    return out


def nav(left, right, up, down):
    return "".join(tag("on" + k, v) for k, v in zip(("left", "right", "up", "down"),
                                                   (left, right, up, down)) if v)


def btn(cid, text, x, y, w, h, action, links, test="", icon="", extra="", color=WHITE,
        align="left", size=21, focus=WHITE, icon_x=None, offset=45, surface="",
        selected="false", selected_icon=""):
    actions = [action] if isinstance(action, str) else action
    highlight = "<texturefocus/>"
    if focus == WHITE:
        highlight = '<texturefocus border="12" colordiffuse="1FFFFFFF">abyss/corner.png</texturefocus>'
        if color == WHITE:
            color = "FFC4C6CC"
    idle = f'<texturenofocus border="12" colordiffuse="{surface}">abyss/corner.png</texturenofocus>' if surface else "<texturenofocus/>"
    body = (visible(test) + links + tag("label", loc(text)) +
            "".join(tag("onclick", a) for a in actions if a) +
            f"<align>{align}</align><aligny>center</aligny><font>abyss{size}</font>"
            f"<textcolor>{color}</textcolor><focusedcolor>{focus}</focusedcolor>"
            + highlight + idle + "<shadowcolor>00000000</shadowcolor>" + extra)
    if icon:
        body += tag("textoffsetx", offset if text else 0)
    if not icon:
        return control("button", x, y, w, h, body, cid)
    if icon_x is None:
        icon_x = 1 if text else (w-26)//2
    body += tag("radioposx", icon_x) + tag("radioposy", (h-26)//2)
    body += "<radiowidth>26</radiowidth><radioheight>26</radioheight>" + tag("selected", selected)
    for state in ("on", "off"):
        for suffix, ink in (("focus", focus), ("nofocus", color)):
            name = "textureradio" + state + suffix
            glyph = selected_icon if selected_icon and state == "on" else icon
            body += f'<{name} colordiffuse="{ink}">abyss/{glyph}.png</{name}>'
    return control("radiobutton", x, y, w, h, body, cid)


def window(default, body, dialog=None, extra="", *, restore_focus=False):
    kind = f' type="dialog" id="{dialog}"' if dialog else ''
    always = "false" if restore_focus else "true"
    return (f'<window{kind}><defaultcontrol always="{always}">{default}</defaultcontrol>'
            + extra + '<controls>' + body + '</controls></window>')


def header_surface(x, y, width, fallback="", *, tint=None):
    # Static windows and uncached art use the renderer's no-art glass.
    texture = "header-icon" if width == 48 else "header-clock"
    if tint is None:
        tint = "$VAR[AbyssGlassLeft]" if width == 48 and x < 960 else "$VAR[AbyssGlassRight]"
    flat = "Skin.HasSetting(Abyss.FlatButtons)"
    return group(img("tab-active", x, y, width, 48, "$VAR[AbyssFlat]", flat, border="24,0,24,0")
                 + img("tab-active", x, y, width, 48, tint, "!" + flat, border="24,0,24,0")
                 + img(texture, x-15, y-15, width+30, 80, test="!" + flat, border="39,0,39,0"), fallback)


PROFILE_VISIBLE = ("String.IsEqual(Skin.String(Abyss.ProfileName),yes) | "
                   "[String.IsEmpty(Skin.String(Abyss.ProfileName)) + "
                   "[System.HasLoginScreen | Integer.IsGreater(System.ProfileCount,1)]]")


def profile_backdrop(clock_x, y, fallback=""):
    # Let Kodi size the background to its own typeface on native windows.
    # This disabled, inkless control measures only. It cannot take focus.
    def layer(texture, height, margin, radius, color):
        inset = PROFILE_PADDING//2 + margin
        left = clock_x - PROFILE_GAP - PROFILE_MAX - margin
        width = PROFILE_MAX + 2*margin
        measure = (f'<control type="button"><width min="{PROFILE_MIN+2*margin}" max="{width}">auto</width>'
                   f'<height>{height}</height><font>abyss19</font><textoffsetx>{inset}</textoffsetx>'
                   '<label>$INFO[System.ProfileName]</label><enable>false</enable>'
                   '<disabledcolor>00000000</disabledcolor><shadowcolor>00000000</shadowcolor>'
                   f'<texturefocus/><texturenofocus border="{radius},0,{radius},0" colordiffuse="{color}">'
                   f'abyss/{texture}.png</texturenofocus></control>')
        return control("grouplist", left, y-margin, width, height,
                       "<orientation>horizontal</orientation><align>right</align>" + measure)
    flat = "Skin.HasSetting(Abyss.FlatButtons)"
    return group(group(layer("tab-active", 48, 0, 24, "$VAR[AbyssFlat]"), flat)
                 + group(layer("tab-active", 48, 0, 24, "$VAR[AbyssGlassRight]")
                         + layer("header-clock", 80, 15, 39, "FFFFFFFF"), "!" + flat), fallback)


def clock_face(width, right, y, fallback, profile, decorate=None):
    x = right - width
    body = header_surface(x, y, width, fallback)
    body += label("[B]$INFO[System.Time][/B]", x, y, width, 48, 19, "E0FFFFFF", "center", shadow="7C000000")
    if decorate:
        body = decorate("clock", width, body)
    if profile:
        show = f"[{PROFILE_VISIBLE}] + {fallback}" if fallback else PROFILE_VISIBLE
        account = profile_backdrop(x, y, show)
        account += label("$INFO[System.ProfileName]", x-PROFILE_GAP-PROFILE_MAX+24, y, PROFILE_MAX-PROFILE_PADDING,
                         48, 19, WHITE, "right", PROFILE_VISIBLE, shadow="7C000000")
        account += img("Users", x-PROFILE_GAP-44, y+12, 24, 24, WHITE, PROFILE_VISIBLE)
        body += decorate("profile", width, account) if decorate else account
    return body


def header_clock(fallback="", *, right=CLOCK_RIGHT, y=23, profile=True, decorate=None):
    return "".join(group(clock_face(width, right, y, fallback, profile, decorate), test)
                   for width, test in CLOCK_FORMATS)


def glass_control(cid, icon, x, y, width, action, links, *, text="", extra="", selected="false", selected_icon=""):
    """Use Home's 48 px lens, 26 px glyph and 52 px focus across the library."""
    focused = f"Control.HasFocus({cid})"
    if width == 48:
        body = img("round", x-2, y-2, 52, 52, "FFF5F5F7", focused)
    else:
        body = img("tab-active", x-2, y-2, width+4, 52, "FFF5F5F7", focused, border="24,0,24,0")
    offset = 18 if text else 11
    idle = "!" + focused
    if selected_icon:
        body += img(selected_icon, x+offset, y+12, 26, 26, "7C000000", f"{idle} + [{selected}]")
        idle += f" + ![{selected}]"
    body += img(icon, x+offset, y+12, 26, 26, "7C000000", idle)
    button = btn(cid, text, x, y, width, 48, action, links, icon=icon, color="E0FFFFFF", focus="FF101115",
                 icon_x=offset, offset=50, size=18 if text else 21, extra=extra,
                 selected=selected, selected_icon=selected_icon)
    return body + (tab_type(button, home=True) if text else button)


def header_button(cid, icon, x, action, links, fallback=""):
    return header_surface(x, 23, 48, fallback) + glass_control(cid, icon, x, 23, 48, action, links)


def tab_type(xml, *, home=False):
    # The bundled Google Sans Semibold is a Latin subset. Keep Kodi's full
    # fallback coverage for other languages and preserve the home pill size.
    latin = "String.IsEqual(System.Language,French) | String.StartsWith(System.Language,English)"
    face, size = ("Tab", 18) if home else ("Section", 21)
    return xml.replace(f"<font>abyss{size}</font>",
                       f'<include condition="{latin}">Abyss{face}Latin</include>'
                       f'<include condition="![{latin}]">Abyss{face}Default</include>')


def back_button(dest, *, x=1580, y=32):
    return btn(8320, 210, x, y, 225, 56, "PreviousMenu", nav(dest, dest, dest, dest),
               icon="ArrowLeft", offset=49, icon_x=13, color="CB1Text", surface="CB1Active")


def divider(x, y, width, height=1):
    return img("colors/white.png", x, y, width, height, "21FFFFFF")


def panel():
    return img("studio", 0, 0, "100%", "100%")


def motion(duration, *, rail=False):
    normal, reduced = (duration, 115) if rail else ((duration + 1) // 2, 58)
    return (f'<include condition="!Skin.HasSetting(Abyss.Reduce)">AbyssTime{normal}</include>'
            f'<include condition="Skin.HasSetting(Abyss.Reduce)">AbyssTime{reduced}</include>')
