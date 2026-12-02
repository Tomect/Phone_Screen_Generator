"""Notification sound synthesis and sample-accurate mixing (AI-generated)."""
import math
import subprocess
import sys
import wave
from array import array
from pathlib import Path

RATE=48000

def settings(config):
    from conversation import number
    value=config.get("notification_audio",False)
    if type(value) is bool:
        value={"enabled":value}
    if not isinstance(value,dict) or type(value.get("enabled",True)) is not bool:
        raise ValueError("notification_audio must be boolean or an object")
    volume=number(value.get("volume",.35),"notification volume")
    if volume>1:
        raise ValueError("notification volume must be between 0 and 1")
    sound=value.get("file")
    if sound is not None:
        if not isinstance(sound,str) or not sound.strip():
            raise ValueError("Notification audio file must be a path or null")
        sound=Path(config.get("_base","."))/Path(sound).expanduser()
        if value.get("enabled",True) and not sound.is_file():
            raise ValueError(f"Notification audio file not found: {sound}")
    return value.get("enabled",True),volume,sound

def arrival_frames(events,fps,frames):
    # Match the first rendered frame at or after the event.
    return [max(0,math.ceil(t*fps-1e-9)) for t,s in events
            if s.get("sound_event") is True and math.ceil(t*fps-1e-9)<frames]

def tone():
    # Original, short two-tone bell; not an Apple recording.
    result=[]
    for i in range(round(.32*RATE)):
        t=i/RATE
        envelope=min(1,t/.006)*math.exp(-t*13)*min(1,(.32-t)/.02)
        result.append(.65*envelope*(math.sin(2*math.pi*1046.5*t)+.35*math.sin(2*math.pi*1568*t)))
    return result

def write_track(config,events,fps,frames,path,ffmpeg):
    enabled,volume,sound=settings(config)
    arrivals=arrival_frames(events,fps,frames)
    if not enabled or not arrivals:
        return False
    if sound:
        raw=subprocess.check_output([ffmpeg,"-nostdin","-v","error","-i",str(sound),
                                     "-map","0:a:0","-t","5","-ac","1","-ar",str(RATE),
                                     "-f","f32le","-"])
        samples=array("f")
        samples.frombytes(raw)
        if sys.byteorder!="little": samples.byteswap()
        if not samples: raise ValueError("Notification sound contains no audio")
    else:
        samples=tone()
    total=round(frames*RATE/fps)
    # Accumulate only around notification arrivals, write silence in chunks.
    offsets=[round(f*RATE/fps) for f in arrivals]
    block=RATE
    with wave.open(str(path),"wb") as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(RATE)
        first=0
        for start in range(0,total,block):
            n=min(block,total-start)
            mix=[0.0]*n
            while first<len(offsets) and offsets[first]+len(samples)<=start:
                first+=1
            for offset in offsets[first:]:
                if offset>=start+n: break
                lo=max(start,offset);hi=min(start+n,offset+len(samples))
                for pos in range(lo,hi):
                    mix[pos-start]+=samples[pos-offset]*volume
            pcm=array("h",(round(32767*max(-.95,min(.95,v))) for v in mix))
            if sys.byteorder!="little": pcm.byteswap()
            out.writeframes(pcm.tobytes())
    return True
