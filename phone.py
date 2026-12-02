"""Scripted phone shell and notification timeline. AI-generated."""
import base64
import copy
import io
import random
from pathlib import Path
import regex


def assets(config):
    from PIL import Image, ImageOps
    c=copy.deepcopy(config)
    base=Path(c.get("_base","."))
    def image(path):
        with Image.open(base / Path(path).expanduser()) as im:
            im=ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1600,1600))
            out=io.BytesIO()
            im.save(out,format="JPEG",quality=88)
            return "data:image/jpeg;base64,"+base64.b64encode(out.getvalue()).decode()
    for key in ("wallpaper","home_wallpaper"):
        if c.get(key):
            c[key]=image(c[key])
    if c.get("photos"):
        folder=base / Path(c["photos"]).expanduser()
        if not folder.is_dir():
            raise ValueError("Photo folder does not exist")
        paths=sorted(p for p in folder.rglob("*") if p.suffix.lower() in (".jpg",".jpeg",".png",".webp",".tif",".tiff"))
        if not paths:
            raise ValueError("No photos found")
        c["photo_images"]=[image(p) for p in paths[:100]]
    return c


def phone_timeline(config):
    from conversation import number
    mode=config.get("mode","sequence")
    screen={"lockscreen":"lock","homescreen":"home","notes":"notes"}.get(mode,"lock")
    screen=config.get("initial_screen",screen)
    allowed=("lock","home","notes","photos","weather","calendar","deliveroo","messages","reminders")
    if screen not in allowed:
        raise ValueError("Invalid initial_screen")
    dnd=config.get("dnd",False)
    if type(dnd) is not bool:
        raise ValueError("dnd must be boolean")
    state={"screen":screen,"dnd":dnd,"notifications":[],"text":"","selection":False,
           "photo":-1,"scroll":0,"transition":None,"sound_event":None}
    t=0.
    events=[]
    rng=random.Random(config.get("seed",2026))
    def emit():
        events.append((t,copy.deepcopy(state)))
        state["sound_event"]=None
    def switch(target,seconds):
        nonlocal t
        state["transition"]={"from":state["screen"],"to":target}
        emit()
        t+=seconds
        state["screen"]=target
        state["transition"]=None
        state["scroll"]=0
        emit()
    emit()
    actions=config.get("actions",[])
    if not isinstance(actions,list):
        raise ValueError("actions must be an array")
    for a in actions:
        if not isinstance(a,dict):
            raise ValueError("Action must be an object")
        kind=a.get("type")
        if kind=="wait":
            t+=number(a.get("seconds",1),"wait")
        elif kind=="dnd":
            if type(a.get("enabled")) is not bool:
                raise ValueError("DND enabled must be boolean")
            state["dnd"]=a["enabled"];emit()
        elif kind in ("notification","burst"):
            entries=[a] if kind=="notification" else a.get("notifications",[])
            if not isinstance(entries,list) or not entries:
                raise ValueError("Notification burst needs entries")
            interval=number(a.get("interval",.35),"notification interval",.05)
            jitter=number(a.get("jitter",0),"notification jitter")
            for i,n in enumerate(entries):
                if not isinstance(n,dict):
                    raise ValueError("Notification must be an object")
                if i:t+=max(.05,interval+rng.uniform(-jitter,jitter))
                state["notifications"].append({k:str(n.get(k,v)) for k,v in
                    (("app","Messages"),("title","New notification"),("body",""))})
                sound=n.get("sound",a.get("sound",True))
                if type(sound) is not bool: raise ValueError("Notification sound must be boolean")
                state["sound_event"]=sound
                emit()
        elif kind=="clear_notifications":
            state["notifications"]=[];emit()
        elif kind in ("unlock","lock","home","open"):
            target={"unlock":"home","lock":"lock","home":"home"}.get(kind,a.get("app"))
            if target not in allowed:
                raise ValueError("Unknown app")
            if kind=="open" and state["screen"]!="home":
                raise ValueError("Open an app from the home screen")
            if kind=="unlock" and state["screen"]!="lock":
                raise ValueError("Unlock requires lock screen")
            switch(target,number(a.get("seconds",.45),"transition",.1))
        elif kind in ("type","delete","clear"):
            if state["screen"]!="notes":
                raise ValueError("Typing actions require Notes")
            chars=regex.findall(r"\X",state["text"])
            if kind=="type":
                text=a.get("text")
                if not isinstance(text,str):raise ValueError("Text must be a string")
                speed=number(a.get("speed",5),"typing speed",.1)
                for ch in regex.findall(r"\X",text):
                    chars.append(ch);state["text"]="".join(chars);emit()
                    t+=rng.uniform(.75,1.25)/speed
            elif kind=="clear":
                state["selection"]=True;emit()
                t+=number(a.get("seconds",1),"selection hold",.1)
                state["text"]="";state["selection"]=False;emit()
            else:
                count=a.get("count",1)
                if type(count) is not int or count<1:raise ValueError("Invalid delete count")
                speed=number(a.get("speed",8),"delete speed",.1)
                for _ in range(min(count,len(chars))):
                    chars.pop();state["text"]="".join(chars);emit();t+=1/speed
        elif kind=="photo":
            if state["screen"]!="photos":raise ValueError("Photo action requires Photos")
            index=a.get("index",-1)
            if type(index) is not int or index < -1:raise ValueError("Invalid photo index")
            state["photo"]=index;emit()
        elif kind=="scroll":
            state["scroll"]=number(a.get("position",0),"scroll position");emit()
        else:
            raise ValueError(f"Unknown phone action: {kind}")
    emit()
    return events,t+number(config.get("end_hold",5),"end_hold",.1)
