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

def publish(p,image,rights):
    n=p["platform"]
    text=p["text"]
    link=p["url"]
    if n=="facebook":
        base="https://graph.facebook.com/v27.0/"+env("FB_PAGE_ID",True)
        return returned_id(api(base+"/feed",env("FB_PAGE_TOKEN"),{"message":text,"link":link},True))
    if n=="threads":
        base="https://graph.threads.net/v1.0/"+env("THREADS_USER_ID",True)
        t=env("THREADS_ACCESS_TOKEN")
        c=returned_id(api(base+"/threads",t,{"media_type":"TEXT","text":text+"\n"+link},True))
        return returned_id(api(base+"/threads_publish",t,{"creation_id":c},True))
    u=urlsplit(image)
    if not rights or u.scheme!="https" or u.netloc!="www.newestpicks.com" or u.path!="/social-assets/"+p["asin"]+".jpg" or u.query or u.fragment:
        raise RuntimeError("Use original, rights-cleared JPEG at /social-assets/<ASIN>.jpg and confirm rights.")
    if n=="instagram":
        # This account uses Instagram API with Facebook Login and a Page access token.
        root="https://graph.facebook.com/v27.0/"
        base=root+env("IG_USER_ID",True)
        t=env("IG_ACCESS_TOKEN")
        c=returned_id(api(base+"/media",t,{"image_url":image,"caption":text+"\nVisit NewestPicks through the link in our bio."},True))
        for _ in range(10):
            status=api(root+c+"?fields=status_code",t).get("status_code")
            if status=="FINISHED":
                return returned_id(api(base+"/media_publish",t,{"creation_id":c},True))
            if status in ("ERROR","EXPIRED","PUBLISHED"):
                raise RuntimeError("Instagram container not publishable.")
            time.sleep(5)
        raise RuntimeError("Container not ready. Check provider before retrying.")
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
