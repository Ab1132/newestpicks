"""Original illustrated NewestPicks research comparisons, with synthetic narration."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess, json, math, shutil, wave
from kokoro_onnx import Kokoro
import soundfile as sf
TTS=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
OUT=Path("social-assets"); OUT.mkdir(exist_ok=True)
TMP=Path("daily-media-20261212"); TMP.mkdir(exist_ok=True)
DAY="2026-12-12"
BASE="https://www.newestpicks.com"
ITEMS=[
 dict(slug="airpods-beats",route="/comparisons/airpods-pro-3-vs-beats-solo-4/",title="AirPods Pro 3 vs Beats Solo 4: Which Fits Your Commute?",a="AirPods Pro 3",b="Beats Solo 4",icons=["buds","headphones"],hook="Pocketable or on-ear?",facts=[["Noise control","AirPods Pro 3 lists active noise cancellation and transparency. Solo 4 is a different on-ear design."],["Fit and connections","AirPods use silicone tips. Solo 4 has a headband and a wired 3.5 mm option."],["Choose for your routine","Pick by fit, noise needs and device compatibility, not brand alone."]]),
 dict(slug="owala-hydrojug",route="/comparisons/owala-freesip-vs-hydrojug-traveler/",title="Owala FreeSip 24 oz vs HydroJug Traveler 40 oz",a="Owala 24 oz",b="HydroJug 40 oz",icons=["bottle","tumbler"],hook="Small bag or fewer refills?",facts=[["Capacity","The 40 ounce Traveler holds 16 fluid ounces more than the 24 ounce FreeSip."],["Lid design","FreeSip combines a straw with a wider drinking opening. Traveler uses a flip straw."],["Choose for your routine","Pick 24 ounces for easier carrying, or 40 ounces when fewer refills matter."]]),
 dict(slug="keurig-express",route="/reviews/keurig-k-express-review/",title="Keurig K-Express Review: Is Single-Serve Worth It?",a="Keurig K-Express",b="Full-pot routine",icons=["coffee","pot"],hook="Convenient cup or full pot?",facts=[["Brew options","Keurig lists 8, 10 and 12 ounce serving sizes, a 42 ounce reservoir and a strong brew option."],["Ongoing cost","Pods add a recurring cost. Compare compatible reusable accessories and cleaning needs."],["Who should consider it","Single cups can suit varied preferences. A full-pot brewer may suit multiple cups."]]),
 dict(slug="beats-solo",route="/reviews/beats-solo-4-review/",title="Beats Solo 4 Review: Three Things Before You Buy",a="Beats Solo 4",b="Over-ear design",icons=["headphones","overear"],hook="On-ear comfort is personal",facts=[["Battery claim","Beats advertises up to 50 hours for Solo 4. Actual runtime depends on use."],["Connection choices","Solo 4 offers wireless listening and a wired 3.5 millimeter option."],["Fit matters","On-ear pads rest against your ears. Consider glasses, pressure and listening duration."]]),
 dict(slug="owala-freesip",route="/reviews/owala-freesip-review/",title="Owala FreeSip 24 oz Review: Is the Lid Worth It?",a="Owala FreeSip",b="Larger bottle",icons=["bottle","tumbler"],hook="Two drinking styles, one lid",facts=[["Drinking design","FreeSip offers a built-in straw and a wider opening for different drinking styles."],["Capacity tradeoff","A 24 ounce bottle carries less water weight than a 40 ounce alternative, but may need refills."],["Before buying","Check lid cleaning, replacement parts and whether the exact size fits your bag."]])
]
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
def f(n,b=False): return ImageFont.truetype(FONT+("-Bold" if b else "")+".ttf",n)
def text(d, s, xy, size, color, bold=False, anchor=None):
    d.text(xy,s,font=f(size,bold),fill=color,anchor=anchor)
def wrap(d,s,xy,width,size,color,bold=False,spacing=9):
    x,y=xy; line=""; lines=[]
    for w in s.split():
        q=(line+" "+w).strip()
        if line and d.textlength(q,font=f(size,bold))>width: lines.append(line); line=w
        else: line=q
    if line: lines.append(line)
    for q in lines: text(d,q,(x,y),size,color,bold); y+=size+spacing
    return y
def product(d, kind, x, y, scale, color):
    # Deliberately stylized category illustrations, not manufacturer photography.
    def box(a,b,c,e): return (int(x+a*scale),int(y+b*scale),int(x+c*scale),int(y+e*scale))
    def rr(a,b,c,e,r,fill,outline=None,w=1): d.rounded_rectangle(box(a,b,c,e),radius=int(r*scale),fill=fill,outline=outline,width=max(1,int(w*scale)))
    def ellipse(a,b,c,e,fill,outline=None,w=1): d.ellipse(box(a,b,c,e),fill=fill,outline=outline,width=max(1,int(w*scale)))
    def line(points,fill,w): d.line([(int(x+a*scale),int(y+b*scale)) for a,b in points],fill=fill,width=max(1,int(w*scale)),joint="curve")
    ink="#173c38"; light="#ecf5ef"
    if kind=="buds":
        rr(20,120,180,200,38,light,ink,3); rr(26,123,174,147,12,"#c5d7d1"); ellipse(47,42,100,98,light,ink,3); ellipse(110,42,163,98,light,ink,3)
        rr(76,80,96,125,10,light,ink,3); rr(114,80,134,125,10,light,ink,3); ellipse(60,61,82,83,color); ellipse(128,61,150,83,color)
    elif kind in ("headphones","overear"):
        d.arc(box(22,20,178,180),180,360,fill=ink,width=int(18*scale))
        d.arc(box(22,20,178,180),180,360,fill=color,width=int(10*scale))
        line([(26,92),(26,130)],ink,10); line([(174,92),(174,130)],ink,10)
        pad=25 if kind=="headphones" else 35
        rr(14,98,14+pad+20,180,20,color,ink,4); rr(166-pad,98,186,180,20,color,ink,4)
        rr(22,109,14+pad+10,169,12,ink); rr(176-pad,109,178,169,12,ink)
    elif kind in ("bottle","tumbler"):
        if kind=="bottle":
            rr(52,45,148,200,27,color,ink,3); rr(57,25,143,72,16,ink); rr(70,14,130,31,8,"#f4d86e")
            d.arc(box(85,5,153,65),190,340,fill=ink,width=int(7*scale)); rr(65,89,75,170,5,"#ffffff")
        else:
            d.polygon([box(49,50,49,50)[:2],box(151,50,151,50)[:2],box(138,198,138,198)[:2],box(62,198,62,198)[:2]],fill=color,outline=ink,width=int(3*scale))
            rr(44,36,156,61,10,ink); rr(90,10,103,38,5,ink); d.arc(box(125,65,194,156),270,90,fill=ink,width=int(10*scale)); line([(69,77),(80,180)],"#ffffff",6)
    elif kind=="coffee":
        rr(38,21,155,196,15,ink); rr(53,33,140,73,12,color); ellipse(85,43,105,63,"#e8f6e9")
        rr(55,85,139,172,12,"#d6e3dd"); rr(71,112,117,160,8,light,ink,3); d.arc(box(106,120,137,150),270,90,fill=ink,width=int(5*scale)); rr(50,173,148,189,5,color)
    elif kind=="pot":
        rr(43,19,158,196,18,ink); rr(55,31,146,82,10,color); rr(50,87,150,177,9,"#c0d5cb"); ellipse(55,103,140,174,"#e9f1ed",ink,3); rr(62,130,133,168,10,"#986740"); d.arc(box(130,110,169,162),270,90,fill=ink,width=int(8*scale))
def canvas(item,scene=0,poster=False):
    W,H=(1080,1080) if poster else (720,1280)
    im=Image.new("RGB",(W,H),"#083a32"); d=ImageDraw.Draw(im)
    # high contrast editorial layout, original decorative lines and icons
    d.ellipse((-W*.45,-H*.22,W*.5,H*.34),fill="#12574a")
    d.ellipse((W*.7,H*.6,W*1.3,H*1.05),fill="#105044")
    d.rounded_rectangle((28,30,W-28,H-32),radius=38,outline="#467a6f",width=2)
    text(d,"NewestPicks",(54,55),36 if poster else 33,"#d9f9e5",True)
    text(d,"BUYER'S GUIDE  /  RESEARCH BASED",(56,105),20,"#99d8bd",True)
    header=item["hook"] if scene==0 else item["facts"][scene-1][0]
    y=wrap(d,header,(54,163),W-108,57 if poster else 49,"#ffffff",True,5)
    top=max(290,y+16); bottom=top+(390 if poster else 430)
    gap=16; cw=(W-108-gap)//2
    for k in range(2):
        left=54+k*(cw+gap)
        highlight=(scene==0 or scene==3 or k==(scene-1))
        d.rounded_rectangle((left,top,left+cw,bottom),radius=26,fill="#e6f2e8" if highlight else "#c2d8cb")
        factor=min((cw-28)/200,1.45 if poster else 1.05)
        product(d,item["icons"][k],left+(cw-200*factor)/2,top+22,factor,["#2e8f83","#d9a54a"][k])
        wrap(d,item["a" if k==0 else "b"],(left+15,bottom-87),cw-30,25 if poster else 23,"#143c32",True,4)
    if scene==0:
        msg="Compare the features before you buy."
    else:
        msg=item["facts"][scene-1][1]
    y2=wrap(d,msg,(54,bottom+24),W-108,33 if poster else 32,"#e4f6ed",False,8)
    assert y2 < H-125,(item["slug"],scene,y2,H)
    text(d,"Full comparison: newestpicks.com",(54,H-104),26 if poster else 25,"#ffe28b",True)
    text(d,"Affiliate site | Research, not hands-on testing",(54,H-63),18,"#b9dccc")
    if not poster:
        for j in range(4):
            d.rounded_rectangle((54+j*154,H-22,190+j*154,H-14),radius=4,fill="#ffda6d" if j<=scene else "#45786b")
    return im
def run(*args): subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
def make(item):
    slug=item["slug"]; folder=TMP/slug; folder.mkdir(exist_ok=True)
    canvas(item,poster=True).save(OUT/(DAY+"-"+slug+".jpg"),quality=91,optimize=True)
    voices=[item["title"]+". Here is what to compare before you buy."]+[p[1] for p in item["facts"]]
    voices[-1]+=" See the full research guide at Newest Picks dot com. We may earn from qualifying purchases."
    assert shutil.which("ffmpeg"),"Encoder unavailable"
    clips=[]
    for n,v in enumerate(voices):
        png=folder/f"scene{n}.png"; wav=folder/f"scene{n}.wav"; mp4=folder/f"scene{n}.mp4"
        canvas(item,n).save(png)
        spoken=v.replace("3.5 mm","three point five millimeter").replace("24 oz","twenty-four ounce").replace("40 oz","forty ounce").replace(" vs "," versus ").replace("FreeSip","Free Sip").replace("HydroJug","Hydro Jug")
        samples,rate=TTS.create(spoken,voice="af_heart",speed=1.02,lang="en-us")
        sf.write(str(wav),samples,rate,subtype="PCM_16")
        with wave.open(str(wav)) as w: secs=w.getnframes()/w.getframerate()
        dur=max(4.0,secs+.35); frames=math.ceil(dur*24)
        # Slow push-in, cut to a different illustrated comparison scene with synchronized voice.
        vf=f"scale=1440:2560,zoompan=z='1+0.025*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=720x1280:fps=24,format=yuv420p"
        run("ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(png),"-i",str(wav),"-vf",vf,"-af","highpass=f=65,acompressor=threshold=0.12:ratio=2:attack=15:release=150,apad,volume=0.95","-t",str(frames/24),"-c:v","libx264","-preset","ultrafast","-crf","23","-c:a","aac","-b:a","96k","-ar","44100","-movflags","+faststart",str(mp4))
        clips.append(mp4)
    manifest=folder/"concat.txt"; manifest.write_text("".join("file '"+p.name+"'\n" for p in clips))
    video=TMP/(slug+".mp4")
    run("ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(manifest),"-c","copy","-movflags","+faststart",str(video))
    assert video.stat().st_size>20000
    print("MEDIA_READY",slug,video.stat().st_size,flush=True)
if __name__=="__main__":
    for item in ITEMS: make(item)
