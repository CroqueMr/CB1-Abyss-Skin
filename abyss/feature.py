# SPDX-License-Identifier: GPL-2.0-or-later
"""File information and one-shot track choices scoped to this dialog and media ID."""

import xbmc
import xbmcgui
from sheets_runtime import rpc

DIALOG = 12003
STREAMS = ("audio", "subtitle")


def describe(track):
    lang = track.get("language", "")
    name = xbmc.convertLanguage(lang, xbmc.ENGLISH_NAME) if lang else ""
    return " · ".join(
        filter(None, [name or lang, track.get("codec", "").upper(), str(track.get("channels", ""))])
    )


def field(win, key):
    return win.getProperty("Ink." + key)


def put(win, key, value):
    win.setProperty("Ink." + key, str(value))


def identity():
    win = xbmcgui.Window(DIALOG)
    kind = win.getProperty("Abyss.Kind")
    number = win.getProperty("Abyss.Media")
    return win, kind, int(number) if number.isdecimal() else 0


def info(kind, number):
    command = kind.capitalize()
    return rpc(
        "VideoLibrary.Get" + command + "Details",
        **{kind + "id": number},
        properties=["streamdetails", "file", "director", "resume", "plot", "cast"],
    ).get(kind + "details", {})


def inspect(action):
    win, kind, number = identity()
    if not number or kind not in ("movie", "episode"):
        return
    record = info(kind, number)
    if not record or identity()[1:] != (kind, number):
        return
    put(win, "resume", "yes" if record.get("resume", {}).get("position", 0) > 0 else "")
    if action == "initial":
        # A dynamically supplied library entry can arrive without ListItem.Cast.
        for i, person in enumerate(record.get("cast", [])[:5]):
            for k in ("name", "role", "thumbnail"):
                put(win, "cast" + str(i) + k, person.get(k, ""))
    tracks = record.get("streamdetails", {})
    for k in STREAMS:
        choices = [describe(stream) or str(i + 1) for i, stream in enumerate(tracks.get(k, []))]
        if k == "subtitle":
            choices.insert(0, xbmc.getLocalizedString(351))
        if action == k and choices:
            now = int(field(win, k + "ID") or ("-1" if k == "subtitle" else "0"))
            selected = xbmcgui.Dialog().select(
                xbmc.getLocalizedString(31858 if k == "audio" else 31859),
                choices,
                preselect=now + int(k == "subtitle"),
            )
            if selected >= 0:
                put(win, k + "ID", selected - int(k == "subtitle"))
                put(win, k, choices[selected])
        elif not field(win, k + "ID"):
            put(win, k, choices[0] if choices else "—")
    video = next(iter(tracks.get("video", [])), {})
    detail = " · ".join(
        filter(
            None,
            [
                str(video.get("width", "")) + " × " + str(video.get("height", ""))
                if video.get("width")
                else "",
                video.get("codec", "").upper(),
                {"dolbyvision": "Dolby Vision", "hdr10plus": "HDR10+"}.get(
                    video.get("hdrtype"), video.get("hdrtype", "").upper()
                ),
            ],
        )
    )
    put(win, "source", detail or record.get("file", "").split(".")[-1].upper()[:8] or "—")
    if action in ("source", "director", "plot"):
        title = record.get("label", "")
        if action == "source":
            import os

            body = detail + "\n\n" + os.path.basename(record.get("file", ""))
        elif action == "plot":
            body = record.get("plot", "")
        else:
            body = "\n".join(record.get("director", []))
        xbmcgui.Dialog().textviewer(title, body or "—")


def play(resume):
    win, kind, number = identity()
    if kind not in ("movie", "episode") or not number:
        return
    selected = {k: int(field(win, k + "ID")) for k in STREAMS if field(win, k + "ID")}
    xbmc.executebuiltin("Dialog.Close(movieinformation)", True)
    result = rpc("Player.Open", item={kind + "id": number}, options={"resume": resume})
    if not selected or result != "OK":
        return
    # Match the actual file's tracks before changing playback. Never fall
    # through to whatever happens to play next after a cancelled start.
    monitor = xbmc.Monitor()
    for _ in range(60):
        if monitor.waitForAbort(0.20):
            return
        if not xbmc.getCondVisibility("Player.HasVideo"):
            continue
        item = rpc("Player.GetItem", playerid=1).get("item", {})
        if not item:
            continue
        if (item.get("type"), item.get("id")) != (kind, number):
            return
        desc = rpc("Player.GetProperties", playerid=1, properties=["audiostreams", "subtitles"])
        if not desc.get("audiostreams"):
            continue
        audio = selected.get("audio", -1)
        if 0 <= audio < len(desc["audiostreams"]):
            rpc("Player.SetAudioStream", playerid=1, stream=audio)
        if "subtitle" in selected:
            sub = selected["subtitle"]
            if sub < 0:
                rpc("Player.SetSubtitle", playerid=1, subtitle="off")
            elif sub < len(desc.get("subtitles", [])):
                rpc("Player.SetSubtitle", playerid=1, subtitle=sub, enable=True)
        return
