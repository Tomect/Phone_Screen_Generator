#!/usr/bin/env python3
"""DEH Phone 3 – offline gallery video generator."""
import argparse, bisect, math, random, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('photos',type=Path,help='Folder of JPG, PNG, WEBP or TIFF photographs')
    p.add_argument('-o','--output',type=Path,default=Path('Phone3_Gallery.mov'))
    p.add_argument('--duration',type=float,default=300,help='Seconds (default 300)')
    p.add_argument('--fps',type=int,default=30)
    p.add_argument('--width',type=int,default=1500,help='Even pixel width; height derived from 15:9.58')
    p.add_argument('--seed',type=int,default=2026)
    p.add_argument('--preview',action='store_true',help='Export a 15-second test instead')
    a=p.parse_args(argv); duration=15 if a.preview else a.duration
    if not a.photos.is_dir(): p.error('Photo folder does not exist')
    if a.width<320 or a.width%2 or not 1<=a.fps<=60 or duration<6: p.error('Use an even width >=320, 1–60 fps, duration >=6 seconds')
    render_gallery(a.photos, a.output, duration, a.fps, a.width, a.seed)


def render_gallery(folder, output, duration=300, fps=30, width=1500, seed=2026, height=None, clock='Photos'):
    from types import SimpleNamespace
    a=SimpleNamespace(photos=Path(folder), output=Path(output), fps=fps, width=width, seed=seed)
    if not a.photos.is_dir(): raise ValueError('Photo folder does not exist')
    if not math.isfinite(duration) or duration<6 or width<320 or width%2 or not 1<=fps<=60: raise ValueError('Invalid gallery dimensions, duration or fps')
    if a.output.suffix.lower() != '.mov': raise ValueError('Output must end in .mov')
    ff=shutil.which('ffmpeg')
    if not ff: raise ValueError('FFmpeg is missing. Install with brew install ffmpeg')
    W=a.width; H=height if height is not None else round(W*9.58/15/2)*2; s=min(W/1500,H/958)
    if H<320 or H%2: raise ValueError('Height must be even and >=320')
    def px(n): return max(1,round(n*s))
    def font(n,bold=False):
        candidates=['/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
        for f in candidates:
            try:return ImageFont.truetype(f,px(n))
            except OSError:pass
        return ImageFont.load_default(size=px(n))
    fbig=font(46,True); fsmall=font(30); fstatus=font(23,True)
    rng=random.Random(a.seed); photos=[]
    for path in sorted(a.photos.rglob('*')):
        if path.suffix.lower() not in ('.jpg','.jpeg','.png','.webp','.tif','.tiff','.bmp'):continue
        try:
            with Image.open(path) as im:
                im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((W*2,H*2)); photos.append(im.copy())
        except (OSError,ValueError) as e: print(f'Skipping {path.name}: {e}',file=sys.stderr)
    if not photos:raise ValueError('No readable photographs found. Export HEIC images to JPEG first.')
    rng.shuffle(photos); print(f'{len(photos)} photographs; {W} x {H}; {duration:g} seconds',flush=True)
    top=px(116); bottom=px(75); gap=px(8); cols=5 if W>=H else 3; tile=(W-gap*(cols+1))//cols; rows=math.ceil(len(photos)/cols); area=H-top-bottom
    sheet=Image.new('RGB',(W,max(area,rows*(tile+gap)+gap)),(238,244,249))
    for i,im in enumerate(photos):sheet.paste(ImageOps.fit(im,(tile,tile),Image.Resampling.LANCZOS),(gap+(i%cols)*(tile+gap),gap+(i//cols)*(tile+gap)))
    maxscroll=max(0,sheet.height-area)
    blue=(35,112,176); ink=(30,47,63)
    def text(d,xy,t,f,c,anchor='lt'):d.text(xy,t,font=f,fill=c,anchor=anchor)
    def chrome(im,view=False,index=0):
        d=ImageDraw.Draw(im); d.rectangle((0,0,W,top-1),fill=(247,251,255)); d.rectangle((0,H-bottom,W,H),fill=(247,251,255))
        text(d,(px(25),px(12)),'••••   Wi-Fi',fstatus,ink); text(d,(W//2,px(12)),str(clock),fstatus,ink,'mt'); text(d,(W-px(25),px(12)),'100%  ▰',fstatus,ink,'rt')
        text(d,(px(30),px(62)),'‹ Camera Roll' if view else '‹ Albums',fsmall,blue)
        text(d,(W//2,px(60)),f'{index+1} of {len(photos)}' if view else 'Camera Roll',fbig,ink,'mt')
        text(d,(W-px(30),px(62)),'Edit' if view else 'Select',fsmall,blue,'rt')
        d.line((0,top-1,W,top-1),fill=(180,202,219),width=px(2))
        if view:
            text(d,(px(34),H-bottom//2),'Share',fsmall,blue,'lm');text(d,(W//2,H-bottom//2),'♡',fbig,blue,'mm');text(d,(W-px(34),H-bottom//2),'Delete',fsmall,blue,'rm')
        else:
            text(d,(W//4,H-bottom//2),'Photos',fsmall,blue,'mm');text(d,(W*3//4,H-bottom//2),'Albums',fsmall,(110,125,140),'mm')
        return im
    def grid(y):
        im=Image.new('RGB',(W,H),(238,244,249)); y=round(y);im.paste(sheet.crop((0,y,W,y+area)),(0,top));return chrome(im)
    def view(i,z=1):
        im=Image.new('RGB',(W,H),(15,20,25)); photo=photos[i]; w,h=photo.size; factor=min(W/w,area/h)*z; sz=(max(1,round(w*factor)),max(1,round(h*factor))); pic=photo.resize(sz,Image.Resampling.BILINEAR)
        panel=Image.new('RGB',(W,area),(15,20,25));panel.paste(pic,((W-sz[0])//2,(area-sz[1])//2));im.paste(panel,(0,top));return chrome(im,True,i)
    def ease(t):return t*t*(3-2*t)
    segments=[]; ends=[]; elapsed=0
    def add(d,fn):
        nonlocal elapsed
        if d<=0:return
        elapsed+=d;segments.append(fn);ends.append(elapsed)
    def hold(d,im):add(d,lambda t,im=im:im)
    def scroll(d,y0,y1):add(d,lambda t,y0=y0,y1=y1:grid(y0+(y1-y0)*ease(t)))
    def blend(d,im1,im2):add(d,lambda t,im1=im1,im2=im2:Image.blend(im1,im2,ease(t)))
    initial=grid(0);hold(2,initial); y=0
    # Reserve final return to initial grid, so the loop has no boundary jump.
    while elapsed+16<duration-3:
        y1=rng.randrange(maxscroll+1) if maxscroll else 0; scroll(1.7,y,y1); y=y1
        g=grid(y);hold(rng.uniform(1,2.2),g)
        first=min(len(photos)-1,max(0,int(y//(tile+gap))*cols));last=min(len(photos)-1,first+cols*2-1);i=rng.randint(first,last);v=view(i);blend(.45,g,v);hold(rng.uniform(2.7,4.5),v)
        if rng.random()<.55:
            add(.9,lambda t,i=i:view(i,1+.18*ease(t)));hold(1.2,view(i,1.18));add(.9,lambda t,i=i:view(i,1.18-.18*ease(t)))
        elif len(photos)>1:
            j=(i+1)%len(photos);v2=view(j);blend(.45,v,v2);hold(2.4,v2);v=v2
        blend(.45,v,g)
    remaining=duration-elapsed
    # Short preview or final gap: show an image, if time allows.
    if remaining>=8:
        g=grid(y);v=view(0);blend(.45,g,v);hold(remaining-4.9,v);blend(.45,v,g)
    remaining=duration-elapsed
    if remaining>2:scroll(min(1.8,remaining-1),y,0)
    hold(max(0,duration-elapsed),initial)
    frames=round(duration*a.fps);a.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.output.with_name(a.output.stem+'.partial.mov')
    cmd=[ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(a.fps),'-i','-','-an','-c:v','prores_ks','-profile:v','1','-pix_fmt','yuv422p10le',str(tmp)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);lastim=None;raw=None
    try:
        for k in range(frames):
            t=k/a.fps; idx=min(len(ends)-1,bisect.bisect_right(ends,t));start=ends[idx-1] if idx else 0;u=max(0,min(1,(t-start)/(ends[idx]-start)));im=segments[idx](u)
            if im is not lastim:raw=im.tobytes();lastim=im
            proc.stdin.write(raw)
            if k%max(1,a.fps*5)==0:print(f'\rRendering {k/frames:.0%}',end='',flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('FFmpeg encoding failed')
        tmp.replace(a.output);print(f'\nSaved: {a.output.resolve()}')
    except BaseException:
        if proc.poll() is None:proc.kill()
        proc.wait();tmp.unlink(missing_ok=True);raise
if __name__=='__main__':main()
