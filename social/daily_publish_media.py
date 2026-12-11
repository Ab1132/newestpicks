"""One-time authorized live media check. Never retry ambiguous writes."""
import datetime as dt, json, os, pathlib, re, sys, time
import urllib.request as ur
import urllib.parse as up
import urllib.error as ue

BASE="https://www.newestpicks.com"
ROUTE="/blog/kitchen-deals-buying-guide/"
DATE="2026-12-11"
OUT=pathlib.Path("daily-media")
IG_CAPTION="Before buying a kitchen gadget, check these three things: counter or storage space, cleaning instructions, and total cost (including replacement parts). Compare the exact model and return terms before checkout. More independent buying guides at newestpicks.com. As an Amazon Associate we earn from qualifying purchases. #KitchenShopping #SmartShopping #NewestPicks"
YT_TITLE="3 Checks Before Buying a Kitchen Gadget | NewestPicks"
YT_DESC="Measure your space, check cleaning instructions and compare total costs before buying a kitchen gadget. Original shopping tips from NewestPicks.\nMore buying guides: "+BASE+ROUTE+"?utm_source=youtube&utm_medium=social&utm_campaign=kitchen_checklist\nAs an Amazon Associate we earn from qualifying purchases.\n#Shorts #KitchenShopping"
def request(url,token=None,form=None,body=None,content_type=None,method=None):
    headers={"Accept":"application/json","User-Agent":"NewestPicks-social/1.0"}
    if token: headers["Authorization"]="Bearer "+token
    if form is not None:
        body=up.urlencode(form).encode(); content_type="application/x-www-form-urlencoded"
    if content_type: headers["Content-Type"]=content_type
    try:
        with ur.urlopen(ur.Request(url,data=body,headers=headers,method=method),timeout=60) as r: return json.load(r)
    except ue.HTTPError as e:
        try:
            err=json.load(e).get("error",{})
            code=err.get("code") if isinstance(err,dict) else None
            sub=err.get("error_subcode") if isinstance(err,dict) else None
            reason=err.get("errors",[{}])[0].get("reason") if isinstance(err,dict) and err.get("errors") else None
        except Exception: code=sub=reason=None
        raise RuntimeError(f"HTTP {e.code}; code={code}; subcode={sub}; reason={reason}") from None
    except (ue.URLError,ValueError,OSError):
        raise RuntimeError("Network or response error; do not retry until checking provider.") from None
def required(name):
    v=os.environ.get(name,"").strip()
    if not v: raise RuntimeError("Missing "+name)
    return v
def assert_id(response,pattern=r"[0-9_]+"):
    v=response.get("id")
    if not isinstance(v,str) or not re.fullmatch(pattern,v): raise RuntimeError("No valid provider ID; inspect provider before retrying")
    return v
def check_landing():
    with ur.urlopen(ur.Request(BASE+ROUTE,headers={"User-Agent":"Mozilla/5.0"}),timeout=20) as r:
        assert r.status==200 and "NewestPicks" in r.read().decode()
def instagram():
    uid=required("IG_USER_ID"); token=required("IG_ACCESS_TOKEN")
    assert uid=="17841450512860348"
    root="https://graph.facebook.com/v27.0/"
    base=root+uid
    identity=request(base+"?fields=id,username,website",token)
    assert identity.get("id")==uid
    recent=request(base+"/media?fields=id,caption,permalink,timestamp&limit=25",token)
    if "data" not in recent: raise RuntimeError("Cannot verify recent Instagram posts")
    for post in recent["data"]:
        if (post.get("caption") or "").startswith(IG_CAPTION[:100]):
            print("IG existing matching post:",post.get("id"),post.get("permalink")); return
        stamp=post.get("timestamp","")
        try:
            day=dt.datetime.fromisoformat(stamp.replace("Z","+00:00")).astimezone(dt.timezone(dt.timedelta(hours=-3))).date().isoformat()
        except ValueError: day=""
        if day==DATE: print("IG daily cap reached; no duplicate"); return
    quota=request(base+"/content_publishing_limit?fields=quota_usage,config",token)
    print("IG account and read access verified; quota:",json.dumps(quota.get("data",[])),flush=True)
    image=required("IG_IMAGE_URL")
    u=up.urlsplit(image)
    if u.scheme!="https" or u.netloc!="raw.githubusercontent.com" or not re.fullmatch(r"/Ab1132/newestpicks/[0-9a-f]{40}/social-assets/2026-12-11-kitchen-checklist.jpg",u.path): raise RuntimeError("Unexpected asset URL")
    with ur.urlopen(ur.Request(image,headers={"User-Agent":"NewestPicks-social/1.0"}),timeout=20) as r:
        if r.status!=200 or r.read(3)!=b"\xff\xd8\xff": raise RuntimeError("Public JPEG not available")
    caption=IG_CAPTION
    if "newestpicks.com" in str(identity.get("website","")): caption+=" Visit the link in our bio."
    container=assert_id(request(base+"/media",token,form={"image_url":image,"caption":caption}))
    print("IG container:",container,flush=True)
    for _ in range(10):
        status=request(root+container+"?fields=status_code",token).get("status_code")
        print("IG container status:",status,flush=True)
        if status=="FINISHED": break
        if status in ("ERROR","EXPIRED","PUBLISHED"): raise RuntimeError("Instagram container not publishable")
        time.sleep(5)
    else: raise RuntimeError("Instagram container not ready; no retry")
    pid=assert_id(request(base+"/media_publish",token,form={"creation_id":container}))
    print("IG PUBLISHED:",pid,flush=True)
    try:
        post=request(root+pid+"?fields=id,permalink,media_type",token)
        print("IG PERMALINK:",post.get("permalink"),flush=True)
    except RuntimeError as ex: print("IG permalink lookup failed:",ex,flush=True)
def youtube():
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    a=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})
    token=a["access_token"]
    if "https://www.googleapis.com/auth/youtube.upload" not in str(a.get("scope",c.get("scopes",""))): raise RuntimeError("YouTube upload scope missing")
    root="https://www.googleapis.com/youtube/v3/"
    channels=request(root+"channels?part=id,contentDetails&mine=true",token)
    expected="UCJVCc6oO3Pz_GEqMB2XctXg"
    ch=next((i for i in channels.get("items",[]) if i.get("id")==expected),None)
    if not ch: raise RuntimeError("YouTube expected channel not confirmed")
    playlist=ch["contentDetails"]["relatedPlaylists"]["uploads"]
    recent=request(root+"playlistItems?"+up.urlencode({"part":"snippet","playlistId":playlist,"maxResults":25}),token)
    if "items" not in recent: raise RuntimeError("Cannot verify prior YouTube uploads")
    for item in recent["items"]:
        s=item.get("snippet",{})
        if s.get("title")==YT_TITLE:
            print("YT matching existing video:",s.get("resourceId",{}).get("videoId")); return
        try:
            day=dt.datetime.fromisoformat(s.get("publishedAt","").replace("Z","+00:00")).astimezone(dt.timezone(dt.timedelta(hours=-3))).date().isoformat()
        except ValueError: day=""
        if day==DATE: print("YT daily cap reached; no duplicate"); return
    print("YT expected channel, upload scope and duplicate check verified",flush=True)
    metadata={"snippet":{"title":YT_TITLE,"description":YT_DESC,"categoryId":"26","defaultLanguage":"en-US"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False}}
    path=OUT/"kitchen-shopping-checklist.mp4"
    boundary="NewestPicksUploadBoundary20261211"
    parts=(f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(metadata).encode()+f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode()+path.read_bytes()+f"\r\n--{boundary}--\r\n".encode())
    response=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=parts,content_type="multipart/related; boundary="+boundary,method="POST")
    vid=assert_id(response,r"[A-Za-z0-9_-]{11}")
    print("YT UPLOAD CONFIRMED:",vid,"privacy:",response.get("status",{}).get("privacyStatus"),"upload:",response.get("status",{}).get("uploadStatus"),flush=True)
    try:
        r=request(root+"videos?"+up.urlencode({"part":"status","id":vid}),token)
        v=r.get("items",[])
        if v: print("YT VERIFIED STATUS:",json.dumps(v[0].get("status",{})),flush=True)
    except RuntimeError as ex: print("YT follow-up lookup failed:",ex,flush=True)
def main():
    check_landing()
    try:
        {"instagram":instagram,"youtube":youtube}[sys.argv[1]]()
    except RuntimeError as exc:
        print("BLOCKED:",exc,flush=True); raise SystemExit(1)
if __name__=="__main__": main()
