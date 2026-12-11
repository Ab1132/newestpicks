"""Prepare social content from current catalog; explicit opt-in for one live post."""
import argparse, datetime as dt, json, os, re, time
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

BASE = "https://www.newestpicks.com"
NETWORKS = ("facebook", "threads", "instagram", "youtube", "pinterest")
ACTIVE_NETWORKS = NETWORKS[:4]
LIVE = ("facebook", "threads", "instagram")
UTC = dt.timezone.utc

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def api(url, token=None, payload=None, form=False):
    headers = {"User-Agent":"NewestPicks-social/1.0","Accept":"application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
        data = (urlencode(payload) if form else json.dumps(payload)).encode()
    try:
        with build_opener(NoRedirect()).open(Request(url,data=data,headers=headers),timeout=45) as response:
            result = json.loads(response.read(20000000))
    except HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} at {urlsplit(url).hostname}; check provider before retrying.") from None
    except (URLError, ValueError, OSError):
        raise RuntimeError("Network/response failure; check provider before retrying.") from None
    if not isinstance(result,dict) or result.get("error") or result.get("errors"):
        raise RuntimeError("Provider reported an error.")
    return result

def stamp(v):
    try:
        x = dt.datetime.fromisoformat(str(v).replace("Z","+00:00"))
        return x.astimezone(UTC) if x.tzinfo else None
    except (ValueError,TypeError):
        return None

def eligible_pick(i):
    if not isinstance(i,dict) or i.get("enabled") is not True:
        return False
    if not re.fullmatch("[A-Z0-9]{10}",str(i.get("asin",""))):
        return False
    if not isinstance(i.get("t"),str) or not i["t"].strip():
        return False
    if i.get("cat") not in ("home","kitchen","electronics","tools","pets","fashion"):
        return False
    return True

def eligible(i,now):
    if not eligible_pick(i): return False
    p=i.get("promo")
    if not isinstance(p,dict): return False
    o,s,e=(stamp(p.get(k)) for k in ("observedAt","reportedStart","hideAfter"))
    return bool(type(p.get("percent")) is int and 0<p["percent"]<100 and o and e and o<=now<min(e,o+dt.timedelta(hours=24)) and (not s or s<=now))

def select(catalog,now,asin="",allow_picks=False):
    if catalog.get("fullCatalog") is not True or not isinstance(catalog.get("items"),list):
        raise RuntimeError("Unexpected catalog schema")
    return sorted((i for i in catalog["items"] if (eligible(i,now) or (allow_picks and eligible_pick(i))) and (not asin or i["asin"]==asin)),
                  key=lambda i:(eligible(i,now),bool(i.get("reportedPrice")),bool(i.get("historicalPrice")),i["asin"]),reverse=True)

def draft(i,network):
    title=" ".join(i["t"].split())[:105]
    url=BASE+"/?"+urlencode({"utm_source":network,"utm_medium":"social","utm_campaign":"daily_picks"})+"#/deal/"+i["asin"]
    text=f"Shopping find: {title}\nExplore the product details and check the current price on Amazon via NewestPicks.\nAffiliate site: we may earn from qualifying purchases."
    return {"platform":network,"asin":i["asin"],"title":title,"text":text,"url":url,"expires":(i.get("promo") or {}).get("hideAfter")}

def env(name, numeric=False):
    val=os.environ.get(name,"").strip()
    if not val or (numeric and not re.fullmatch("[0-9]+",val)):
        raise RuntimeError("Missing or invalid configuration: "+name)
    return val

def returned_id(result):
    val=result.get("id")
    if not isinstance(val,str) or not re.fullmatch("[0-9_]+",val):
        raise RuntimeError("No valid provider ID; inspect provider before retry.")
    return val

def check_image(image, rights):
    u=urlsplit(image)
    valid=(u.scheme=="https" and not u.query and not u.fragment and (
        (u.netloc=="www.newestpicks.com" and re.fullmatch(r"/social-assets/[A-Za-z0-9_-]+\.jpg",u.path)) or
        (u.netloc=="raw.githubusercontent.com" and re.fullmatch(r"/Ab1132/newestpicks/[0-9a-f]{40}/social-assets/[A-Za-z0-9_-]+\.jpg",u.path))
    ))
    if not rights or not valid:
        raise RuntimeError("Visual post required: original rights-cleared public JPEG; do not fall back to text.")
    with build_opener(NoRedirect()).open(Request(image,headers={"User-Agent":"NewestPicks-social/1.0"}),timeout=20) as response:
        if response.status!=200 or response.read(3)!=b"\xff\xd8\xff":
            raise RuntimeError("Image unavailable or not JPEG; skip post.")

def wait_ready(root,container,token,field):
    for _ in range(12):
        state=api(root+container+"?fields="+field,token).get(field)
        if state=="FINISHED": return
        if state in ("ERROR","EXPIRED","PUBLISHED"): raise RuntimeError("Container not publishable: "+state)
        time.sleep(5)
    raise RuntimeError("Container not ready. No text fallback and no blind retry.")

def publish(p,image,rights):
    n=p["platform"]
    text=p["text"]
    link=p["url"]
    check_image(image,rights)
    if n=="facebook":
        base="https://graph.facebook.com/v27.0/"+env("FB_PAGE_ID",True)
        t=env("FB_PAGE_TOKEN")
        result=api(base+"/photos",t,{"url":image,"caption":text+"\n"+link,"published":"true"},True)
        if "post_id" in result: return returned_id({"id":result["post_id"]})
        return returned_id(result)
    if n=="threads":
        root="https://graph.threads.net/v1.0/"
        base=root+env("THREADS_USER_ID",True)
        t=env("THREADS_ACCESS_TOKEN")
        c=returned_id(api(base+"/threads",t,{"media_type":"IMAGE","image_url":image,"text":text+"\n"+link},True))
        wait_ready(root,c,t,"status")
        return returned_id(api(base+"/threads_publish",t,{"creation_id":c},True))
    if n=="instagram":
        root="https://graph.facebook.com/v27.0/"
        base=root+env("IG_USER_ID",True)
        t=env("IG_ACCESS_TOKEN")
        c=returned_id(api(base+"/media",t,{"image_url":image,"caption":text+"\nnewestpicks.com"},True))
        wait_ready(root,c,t,"status_code")
        return returned_id(api(base+"/media_publish",t,{"creation_id":c},True))
    raise RuntimeError("Manual platform")

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--platform",choices=NETWORKS+("all",),default="all")
    a.add_argument("--asin",default="")
    a.add_argument("--image",default="")
    a.add_argument("--rights",action="store_true")
    a.add_argument("--publish",action="store_true")
    a.add_argument("--catalog",type=Path)
    args=a.parse_args()
    if args.publish and (args.platform not in LIVE or not args.asin or args.catalog or os.getenv("SOCIAL_PUBLISH_ENABLED")!="true"):
        raise RuntimeError("Live publishing disabled or missing explicit platform/ASIN.")
    cat=json.loads(args.catalog.read_text()) if args.catalog else api(BASE+"/catalogo.json")
    rows=select(cat,dt.datetime.now(UTC),args.asin,allow_picks=True)
    if not rows:
        if args.publish: raise RuntimeError("No eligible product.")
        print("No eligible offers; no posts.")
        return
    networks=ACTIVE_NETWORKS if args.platform=="all" else (args.platform,)
    posts=[draft(i,n) for i in rows[:1 if args.asin else 3] for n in networks]
    if args.publish:
        if not eligible_pick(rows[0]): raise RuntimeError("Product unavailable.")
        print("Provider ID:",publish(posts[0],args.image,args.rights))
    else:
        Path("social-preview.json").write_text(json.dumps(posts,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        print(f"{len(posts)} drafts prepared; no posts sent.")
if __name__=="__main__":
    main()
