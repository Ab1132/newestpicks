"""Batch renderer, based on approved vertical pilot, one distinct topic per render."""
import sys, json, base64, io, math, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from functools import lru_cache
from kokoro_onnx import Kokoro
W,H=720,1280; FPS=24
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
@lru_cache(None)
def font(n,b=True):return ImageFont.truetype(FONT+("-Bold" if b else "")+".ttf",n)
def text(d,t,xy,n,c="#fffdf3",stroke=2,anchor="mm"):
    d.text(xy,t,font=font(n),fill=c,stroke_width=stroke,stroke_fill="#13201b",anchor=anchor)
def lines(d,s,width,n):
    out=[];line=""
    for w in s.split():
        p=(line+" "+w).strip()
        if line and d.textlength(p,font=font(n))>width:out.append(line);line=w
        else:line=p
    if line:out.append(line)
    return out
def load(s):return Image.open(io.BytesIO(base64.b64decode(s))).convert("RGB")
def tiles(im):
    w,h=im.size
    return [im.crop((int(w*(j%2)*.5)+int(w*.035),int(h*(j//2)*.5)+int(h*.05),int(w*((j%2)+1)*.5)-int(w*.035),int(h*((j//2)+1)*.5)-int(h*.08))) for j in range(4)]
def crop(im,z,reverse):
    k=1.015+.12*z; ww,hh=int(W*k),int(H*k)
    v=ImageOps.fit(im,(ww,hh),method=Image.Resampling.LANCZOS)
    x=int((ww-W)*(.25+.5*z if reverse else .75-.5*z)); y=int((hh-H)*.45)
    return v.crop((x,y,x+W,y+H))
def frame(im,title,phrase,z,idx,total,style):
    b=crop(im,z,idx%2)
    # Use darkened vignette rather than caption panels.
    shade=Image.new("RGBA",(W,H));sd=ImageDraw.Draw(shade)
    for y in range(H):
        a=max(int(170*max(0,1-y/330)),int(160*max(0,(y-720)/560)))
        sd.line((0,y,W,y),fill=(5,16,12,a))
    b=Image.alpha_composite(b.convert("RGBA"),shade).convert("RGB")
    d=ImageDraw.Draw(b)
    accent=["#a4ffd1","#ffd888","#99dbff","#ffbfa0"][style%4]
    text(d,"NewestPicks",(32,45),29,accent,1,"la")
    y=142
    for line in lines(d,title,610,48):text(d,line,(34,y),48,accent,2,"la");y+=57
    # Floating captions are in safe area, without a box.
    cap=phrase.upper();size=52
    while size>33 and d.textlength(cap,font=font(size))>575:size-=2
    caplines=lines(d,cap,575,size)
    y=925+(12 if len(caplines)==1 else -14)
    for line in caplines:
        text(d,line,(325,y+5),size,"#111613",5)
        text(d,line,(325,y),size,"#ffffff",3)
        y+=size+5
    text(d,"RESEARCH GUIDE  •  AFFILIATE SITE",(32,1148),19,"#ffffff",1,"la")
    d.rounded_rectangle((32,1212,688,1220),radius=4,fill="#263b31")
    d.rounded_rectangle((32,1212,32+int(656*(idx+z)/total),1220),radius=4,fill=accent)
    return b
def render(slug):
    allrows=json.loads(Path("social/review_batch_20261212.json").read_text())
    row=next(r for r in allrows if r["slug"]==slug)
    style=allrows.index(row)
    assets=json.loads(Path("social/review_batch_assets.json").read_text())
    pics=tiles(load(assets[row["asset"]]))
    if row["asset"]=="gifts":
        old=json.loads(Path("social/pilot-coffee-assets.json").read_text())
        pics=[tiles(load(assets["chopper"]))[0],load(old["machine"]),pics[2],pics[3]]
    # Shot sequence uses distinct close-ups; each spoken phrase gets a measured audio time.
    beats=row["beats"]+[["FULL GUIDE","Visit Newest Picks dot com for the full guide and product links."],["RESEARCH GUIDE","We may earn a commission from qualifying purchases."]]
    out=Path("review-batch")/slug;out.mkdir(parents=True,exist_ok=True)
    model=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
    seq=[0,1,2,3,2,0,3,1]
    if row["asset"]=="gifts":seq=[3,0,1,2,3,0,2,1]
    if row["asset"]=="beauty":seq=[1,1,3,2,3,1,2,3]
    if row["asset"]=="kitchen":seq=[1,1,0,2,3,0,1,2]
    clips=[]
    for i,(title,spoken) in enumerate(beats):
        # Synthesize each sentence naturally, with caption timing proportional to phrase lengths.
        a,sr=model.create(spoken,voice="am_michael",speed=.98,lang="en-us")
        a=np.asarray(a,dtype=np.float32);assert np.isfinite(a).all() and np.max(np.abs(a))>.01
        a=np.concatenate([a,np.zeros(int(sr*.12),np.float32)])
        wav=out/f"b{i}.wav";sf.write(wav,a,sr,subtype="PCM_16")
        frames=math.ceil(len(a)/sr*FPS);clip=out/f"b{i}.mp4"
        words=spoken.split();chunks=[" ".join(words[j:j+4]) for j in range(0,len(words),4)]
        weights=np.array([max(1,len(c)) for c in chunks]);bounds=np.cumsum(weights)/sum(weights)
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0","-i",str(wav),"-af","highpass=f=65,acompressor=threshold=0.12:ratio=2:attack=15:release=140,loudnorm=I=-16:TP=-1.5:LRA=9,apad","-t",str(frames/FPS),"-c:v","libx264","-threads","2","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-movflags","+faststart",str(clip)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for n in range(frames):
            z=n/max(1,frames-1);k=min(len(chunks)-1,int(np.searchsorted(bounds,z,side="right")))
            p.stdin.write(frame(pics[seq[i]],title,chunks[k],z,i,len(beats),style).tobytes())
        p.stdin.close();assert p.wait()==0;clips.append(clip)
        print("BEAT_READY",slug,i,round(frames/FPS,2),flush=True)
    (out/"concat.txt").write_text("".join("file '"+p.name+"'\n" for p in clips))
    dest=out/(slug+".mp4")
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(out/"concat.txt"),"-c","copy","-movflags","+faststart",str(dest)],check=True)
    assert dest.stat().st_size>100000
    (out/"meta.json").write_text(json.dumps(row,indent=2))
if __name__=="__main__":render(sys.argv[1])
