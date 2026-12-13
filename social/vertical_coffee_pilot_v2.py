"""Vertical coffee review preview; original illustrative visuals, research-based specs."""
from pathlib import Path
import base64, io, json, math, subprocess
from functools import lru_cache
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageOps
from kokoro_onnx import Kokoro
from research_media_20261212 import product
W,H=720,1280; FPS=24
O=Path("coffee-pilot-v2"); O.mkdir(exist_ok=True)
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
@lru_cache(None)
def f(n,b=False): return ImageFont.truetype(FONT+("-Bold" if b else "")+".ttf",n)
INK="#f7f6ef"; MINT="#83f5b9"; GOLD="#ffcd77"; BG="#102520"
ASSETS=json.loads(Path("social/pilot-coffee-assets.json").read_text())
PHOTOS={k:Image.open(io.BytesIO(base64.b64decode(v))).convert("RGB") for k,v in ASSETS.items()}
# Short spoken beats, each matched to a distinct shot. Prices are hypothetical, not offers.
BEATS=[
("brew","YOUR CHEAP COFFEE MAKER","Could cost you more.","Your cheap coffee maker might be costing you a fortune."),
("machine","THE REAL COST","It is not the machine.","Not because of the machine. Because of every cup."),
("morning","ONE CUP A DAY","The math adds up.","Let's say one brewing method costs twenty-five cents more per cup."),
("math","25¢ × 365","$91.25 a year","That's over ninety dollars a year, at just one cup a day."),
("machine","KEURIG K-EXPRESS","Research-based review","So, where does the Keurig K Express fit in?"),
("cup","8 / 10 / 12 OZ","Three serving sizes","Keurig lists three cup sizes: eight, ten, and twelve ounces."),
("diagram","42 OZ RESERVOIR","Manufacturer-listed feature","It also lists a forty-two ounce water reservoir."),
("brew","STRONG BREW","Check the exact variant","And a strong brew option, if you prefer a stronger cup."),
("clean","THE CATCH","Check pod compatibility","But check the price of compatible pods, and reusable filter options."),
("clean","MAINTENANCE","Cleaning and descaling","You'll also need to clean and descale it, according to the manual."),
("drip","MAKE SEVERAL CUPS?","Consider a drip machine","If you're brewing for the whole family, a drip machine may make more sense."),
("morning","ONE CUP AT A TIME?","Consider single serve","If you want one quick cup, single serve can be convenient."),
("verdict","THE VERDICT","Convenience vs. running cost","Compare the cost per cup, not just the price on the box."),
("end","SEE THE FULL REVIEW","newestpicks.com","Visit Newest Picks dot com for the full guide and current product links."),
("morning","RESEARCH, NOT HANDS-ON","Affiliate disclosure","This is a research based guide. We may earn a commission.")
]
def txt(d,s,x,y,n,c=INK,b=False,anchor=None):d.text((x,y),s,font=f(n,b),fill=c,anchor=anchor)
def wrap(d,s,x,y,width,n,c=INK,b=False,gap=7):
    line="";lines=[]
    for w in s.split():
        q=(line+" "+w).strip()
        if line and d.textlength(q,font=f(n,b))>width: lines.append(line);line=w
        else:line=q
    if line:lines.append(line)
    for line in lines:txt(d,line,x,y,n,c,b);y+=n+gap
    return y
def rr(d,coords,color,r=20):d.rounded_rectangle(coords,radius=r,fill=color)
def picture(key,z,mode):
    a=PHOTOS[key]; scale=1.02+.15*z
    ww,hh=int(W*scale),int(H*scale)
    p=ImageOps.fit(a,(ww,hh),method=Image.Resampling.LANCZOS)
    left=int((ww-W)*(.24+.5*z if mode%2 else .75-.5*z));top=int((hh-H)*.45)
    return p.crop((left,top,left+W,top+H))
def frame(i,z,cap):
    key,headline,sub,spoken=BEATS[i]
    if key in PHOTOS:
        im=picture(key,z,i)
        shade=Image.new("RGBA",(W,H));s=ImageDraw.Draw(shade)
        for y in range(H):
            opacity=max(int(190*max(0,1-y/300)),int(222*max(0,(y-760)/520)))
            s.line((0,y,W,y),fill=(5,15,12,opacity))
        im=Image.alpha_composite(im.convert("RGBA"),shade).convert("RGB")
    else:
        im=Image.new("RGB",(W,H),BG)
        d=ImageDraw.Draw(im)
        d.ellipse((-260,-270,800,450),fill="#204537")
        if key=="math":
            txt(d,"25¢",360,390,140,GOLD,True,anchor="mm")
            txt(d,"× 365 cups",360,545,62,INK,True,anchor="mm")
            rr(d,(65,670,655,820),"#275744",22)
            txt(d,"$91.25",360,745,98,MINT,True,anchor="mm")
            txt(d,"Illustrative example, not a product price",360,855,20,INK,anchor="mm")
        elif key=="diagram":
            product(d,"coffee",180,300,1.75,"#83a99b")
            txt(d,"42 oz",360,745,88,MINT,True,anchor="mm")
            txt(d,"Generic schematic",360,850,26,INK,anchor="mm")
        elif key=="verdict":
            for j,(pic,label) in enumerate([("machine","ONE CUP"),("drip","MANY CUPS")]):
                crop=ImageOps.fit(PHOTOS[pic],(320,440),method=Image.Resampling.LANCZOS)
                im.paste(crop,(30+j*340,350));txt(d,label,190+j*340,825,27,MINT,True,anchor="mm")
        else:
            txt(d,"NewestPicks",360,480,64,MINT,True,anchor="mm")
            txt(d,"newestpicks.com",360,600,50,INK,True,anchor="mm")
            txt(d,"Full guide & product links",360,690,30,GOLD,True,anchor="mm")
    d=ImageDraw.Draw(im)
    rr(d,(28,35,259,89),"#0d231d",17);txt(d,"NewestPicks",43,46,29,MINT,True)
    # Title is split into small visual hook cards rather than overlaying paragraphs on a photo.
    y=wrap(d,headline,32,123,650,48,GOLD,True,5)
    wrap(d,sub,32,y+12,650,34,INK,True)
    # Floating captions: short phrases, strong contrast, no background panel.
    words=cap.split()
    chunks=[words[j:j+4] for j in range(0,len(words),4)]
    weights=[sum(len(w) for w in chunk)+len(chunk)*2 for chunk in chunks]
    pos=z*sum(weights); index=0
    while index<len(chunks)-1 and pos>=weights[index]:
        pos-=weights[index];index+=1
    phrase=" ".join(chunks[index]).upper()
    size=58
    while size>34 and d.textlength(phrase,font=f(size,True))>570: size-=2
    font=f(size,True)
    # Slight lift on each phrase; timing is proportional within the spoken beat.
    cy=965-int(8*min(1,pos/max(1,weights[index])*4))
    d.text((330,cy+5),phrase,font=font,fill="#080b09",stroke_width=6,stroke_fill="#080b09",anchor="mm")
    d.text((330,cy),phrase,font=font,fill=INK,stroke_width=3,stroke_fill="#101310",anchor="mm")
    txt(d,"RESEARCH REVIEW  /  AFFILIATE SITE",30,1143,19,INK,True)
    for j in range(len(BEATS)):
        x=30+j*44;rr(d,(x,1210,x+37,1217),MINT if j<=i else "#5e7770",3)
    return im
def render():
    model=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
    clips=[]; manifest=[]
    for i,(key,headline,sub,spoken) in enumerate(BEATS):
        samples,rate=model.create(spoken,voice="am_michael",speed=.98,lang="en-us")
        samples=np.asarray(samples,dtype=np.float32);assert np.isfinite(samples).all() and np.max(np.abs(samples))>.01
        pad=np.zeros(int(rate*.12),np.float32)
        wav=O/f"beat{i:02}.wav";sf.write(wav,np.concatenate((samples,pad)),rate,subtype="PCM_16")
        dur=(len(samples)+len(pad))/rate;frames=math.ceil(dur*FPS)
        target=O/f"beat{i:02}.mp4"
        # Same voice and processing chain as the approved first pilot.
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0","-i",str(wav),"-af","highpass=f=65,acompressor=threshold=0.12:ratio=2:attack=15:release=140,loudnorm=I=-16:TP=-1.5:LRA=9,apad","-t",str(frames/FPS),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-movflags","+faststart",str(target)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for n in range(frames):
            z=n/max(1,frames-1)
            p.stdin.write(frame(i,z,spoken).tobytes())
        p.stdin.close();assert p.wait()==0
        clips.append(target);manifest.append({"beat":i,"duration":dur,"image":key})
        print("BEAT_READY",i,round(dur,2),flush=True)
    (O/"concat.txt").write_text("".join("file '"+p.name+"'\n" for p in clips))
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(O/"concat.txt"),"-c","copy","-movflags","+faststart",str(O/"keurig-review-pilot.mp4")],check=True)
    (O/"manifest.json").write_text(json.dumps(manifest,indent=2))
    (O/"script.txt").write_text("\n".join(b[3] for b in BEATS))
if __name__=="__main__":render()
