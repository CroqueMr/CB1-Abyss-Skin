# SPDX-License-Identifier: GPL-2.0-or-later
"""Home episodes in series activity order. Kodi sorts multipaths by item label."""

FIELDS = ["title", "showtitle", "tvshowid", "season", "episode", "file", "resume", "playcount",
          "lastplayed", "art", "plot", "genre", "firstaired", "rating", "runtime", "streamdetails"]
REGULAR = {"field": "season", "operator": "greaterthan", "value": "0"}


def select(shows, resumes, first_unwatched):
    # A synced bookmark can predate a gap, be on a rewatch or have no lastplayed.
    pending = {}
    for item in resumes:
        point = item.get("resume") or {}
        if item["season"] <= 0 or not 0 < point.get("position", 0) < point.get("total", 0):
            continue
        show = item["tvshowid"]
        if show not in pending or item["lastplayed"] > pending[show]["lastplayed"]:
            pending[show] = item

    activity = {show: item["lastplayed"] for show, item in pending.items()}
    for item in shows:
        show = item["tvshowid"]
        watched = item["watchedepisodes"]
        if show in pending or (item["episode"] > watched and (watched or item["lastplayed"])):
            activity[show] = max(activity.get(show, ""), item["lastplayed"])

    for show in sorted(activity, key=lambda key: (activity[key], key), reverse=True):
        episode = pending.get(show) or first_unwatched(show)
        if episode:
            yield episode


def entry(data):
    import xbmc
    import xbmcgui

    item = xbmcgui.ListItem(data["label"], offscreen=True)
    # Kodi serializes fallback texture names as image URLs. Let the skin
    # resolve its own default icon when the library has no artwork.
    item.setArt({key: value for key, value in data.get("art", {}).items() if key != "icon"})
    item.setProperty("IsPlayable", "true")
    item.setProperty("ParentPath", f'videodb://tvshows/titles/{data["tvshowid"]}/{data["season"]}/')
    tag = item.getVideoInfoTag()
    tag.setMediaType("episode")
    tag.setDbId(data["episodeid"])
    tag.setFilenameAndPath(data["file"])
    tag.setTitle(data["title"])
    tag.setTvShowTitle(data["showtitle"])
    tag.setSeason(data["season"])
    tag.setEpisode(data["episode"])
    tag.setPlaycount(data["playcount"])
    tag.setPlot(data.get("plot", ""))
    tag.setGenres(data.get("genre", []))
    tag.setDuration(data.get("runtime", 0))
    if data.get("firstaired"):
        tag.setFirstAired(data["firstaired"])
    if data.get("rating"):
        tag.setRating(data["rating"])
    if data["lastplayed"]:
        tag.setLastPlayed(data["lastplayed"])
    point = data["resume"]
    if 0 < point["position"] < point["total"]:
        tag.setResumePoint(point["position"], point["total"])
    streams = data.get("streamdetails", {})
    for v in streams.get("video", []):
        tag.addVideoStream(xbmc.VideoStreamDetail(v["width"], v["height"], v["aspect"], v["duration"],
                                                  v["codec"], v["stereomode"], v["language"], v["hdrtype"]))
    for a in streams.get("audio", []):
        tag.addAudioStream(xbmc.AudioStreamDetail(a["channels"], a["codec"], a["language"]))
    return data["file"], item, False


def listing(handle):
    import xbmcplugin
    from sheets_runtime import rpc

    def episodes(rule, **params):
        result = rpc("VideoLibrary.GetEpisodes", properties=FIELDS, filter={"and": [REGULAR, rule]}, **params)
        return result.get("episodes", [])

    def first_unwatched(show):
        rows = episodes({"field": "playcount", "operator": "lessthan", "value": "1"},
                        tvshowid=show, sort={"method": "episode", "order": "ascending"}, limits={"end": 1})
        return rows[0] if rows else None

    shows = rpc("VideoLibrary.GetTVShows", properties=["episode", "watchedepisodes", "lastplayed"])
    resumes = episodes({"field": "inprogress", "operator": "true", "value": "true"})
    items = select(shows.get("tvshows", []), resumes, first_unwatched)
    xbmcplugin.addDirectoryItems(handle, [entry(item) for item in items])
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)
