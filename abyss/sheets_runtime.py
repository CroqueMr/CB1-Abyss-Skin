# SPDX-License-Identifier: GPL-2.0-or-later
"""Library-backed dialogs. Only local database IDs pass through skin actions."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json

import xbmc
import xbmcgui
import xbmcvfs

ROOT = Path(__file__).parent
ADDON = "skin.abyss"
ART = ["title", "art", "year", "genre", "runtime"]
MOVIE = ART + ["plot", "file", "director", "streamdetails", "setid", "rating", "resume"]
BACK = (10, 92, 216)
MODES = {"search": 101, "cast": 201, "collection": 203, "album": 204, "versions": 205}


def rpc(method, **params):
    reply = json.loads(xbmc.executeJSONRPC(json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})))
    if "error" in reply:
        xbmc.log("Abyss: " + method + " " + str(reply["error"].get("code")), xbmc.LOGWARNING)
    return reply.get("result") or {}


def layout():
    base = Path(xbmcvfs.translatePath("special://xbmc/system/keyboardlayouts/"))
    value = rpc("Settings.GetSettingValue", setting="locale.keyboardlayouts").get("value", [])
    preferred = value[0] if isinstance(value, list) and value else str(value).split("|")[0]
    french = xbmc.getLanguage(xbmc.ISO_639_1) == "fr"
    if "abc" in preferred.lower():
        preferred = "French AZERTY" if french else "English QWERTY"
    if french and preferred in ("", "English QWERTY"):
        preferred = "French AZERTY"
    for filename in [*sorted(base.glob("*.xml")),base/("french.xml" if french else "english.xml")]:
        if not filename.is_file():
            continue
        for item in ET.parse(filename).getroot().findall("layout"):
            name = item.get("language","")+" "+item.get("layout","")
            if name != preferred or "abc" in name.lower():
                continue
            rows = {kb.get("modifiers",""): [(r.text or "") for r in kb.findall("row")]
                    for kb in item.findall("keyboard")}
            if "" in rows and len(rows[""]) == 4 and max(map(len,rows[""])) <= 12:
                return name, (rows[""], rows.get("shift", rows[""]),
                              next((a for k,a in rows.items() if "symbol" in k),rows[""]))
    return None


def caption(movie):
    minutes = movie.get("runtime",0)//60
    return "    ·    ".join(filter(None,[str(movie.get("year") or ""),
        f"{minutes//60} h {minutes%60:02}" if minutes else "", next(iter(movie.get("genre",[])), "")]))


def thumbnail(art):
    return art.get("landscape") or art.get("thumb") or art.get("fanart") or art.get("poster","")


def card(data):
    if "albumid" in data or "songid" in data:
        kind = 132 if "albumid" in data else 134
        detail = "   ·   ".join(filter(None, (xbmc.getLocalizedString(kind), ", ".join(data.get("artist", [])))))
        item = xbmcgui.ListItem(data.get("title") or data["label"], detail)
        item.setArt({"thumb": data.get("thumbnail") or "DefaultAlbumCover.png"})
        item.setProperty("music", "1")
        return item
    item = xbmcgui.ListItem(data.get("title") or data["label"], caption(data))
    art = data.get("art",{}).copy()
    art["thumb"] = thumbnail(art)
    item.setArt(art)
    tag = item.getVideoInfoTag()
    if "movieid" in data:
        tag.setDbId(data["movieid"])
        tag.setMediaType("movie")
    for v in data.get("streamdetails",{}).get("video",[])[:1]:
        stream=xbmc.VideoStreamDetail()
        stream.setWidth(v.get("width",0))
        stream.setHeight(v.get("height",0))
        stream.setHDRType(v.get("hdrtype",""))
        tag.addVideoStream(stream)
    for a in data.get("streamdetails",{}).get("audio",[])[:1]:
        stream=xbmc.AudioStreamDetail()
        stream.setCodec(a.get("codec",""))
        tag.addAudioStream(stream)
    tag.setYear(data.get("year",0))
    tag.setDuration(data.get("runtime",0))
    tag.setGenres(data.get("genre",[]))
    from excerpt import fit
    tag.setPlot(fit("Home", data.get("plot","")))
    if data.get("rating"):
        tag.setRating(data["rating"])
    resume=data.get("resume") or {}
    if resume.get("total",0)>0:
        tag.setResumePoint(resume.get("position",0),resume["total"])
    return item


def info(movie):
    li = card(movie)
    key = "tvshow" if "tvshowid" in movie else "movie"
    data = rpc("VideoLibrary.Get"+("TVShowDetails" if key=="tvshow" else "MovieDetails"),
               **{key+"id":movie[key+"id"]}, properties=ART+["plot","file"]).get(key+"details",{})
    tag = li.getVideoInfoTag()
    tag.setDbId(movie[key+"id"])
    tag.setMediaType(key)
    tag.setTitle(movie["title"] or movie["label"])
    tag.setYear(movie.get("year",0))
    tag.setPlot(data.get("plot",""))
    tag.setDuration(movie.get("runtime",0))
    tag.setGenres(movie.get("genre",[]))
    li.setPath(data.get("file",""))
    xbmcgui.Dialog().info(li)


def movie_query(condition, limit):
    return rpc("VideoLibrary.GetMovies", filter=condition, properties=ART,
               limits={"end":limit}, sort={"method":"year","order":"descending"}).get("movies",[])


class Sheet(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.items = []
        self.selected = None
        self.last = -1
        self.query = ""
        self.mode = 0
        self.kind, self.dbid = self.request
        if self.kind=="search":
            self.setProperty("layout",self.keyboard[0].replace("French AZERTY","Français   AZERTY") if xbmc.getLanguage(xbmc.ISO_639_1)=="fr" else self.keyboard[0])
            self.keys()
        if self.kind=="album":
            self.tracks()
        if self.kind in ("versions","collection","cast"):
            self.video()
        if self.kind!="search" and not self.items:
            self.close()
            return
        self.setFocusId(MODES[self.kind])
        if self.kind=="cast":
            self.filmography()

    def keys(self):
        rows = self.keyboard[1][self.mode]
        self.letters = "".join(row.ljust(12)[:12] for row in rows)
        for index,letter in enumerate(self.letters):
            self.getControl(101+index).setLabel(letter)
        for index,label in enumerate(["    Aa","#+=",xbmc.getLocalizedString(20182),"","OK"]):
            self.getControl(149+index).setLabel(label)

    def update_results(self):
        self.setProperty("query",self.query+"│")
        results=self.getControl(200)
        results.reset()
        self.items=[]
        q=self.query.strip()
        if not q:
            return
        condition={"field":"title","operator":"contains","value":q}
        # Dispatch a bounded query to the active library only. Video search
        # must stay responsive with a large music library on a network drive.
        if self.music_search:
            self.items = audio_results(q)
        else:
            self.items=movie_query(condition,24)
            self.items+=rpc("VideoLibrary.GetTVShows",filter=condition,properties=ART,
                            limits={"end":12}).get("tvshows",[])
        results.addItems([card(m) for m in self.items])

    def tracks(self):
        album=rpc("AudioLibrary.GetAlbumDetails",albumid=self.dbid,
                  properties=["artist","thumbnail","genre","year","title"]).get("albumdetails",{})
        self.setProperty("cover",album.get("thumbnail",""))
        self.setProperty("film",album.get("title",""))
        self.setProperty("artist","    ·    ".join(filter(None,[", ".join(album.get("artist",[])),str(album.get("year") or "")])))
        self.setProperty("style",", ".join(album.get("genre",[])))
        self.items=rpc("AudioLibrary.GetSongs",filter={"albumid":self.dbid},
                       properties=["title","track","disc","duration","file","samplerate","channels","artist"],
                       sort={"method":"track"}).get("songs",[])
        self.items.sort(key=lambda s: (s.get("disc") or 1, s.get("track") or 0, s["songid"]))
        discs = max((s.get("disc", 0) for s in self.items), default=0)
        minutes, seconds = divmod(sum(s.get("duration", 0) for s in self.items), 60)
        self.setProperty("summary", f"{len(self.items)}    ·    {minutes}:{seconds:02}")
        for i,song in enumerate(self.items):
            secs=song.get("duration",0)
            li=xbmcgui.ListItem(song["title"] or song["label"],f"{secs//60:02}:{secs%60:02}")
            disc = str(song.get("disc") or 1) + "·" if discs > 1 else ""
            li.setProperty("number", disc + f"{song.get('track') or i+1:02}")
            li.setProperty("songpath", song.get("file", ""))
            details = [", ".join(song.get("artist", [])), Path(song.get("file","")).suffix.lstrip(".").upper()]
            details = [part for part in details if part]
            if song.get("samplerate"):
                details.append(f"{song['samplerate']/1000:g} kHz")
            if song.get("channels"):
                details.append(str(song["channels"])+" ch")
            li.setProperty("audio","    ·    ".join(details))
            self.getControl(204).addItem(li)

    def video(self):
        if self.kind=="collection":
            data=rpc("VideoLibrary.GetMovieSetDetails",setid=self.dbid,
                     movies={"properties":MOVIE,"sort":{"method":"year"}}).get("setdetails",{})
            self.setProperty("film",data.get("label",""))
            self.items=data.get("movies",[])
            self.getControl(203).addItems([card(m) for m in self.items])
            return
        movie=rpc("VideoLibrary.GetMovieDetails",movieid=self.dbid,
                  properties=MOVIE+["cast"]).get("moviedetails",{})
        self.setProperty("film",movie.get("title",""))
        if self.kind=="cast":
            self.items=movie.get("cast",[])
            for actor in self.items:
                li=xbmcgui.ListItem(actor["name"],actor.get("role",""))
                li.setArt({"thumb":actor.get("thumbnail") or "DefaultActor.png"})
                self.getControl(201).addItem(li)
            return
        art=movie.get("art",{})
        self.setProperty("cover",thumbnail(art))
        self.setProperty("meta",caption(movie))
        self.items=[m for m in rpc("Files.GetDirectory",directory=f"videodb://movies/titles/{self.dbid}/1/",
                                    media="video",properties=["streamdetails","title","file"]).get("files",[])
                    if m.get("filetype")=="file" and m.get("file")]
        for item in self.items:
            sd=item.get("streamdetails",{})
            v=next(iter(sd.get("video",[])),{})
            a=next(iter(sd.get("audio",[])),{})
            resolution=f"{v['width']} × {v['height']}" if v.get("width") and v.get("height") else "—"
            li=xbmcgui.ListItem(item["label"],resolution)
            hdr=v.get("hdrtype","").lower()
            li.setProperty("hdr",{"dolbyvision":"Dolby Vision","hdr10plus":"HDR10+","hdr10":"HDR10",
                                  "hlg":"HLG","sdr":"SDR"}.get(hdr,hdr.upper() or "—"))
            codec = a.get("codec", "")
            li.setProperty("audio", {"truehd_atmos":"TrueHD Atmos", "truehd":"TrueHD", "dca":"DTS",
                                     "dtshd_ma":"DTS-HD MA","eac3":"DD+","eac3_atmos":"DD+ Atmos"}.get(
                                         codec, codec.replace("_"," ").upper() or "—"))
            self.getControl(205).addItem(li)

    def filmography(self):
        idx=self.getControl(201).getSelectedPosition()
        if idx==self.last or not 0<=idx<len(self.items):
            return
        self.last=idx
        self.movies=movie_query({"actor":self.items[idx]["name"]},36)
        listing=self.getControl(202)
        listing.reset()
        for m in self.movies:
            li=card(m)
            li.setLabel2(str(m.get("year") or ""))
            listing.addItem(li)

    def onAction(self,action):
        if action.getId() in BACK:
            self.close()
        elif self.kind=="cast" and self.getFocusId()==201:
            self.filmography()
        elif self.kind=="search":
            code=action.getButtonCode()
            if code and code & 0xFF00 == 0xF100 and 32<=code & 255<127:
                self.query=(self.query+chr(code&255))[:60]
                self.update_results()
            elif action.getId()==110:
                self.onClick(152)

    def onClick(self,cid):
        if cid==21 or cid==31:
            self.close()
        elif cid==32:
            self.close()
            xbmc.executebuiltin("ActivateWindow(Home)")
        elif 101<=cid<=148 or cid in (20,151,152):
            if cid==20:
                self.query=""
            elif cid==152:
                self.query=self.query[:-1]
            else:
                self.query=(self.query+(" " if cid==151 else self.letters[cid-101]))[:60]
            self.update_results()
        elif cid in (149,150):
            self.mode=0 if self.mode==cid-148 else cid-148
            self.keys()
        elif cid in (153,201):
            if self.getControl(200 if cid==153 else 202).size():
                self.setFocusId(200 if cid==153 else 202)
        elif self.kind == "album" and cid in (301, 302, 303):
            if cid == 302:
                if rpc("Playlist.Add", playlistid=0, item={"albumid": self.dbid}) == "OK":
                    xbmcgui.Dialog().notification(xbmc.getLocalizedString(13350), self.getProperty("film"),
                                                  self.getProperty("cover"), 1950, False)
                return
            if cid == 301 and not self.items:
                return
            self.selected = {"queue": True} if cid == 303 else dict(self.items[0], play_all=True)
            self.close()
        elif cid in (200,202,203,204,205):
            items=self.movies if cid==202 else self.items
            pos=self.getControl(cid).getSelectedPosition()
            if 0<=pos<len(items):
                self.selected=items[pos]
                self.close()


def choose_sounds():
    setting = "audiooutput.guisoundmode"
    current = rpc("Settings.GetSettingValue", setting=setting).get("value")
    # Keep Kodi's sound mode values as the indices, starting with Never.
    labels = [xbmc.getLocalizedString(i) for i in (34123, 34121, 34122)]
    if current not in range(len(labels)):
        return
    choice = xbmcgui.Dialog().select(xbmc.getLocalizedString(34120), labels, preselect=current)
    if 0 <= choice < len(labels) and choice != current:
        rpc("Settings.SetSettingValue", setting=setting, value=choice)


def audio_results(query):
    results = []
    for name, field in (("Albums", "album"), ("Songs", "title"), ("Albums", "artist")):
        values = rpc("AudioLibrary.Get" + name, properties=["title", "artist", "thumbnail"],
                     filter={"field": field, "operator": "contains", "value": query},
                     limits={"end": 18}).get(name.lower(), [])
        results.extend(item for item in values if item not in results)
    return results


def play_record(album, songs, selected, *, play_all=False):
    # Revalidate before changing a playlist. A scan may have changed a
    # multi-disc release while its sheet was open.
    ids = [s.get("songid") for s in songs]
    if (selected not in ids or len(ids) != len(set(ids)) or
            not all(type(s) is int and s > 0 for s in ids) or
            not all(s.get("file") for s in songs)):
        return False
    if type(album) is not int or album <= 0:
        return False
    current = rpc("AudioLibrary.GetSongs", filter={"albumid": album},
                  properties=["file"]).get("songs", [])
    if {s.get("songid"): s.get("file") for s in current} != {s["songid"]: s["file"] for s in songs}:
        return False
    # Kodi can replace the whole album directly for the common Play all case.
    if play_all:
        return rpc("Player.Open", item={"albumid": album}) == "OK"

    def snapshot():
        return rpc("Playlist.GetItems", playlistid=0, properties=["file"])

    def entry(item):
        if item.get("type") == "song" and item.get("id", -1) > 0:
            return {"songid": item["id"]}
        return {"file": item.get("file")}

    old = snapshot()
    previous = [entry(item) for item in old.get("items", [])]
    if "limits" not in old or any(not next(iter(item.values())) for item in previous):
        return False
    if rpc("Playlist.Clear", playlistid=0) != "OK":
        return False
    added = rpc("Playlist.Add", playlistid=0, item=[{"songid": s} for s in ids])
    # GetItems runs after the queued mutations. Shuffle can change positions.
    state = snapshot()
    queued = [item.get("id") for item in state.get("items", [])]
    if added == "OK" and len(queued) == len(ids) and set(queued) == set(ids):
        if rpc("Player.Open", item={"playlistid": 0, "position": queued.index(selected)}) == "OK":
            return True
    # Do not overwrite another controller's replacement queue on failure.
    if "limits" in state and set(queued).issubset(ids) and snapshot() == state:
        if rpc("Playlist.Clear", playlistid=0) == "OK" and previous:
            rpc("Playlist.Add", playlistid=0, item=previous)
    return False


# @theme_hooks
def open_sheet(kind, key):
    if kind not in MODES or (kind!="search" and not key.isdecimal()):
        return
    window=Sheet("Abyss"+kind.title()+".xml",str(ROOT),"Default","1080i")
    window.request=(kind,int(key or 0))
    if kind=="search":
        window.music_search = xbmc.getCondVisibility("Window.IsActive(music)")
        window.keyboard=layout()
        if not window.keyboard:
            kb=xbmc.Keyboard("",xbmc.getLocalizedString(137))
            kb.doModal()
            if kb.isConfirmed() and kb.getText().strip():
                movies=(audio_results(kb.getText().strip()) if window.music_search else
                        movie_query({"field":"title","operator":"contains","value":kb.getText().strip()},36))
                selected=xbmcgui.Dialog().select(xbmc.getLocalizedString(31744),[m["label"] for m in movies])
                if selected>=0:
                    open_result(movies[selected])
            return
    if kind in ("search", "cast", "versions"):
        # Match the drawer blur and keep video frames out of the texture cache.
        from glass import cached, drawer_art, drawer_tiles
        home = xbmcgui.Window(10000)
        art = xbmc.getInfoLabel("ListItem.Art(fanart)")
        if not art:
            row = home.getProperty("Abyss.Row")
            if row.isdigit():
                art = xbmc.getInfoLabel(f"Container({row}).ListItem.Art(fanart)")
        picture = cached(art) if art else None
        if picture:
            tiles = [cached(url) if url else None for url in drawer_tiles(home)] if kind == "search" else []
            target = Path(xbmcvfs.translatePath("special://temp/")) / ("abyss-" + kind + ".png")
            try:
                drawer_art(picture, tiles, target)
                window.setProperty("backdrop", str(target))
            except (OSError, ImportError) as error:
                xbmc.log("Abyss: backdrop unavailable " + type(error).__name__, xbmc.LOGDEBUG)
    window.doModal()
    item=getattr(window,"selected",None)
    songs = getattr(window, "items", [])
    del window
    if not item:
        return
    if kind == "album" and item.get("queue"):
        xbmc.executebuiltin("ActivateWindow(musicplaylist)")
    elif kind == "album":
        if not play_record(int(key), songs, item["songid"], play_all=item.get("play_all", False)):
            xbmcgui.Dialog().notification(xbmc.getLocalizedString(16026), item.get("title", ""),
                                          xbmcgui.NOTIFICATION_ERROR)
    elif kind=="versions":
        rpc("Player.Open",item={"file":item["file"]},options={"resume":True})
    else:
        open_result(item)


def open_result(item):
    if "songid" in item:
        rpc("Player.Open", item={"songid": item["songid"]})
    elif "albumid" in item:
        open_sheet("album", str(item["albumid"]))
    else:
        info(item)
