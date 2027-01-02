# SPDX-License-Identifier: GPL-2.0-or-later
"""Profile-local Home shelves. Store references, never executable commands."""
from urllib.parse import quote, unquote
import re

from views import USER_ROW, unpack

WINDOWS = {"settings": 5, "playersettings": 14200, "mediasettings": 14211,
           "interfacesettings": 14206, "systemsettings": 13000, "systeminfo": 130}
FEEDS = {"movies": 31702, "shows": 31717, "episodes": 20360, "resume": 31700,
         "favourites": 10134}
VIDEO = {"movie": ("Movie","movies"), "show": ("TVShow","tvshows"), "episode": ("Episode","episodes")}
ITEMS = {"movie": 342, "show": 20343, "episode": 20360, "folder": 31888,
         "addon": 24001, "setting": 5, "feed": 31905}
ICONS = {"movie": "ListVideo", "show": "Monitor", "episode": "ListVideo", "folder": "Folder",
         "addon": "Puzzle", "setting": "Settings", "feed": "Rows3"}
DISPLAY = {**WINDOWS, **FEEDS}


def clean(name):
    return " ".join(name.translate(str.maketrans({"[":"(","]":")","$":""})).split())[:64]


def valid(ref):
    if not isinstance(ref, list) or len(ref) != 3 or not all(isinstance(s,str) for s in ref):
        return False
    kind, key, label = ref
    if not key:
        return False
    if kind in VIDEO:
        return key.isascii() and key.isdigit() and len(key) <= 9
    if kind == "feed":
        return key in FEEDS
    if kind == "setting":
        return key in WINDOWS
    if kind == "addon":
        return bool(re.fullmatch(r"[a-zA-Z0-9._-]+",key))
    return kind == "folder" and key.startswith(("/", "smb://", "nfs://", "special://", "sources://",
                                              "upnp://", "videodb://", "musicdb://", "plugin://",
                                              "dav://", "davs://", "sftp://", "ftp://", "multipath://"))


def decode(token):
    rows = {}
    for key, data in unpack(token).items():
        if not re.fullmatch(r"g:[0-9a-f]{12}",key) or not isinstance(data,dict):
            continue
        name, entries = data.get("name"), data.get("items")
        if isinstance(name,str) and clean(name) and isinstance(entries,list):
            rows[key] = {"name": clean(name), "items": [r for r in entries if valid(r)]}
    return rows


def caption(ref, get):
    kind, key, label = ref
    return get(DISPLAY[key]) if kind in ("setting","feed") else label


def pick(kind):
    import xbmc
    import xbmcgui
    from sheets_runtime import rpc
    dialog, get = xbmcgui.Dialog(), xbmc.getLocalizedString
    title = get(ITEMS[kind])
    if kind == "folder":
        path = dialog.browseSingle(0,title,"video")
        label = unquote(path.rstrip("/").split("/")[-1])
        return [[kind,path,clean(label) if label and "@" not in label else title]] if path else []
    if kind in VIDEO:
        media, field = VIDEO[kind]
        data = rpc("VideoLibrary.Get"+media+"s",sort={"method":"title","order":"ascending"})
        choices = [[kind,str(v[media.lower()+"id"]),v["label"]] for v in data.get(field) or []]
    elif kind == "addon":
        data = rpc("Addons.GetAddons",enabled=True,properties=["name"])
        choices = sorted(([kind,v["addonid"],v["name"]] for v in data.get("addons") or []
                         if v["type"] in ("xbmc.python.pluginsource","xbmc.python.script",
                                          "kodi.gameclient","kodi.standalonegame")),key=lambda r:r[2].casefold())
    else:
        choices = [[kind,k,""] for k in (WINDOWS if kind=="setting" else FEEDS)]
    if not choices:
        dialog.notification(title,get(31819))
        return []
    labels = [caption(r,get) for r in choices]
    return [choices[i] for i in dialog.multiselect(title,labels) or []]


def libraries(ref):
    """Expand automatic sources when the provider refreshes. No polling."""
    from sheets_runtime import rpc
    from favourite_items import sources
    kind, key, _ = ref
    if kind != "feed":
        yield ref
        return
    if key == "favourites":
        for path, label, icon in sources():
            yield ("favourite",path,(label,icon))
        return
    if key == "resume":
        import xbmc
        from views import WEEKS
        age = xbmc.getInfoLabel("Skin.String(Abyss.Weeks)")
        weeks = int(age) if age in map(str,WEEKS) else 12
        query = {"field":"inprogress","operator":"true","value":"true"}
        if weeks:
            query = {"and":[query,{"field":"lastplayed","operator":"inthelast","value":str(weeks*7)}]}
        rows = []
        for what in ("movie","episode"):
            media, field = VIDEO[what]
            result = rpc("VideoLibrary.Get"+media+"s",filter=query,properties=["lastplayed"],
                         sort={"method":"lastplayed","order":"descending"},limits={"end":16})
            for v in result.get(field) or []:
                rows.append((v["lastplayed"],what,str(v[what+"id"])))
        for _,what,uid in sorted(rows,reverse=True)[:16]:
            yield what,uid,""
        return
    what = {"movies":"movie","shows":"show","episodes":"episode"}[key]
    media, field = VIDEO[what]
    result = rpc("VideoLibrary.Get"+media+"s",sort={"method":"dateadded","order":"descending"},
                 limits={"end":12})
    for v in result.get(field) or []:
        yield what,str(v[media.lower()+"id"]),""


def expand(items):
    seen = set()
    for ref in items:
        for kind, uid, label in libraries(ref):
            if (kind, uid) not in seen:
                seen.add((kind,uid))
                yield kind,uid,label


def media_entry(kind, key):
    from sheets_runtime import card,rpc
    media = VIDEO[kind][0]
    vid = media.lower()
    props = ["art","title","plot","year","genre","rating","playcount","file"]
    if kind != "show":
        props += ["runtime","streamdetails","resume"]
    if kind == "episode":
        props.remove("year")
        props += ["showtitle","season","episode","tvshowid"]
    result = rpc("VideoLibrary.Get"+media+"Details",**{vid+"id":int(key)},properties=props)
    data = result.get(vid+"details")
    if not data:
        return None
    item = card(data)
    item.setProperty("librarypath",data.get("file",""))
    tag = item.getVideoInfoTag()
    tag.setDbId(int(key))
    tag.setMediaType(vid)
    tag.setTitle(data["title"])
    tag.setPlaycount(data.get("playcount",0))
    if kind == "show":
        return "videodb://tvshows/titles/"+key+"/",item,True
    if kind == "episode":
        tag.setSeason(data["season"])
        tag.setEpisode(data["episode"])
        tag.setTvShowTitle(data["showtitle"])
    tag.setFilenameAndPath(data["file"])
    item.setProperty("IsPlayable","true")
    return data["file"],item,False


def listing(handle,key):
    import xbmc
    import xbmcgui
    import xbmcplugin
    from favourite_items import entry
    shelf = decode(xbmc.getInfoLabel("Skin.String(Abyss.UserRows)")).get(key)
    out = []
    for kind, uid, label in expand(shelf["items"] if shelf else ()):
        if kind in VIDEO:
            media = media_entry(kind,uid)
            if media:
                out.append(media)
        elif kind == "favourite":
            out.append((uid,entry(uid,*label)[1],False))
        else:
            title = caption((kind,uid,label),xbmc.getLocalizedString)
            item = xbmcgui.ListItem(title,offscreen=True)
            item.setProperty("kind",kind)
            item.setProperty("typeLabel",xbmc.getLocalizedString(ITEMS[kind]))
            if kind == "folder":
                out.append((uid,item,True))
                continue
            # Reuse Kodi's own shortcut handling, with a restricted action and
            # an already validated window or add-on ID. Never parse a user label.
            action = "ActivateWindow" if kind=="setting" else "RunAddon"
            out.append(("favourites://"+quote(action+"("+uid+")",safe=""),item,False))
    xbmcplugin.addDirectoryItems(handle,out)
    xbmcplugin.endOfDirectory(handle,cacheToDisc=False)


class ShelfMenu:
    """A stack inside the existing editor. Only Apply writes the profile."""
    def __init__(self, editor):
        from weakref import proxy
        self.editor = proxy(editor)
        self.stack = []

    def open(self, stage, key="", argument=""):
        self.stack.append([stage,key,argument,""])
        self.show()

    def pop(self):
        self.stack.pop()
        if self.stack:
            self.show()
        else:
            self.editor.submenu = None
            self.editor.choice = None
            self.editor.render(self.editor.positions[self.editor.page])

    def show(self, focus=""):
        import xbmc
        from views import SHAPES, TYPE_NAMES, ART_LABELS, SIZES, WEEKS, label_age, kinds, row_style
        get = xbmc.getLocalizedString
        e = self.editor
        d = e.data
        stage, key, arg, previous = self.stack[-1]
        rows = d["userRows"]
        selected = None
        values = []
        add = values.append
        if stage == "manage":
            title = get(31899)
            add(("new",get(31900),"ListPlus"))
            for k, row in rows.items():
                add((k,row["name"],"Rows3",str(len(row["items"]))))
        elif stage == "details":
            title = rows[key]["name"]
            add(("content",get(31912),"ListVideo",str(len(rows[key]["items"]))))
            add(("row",get(31898),"Rows3"))
            add(("rename",get(31880)))
            add(("delete",get(31902)))
        elif stage == "content":
            title = rows[key]["name"]
            add(("add",get(31901),"ListPlus"))
            for i, item in enumerate(rows[key]["items"]):
                add((str(i),caption(item,get),ICONS[item[0]]))
        elif stage == "item":
            items = rows[key]["items"]
            title = caption(items[int(arg)],get)
            if int(arg)>0:
                add(("up",get(13332)))
            if int(arg)<len(items)-1:
                add(("down",get(13333)))
            add(("remove",get(1210)))
        elif stage == "add":
            title = get(31901)
            values = [(t,get(label),ICONS[t]) for t,label in ITEMS.items()]
        elif stage == "row":
            title = get(31898) if key=="*" else next(n for k,n,_ in d["rows"]["Home"] if k==key)
            size, mask = row_style(d,key)
            if key!="*":
                active = next(on for k,_,on in d["rows"]["Home"] if k==key)
                add(("toggle", get(31847),"","","", active))
                if key in rows:
                    add(("content",get(31912),"ListVideo",str(len(rows[key]["items"]))))
                add(("layout",get(31911) if mask else get(31800),"Rows3",
                     get(SIZES[size] if mask else ART_LABELS[size])))
            if mask and key != "*" and len(kinds(key)) > 1:
                add(("match", get(31934), "Rows3", "", "", key not in d["freeRows"]))
            for t in kinds(key):
                mode = d["typeArt"].get(key,{}).get(t,"inherit")
                add(("type."+t,get(TYPE_NAMES[t]),ICONS.get(t,"Folder"),get(SHAPES[mode])))
            if key!="*" and key not in ("Music","TV","DVR"):
                add(("seen",get(31904),"","","",key in d["hidden"]))
                add(("folders",get(31903),"Folder",str(len(d["exclude"].get(key,[])))))
            if key == "Resume":
                add(("age",get(31818),"Clock3",label_age(d["weeks"],get)))
        elif stage == "type":
            title = get(TYPE_NAMES[arg])
            values = [(v,get(label)) for v,label in SHAPES.items() if v!="square" or arg=="other"]
            selected = d["typeArt"].get(key,{}).get(arg,"inherit")
        elif stage == "layout":
            title = get(31911) if arg else get(31800)
            add(("inherit",get(31882)))
            if arg:
                values.extend((a,get(label)) for a,label in SIZES.items())
            else:
                values.extend((a,get(label)) for a,label in ART_LABELS.items())
            selected = d["sizes" if arg else "rowArt"].get(key,"inherit")
        elif stage == "folders":
            title = get(31903)
            add(("add",get(31906),"ListPlus"))
            for i,path in enumerate(d["exclude"].get(key,[])):
                add((str(i),path.rsplit("@",1)[-1],"Folder"))
        elif stage == "age":
            title = get(31818)
            values = [(w,label_age(w,get)) for w in WEEKS]
            selected = d["weeks"]
        e.pick("_shelf",title,values,selected,focus or previous)

    def choose(self, value):
        import xbmc
        import xbmcgui
        from views import row_style
        e, get = self.editor, xbmc.getLocalizedString
        d = e.data
        stage, k, arg, _ = self.stack[-1]
        self.stack[-1][-1] = value
        custom = d["userRows"]
        rows = d["rows"]["Home"]
        dialog = xbmcgui.Dialog()
        if stage == "manage":
            if value != "new":
                self.open("details",value)
                return
            from secrets import token_hex
            from genres import SLOTS
            if sum(on and name.startswith("g") for name,_,on in rows)>=SLOTS:
                dialog.notification(get(31899),get(31742))
                return
            name = clean(dialog.input(get(31900)).strip())
            if not name:
                return
            key = USER_ROW+token_hex(6)
            custom[key] = {"name":name,"items":[]}
            rows.insert(0,[key,name,True])
            e.art_id["Home"][key] = len(e.art_id["Home"])
            self.stack[-1][-1] = key
            self.stack.append(["details",key,"","content"])
            self.open("content",key)
        elif stage == "details":
            if value == "rename":
                name = clean(dialog.input(get(31880),custom[k]["name"]).strip())
                if name:
                    custom[k]["name"] = name
                    next(row for row in rows if row[0]==k)[1] = name
                    self.show()
            elif value == "delete":
                if dialog.yesno(get(31902),custom[k]["name"]):
                    rows[:] = [r for r in rows if r[0]!=k]
                    for name in ("sizes","typeArt","rowArt","userRows","exclude"):
                        d[name].pop(k,None)
                    d["hidden"].discard(k)
                    d["freeRows"].discard(k)
                    self.pop()
            else:
                self.open(value,k)
        elif stage == "content":
            self.open("add" if value=="add" else "item",k,value)
        elif stage == "add":
            items = custom[k]["items"]
            chosen = pick(value)
            if chosen:
                for ref in chosen:
                    if valid(ref) and all(existing[:2]!=ref[:2] for existing in items):
                        items.append(ref)
                self.pop()
        elif stage == "item":
            items = custom[k]["items"]
            i = int(arg)
            item = items.pop(i)
            if value!="remove":
                i += 1 if value=="down" else -1
                items.insert(i,item)
            self.stack[-2][-1] = str(i)
            self.pop()
        elif stage == "row":
            if value == "toggle":
                e.toggle(k)
                self.show()
            elif value == "match":
                d["freeRows"] ^= {k}
                self.show()
            elif value == "seen":
                d["hidden"] ^= {k}
                self.show()
            elif value.startswith("type."):
                self.open("type",k,value.split(".")[1])
            else:
                self.open(value,k,row_style(d,k)[1] if value=="layout" else "")
        elif stage == "folders":
            paths = d["exclude"].get(k,[])[:]
            if value=="add":
                path = dialog.browseSingle(0,get(31906),"video")
                if path and path not in paths:
                    paths.append(path)
            elif dialog.yesno(get(1210),paths[int(value)].rsplit("@",1)[-1]):
                paths.pop(int(value))
            if paths:
                d["exclude"][k]=paths
            else:
                d["exclude"].pop(k,None)
            self.show()
        else:
            apply_choice(d,stage,k,arg,value)
            self.pop()


def apply_choice(data, stage, key, arg, value):
    if stage=="type":
        rules = data["typeArt"].setdefault(key,{})
        if value=="inherit":
            rules.pop(arg,None)
        else:
            rules[arg] = value
        if not rules:
            data["typeArt"].pop(key,None)
    elif stage=="layout":
        sizes = data["sizes" if arg else "rowArt"]
        if value=="inherit":
            sizes.pop(key,None)
        else:
            sizes[key] = value
    elif stage=="age":
        data["weeks"]=value
