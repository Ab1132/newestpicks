"""Publish five approved NewestPicks Reels through Meta's hosted-video URL flow.
The previous resumable upload returned HTTP 400; this uses Meta's documented video_url flow.
"""
import datetime as dt,json,os,re,sys,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,urlopen
from daily_publish_media import request,required,assert_id
DAY="2026-12-13"
TZ=dt.timezone(dt.timedelta(hours=-3))
ROOT="https://graph.facebook.com/v27.0/"
BASE="https://www.newestpicks.com"
H=Path("social/history/2026-12-13-instagram-hosted-reels.json")
OLD_H=Path("social/history/2026-12-13-instagram-reels.json")
SLUGS=["chopper-cleanup","office-setup","brush-heads","cookware-fit","usb-c-check"]
ROWS={r["slug"]:r for r in json.loads(Path("social/review_batch_20261212.json").read_text())}
HOOKS={
"chopper-cleanup":"A vegetable chopper can save prep time, but don't forget cleanup. Compare the tool with your real cooking routine.",
"office-setup":"Before replacing your whole desk setup, identify the bottleneck. Explore practical desk essentials.",
"brush-heads":"The toothbrush isn't the only cost. Check compatible replacement heads before you buy.",
"cookware-fit":"Don't buy a pan that won't work on your stove. Check cookware compatibility first.",
"usb-c-check":"Same connector, different capabilities. Match your USB-C cable to the charging or display job."
}
def today():
    assert dt.datetime.now(TZ).date().isoformat()==DAY,"Date mismatch"
def save(x):H.parent.mkdir(parents=True,exist_ok=True);H.write_text(json.dumps(x,indent=2)+"\n")
def landing(slug,network):
    u=BASE+ROWS[slug]["page"]+"?"+urlencode({"utm_source":network,"utm_medium":"social","utm_campaign":"reels_20261213_"+slug})+"#product-picks"
    with urlopen(Request(u,headers={"User-Agent":"NewestPicks/1.0"}),timeout=30) as r:
        html=r.read(2_000_000).decode("utf-8",errors="replace")
        assert r.status==200 and 'id="product-picks"' in html and 'class="ed-product"' in html and 'tag=newestpicks20-20' in html,"Destination lacks visible product cards or affiliate links"
    return u
def main():
    today()
    uid=required("IG_USER_ID");token=required("IG_ACCESS_TOKEN")
    assert uid=="17841450512860348"
    base=ROOT+uid
    me=request(base+"?fields=id,username,website",token)
    assert me.get("id")==uid and me.get("username","").lower()=="newestpicks","Unexpected Instagram identity"
    website=str(me.get("website") or "")
    print("IG_PROFILE_WEBSITE",website,flush=True)
    recent=request(base+"/media?"+urlencode({"fields":"id,caption,permalink,timestamp,media_product_type","limit":50}),token)
    assert isinstance(recent.get("data"),list),"Cannot reconcile Instagram history"
    quota=request(base+"/content_publishing_limit?fields=quota_usage,config",token)
    print("IG_QUOTA",json.dumps(quota.get("data",[])),flush=True)
    history={"date":DAY,"additionalPosts":[],"errors":{}}
    if OLD_H.exists():
        old=json.loads(OLD_H.read_text())
        oldid=next((p.get("container_id") for p in old.get("additionalPosts",[]) if p.get("container_id")),None)
        if oldid:
            state=request(ROOT+oldid+"?fields=status_code,status",token)
            print("RECONCILED_PREVIOUS_CONTAINER",json.dumps(state),flush=True)
            assert state.get("status_code") not in ("PUBLISHED",),"Prior failed attempt unexpectedly published; reconcile profile before proceeding"
    save(history)
    for slug in SLUGS:
        marker="reels_20261213_"+slug
        already=next((p for p in recent["data"] if marker in (p.get("caption") or "")),None)
        if already:
            rec={"network":"instagram","slug":slug,"id":already["id"],"url":already.get("permalink"),"status":"published","mediaType":"REELS"}
            history["additionalPosts"].append(rec);save(history);print("ALREADY_PUBLISHED",json.dumps(rec),flush=True);continue
        row=ROWS[slug]
        p=Path("social-assets/reels")/("2026-12-13-"+slug+".mp4")
        assert p.is_file() and 100_000<p.stat().st_size<100_000_000
        # Validate public raw GitHub media before asking Meta to fetch it.
        sha=required("ASSET_SHA")
        assert re.fullmatch("[0-9a-f]{40}",sha)
        video="https://raw.githubusercontent.com/Ab1132/newestpicks/"+sha+"/"+str(p)
        with urlopen(Request(video,headers={"User-Agent":"NewestPicks/1.0","Range":"bytes=0-31"}),timeout=30) as r:
            head=r.read(32)
            assert r.status in (200,206) and len(head)>=12 and head[4:8]==b"ftyp","Public MP4 URL failed validation"
        dest=landing(slug,"instagram")
        call_to_action="Shop the product picks at the top of the guide. " + ( "Tap the link in our bio. " if "newestpicks.com" in website else "Visit NewestPicks.com. ")
        caption=HOOKS[slug]+"\n\n"+call_to_action+dest+"\n\nIllustrative editorial visuals; this is research, not a hands-on product test. As an Amazon Associate, we earn from qualifying purchases. #NewestPicks #SmartShopping"
        rec={"network":"instagram","slug":slug,"destination":dest,"status":"creating_container"}
        history["additionalPosts"].append(rec);save(history)
        container=assert_id(request(base+"/media",token,form={"media_type":"REELS","video_url":video,"caption":caption,"share_to_feed":"true"}))
        rec.update(container_id=container,status="container_created");save(history)
        print("CONTAINER_CREATED",slug,container,flush=True)
        for _ in range(30):
            status=request(ROOT+container+"?fields=status_code,status",token)
            state=status.get("status_code")
            print("CONTAINER_STATUS",slug,state,flush=True)
            if state=="FINISHED":break
            if state in ("ERROR","EXPIRED","PUBLISHED"):raise RuntimeError("Container not publishable: "+str(state))
            time.sleep(10)
        else:raise RuntimeError("Container did not finish within 5 minutes; reconcile before retry")
        rec["status"]="ready_to_publish";save(history)
        pid=assert_id(request(base+"/media_publish",token,form={"creation_id":container}))
        rec.update(id=pid,status="returned_id_unverified");save(history)
        post=request(ROOT+pid+"?fields=id,permalink,media_type,media_product_type,timestamp",token)
        assert post.get("permalink") and post.get("media_type")=="VIDEO" and post.get("media_product_type")=="REELS","Published Reel readback failed"
        rec.update(url=post["permalink"],status="published",mediaType="REELS",resolution="1080x1920")
        save(history);print("CONFIRMED",json.dumps(rec),flush=True)
    print("FINAL_RESULT",json.dumps(history),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("STOPPED",str(e) if isinstance(e,RuntimeError) else type(e).__name__,flush=True)
        raise
