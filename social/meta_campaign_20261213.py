"""One-day Meta campaign; no YouTube calls. Reuse rights-cleared editorial illustrations."""
import datetime as dt, json, os, time, re, sys, subprocess
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from PIL import Image, ImageDraw, ImageOps, ImageFont
from daily_publish_media import request,required,assert_id
from publish import publish,wait_ready
DAY="2026-12-13"; TZ=dt.timezone(dt.timedelta(hours=-3))
BASE="https://www.newestpicks.com"; H=Path("social/history")/(DAY+".json")
ROWS=json.loads(Path("social/review_batch_20261212.json").read_text())
R={r["slug"]:r for r in ROWS}
PLAN={
"facebook":[("office-setup",1,"UPGRADE SMARTER","Find the bottleneck before replacing your entire desk setup."),("brush-heads",1,"THE HIDDEN COST","Check compatible replacement heads before buying an electric toothbrush."),("cookware-fit",1,"WILL IT WORK?","An induction stove needs compatible cookware. Check the model before ordering."),("furniture-fit",0,"MEASURE FIRST","Measure the doorway and hallway turns before ordering bulky furniture."),("usb-c-check",0,"SAME PLUG. DIFFERENT JOB.","Check charging and display support, not just the connector.")],
"threads":[("chopper-cleanup",0,"PREP OR CLEANUP?","A chopper can save prep time, but factor in washing the blades."),("kitchen-gift",3,"GIFTS THEY'LL USE","Match a kitchen gift to the recipient's real routine."),("deal-bundle",1,"LOOK PAST THE BADGE","Compare the exact model, quantity and included accessories."),("office-setup",2,"DESK SPACE MATTERS","Check the depth and clearance before buying a monitor stand."),("cookware-fit",0,"LESS CAN BE MORE","A smaller compatible pan set may be a better fit than a bulky bundle.")]}
REELS=["chopper-cleanup","office-setup","brush-heads","cookware-fit","usb-c-check"]
def today():
    assert dt.datetime.now(TZ).date().isoformat()==DAY,"Date mismatch"
def imgpath(net,slug):return Path("social-assets")/f"{DAY}-{net}-{slug}.jpg"
def art():
    import base64,io
    assets=json.loads(Path("social/review_batch_assets.json").read_text())
    for net,items in PLAN.items():
        for index,(slug,tile,hook,caption) in enumerate(items):
            im=Image.open(io.BytesIO(base64.b64decode(assets[R[slug]["asset"]]))).convert("RGB")
            w,h=im.size; x=tile%2;y=tile//2
            im=im.crop((int(w*x/2+8),int(h*y/2+12),int(w*(x+1)/2-8),int(h*(y+1)/2-12)))
            W,Hh=1080,1350; im=ImageOps.fit(im,(W,Hh),method=Image.Resampling.LANCZOS)
            shade=Image.new("RGBA",im.size); d=ImageDraw.Draw(shade)
            for yy in range(Hh):
                a=int(228*max(0,(yy-650)/700)**.7)
                d.line((0,yy,W,yy),fill=(7,15,23,a))
            im=Image.alpha_composite(im.convert("RGBA"),shade).convert("RGB"); d=ImageDraw.Draw(im)
            f="/usr/share/fonts/truetype/dejavu/DejaVuSans"
            accent=["#f0d8a8","#b3d8ef","#f4b99b","#b8e6c9","#e8d4fe"][index]
            def font(n,b=True):return ImageFont.truetype(f+("-Bold" if b else "")+".ttf",n)
            d.rounded_rectangle((48,46,350,108),radius=30,fill="#111a23")
            d.text((72,59),"NewestPicks",font=font(32),fill="white")
            d.rectangle((55,1010,142,1020),fill=accent)
            words=hook.split(); lines=[]; line=""
            for word in words:
                p=(line+" "+word).strip()
                if line and d.textlength(p,font=font(76))>970:lines.append(line);line=word
                else:line=p
            if line:lines.append(line)
            yy=1040-((len(lines)-1)*90)
            for line in lines:
                d.text((55,yy),line,font=font(76),fill="white",stroke_width=1,stroke_fill="#131c25");yy+=90
            d.text((57,1210),"READ THE BUYING GUIDE",font=font(34),fill=accent)
            d.text((57,1260),"newestpicks.com  /  Illustrative image",font=font(26,False),fill="white")
            path=imgpath(net,slug);path.parent.mkdir(exist_ok=True);im.save(path,quality=94)
            with Image.open(path) as check:assert check.size==(1080,1350);check.verify()
def reel(slug):
    import review_batch_renderer as renderer
    def stable(im,title,phrase,z,idx,total,style):
        b=ImageOps.fit(im,(renderer.W,renderer.H),method=Image.Resampling.LANCZOS)
        d=ImageDraw.Draw(b); words=phrase.upper(); size=53
        while size>34 and d.textlength(words,font=renderer.font(size))>580:size-=2
        ls=renderer.lines(d,words,580,size)
        y=920-(len(ls)-1)*size/2
        for line in ls:
            renderer.text(d,line,(325,y),size,"#ffffff",4);y+=size+8
        if idx==0 and z<.22:renderer.text(d,"BEFORE YOU BUY",(360,160),43,"#ffffff",3)
        return b
    renderer.frame=stable
    renderer.render(slug)
def localday(s):
    try:return dt.datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(TZ).date().isoformat()
    except Exception:return ""
def links(slug,net):
    return BASE+R[slug]["page"]+"?"+urlencode(dict(utm_source=net,utm_medium="social",utm_campaign="20261213_"+slug))
def identity(net):
    if net=="facebook":
        root="https://graph.facebook.com/v27.0/"; ident=required("FB_PAGE_ID");tok=required("FB_PAGE_TOKEN");edge="published_posts";fields="id,name";pf="id,created_time"
        assert ident=="1451697621368544"
    elif net=="instagram":
        root="https://graph.facebook.com/v27.0/";ident=required("IG_USER_ID");tok=required("IG_ACCESS_TOKEN");edge="media";fields="id,username";pf="id,timestamp"
        assert ident=="17841450512860348"
    else:
        root="https://graph.threads.net/v1.0/";ident=os.getenv("THREADS_USER_ID") or "me";tok=required("THREADS_ACCESS_TOKEN");edge="threads";fields="id,username";pf="id,timestamp"
    me=request(root+ident+"?fields="+fields,tok)
    assert ident=="me" or str(me["id"])==ident
    if net=="threads":
        assert me["username"].lower()=="newestpicks"
        ident=str(me["id"]);os.environ["THREADS_USER_ID"]=ident
    prior=request(root+ident+"/"+edge+"?"+urlencode(dict(fields=pf,limit=50)),tok)
    assert isinstance(prior.get("data"),list)
    assert not any(localday(x.get("timestamp",x.get("created_time","")))==DAY for x in prior["data"]),"Existing posts today; reconcile first"
    return root,ident,tok
def publish_day():
    today(); assert not H.exists()
    out={"date":DAY,"additionalPosts":[],"errors":{}}
    def save():H.write_text(json.dumps(out,indent=2)+"\n")
    save()
    sha=required("ASSET_SHA"); assert re.fullmatch("[0-9a-f]{40}",sha)
    for net in ("facebook","threads"):
        try:
            root,ident,tok=identity(net)
            for slug,tile,hook,caption in PLAN[net]:
                u=links(slug,net)
                with urlopen(Request(u,headers={"User-Agent":"NewestPicks/1.0"}),timeout=20) as resp:assert resp.status==200
                text=hook+"\n"+caption+"\nIllustrative image. We may earn a commission from qualifying purchases."
                image="https://raw.githubusercontent.com/Ab1132/newestpicks/"+sha+"/"+str(imgpath(net,slug))
                pid=publish({"platform":net,"text":text,"url":u},image,True)
                rec=dict(network=net,slug=slug,id=pid,status="returned_id_unverified");out["additionalPosts"].append(rec);save()
                fields="id,permalink_url,attachments" if net=="facebook" else "id,permalink,media_type"
                obj=request(root+pid+"?fields="+fields,tok)
                url=obj.get("permalink_url") if net=="facebook" else obj.get("permalink")
                media=bool(obj.get("attachments",{}).get("data")) if net=="facebook" else obj.get("media_type")=="IMAGE"
                assert url and media
                rec.update(url=url,status="published",mediaType="IMAGE");save();print("CONFIRMED",json.dumps(rec),flush=True)
        except Exception as e:out["errors"][net]=str(e) if isinstance(e,RuntimeError) else type(e).__name__;save()
    out["errors"]["instagram"]="Five Reels prepared for visual/audio preview; no upload until rendered QA is confirmed."
    save()
if __name__=="__main__":
    today()
    if sys.argv[1]=="art":art()
    elif sys.argv[1]=="reel":reel(sys.argv[2])
    elif sys.argv[1]=="publish":publish_day()
