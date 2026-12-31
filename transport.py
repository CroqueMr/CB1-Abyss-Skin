# SPDX-License-Identifier: GPL-2.0-or-later
"""Only park a video that the user left playing in fullscreen."""

from xml.etree import ElementTree as ET


def install(xml, timers):
    path = xml / "VideoFullScreen.xml"
    doc = ET.parse(path)
    player = doc.getroot()
    key = "Abyss.Parked"
    saved = f"Window(Home).Property({key})"
    video = "Player.HasVideo + !Player.IsRemote + !VideoPlayer.Content(LiveTV)"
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
