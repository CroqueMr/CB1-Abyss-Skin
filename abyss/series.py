# SPDX-License-Identifier: GPL-2.0-or-later
"""Remember an episode cursor per season for the lifetime of one Kodi info sheet."""


def suggestions(episodes):
    # Rewatches and bookmarks synced from a different client can precede
    # a gap. Prefer the latest valid resume, then the first unseen episode.
    def order(row):
        point = row.get("resume") or {}
        pending = 0 < point.get("position", 0) < point.get("total", 0)
        return (2 if pending else 0 if row.get("playcount") else 1,
                row.get("lastplayed", "") if pending else "", -row["season"], -row["episode"])

    picks = {}
    for row in episodes:
        key = str(row["season"])
        if key not in picks or order(row) > order(picks[key]):
            picks[key] = row
    regular = [item for key, item in picks.items() if key != "0"]
    first = max(regular or picks.values(), key=order, default=None)
    return (str(first["season"]) if first else "", {key: str(row["episodeid"]) for key, row in picks.items()})


def locate(cid, field, target):
    import xbmc

    count = xbmc.getInfoLabel(f"Container({cid}).NumItems")
    for pos in range(int(count or 0)):
        if xbmc.getInfoLabel(f"Container({cid}).ListItemAbsolute({pos}).{field}") == target:
            return pos
    return 0


class Cursor:
    def __init__(self, show, direct=None):
        from sheets_runtime import rpc

        rows = rpc("VideoLibrary.GetEpisodes", tvshowid=int(show),
                   properties=["season", "episode", "playcount", "resume", "lastplayed"])
        self.show = show
        self.direct = direct
        self.initial, self.saved = suggestions(rows.get("episodes", []))
        self.season = ""
        self.last = None

    def update(self, win):
        import xbmc

        label = xbmc.getInfoLabel
        # A native season folder only has the episode rail. The virtual
        # All seasons folder starts at the same resume as the show itself.
        if self.direct is not None:
            if self.initial and label("Container(5104).ListItem.DBType") == "episode":
                if xbmc.getCondVisibility("Container(5104).IsUpdating"):
                    return
                target = self.saved.get(self.direct or self.initial)
                self.initial = ""
                if target and xbmc.getCondVisibility("Control.HasFocus(5300)"):
                    win.getControl(5104).selectItem(locate(5104, "DBID", target))
            return
        season = label("Container(5106).ListItem.Season")
        item = label("Container(5104).ListItem.DBID")
        if not season or self.last == (season, item):
            return
        if xbmc.getCondVisibility("Container(5106).IsUpdating"):
            return
        if self.initial:
            preferred, self.initial = self.initial, ""
            if season != preferred and xbmc.getCondVisibility("Control.HasFocus(5300)"):
                win.getControl(5106).selectItem(locate(5106, "Season", preferred))
                return
        # Directory responses may arrive after the next keypress. Only
        # restore the row once, without ever moving focus or overriding a key.
        if (season != label("Container(5104).ListItem.Season") or
                xbmc.getCondVisibility("Container(5104).IsUpdating")):
            return
        if not item.isdigit():
            return
        if self.season != season:
            if self.season and not xbmc.getCondVisibility("Control.HasFocus(5104)"):
                win.clearProperty("Abyss.Preview")
            self.season = season
            previous = self.saved.get(season)
            if previous and previous != item and not xbmc.getCondVisibility("Control.HasFocus(5104)"):
                win.getControl(5104).selectItem(locate(5104, "DBID", previous))
                return
        self.last = (season, item)
        self.saved[season] = item


def command(action, episode):
    import xbmc
    import xbmcgui
    from sheets_runtime import rpc

    def current():
        label = xbmc.getInfoLabel
        if label("Container(5104).ListItem.DBType") != "episode":
            return False
        if (label("ListItem.DBType") == "tvshow" and
                label("Container(5106).ListItem.Season") != label("Container(5104).ListItem.Season")):
            return False
        return (xbmc.getCondVisibility("Window.IsActive(movieinformation)") and
                episode == label("Container(5104).ListItem.DBID") and
                not xbmc.getCondVisibility("Container(5104).IsUpdating"))

    if not episode.isdigit() or not current():
        return
    fields = {"seriesplay": ["title", "season", "episode", "resume"],
              "serieswatched": ["playcount"], "seriesplot": ["title", "plot", "cast"]}
    details = rpc("VideoLibrary.GetEpisodeDetails", episodeid=int(episode), properties=fields[action])
    item = details.get("episodedetails")
    if not item or not current():
        return
    if action == "serieswatched":
        rpc("VideoLibrary.SetEpisodeDetails", episodeid=int(episode),
            playcount=0 if item["playcount"] else 1, resume={"position": 0.0, "total": 0.0})
        return
    dialog = xbmcgui.Dialog()
    text = xbmc.getLocalizedString
    if action == "seriesplot":
        if (xbmc.getInfoLabel("ListItem.DBType") == "tvshow" and
                xbmc.getInfoLabel("Window(movieinformation).Property(Abyss.Preview)") != "episode"):
            title = xbmc.getInfoLabel("ListItem.Title")
            body = xbmc.getInfoLabel("ListItem.Plot")
            cast = xbmc.getInfoLabel("ListItem.Cast(comma)")
            dialog.textviewer(title, body + ("[CR][CR][B]" + text(206) + "[/B]   " + cast if cast else ""))
            return
        names = ", ".join(dict.fromkeys(actor["name"] for actor in item["cast"] if actor.get("name")))
        dialog.textviewer(item["title"], item["plot"] + ("[CR][CR][B]" + text(206) + "[/B]   " + names if names else ""))
        return
    point = item.get("resume") or {}
    pos = int(point.get("position", 0))
    resume = 0 < pos < point.get("total", 0)
    options = [text(12021) if resume else text(208)]
    if resume:
        options.insert(0, f"{text(12023)} {pos//3600:d}:{pos//60%60:02d}:{pos%60:02d}")
    choice = dialog.select(f'S{item["season"]} E{item["episode"]}  ·  {item["title"]}', options)
    if choice < 0 or not current():
        return
    xbmc.executebuiltin("Dialog.Close(movieinformation)", True)
    rpc("Player.Open", item={"episodeid": int(episode)}, options={"resume": resume and choice == 0})
