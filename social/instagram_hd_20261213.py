"""December 13 Instagram-only publication; stop on ambiguous writes."""
import datetime as dt, json, os, re, sys, time, subprocess
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, urlopen
from urllib.error import HTTPError, URLError
from daily_publish_media import request, required, assert_id
DAY="2026-12-13"
TZ=dt.timezone(dt.timedelta(hours=-3))
ROOT="https://graph.facebook.com/v27.0/"
BASE="https://www.newestpicks.com"
H=Path("social/history/2026-12-13-instagram-reels.json")
SLUGS=["chopper-cleanup","office-setup","brush-heads","cookware-fit","usb-c-check"]
ROWS={r["slug"]:r for r in json.loads(Path("social/review_batch_20261212.json").read_text())}
HOOKS={
"chopper-cleanup":"The hidden cost of a vegetable chopper? Cleanup. Compare the tool with your actual meal prep routine.",
"office-setup":"Before upgrading your entire desk, fix the thing that slows you down. Compare useful desk essentials.",
"brush-heads":"The toothbrush isn't the only cost. Check the compatible replacement heads before you buy.",
"cookware-fit":"Don't buy a pan that won't work on your stove. Compare compatible cookware before checking out.",
"usb-c-check":"Same connector, different capabilities. Match the cable to your charging or display needs."
}
def day():return dt.datetime.now(TZ).date().isoformat()
def localday(stamp):
    try:return dt.datetime.fromisoformat(stamp.replace("Z","+00:00")).astimezone(TZ).date().isoformat()
    except (TypeError,ValueError,AttributeError):return ""
def render(slug):
    from PIL import Image, ImageOps, ImageDraw, ImageFilter
    from functools import lru_cache
    import review_batch_renderer as rr
    rr.W,rr.H=1080,1920
    # Reuse original licensed/owned scene art; no claim of real product photography.
    # Avoid zooming low-resolution crops further; typography rendered at output resolution.
    @lru_cache(maxsize=12)
    def background(im_id):
        im=images[im_id]
        fg=ImageOps.contain(im,(1080,1380),method=Image.Resampling.LANCZOS)
        fg=fg.filter(ImageFilter.UnsharpMask(radius=1.4,percent=85,threshold=4))
        bg=ImageOps.fit(im,(1080,1920),method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(36))
        from PIL import ImageEnhance
        bg=ImageEnhance.Brightness(bg).enhance(.52)
        bg.paste(fg,((1080-fg.width)//2,(1920-fg.height)//2-90))
        return bg
    images={}
    def frame(im,title,phrase,z,idx,total,style):
        key=id(im);images[key]=im
        b=background(key).copy()
        d=ImageDraw.Draw(b)
        size=76
        while size>50 and d.textlength(phrase.upper(),font=rr.font(size))>850:size-=2
        lines=rr.lines(d,phrase.upper(),850,size)
        y=1420-(len(lines)-1)*size/2
        for line in lines:
            rr.text(d,line,(500,y),size,"#ffffff",5);y+=size+10
        if idx==0 and z<.18:
            rr.text(d,"BEFORE YOU BUY",(540,230),60,"#ffffff",4)
        return b
    rr.frame=frame
    rr.render(slug)
    path=Path("review-batch")/slug/(slug+".mp4")
    # Encode high-quality delivery file with mobile-friendly codec and 30 fps.
    dest=path.with_name(slug+"-hd.mp4")
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(path),"-vf","fps=30","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",str(dest)],check=True)
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(dest)]))
    assert any(x.get("codec_name")=="h264" and x.get("width")==1080 and x.get("height")==1920 for x in info["streams"])
    assert any(x.get("codec_name")=="aac" for x in info["streams"])
    assert 15<float(info["format"]["duration"])<180
    assert dest.stat().st_size<100_000_000
    subprocess.run(["ffmpeg","-v","error","-i",str(dest),"-f","null","-"],check=True)
    # A contact sheet for visual inspection and audit.
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(dest),"-vf","fps=1/8,scale=270:480,tile=4x2","-frames:v","1",str(dest.with_suffix(".jpg"))],check=True)
    print("HD_VALIDATED",slug,info["format"]["duration"],dest.stat().st_size,flush=True)
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def upload(uri,token,path):
    u=urlsplit(uri)
    assert u.scheme=="https" and u.netloc=="rupload.facebook.com" and re.fullmatch(r"/ig-api-upload/v[0-9]+\\.[0-9]+/[0-9]+",u.path) and not u.query and not u.fragment,"Unexpected upload destination"
    data=path.read_bytes()
    headers={"Authorization":"OAuth "+token,"offset":"0","file_size":str(len(data)),"Content-Type":"application/octet-stream"}
    try:
        with build_opener(NoRedirect()).open(Request(uri,data=data,headers=headers,method="POST"),timeout=180) as r:
            result=json.load(r)
    except HTTPError as e:raise RuntimeError("Instagram binary upload HTTP "+str(e.code)) from None
    except (URLError,ValueError,OSError):raise RuntimeError("Instagram upload response uncertain; reconcile before retry") from None
    if result.get("success") is not True:raise RuntimeError("Instagram did not confirm video bytes")
def publish_all():
    assert day()==DAY
    assert not H.exists(),"History already exists; reconcile before retry"
    result={"date":DAY,"additionalPosts":[],"errors":{}}
    def save():H.write_text(json.dumps(result,indent=2)+"\\n")
    save()
    try:
        uid=required("IG_USER_ID");tok=required("IG_ACCESS_TOKEN")
        assert uid=="17841450512860348"
        base=ROOT+uid
        me=request(base+"?fields=id,username,website",tok)
        assert me.get("id")==uid and str(me.get("username","")).lower()=="newestpicks","Unexpected Instagram account"
        prior=request(base+"/media?"+urlencode({"fields":"id,caption,media_product_type,timestamp,permalink","limit":50}),tok)
        assert isinstance(prior.get("data"),list),"History unavailable"
        assert not any(localday(x.get("timestamp"))==DAY for x in prior["data"]),"Posts today already present; reconcile"
        quota=request(base+"/content_publishing_limit?fields=quota_usage,config",tok)
        print("IG_QUOTA",json.dumps(quota.get("data",[])),flush=True)
        website=urlsplit(str(me.get("website") or ""))
        bio=website.hostname in ("newestpicks.com","www.newestpicks.com")
        for slug in SLUGS:
            row=ROWS[slug];p=Path("rendered")/("ig-hd-"+slug)/(slug+"-hd.mp4")
            assert p.is_file() and p.stat().st_size>100000
            u=BASE+row["page"]+"?"+urlencode({"utm_source":"instagram","utm_medium":"social","utm_campaign":"reels_20261213_"+slug})+"#product-picks"
            try:
                with urlopen(Request(u,headers={"User-Agent":"NewestPicks/1.0"}),timeout=25) as response:
                    html=response.read(1000000).decode("utf-8",errors="replace")
                    assert response.status==200 and 'id="product-picks"' in html and "tag=newestpicks20-20" in html,"Shopping cards not verified on destination"
            except Exception as e:
                result["errors"][slug]="Shopping destination not verified; skipped";save();continue
            caption=HOOKS[slug]+"\\n\\n"+("Shop the picks via our profile. " if bio else "Find the picks at NewestPicks.com. ")+ "Products and Amazon purchase buttons are at the top of this page: "+u+"\\n\\nIllustrative visuals; research-based, not a hands-on test. As an Amazon Associate, we earn from qualifying purchases. #NewestPicks #SmartShopping"
            rec={"network":"instagram","slug":slug,"status":"starting","destination":u}
            result["additionalPosts"].append(rec);save()
            c=request(base+"/media",tok,form={"media_type":"REELS","upload_type":"resumable","caption":caption,"share_to_feed":"true"})
            cid=assert_id(c);rec.update(container_id=cid,status="container_created");save()
            uri=c.get("uri") or "https://rupload.facebook.com/ig-api-upload/v27.0/"+cid
            upload(uri,tok,p);rec["status"]="uploaded";save()
            for _ in range(30):
                state=request(ROOT+cid+"?fields=status_code",tok).get("status_code")
                if state=="FINISHED":break
                if state in ("ERROR","EXPIRED","PUBLISHED"):raise RuntimeError("Reel container status "+state)
                time.sleep(5)
            else:raise RuntimeError("Reel processing not confirmed")
            pid=assert_id(request(base+"/media_publish",tok,form={"creation_id":cid}))
            rec.update(id=pid,status="returned_id_unverified");save()
            obj=request(ROOT+pid+"?fields=id,permalink,media_type,media_product_type",tok)
            assert obj.get("permalink") and obj.get("media_type")=="VIDEO" and obj.get("media_product_type")=="REELS","Reel readback not confirmed"
            rec.update(url=obj["permalink"],status="published",mediaType="REELS",resolution="1080x1920");save()
            print("CONFIRMED",json.dumps(rec),flush=True)
    except Exception as e:
        result["errors"]["instagram"]=str(e) if isinstance(e,RuntimeError) else type(e).__name__
        save();print("STOPPED",result["errors"]["instagram"],flush=True)
    print("FINAL_RESULT",json.dumps(result),flush=True)
if __name__=="__main__":
    assert day()==DAY
    if sys.argv[1]=="render":render(sys.argv[2])
    elif sys.argv[1]=="publish":publish_all()
