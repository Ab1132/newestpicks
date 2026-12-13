"""Render and upload one polished, unlisted NewestPicks Owala FreeSip pilot."""
import os, sys, json, math, time, urllib.request, urllib.parse
from pathlib import Path
from functools import lru_cache
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageOps
from kokoro_onnx import Kokoro
from daily_publish_media import request, required, assert_id

W, H, FPS = 720, 1280, 24
OUT = Path("owala-pilot")
OUT.mkdir(exist_ok=True)
HISTORY = Path("social/history/2026-12-13-owala-freesip-pilot.json")
GUIDE = "https://www.newestpicks.com/reviews/owala-freesip-review/"
OFFICIAL = "https://owalalife.com/products/freesip?Material=Stainless+Steel&Size=24oz"
CHANNEL = "UCJVCc6oO3Pz_GEqMB2XctXg"
TITLE = "Owala FreeSip: 2 Ways to Drink in One Bottle? #Shorts"

# The four photos were imported successfully from the approved Amazon product listing.
IMAGE_URLS = [
    [
        "https://pikaso.cdnpdn.net/private/production/6354761090/4007232490.jpg?token=exp=1797552000~hmac=a42f132614e84747bc65df3e98cdc765def163fd1b860948e762905b1fa8834e",
        "https://m.media-amazon.com/images/I/718RbhzhVbL._AC_SL1500_.jpg",
    ],
    [
        "https://pikaso.cdnpdn.net/private/production/6354761335/4007232576.jpg?token=exp=1797552000~hmac=c4753eb28182e8f2f176c08657871b76143211b30de447d51019656bce5fe8e6",
        "https://m.media-amazon.com/images/I/51NEAowN4KL._AC_SL1080_.jpg",
    ],
    [
        "https://pikaso.cdnpdn.net/private/production/6354761549/4007232702.jpg?token=exp=1797552000~hmac=13d413ba62b3355ee3e984d466a454544877b0cc4ed8b7a077d2d3373587547d",
        "https://m.media-amazon.com/images/I/512t1wfCMZL._AC_SL1080_.jpg",
    ],
    [
        "https://pikaso.cdnpdn.net/private/production/6354761784/4007232801.jpg?token=exp=1797552000~hmac=a9e75c4ea4780b7e755b445852edaf585e6038ac60a748da917641049c2d08e1",
        "https://m.media-amazon.com/images/I/51anzLGSWOL._AC_SL1080_.jpg",
    ],
]

SCENES = [
    {"label":"THE BIG IDEA", "title":"Two ways to drink. One clever lid.", "voice":"What if one water bottle gave you two ways to drink? Meet the Owala FreeSip.", "image":0, "accent":"#9DF2D0"},
    {"label":"SIP OR SWIG", "title":"A straw. Or a wider opening.", "voice":"Keep it upright to sip through the built-in straw, or tilt it back to drink through the wider opening.", "image":2, "accent":"#FFD47C"},
    {"label":"ONE-PUSH LID", "title":"Open it. Lock it. Go.", "voice":"The push-button lid opens easily, and the carry loop folds down to help lock it closed.", "image":1, "accent":"#A9DFFF"},
    {"label":"COLD FOR 24 HOURS", "title":"Triple-layer insulation.", "voice":"Owala says its triple-layer, vacuum-insulated stainless steel keeps drinks cold for up to twenty-four hours.", "image":3, "accent":"#9DF2D0"},
    {"label":"PICK YOUR SIZE", "title":"24, 32, or 40 ounces.", "voice":"The stainless-steel FreeSip comes in twenty-four, thirty-two, and forty ounces. This is the twenty-four-ounce size.", "image":0, "accent":"#FFD47C"},
    {"label":"CARE CHECK", "title":"Know how to clean it.", "voice":"The lid is top-rack dishwasher safe. Owala recommends hand-washing the stainless-steel bottle.", "image":1, "accent":"#A9DFFF"},
    {"label":"BEFORE YOU BUY", "title":"Compare the details first.", "voice":"See the full buying guide and check current availability at NewestPicks dot com. This is a research-based guide, not a hands-on test.", "image":0, "accent":"#9DF2D0"},
]

BASE_BG = Image.new("RGB", (W,H))
_bg = ImageDraw.Draw(BASE_BG)
for y in range(H):
    t = y / H
    _bg.line((0,y,W,y), fill=(int(5+4*t), int(35-10*t), int(31-8*t)))
_bg.ellipse((-310,-430,610,490), fill="#10483F")
_bg.ellipse((500,790,1100,1400), fill="#0D3D36")
for y in range(300,900,100):
    _bg.line((0,y,W,y), fill="#123B35", width=1)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
@lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype(FONT_PATH + ("-Bold" if bold else "") + ".ttf", size)

def wrap(draw, text, max_width, size, bold=True):
    f = font(size,bold)
    lines, line = [], ""
    for word in text.split():
        test = (line + " " + word).strip()
        if line and draw.textlength(test,font=f) > max_width:
            lines.append(line); line = word
        else:
            line = test
    if line: lines.append(line)
    return lines

def fetch_image(candidates, index):
    last = None
    for url in candidates:
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 NewestPicks/1.0"})
            with urllib.request.urlopen(req, timeout=30) as response:
                data = response.read()
            im = Image.open(__import__("io").BytesIO(data)).convert("RGB")
            if im.width < 200 or im.height < 200:
                raise ValueError("Image too small")
            print("IMAGE_OK", index, im.size, flush=True)
            return im
        except Exception as exc:
            last = type(exc).__name__
    raise RuntimeError("Could not fetch product image " + str(index) + ": " + str(last))

def rounded_image(dst, im, box, progress):
    x1,y1,x2,y2 = box
    cw,ch=x2-x1,y2-y1
    card=Image.new("RGB",(cw,ch),"#F0F6EF")
    d=ImageDraw.Draw(card)
    d.rounded_rectangle((0,0,cw-1,ch-1),radius=30,fill="#F0F6EF")
    scale=0.96+0.045*(0.5-0.5*math.cos(math.pi*progress))
    fitted=ImageOps.contain(im,(int((cw-36)*scale),int((ch-36)*scale)),method=Image.Resampling.LANCZOS)
    ox=(cw-fitted.width)//2 + int(math.sin(progress*math.pi)*5)
    oy=(ch-fitted.height)//2
    card.paste(fitted,(ox,oy))
    mask=Image.new("L",(cw,ch),0)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,cw-1,ch-1),radius=30,fill=255)
    dst.paste(card,(x1,y1),mask)

def render_frame(scene, im, progress, scene_index, scene_count):
    frame=BASE_BG.copy()
    d=ImageDraw.Draw(frame)
    accent=scene["accent"]
    d.text((34,34),"NEWESTPICKS",font=font(27),fill="#F4FFF8")
    d.text((686,44),"BUYER'S GUIDE  /  RESEARCH BASED",font=font(14),fill="#B4D9CC",anchor="ra")
    d.rounded_rectangle((34,100,270,140),radius=18,fill="#164D42")
    d.text((152,120),scene["label"],font=font(17),fill=accent,anchor="mm")
    title_lines=wrap(d,scene["title"],650,44,True)
    yy=166
    for line in title_lines[:2]:
        d.text((34,yy),line,font=font(44),fill="#FFFFFF",stroke_width=1,stroke_fill="#0A2823")
        yy+=55
    rounded_image(frame,im,(34,300,686,850),progress)
    # Small visual cue and a clean, stable subtitle area.
    d.rounded_rectangle((34,884,686,1114),radius=26,fill="#F0F7F1")
    cap_lines=wrap(d,scene["voice"],590,29,True)
    cap_lines=cap_lines[:4]
    total_h=len(cap_lines)*39
    cy=884+(230-total_h)//2
    for line in cap_lines:
        d.text((360,cy),line,font=font(29),fill="#143B34",anchor="mm")
        cy+=39
    d.text((34,1150),"OFFICIAL SPECS  •  NOT A HANDS-ON TEST",font=font(17),fill="#C2DED3")
    d.text((686,1150),f"{scene_index+1:02d} / {scene_count:02d}",font=font(17),fill=accent,anchor="ra")
    d.rounded_rectangle((34,1210,686,1219),radius=5,fill="#234C43")
    d.rounded_rectangle((34,1210,34+int(652*(scene_index+progress)/scene_count),1219),radius=5,fill=accent)
    return frame

def render():
    if not __import__("shutil").which("ffmpeg"):
        raise RuntimeError("ffmpeg missing")
    images=[fetch_image(urls,i) for i,urls in enumerate(IMAGE_URLS)]
    voice=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin")
    clips=[]
    for i,scene in enumerate(SCENES):
        audio,sr=voice.create(scene["voice"],voice="am_michael",speed=0.98,lang="en-us")
        audio=np.asarray(audio,dtype=np.float32)
        if len(audio)<sr or not np.isfinite(audio).all() or np.max(np.abs(audio))<0.01:
            raise RuntimeError("Voice generation failed on scene "+str(i))
        audio=np.concatenate([audio,np.zeros(int(sr*0.18),dtype=np.float32)])
        wav=OUT/f"scene{i}.wav"
        sf.write(wav,audio,sr,subtype="PCM_16")
        frames=math.ceil(len(audio)/sr*FPS)
        clip=OUT/f"scene{i}.mp4"
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0","-i",str(wav),"-af","highpass=f=65,acompressor=threshold=0.12:ratio=2:attack=15:release=140,loudnorm=I=-16:TP=-1.5:LRA=9,apad","-t",str(frames/FPS),"-c:v","libx264","-threads","2","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-movflags","+faststart",str(clip)]
        proc=__import__("subprocess").Popen(cmd,stdin=__import__("subprocess").PIPE)
        for n in range(frames):
            progress=n/max(1,frames-1)
            proc.stdin.write(render_frame(scene,images[scene["image"]],progress,i,len(SCENES)).tobytes())
        proc.stdin.close()
        if proc.wait()!=0:
            raise RuntimeError("ffmpeg failed on scene "+str(i))
        clips.append(clip)
        print("SCENE_READY",i,round(frames/FPS,2),flush=True)
    concat=OUT/"concat.txt"
    concat.write_text("".join("file '"+p.name+"'\n" for p in clips))
    final=OUT/"owala-freesip-pilot.mp4"
    __import__("subprocess").run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(final)],check=True)
    probe=__import__("subprocess").check_output(["ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_type,width,height","-of","json",str(final)],text=True)
    info=json.loads(probe)
    assert final.stat().st_size>100000
    assert any(s.get("codec_type")=="video" and s.get("width")==W and s.get("height")==H for s in info["streams"])
    assert any(s.get("codec_type")=="audio" for s in info["streams"])
    duration=float(info["format"]["duration"])
    assert duration<60, "Short exceeds 60 seconds"
    print("RENDER_OK",json.dumps({"file":str(final),"duration":duration,"bytes":final.stat().st_size}),flush=True)

def upload():
    if HISTORY.exists():
        raise RuntimeError("Pilot history already exists; inspect before retrying")
    video=OUT/"owala-freesip-pilot.mp4"
    if not video.is_file() or video.stat().st_size<100000:
        raise RuntimeError("Rendered pilot missing")
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    token_data=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})
    token=token_data["access_token"]
    root="https://www.googleapis.com/youtube/v3/"
    channels=request(root+"channels?part=id&mine=true",token)
    if not any(v.get("id")==CHANNEL for v in channels.get("items",[])):
        raise RuntimeError("Connected YouTube channel does not match NewestPicks")
    description=(
        "Full NewestPicks buying guide: "+GUIDE+"\n\n"
        "Official product specifications: "+OFFICIAL+"\n\n"
        "The Owala FreeSip stainless-steel bottle has a built-in straw and a wider sip opening, a push-button lid with a locking carry loop, and triple-layer insulation. Owala states that it keeps drinks cold for up to 24 hours. The 24 oz, 32 oz and 40 oz sizes are available; this video focuses on the 24 oz version.\n\n"
        "Research-based product overview using manufacturer specifications and product imagery. This is not a hands-on test. Product features and availability can vary by version and retailer.\n\n"
        "As an Amazon Associate, NewestPicks earns from qualifying purchases.\n"
        "#Shorts #Owala #FreeSip #WaterBottle #NewestPicks"
    )
    metadata={"snippet":{"title":TITLE,"description":description,"categoryId":"26","defaultLanguage":"en-US","tags":["Owala","Owala FreeSip","water bottle","product review","shopping guide","NewestPicks","Shorts"]},"status":{"privacyStatus":"unlisted","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
    boundary="NewestPicksOwalaFreeSipPilot20261213"
    body=(f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(metadata).encode()+f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode()+video.read_bytes()+f"\r\n--{boundary}--\r\n".encode())
    response=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=body,content_type="multipart/related; boundary="+boundary,method="POST")
    video_id=assert_id(response,r"[A-Za-z0-9_-]{11}")
    row={"id":video_id,"url":"https://www.youtube.com/watch?v="+video_id,"title":TITLE,"privacy":"unlisted","status":"returned_id"}
    HISTORY.parent.mkdir(parents=True,exist_ok=True)
    HISTORY.write_text(json.dumps(row,indent=2)+"\n")
    check=request(root+"videos?"+urllib.parse.urlencode({"part":"snippet,status","id":video_id}),token).get("items",[])
    if not check:
        raise RuntimeError("Upload returned an ID but follow-up verification did not find the video")
    v=check[0]
    assert v.get("snippet",{}).get("channelId")==CHANNEL
    assert v.get("status",{}).get("privacyStatus")=="unlisted"
    row.update(status="unlisted",processing=v.get("status",{}).get("uploadStatus"))
    HISTORY.write_text(json.dumps(row,indent=2)+"\n")
    print("PILOT_CONFIRMED",json.dumps(row),flush=True)

if __name__=="__main__":
    if len(sys.argv)!=2 or sys.argv[1] not in ("render","upload"):
        raise SystemExit("Usage: python social/owala_freesip_pilot.py render|upload")
    render() if sys.argv[1]=="render" else upload()
