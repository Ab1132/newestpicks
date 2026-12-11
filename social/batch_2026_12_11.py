"""Four additional original editorial posts per network, 2026-12-11 only."""
import concurrent.futures as cf
import json, os, pathlib, re, sys, time, subprocess
import urllib.request as ur
import urllib.parse as up
from daily_publish_media import request, required, assert_id
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

BASE="https://www.newestpicks.com"
DATE="2026-12-11"
OUT=pathlib.Path("batch-media")
ASSETS=pathlib.Path("social-assets")
DISC="As an Amazon Associate, we earn from qualifying purchases."
TOPICS=[
 {"slug":"headphones","label":"TECH PICKS","headline":"Stop buying the wrong headphones","title":"Earbuds or Headphones? 3 Checks for Your Commute","route":"/blog/headphones-for-commuting-and-travel/","colors":("#14263D","#82D8F8","#F6F8FC"),"kind":"headphones","steps":[["Fit first","For long trips, check weight, ear pressure and fit."],["Noise vs awareness","Check noise control and transparency for your route."],["Battery matters","Compare runtime with the settings you actually use."]],"hook":"Earbuds or over-ear headphones? Start with your commute, not the brand.","thread":"Earbuds vs over-ear headphones: what matters for your commute? Fit, noise control and battery life with your usual settings. The right choice depends on how you travel."},
 {"slug":"bottles","label":"EVERYDAY ESSENTIALS","headline":"24 oz or 40 oz? Choose wisely.","title":"24 oz vs 40 oz Water Bottle: Which Fits Your Day?","route":"/blog/water-bottle-size-for-work-and-gym/","colors":("#153B35","#D1EA78","#F3F8E8"),"kind":"bottles","steps":[["24 oz","Consider portability, bag size and frequent refill access."],["40 oz","More capacity, but check filled weight and cup-holder fit."],["Check the lid","Choose a lid and cleaning routine that suit your day."]],"hook":"Bigger is not automatically better: choose a bottle for the day you actually have.","thread":"24 oz or 40 oz? A larger bottle means fewer refills, but more weight. Check your bag, cup holder and lid style before choosing. Match capacity to your routine."},
 {"slug":"coffee","label":"COFFEE CORNER","headline":"The real cost of your coffee maker","title":"Single-Serve Coffee Makers: Check the Real Cost","route":"/blog/single-serve-coffee-maker-cost-guide/","colors":("#39251D","#FFD08B","#FFF4DF"),"kind":"coffee","steps":[["Think per cup","Compare the cost of pods or grounds you plan to use."],["Check compatibility","Make sure your preferred coffee works with the machine."],["Factor in upkeep","Look up cleaning, descaling and filter requirements."]],"hook":"The machine price is only part of your coffee budget.","thread":"A coffee maker is not just a one-time cost. Compare pods or grounds per cup, compatibility and cleaning supplies. A little math before checkout can make the choice easier."},
 {"slug":"chopper","label":"KITCHEN SMARTS","headline":"Chopper or knife? Here is the trade-off.","title":"Vegetable Chopper vs Knife: Which Makes Sense?","route":"/blog/vegetable-chopper-vs-knife/","colors":("#41284A","#FFC0A3","#FFF1F0"),"kind":"chopper","steps":[["Batch prep","A chopper may help with repeated cuts of suitable foods."],["Small jobs","A knife may be quicker for a small amount of prep."],["Cleanup counts","Check the blade-cleaning instructions and storage."]],"hook":"A kitchen tool should save time overall — not just on the cutting board.","thread":"Vegetable chopper or knife? For repeated batches, a suitable chopper may help. For a tiny prep job, a knife may be faster. Count setup, cleanup and storage too."}
]
def font(size,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
def block(d,txt,x,y,w,size,color,bold=False,gap=8):
    f=font(size,bold); line=""; lines=[]
    for word in txt.split():
        s=(line+" "+word).strip()
        if line and d.textlength(s,font=f)>w: lines.append(line); line=word
        else: line=s
    if line: lines.append(line)
    for l in lines:
        d.text((x,y),l,font=f,fill=color); y+=size+gap
    return y
def illustration(d,kind,cx,cy,s,accent,ink):
    def p(x,y): return (int(cx+x*s),int(cy+y*s))
    def r(x1,y1,x2,y2): return (*p(x1,y1),*p(x2,y2))
    def line(coords,fill,width): d.line([p(*a) for a in coords],fill=fill,width=max(1,int(width*s)),joint="curve")
    def rr(x1,y1,x2,y2,rad,fill,outline=None,width=1): d.rounded_rectangle(r(x1,y1,x2,y2),radius=int(rad*s),fill=fill,outline=outline,width=max(1,int(width*s)))
    d.ellipse(r(-135,-135,135,135),fill=accent)
    if kind=="headphones":
        d.arc(r(-100,-104,100,105),190,350,fill=ink,width=int(16*s))
        line([(-94,-15),(-94,49)],ink,17); line([(94,-15),(94,49)],ink,17)
        rr(-111,-8,-56,86,18,ink); rr(56,-8,111,86,18,ink)
        rr(-104,5,-71,72,12,"#EDF6FF"); rr(71,5,104,72,12,"#EDF6FF")
    elif kind=="bottles":
        rr(-100,-45,-23,96,18,"#F6F8F0",ink,4); rr(-86,-68,-37,-39,8,ink)
        rr(14,-99,101,96,20,ink); rr(30,-122,85,-91,9,"#F6F8F0")
        line([(45,-53),(45,60)],accent,6); line([(-75,-15),(-75,63)],ink,4)
    elif kind=="coffee":
        rr(-98,-100,83,89,20,ink); rr(-75,-79,60,-43,7,"#F8F1E4")
        rr(-46,-30,55,74,12,accent); rr(-37,9,37,61,10,"#F8F1E4")
        d.arc(r(23,15,62,54),270,90,fill="#F8F1E4",width=int(7*s))
        line([(-5,-27),(-5,1)],ink,6); rr(-106,77,98,103,9,ink)
        for x in (-56,-27): line([(x,-24),(x+5,-7)],"#FFF4DF",3)
    else:
        rr(-113,-70,21,68,15,"#FFF3EB",ink,4); rr(-119,-86,27,-50,8,ink)
        for x in (-90,-55,-20):
            for y in (-25,7,39): rr(x,y,x+20,y+19,4,"#D67A52")
        d.polygon([p(35,40),p(114,-83),p(126,-43),p(74,35)],fill="#F5F5F6",outline=ink)
        rr(22,30,70,105,12,ink)
def graphic(t,video=False,step=None):
    w,h=(720,1280) if video else (1080,1350)
    ink,accent,paper=t["colors"]; im=Image.new("RGB",(w,h),ink);d=ImageDraw.Draw(im)
    # Decorative orbit, oversized editorial title and illustrated subject.
    d.ellipse((w*.47,-h*.10,w*1.25,h*.45),outline=accent,width=3)
    d.ellipse((w*.58,-h*.06,w*1.18,h*.38),outline=accent,width=2)
    margin=46 if video else 66
    d.text((margin,70),"NewestPicks",font=font(31 if video else 45,True),fill=paper)
    d.rounded_rectangle((margin,139,w-margin,183 if video else 195),radius=18,fill=accent)
    d.text((w/2,161 if video else 167),t["label"],font=font(22 if video else 27,True),fill=ink,anchor="mm")
    title=t["headline"] if step is None or step==0 else t["steps"][step-1][0]
    y=block(d,title,margin,218,w-2*margin,59 if video else 78,paper,True,7)
    if video:
        cy=570 if y<450 else 650
        illustration(d,t["kind"],w//2,cy,1.03,accent,ink)
        body=t["hook"] if step==0 else t["steps"][step-1][1]
        y2=block(d,body,margin,cy+168,w-2*margin,35,paper,False,9)
        assert y2<1070,(t["slug"],step,y2)
        for i in range(4):
            d.rounded_rectangle((margin+i*159,1120,margin+i*159+142,1132),radius=6,fill=accent if i<=(step or 0) else "#626E79")
        d.text((w/2,1170),"newestpicks.com",font=font(32,True),fill=accent,anchor="mm")
        d.text((w/2,1210),"Affiliate site • We may earn commissions.",font=font(19),fill=paper,anchor="mm")
    else:
        cy=max(545,y+150)
        illustration(d,t["kind"],w//2,cy,1.1,accent,ink)
        y=cy+177
        for k,(label,body) in enumerate(t["steps"],1):
            d.rounded_rectangle((margin,y,w-margin,y+117),radius=20,fill=paper)
            d.ellipse((margin+15,y+20,margin+70,y+75),fill=accent)
            d.text((margin+42,y+47),str(k),font=font(28,True),fill=ink,anchor="mm")
            d.text((margin+86,y+10),label,font=font(31,True),fill=ink)
            yy=block(d,body,margin+86,y+49,w-2*margin-108,25,ink,False,4)
            assert yy<=y+117,(t["slug"],yy,y)
            y+=128
        assert y<=1218,(t["slug"],y)
        d.text((w/2,1261),"Explore the full guide at newestpicks.com",font=font(31,True),fill=accent,anchor="mm")
        d.text((w/2,1305),"Affiliate site • We may earn commissions.",font=font(22),fill=paper,anchor="mm")
    return im
def generate():
    OUT.mkdir(exist_ok=True);ASSETS.mkdir(exist_ok=True)
    exe=imageio_ffmpeg.get_ffmpeg_exe()
    for t in TOPICS:
        slug=t["slug"]; graphic(t).save(ASSETS/f"{DATE}-{slug}.jpg",quality=94,optimize=True)
        files=[]
        for i in range(4):
            png=OUT/f"{slug}-{i}.png";part=OUT/f"{slug}-{i}.mp4";graphic(t,True,i).save(png)
            # Gentle animated push-in with cuts; captions remain inside safe areas.
            vf="scale=1440:2560,zoompan=z='min(1.025,1+on*0.0003)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=108:s=720x1280:fps=24,format=yuv420p"
            subprocess.run([exe,"-hide_banner","-loglevel","error","-y","-i",str(png),"-vf",vf,"-frames:v","108","-c:v","libx264","-threads","2","-preset","ultrafast",str(part)],check=True)
            files.append(part.name)
        concat=OUT/f"{slug}.txt";concat.write_text("".join("file '"+f+"'\n" for f in files))
        subprocess.run([exe,"-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(OUT/f"{slug}.mp4")],check=True)
        print("ASSET READY",slug,flush=True)
def link(t,n): return BASE+t["route"]+"?"+up.urlencode({"utm_source":n,"utm_medium":"social","utm_campaign":"daily_20261211_"+t["slug"]})
def caption(t): return t["hook"]+"\n\n"+"\n".join(a+": "+b for a,b in t["steps"])+"\n\n"+DISC
def asset(t):
    sha=required("ASSET_SHA")
    assert re.fullmatch("[0-9a-f]{40}",sha)
    u="https://raw.githubusercontent.com/Ab1132/newestpicks/"+sha+"/social-assets/"+DATE+"-"+t["slug"]+".jpg"
    with ur.urlopen(u,timeout=15) as r:
        if r.status!=200 or r.read(3)!=b"\xff\xd8\xff": raise RuntimeError("Original asset not public")
    return u
def validate():
    for t in TOPICS:
        with ur.urlopen(ur.Request(BASE+t["route"],headers={"User-Agent":"Mozilla/5.0"}),timeout=20) as r:
            if r.status!=200 or "NewestPicks" not in r.read().decode(): raise RuntimeError("Guide unavailable: "+t["slug"])
def finish(container,root,token,field):
    for _ in range(12):
        state=request(root+container+"?fields="+field,token).get(field)
        if state=="FINISHED": return
        if state in ("ERROR","EXPIRED","PUBLISHED"): raise RuntimeError("Unexpected container state "+state)
        time.sleep(3)
    raise RuntimeError("Container not finished; do not retry")
def record(n,t,id,url,status="published"):
    print("CONFIRMED "+json.dumps({"network":n,"slug":t["slug"],"id":id,"url":url,"status":status}),flush=True)
def fb():
    token=required("FB_PAGE_TOKEN");uid=required("FB_PAGE_ID");assert uid=="1451697621368544"
    root="https://graph.facebook.com/v27.0/"+uid
    assert request(root+"?fields=id",token).get("id")==uid
    for t in TOPICS:
        # Link post preserves direct destination; original image used on Instagram.
        r=request(root+"/feed",token,form={"message":caption(t),"link":link(t,"facebook")})
        pid=assert_id(r);record("facebook",t,pid,"https://www.facebook.com/"+uid+"/posts/"+pid.split("_")[-1]);time.sleep(2)
def threads():
    token=required("THREADS_ACCESS_TOKEN");uid=required("THREADS_USER_ID");root="https://graph.threads.net/v1.0/"
    assert request(root+"me?fields=id",token).get("id")==uid
    recent=request(root+uid+"/threads?fields=id,text,permalink&limit=25",token)
    assert "data" in recent
    for t in TOPICS:
        copy=t["thread"]+"\n\nMore guides: NewestPicks. "+DISC
        if any((p.get("text") or "").startswith(t["thread"]) for p in recent["data"]): continue
        c=assert_id(request(root+uid+"/threads",token,form={"media_type":"TEXT","text":copy}))
        finish(c,root,token,"status")
        pid=assert_id(request(root+uid+"/threads_publish",token,form={"creation_id":c}))
        try: url=request(root+pid+"?fields=permalink",token).get("permalink")
        except RuntimeError: url=None
        record("threads",t,pid,url);time.sleep(2)
def ig():
    token=required("IG_ACCESS_TOKEN");uid=required("IG_USER_ID");assert uid=="17841450512860348"
    root="https://graph.facebook.com/v27.0/";base=root+uid
    ident=request(base+"?fields=id,website",token);assert ident.get("id")==uid
    recent=request(base+"/media?fields=id,caption,permalink&limit=25",token);assert "data" in recent
    quota=request(base+"/content_publishing_limit?fields=quota_usage,config",token)
    for q in quota.get("data",[]):
        total=q.get("config",{}).get("quota_total",0)
        if total and total-q.get("quota_usage",0)<4: raise RuntimeError("Insufficient publishing quota")
    for t in TOPICS:
        if any((p.get("caption") or "").startswith(t["hook"]) for p in recent["data"]): continue
        cap=caption(t)+"\n\nExplore more at newestpicks.com."
        if "newestpicks.com" in str(ident.get("website")): cap+=" Link in bio."
        c=assert_id(request(base+"/media",token,form={"image_url":asset(t),"caption":cap}))
        finish(c,root,token,"status_code")
        pid=assert_id(request(base+"/media_publish",token,form={"creation_id":c}))
        try: url=request(root+pid+"?fields=permalink",token).get("permalink")
        except RuntimeError: url=None
        record("instagram",t,pid,url);time.sleep(2)
def yt():
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    a=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})
    token=a["access_token"]
    assert "https://www.googleapis.com/auth/youtube.upload" in str(a.get("scope",c.get("scopes","")))
    root="https://www.googleapis.com/youtube/v3/"
    ch=next((i for i in request(root+"channels?part=id,contentDetails&mine=true",token).get("items",[]) if i.get("id")=="UCJVCc6oO3Pz_GEqMB2XctXg"),None)
    if not ch: raise RuntimeError("Unexpected channel")
    recent=request(root+"playlistItems?"+up.urlencode({"part":"snippet","playlistId":ch["contentDetails"]["relatedPlaylists"]["uploads"],"maxResults":25}),token)
    assert "items" in recent
    for t in TOPICS:
        if any(i.get("snippet",{}).get("title")==t["title"] for i in recent["items"]): continue
        meta={"snippet":{"title":t["title"],"description":caption(t)+"\n\nFull guide: "+link(t,"youtube")+"\n#Shorts","categoryId":"26","defaultLanguage":"en-US"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False}}
        b="NewestPicksBatch20261211"+t["slug"]
        data=(f"--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(meta).encode()+f"\r\n--{b}\r\nContent-Type: video/mp4\r\n\r\n".encode()+(OUT/f"{t['slug']}.mp4").read_bytes()+f"\r\n--{b}--\r\n".encode())
        res=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=data,content_type="multipart/related; boundary="+b,method="POST")
        pid=assert_id(res,r"[A-Za-z0-9_-]{11}")
        s=res.get("status",{});record("youtube",t,pid,"https://www.youtube.com/shorts/"+pid,s.get("privacyStatus","unknown")+"_"+s.get("uploadStatus","unknown"));time.sleep(2)
def safe(n,fn):
    try: fn();print("NETWORK COMPLETE "+n,flush=True)
    except Exception as exc: print("NETWORK STOPPED "+n+" "+(str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="generate": generate()
    else:
        validate()
        with cf.ThreadPoolExecutor(max_workers=4) as pool:
            fs=[pool.submit(safe,n,fn) for n,fn in [("facebook",fb),("threads",threads),("instagram",ig),("youtube",yt)]]
            for f in fs:f.result()
