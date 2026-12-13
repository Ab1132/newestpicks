"""NewestPicks review pilot: original motion graphics + neural US narration."""
from pathlib import Path
import math, json, subprocess, wave, shutil
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro
from research_media_20261212 import product
W,H=720,1280
FPS=24
O=Path("review-pilot");O.mkdir(exist_ok=True)
F="/usr/share/fonts/truetype/dejavu/DejaVuSans"
BG="#081b1b"; INK="#eaf8f1"; MINT="#7df4c2"; GOLD="#ffd479"; MUTED="#9bb9b1"
# Original, research-based editorial script. No claim of listening tests.
SCENES=[
("DON'T BUY BY BRAND", "Noise control or battery life?", "Before you buy AirPods Pro three or Beats Solo four, ask yourself one thing. What actually matters on your commute?", "intro"),
("01 / NOISE", "AirPods: ANC + transparency", "If your train is loud, AirPods have active noise cancellation and a transparency mode. Solo four relies on passive isolation. That is an important difference.", "noise"),
("02 / BATTERY", "Up to 8h vs 50h", "On one charge, Apple claims up to eight hours with noise cancellation on. Beats claims up to fifty hours. These are different testing conditions, not a head-to-head battery test.", "battery"),
("03 / COMFORT", "Ear tips or on-ear pads?", "Hate silicone ear tips? Solo four might suit you better. But the pads sit directly on your ears, so comfort is personal. AirPods are easier to slip into a pocket.", "fit"),
("04 / CONNECTIONS", "Wireless or wired", "Solo four also gives you wired USB-C and three point five millimeter listening options. That's useful if you switch between devices.", "wire"),
("THE VERDICT", "Choose for your routine", "For noisy commutes and a smaller carry case, I'd shortlist AirPods. For long listening sessions and wired flexibility, I'd shortlist Solo four.", "verdict"),
("BEFORE CHECKOUT", "Compare both on NewestPicks", "See the full comparison and check current offers at Newest Picks dot com. This is a research based guide, not a hands-on test. We may earn from qualifying purchases.", "end")
]
def font(n,b=False):return ImageFont.truetype(F+("-Bold" if b else "")+".ttf",n)
def t(d,s,x,y,n=34,c=INK,b=False,anchor=None):d.text((x,y),s,font=font(n,b),fill=c,anchor=anchor)
def wrap(d,s,x,y,w,n,c=INK,b=False,gap=7):
    words=s.split();lines=[];line=""
    for word in words:
        q=(line+" "+word).strip()
        if line and d.textlength(q,font=font(n,b))>w:lines.append(line);line=word
        else:line=q
    if line:lines.append(line)
    for line in lines:t(d,line,x,y,n,c,b);y+=n+gap
    return y
def rr(d,xy,fill,r=24,outline=None,w=1):d.rounded_rectangle(xy,radius=r,fill=fill,outline=outline,width=w)
def ease(x):return 1-(1-max(0,min(1,x)))**3
def draw(i,seconds,duration,caption):
    lab,head,spoken,kind=SCENES[i]
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    # Distinct visual sections: dark studio set, animated bars, connection diagrams, verdict.
    d.ellipse((-260,-500,730,490),fill="#123432")
    for y in range(190,910,96):d.line((0,y,W,y),fill="#102727",width=1)
    for x in range(0,W,90):d.line((x,190,x,920),fill="#102727",width=1)
    t(d,"newest",42,48,32,INK,True);t(d,"picks",164,48,32,MINT,True)
    t(d,"RESEARCH REVIEW",678,57,17,MUTED,True,anchor="ra")
    t(d,lab,42,117,22,MINT,True)
    wrap(d,head,42,160,636,51,INK,True,5)
    a=ease(seconds/.65); bump=round(25*(1-a))
    if kind in ("intro","fit","verdict"):
        for x,name,k,color in [(42,"AirPods Pro 3","buds","#dce9e5"),(368,"Beats Solo 4","headphones","#6199a9")]:
            rr(d,(x,326+bump,x+310,746+bump),"#dcece5",25)
            product(d,k,x+40,364+bump,1.13,color)
            t(d,name,x+155,693+bump,25,"#173c38",True,anchor="mm")
        if kind=="intro":
            t(d,"VS",360,544,43,GOLD,True,anchor="mm")
        elif kind=="fit":
            t(d,"Pocketable",197,778,25,MINT,True,anchor="mm")
            t(d,"On-ear fit",523,778,25,GOLD,True,anchor="mm")
        else:
            t(d,"NOISY COMMUTE",197,779,21,MINT,True,anchor="mm")
            t(d,"LONG SESSIONS",523,779,21,GOLD,True,anchor="mm")
    elif kind=="noise":
        product(d,"buds",50,310,1.0,"#ecf3f0")
        product(d,"headphones",395,310,1.0,"#77b0bc")
        for k,(name,flag,col) in enumerate([("AirPods Pro 3","ACTIVE ANC",MINT),("Beats Solo 4","PASSIVE ONLY",GOLD)]):
            x=44+k*330;rr(d,(x,555,x+302,780),"#153c39",24)
            t(d,name,x+151,590,24,INK,True,anchor="mm")
            t(d,flag,x+151,650,30,col,True,anchor="mm")
            for n in range(8):
                hh=round((12+22*abs(math.sin(seconds*4+n*.75)))*(0.4 if k==0 else 1))
                rr(d,(x+27+n*33,727-hh,x+43+n*33,727+hh),col,7)
    elif kind=="battery":
        for k,(name,h,col,sub) in enumerate([("AirPods Pro 3",8,MINT,"ANC on"),("Beats Solo 4",50,GOLD,"Wireless")]):
            y=355+k*227; t(d,name,44,y,29,INK,True)
            t(d,str(h)+" h",674,y-10,47,col,True,anchor="ra")
            rr(d,(44,y+65,676,y+127),"#183b38",18)
            end=44+round(632*h/50*ease(seconds/1.15))
            if end>44:rr(d,(44,y+65,end,y+127),col,18)
            t(d,sub,45,y+140,25,MUTED)
        t(d,"Manufacturer claims; conditions differ",45,845,22,MUTED)
    elif kind=="wire":
        product(d,"headphones",234,300,1.25,"#a9d4d9")
        for k,(name,sub) in enumerate([("Bluetooth","Wireless"),("USB-C","Digital cable"),("3.5 mm","Analog cable")]):
            x=44+k*216; yy=625+round((1-ease((seconds-k*.12)/.5))*36)
            rr(d,(x,yy,x+200,yy+151),"#1a403c",22)
            t(d,name,x+100,yy+43,27,MINT,True,anchor="mm");t(d,sub,x+100,yy+103,20,INK,anchor="mm")
    else:
        rr(d,(42,330+bump,678,738+bump),"#133e38",28,outline=MINT,w=2)
        t(d,"COMPARE",360,416+bump,51,INK,True,anchor="mm")
        t(d,"newestpicks.com",360,504+bump,45,MINT,True,anchor="mm")
        t(d,"Full buying guide + current offers",360,590+bump,25,INK,anchor="mm")
        t(d,"Links in the description",360,658+bump,26,GOLD,True,anchor="mm")
    # Caption area stays clear of bottom UI and right-side buttons.
    rr(d,(35,915,685,1111),"#081313",22)
    wrap(d,caption,58,944,600,34,INK,True,9)
    t(d,"Manufacturer specs  /  Original illustrations",42,1150,20,MUTED)
    t(d,"Affiliate site • Research, not hands-on testing",42,1178,19,MUTED)
    for k in range(len(SCENES)):
        x=42+k*92;rr(d,(x,1218,x+81,1227),MINT if k<=i else "#244846",4)
    return im
def render():
    assert shutil.which("ffmpeg")
    model=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
    def speak(text,voice):
        a,rate=model.create(text,voice=voice,speed=0.98,lang="en-us")
        a=np.asarray(a,dtype=np.float32)
        assert len(a)>rate and np.isfinite(a).all() and np.max(np.abs(a))>.01
        return a,rate
    # Two short voice examples for listening, not automatic approval.
    for voice in ("af_heart","am_michael"):
        a,rate=speak(SCENES[0][2],voice);sf.write(O/(voice+".wav"),a,rate,subtype="PCM_16")
    clips=[]
    for i,(_,_,spoken,_) in enumerate(SCENES):
        # Sentence boundaries make captions and voice pacing readable.
        import re
        sentences=[x.strip() for x in re.split(r"(?<=[.!?])\s+",spoken) if x.strip()]
        audio=[];timeline=[];elapsed=0
        for sentence in sentences:
            a,rate=speak(sentence,"am_michael")
            pad=np.zeros(int(rate*.15),dtype=np.float32);audio.extend([a,pad])
            dur=(len(a)+len(pad))/rate
            timeline.append((elapsed,elapsed+dur,sentence));elapsed+=dur
        wav=O/f"scene{i}.wav";sf.write(wav,np.concatenate(audio),rate,subtype="PCM_16")
        frames=math.ceil(elapsed*FPS);output=O/f"scene{i}.mp4"
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0","-i",str(wav),"-af","highpass=f=65,acompressor=threshold=0.12:ratio=2:attack=15:release=140,loudnorm=I=-16:TP=-1.5:LRA=9,apad","-t",str(frames/FPS),"-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-movflags","+faststart",str(output)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for n in range(frames):
            sec=n/FPS;cap=next((s for st,en,s in timeline if st<=sec<en),timeline[-1][2])
            p.stdin.write(draw(i,sec,elapsed,cap).tobytes())
        p.stdin.close()
        assert p.wait()==0
        clips.append(output);print("SCENE_READY",i,round(elapsed,2),flush=True)
    (O/"concat.txt").write_text("".join("file '"+p.name+"'\n" for p in clips))
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(O/"concat.txt"),"-c","copy","-movflags","+faststart",str(O/"airpods-vs-beats-review.mp4")],check=True)
    (O/"script.txt").write_text("\n\n".join(x[2] for x in SCENES))
if __name__=="__main__":render()
