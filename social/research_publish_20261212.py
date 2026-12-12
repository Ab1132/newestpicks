"""Authorized one-time research media publication. No secret output, no automatic write retries."""
import os,sys,json,datetime as dt,urllib.request as ur,urllib.parse as up,urllib.error as ue
from pathlib import Path
from research_media_20261212 import ITEMS,OUT,TMP,DAY,BASE
from daily_publish_media import request,required,assert_id
from publish import publish
TZ=dt.timezone(dt.timedelta(hours=-3))
SHA=os.environ.get("ASSET_SHA","")
HISTORY=Path("social/history")/(DAY+".json")
if HISTORY.exists(): raise SystemExit("History exists; inspect before publication.")
if dt.datetime.now(TZ).date().isoformat()!=DAY: raise SystemExit("Date mismatch; no posts.")
result={"date":DAY,"additionalPosts":[],"errors":{}}
def save():
    HISTORY.parent.mkdir(exist_ok=True)
    HISTORY.write_text(json.dumps(result,indent=2)+"\n")
def info(network,slug,vid,url,**kw):
    row=dict(network=network,slug=slug,id=vid,url=url,**kw)
    result["additionalPosts"].append(row);save()
    print("CONFIRMED",json.dumps(row),flush=True)
def localday(s):
    try:return dt.datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(TZ).date().isoformat()
    except (ValueError,AttributeError):return ""
def link(it,net):
    return BASE+it["route"]+"?"+up.urlencode(dict(utm_source=net,utm_medium="social",utm_campaign="research_20261212_"+it["slug"]))
def landing(it):
    with ur.urlopen(ur.Request(BASE+it["route"],headers={"User-Agent":"NewestPicks/1.0"}),timeout=20) as r:
        if r.status!=200 or "NewestPicks" not in r.read(250000).decode(errors="replace"): raise RuntimeError("Article unavailable")
def copy(it,net):
    facts="\n".join(k+": "+v for k,v in it["facts"])
    return it["title"]+"\n\n"+facts+"\n\nResearch-based comparison, not hands-on testing. As an Amazon Associate, we earn from qualifying purchases.\nFull guide: "+link(it,net)
def meta(net):
    if net=="facebook":
        root="https://graph.facebook.com/v27.0/"; ident=required("FB_PAGE_ID"); tok=required("FB_PAGE_TOKEN"); fields="id,name"; edge="published_posts"; postfields="id,created_time"
        if ident!="1451697621368544": raise RuntimeError("Unexpected Facebook ID")
    elif net=="instagram":
        root="https://graph.facebook.com/v27.0/"; ident=required("IG_USER_ID"); tok=required("IG_ACCESS_TOKEN"); fields="id,username"; edge="media"; postfields="id,timestamp"
        if ident!="17841450512860348": raise RuntimeError("Unexpected Instagram ID")
    else:
        root="https://graph.threads.net/v1.0/"; tok=required("THREADS_ACCESS_TOKEN"); ident=os.environ.get("THREADS_USER_ID") or "me"; fields="id,username"; edge="threads"; postfields="id,timestamp"
    me=request(root+ident+"?fields="+fields,tok)
    if ident!="me" and str(me.get("id"))!=ident: raise RuntimeError("Account mismatch")
    if net=="threads":
        if me.get("username","").lower()!="newestpicks": raise RuntimeError("Threads account mismatch")
        ident=str(me["id"]);os.environ["THREADS_USER_ID"]=ident
    prior=request(root+ident+"/"+edge+"?"+up.urlencode(dict(fields=postfields,limit=50)),tok)
    if not isinstance(prior.get("data"),list) or prior.get("paging",{}).get("next"): raise RuntimeError("History incomplete; no writes")
    count=sum(localday(x.get("timestamp",x.get("created_time","")))==DAY for x in prior["data"])
    if count: raise RuntimeError("Existing posts today; reconcile before writes")
    for it in ITEMS:
        caption=copy(it,net)
        if net=="instagram": caption=caption.replace("Full guide: "+link(it,net),"Read the full guide via our profile. newestpicks.com"+it["route"])
        if net=="threads": # 500 character limit including destination
            caption=it["title"]+"\n"+it["facts"][0][1]+" "+it["facts"][2][1]+"\nResearch-based; affiliate site. "+link(it,net)
            if len(caption)+len(link(it,net))+1>500: caption=it["title"]+"\n"+it["facts"][2][1]+"\nResearch-based; affiliate site."
        p={"platform":net,"text":caption,"url":link(it,net)}
        if net=="threads": p["text"]=caption.replace(link(it,net),"").strip()
        if net=="facebook":p["text"]=caption.replace("Full guide: "+link(it,net),"").strip()
        image="https://raw.githubusercontent.com/Ab1132/newestpicks/"+SHA+"/social-assets/"+DAY+"-"+it["slug"]+".jpg"
        pid=publish(p,image,True)
        # Record returned ID before readback to preserve ambiguous states.
        pending=dict(network=net,slug=it["slug"],id=pid,status="returned_id_unverified")
        result["additionalPosts"].append(pending);save()
        if net=="facebook":
            obj=request(root+pid+"?fields=id,permalink_url,attachments",tok)
            url=obj.get("permalink_url"); media="IMAGE" if obj.get("attachments",{}).get("data") else None
        else:
            obj=request(root+pid+"?fields=id,permalink,media_type",tok)
            url=obj.get("permalink");media=obj.get("media_type")
        if not url or media!="IMAGE":raise RuntimeError("Provider returned ID but image/permalink not verified")
        result["additionalPosts"].remove(pending)
        info(net,it["slug"],pid,url,status="published",mediaType=media)
def youtube():
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    a=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})
    token=a["access_token"];root="https://www.googleapis.com/youtube/v3/"
    chs=request(root+"channels?part=id,contentDetails&mine=true",token)
    ch=next((i for i in chs.get("items",[]) if i.get("id")=="UCJVCc6oO3Pz_GEqMB2XctXg"),None)
    if not ch:raise RuntimeError("Unexpected YouTube channel")
    prior=request(root+"playlistItems?"+up.urlencode(dict(part="snippet",playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"],maxResults=50)),token)
    if not isinstance(prior.get("items"),list) or prior.get("nextPageToken"):raise RuntimeError("Incomplete YouTube history")
    if any(localday(i.get("snippet",{}).get("publishedAt",""))==DAY for i in prior["items"]):raise RuntimeError("Existing uploads today; reconcile before writes")
    for it in ITEMS:
        desc=copy(it,"youtube")+"\nIllustrations and synthetic narration. #Shorts #NewestPicks"
        md={"snippet":{"title":it["title"],"description":desc,"categoryId":"26","defaultLanguage":"en-US"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False}}
        boundary="NewestPicksResearch20261212"
        body=(f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(md).encode()+f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode()+(TMP/(it["slug"]+".mp4")).read_bytes()+f"\r\n--{boundary}--\r\n".encode())
        resp=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=body,content_type="multipart/related; boundary="+boundary,method="POST")
        vid=assert_id(resp,r"[A-Za-z0-9_-]{11}")
        pending=dict(network="youtube",slug=it["slug"],id=vid,status="returned_id_unverified")
        result["additionalPosts"].append(pending);save()
        st=request(root+"videos?"+up.urlencode(dict(part="snippet,status",id=vid)),token).get("items",[])
        if not st:raise RuntimeError("Video returned but status unavailable")
        status=st[0].get("status",{})
        if status.get("privacyStatus")!="public" or link(it,"youtube") not in st[0].get("snippet",{}).get("description",""):raise RuntimeError("Video privacy or description not verified")
        result["additionalPosts"].remove(pending)
        info("youtube",it["slug"],vid,"https://www.youtube.com/watch?v="+vid,status="public",processing=status.get("uploadStatus"),title=it["title"],page=it["route"])
if __name__=="__main__":
    import re
    if not re.fullmatch("[a-f0-9]{40}",SHA):raise SystemExit("Missing immutable asset SHA")
    for it in ITEMS:landing(it)
    for net in ("youtube","facebook","instagram","threads"):
        try:
            youtube() if net=="youtube" else meta(net)
        except Exception as e:
            # Official helper reports only sanitized HTTP errors; avoid logging credentials.
            msg=str(e) if isinstance(e,RuntimeError) else type(e).__name__
            result["errors"][net]=msg;save();print("BLOCKED",net,msg,flush=True)
    save()
