"""Cross-post same five NEW topics to Facebook and Threads; host Pinterest assets.
All actual publication IDs are recorded. YouTube is not touched and IG only reuses
a separately verified original public YouTube MP4.
"""
import datetime as dt, json, os, random, re, sys, time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen,Request
from PIL import Image,ImageDraw,ImageFont,ImageFilter
sys.path.insert(0,"social")
from publish import publish
from daily_publish_media import request, required
DAY="2026-12-14"
TZ=dt.timezone(dt.timedelta(hours=-3))
BASE="https://www.newestpicks.com"
H=Path("social/history")/(DAY+".json")
PLAN=Path("social/campaigns")/(DAY+"-planned.json")
C=json.loads(PLAN.read_text())["campaigns"]
NAMES={"air-fryer-capacity":("AIR FRYER","SIZE GUIDE","MEASURE THE BASKET", "kitchen"),
"cordless-drill-12v-18v":("12V OR 18V?","DRILL GUIDE","MATCH THE JOB","drill"),
"nvme-ssd-compatibility":("NVMe SSD","UPGRADE GUIDE","CHECK THE SLOT FIRST","ssd"),
"air-purifier-filter-cost":("AIR PURIFIER","BUYING GUIDE","FILTERS MATTER","purifier"),
"stand-mixer-bowl-capacity":("STAND MIXER","SIZE GUIDE","CHECK BOWL & SPACE","mixer")}
PALETTE=[((17,39,48),(235,155,106)),((26,37,52),(238,176,75)),((22,31,58),(101,198,211)),((26,46,43),(167,211,165)),((46,30,50),(234,170,167))]
def font(n,bold=True):
 p="/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf"
 return ImageFont.truetype(p,n)
def device(d,kind,x,y,S,light):
 # Original 2D product silhouettes: no third-party artwork or branded photos.
 o=(19,24,30); hi=(235,239,230);metal=(104,121,127)
 def rect(bb,rad,fill,outline=None,width=0): d.rounded_rectangle(bb,radius=rad,fill=fill,outline=outline,width=width)
 if kind=="kitchen":
  rect((x+90,y+40,x+S-90,y+S-100),90,(34,39,43),outline=metal,width=10)
  rect((x+125,y+92,x+S-125,y+S-295),35,(53,60,63))
  d.ellipse((x+S//2-35,y+122,x+S//2+35,y+192),fill=light)
  rect((x+105,y+S-280,x+S-105,y+S-95),34,(66,74,75),outline=(196,205,197),width=8)
  rect((x+S//2-40,y+S-145,x+S//2+145,y+S-105),16,(20,23,24))
  for j in range(8):
   xx=x+148+j*59
   d.polygon([(xx,y+S-233),(xx+16,y+S-277),(xx+42,y+S-266),(xx+34,y+S-214)],fill=(242,180+(j%3)*10,70))
 elif kind=="ssd":
  rect((x+20,y+S*.34,x+S-20,y+S*.65),26,(33,90,65),outline=(138,187,153),width=9)
  for j in range(4):
   rect((x+90+j*130,y+S*.40,x+195+j*130,y+S*.58),13,(22,32,41),outline=metal,width=3)
  for j in range(13):
   xx=x+60+j*42
   d.line((xx,y+S*.66,xx+8,y+S*.66),fill=light,width=8)
  d.ellipse((x+30,y+S*.46,x+55,y+S*.50),fill=(9,20,22))
 elif kind=="drill":
  d.polygon([(x+80,y+S*.28),(x+S*.67,y+S*.26),(x+S*.78,y+S*.36),(x+S*.68,y+S*.50),(x+S*.34,y+S*.50),(x+S*.29,y+S*.43),(x+80,y+S*.43)],fill=light)
  rect((x+S*.34,y+S*.45,x+S*.49,y+S*.85),28,(42,50,53))
  rect((x+S*.26,y+S*.80,x+S*.56,y+S*.91),17,(38,42,48))
  rect((x+S*.72,y+S*.29,x+S*.82,y+S*.47),17,(37,47,52))
  d.rectangle((x+S*.82,y+S*.34,x+S*.98,y+S*.40),fill=(165,173,177))
  for t in range(4):d.line((x+S*.82+t*17,y+S*.34,x+S*.82+t*17,y+S*.40),fill=(50,60,63),width=4)
  d.ellipse((x+S*.12,y+S*.32,x+S*.22,y+S*.42),fill=(38,45,51))
 elif kind=="purifier":
  rect((x+S*.28,y+S*.08,x+S*.76,y+S*.87),64,(228,232,223),outline=(138,158,151),width=9)
  d.ellipse((x+S*.39,y+S*.14,x+S*.65,y+S*.25),fill=(62,76,72))
  for j in range(13):
   yy=y+S*.55+j*15
   d.line((x+S*.37,yy,x+S*.67,yy),fill=(129,148,142),width=6)
  d.ellipse((x+S*.61,y+S*.31,x+S*.65,y+S*.35),fill=light)
 elif kind=="mixer":
  rect((x+S*.25,y+S*.75,x+S*.83,y+S*.86),24,(66,72,75))
  d.pieslice((x+S*.35,y+S*.43,x+S*.78,y+S*.82),0,180,fill=(191,199,195))
  rect((x+S*.21,y+S*.16,x+S*.38,y+S*.76),38,(123,133,126))
  rect((x+S*.2,y+S*.14,x+S*.82,y+S*.40),65,light)
  d.rectangle((x+S*.58,y+S*.39,x+S*.63,y+S*.60),fill=(164,173,167))
  d.ellipse((x+S*.26,y+S*.25,x+S*.34,y+S*.32),fill=(33,39,38))
def render(kind,topic,network):
 W=1000 if network=="pinterest" else 1080
 H=1500 if network=="pinterest" else 1350
 idx=list(NAMES).index(topic)
 bg,accent=PALETTE[idx]
 im=Image.new("RGB",(W,H));pix=im.load()
 for yy in range(H):
  t=yy/H
  for xx in range(W):
   v=int(17*t+14*xx/W)
   pix[xx,yy]=(min(255,bg[0]+v),min(255,bg[1]+v),min(255,bg[2]+v))
 d=ImageDraw.Draw(im)
 d.ellipse((-280,380,430,1090),outline=accent,width=11)
 d.ellipse((690,-190,1320,445),outline=tuple(min(255,c+50) for c in bg),width=14)
 first,second,tip,sketch=NAMES[topic]
 d.text((68,80),"NewestPicks",font=font(47),fill=(244,240,231))
 d.line((70,160,W-70,160),fill=accent,width=5)
 d.text((68,208),first,font=font(87),fill=(255,249,232),stroke_width=1)
 d.text((68,315),second,font=font(74),fill=accent)
 size=min(660,W-120)
 # large central original illustrative product, rather than a square text-only card
 device(d,kind,180,450,650,accent)
 d.line((82,H-340,W-82,H-340),fill=accent,width=6)
 d.text((75,H-290),tip,font=font(52),fill=(252,245,229))
 d.text((78,H-177),"Read the NewestPicks buying guide",font=font(31,False),fill=(220,230,225))
 d.text((78,H-120),"Original illustration · Research-based guide",font=font(21,False),fill=(175,190,188))
 p=Path("social-assets")/f"{DAY}-{network}-{topic}.jpg";p.parent.mkdir(exist_ok=True)
 im.save(p,quality=93,optimize=True)
 with Image.open(p) as check:assert check.size==(W,H)
def art():
 for c in C:
  for net in ("meta","pinterest"):render(NAMES[c["slug"]][3],c["slug"],net)
def localday(t):
 try:return dt.datetime.fromisoformat(str(t).replace("Z","+00:00")).astimezone(TZ).date().isoformat()
 except Exception:return ""
def verify(net):
 if net=="facebook":
  root="https://graph.facebook.com/v27.0/"
  uid=required("FB_PAGE_ID");token=required("FB_PAGE_TOKEN")
  assert uid=="1451697621368544","Unexpected FB Page"
  profile=request(root+uid+"?fields=id,name",token)
  assert profile.get("id")==uid
  edge="published_posts";fields="id,created_time"
 else:
  root="https://graph.threads.net/v1.0/"
  uid=os.environ.get("THREADS_USER_ID") or "me"
  token=required("THREADS_ACCESS_TOKEN")
  profile=request(root+uid+"?fields=id,username",token)
  assert profile.get("username","").lower()=="newestpicks","Unexpected Threads account"
  uid=str(profile["id"]);os.environ["THREADS_USER_ID"]=uid
  edge="threads";fields="id,timestamp"
 recent=request(root+uid+"/"+edge+"?"+urlencode(dict(fields=fields,limit=80)),token)
 assert isinstance(recent.get("data"),list)
 prior=[p for p in recent["data"] if localday(p.get("created_time") or p.get("timestamp"))==DAY]
 assert not prior,"There are already posts on this account today. Reconcile manually to avoid duplicate/cap overflow."
 return root,token
def main():
 assert dt.datetime.now(TZ).date().isoformat()==DAY
 assert not H.exists(),"History exists; stop without retry"
 sha=required("ASSET_SHA");assert re.fullmatch("[0-9a-f]{40}",sha)
 out={"date":DAY,"campaignPlan":"social/campaigns/"+DAY+"-planned.json","posts":[],"errors":{}}
 def save():H.write_text(json.dumps(out,indent=2)+"\n")
 save()
 # Verify all destinations before writing to either social channel
 for c in C:
  with urlopen(Request(c["landing_url"],headers={"User-Agent":"NewestPicks/1.0"}),timeout=22) as response:
   assert response.status==200,"Invalid landing URL: "+c["landing_url"]
 texts=[
  "Measure the basket, not just the quart label. Check usable cooking area and countertop fit before choosing an air fryer.",
  "12V vs 18V? Pick a drill for the job, grip, weight and compatible battery platform—not a bigger number alone.",
  "Before buying an NVMe SSD, match your M.2 slot, connection standard and physical drive length.",
  "Don't overlook replacement filters: check availability, room suitability and maintenance before choosing an air purifier.",
  "A stand mixer should fit your kitchen. Compare bowl capacity, cabinet clearance and attachments before choosing."
 ]
 for net in ("facebook","threads"):
  try:
   root,tok=verify(net)
   for c,msg in zip(C,texts):
    url=c["landing_url"]+"?"+urlencode(dict(utm_source=net,utm_medium="social",utm_campaign="crosspost_20261214_"+c["slug"]))
    asset=f"https://raw.githubusercontent.com/Ab1132/newestpicks/{sha}/social-assets/{DAY}-meta-{c['slug']}.jpg"
    caption=msg+"\n\nGuide and product picks: "+url+"\n\nOriginal illustration. Research-based buyer information; as an Amazon Associate, we earn from qualifying purchases."
    item={"campaign_id":c["campaign_id"],"network":net,"status":"sending"}
    out["posts"].append(item);save()
    pid=publish({"platform":net,"text":caption,"url":url},asset,True)
    item.update(status="returned_id_not_yet_verified",id=pid);save()
    fields="id,permalink_url,attachments" if net=="facebook" else "id,permalink,media_type"
    info=request(root+pid+"?fields="+fields,tok)
    permalink=info.get("permalink_url") if net=="facebook" else info.get("permalink")
    visual=bool(info.get("attachments",{}).get("data")) if net=="facebook" else info.get("media_type")=="IMAGE"
    assert permalink and visual,"Publishing readback did not confirm image/permalink"
    item.update(status="published",url=permalink,mediaType="IMAGE");save()
    print("CONFIRMED",json.dumps(item),flush=True)
  except Exception as e:
   out["errors"][net]=str(e)[:200] if isinstance(e,(ValueError,RuntimeError,AssertionError)) else type(e).__name__
   save()
 out["errors"]["instagram"]="Awaiting original public YouTube MP4 for these new campaigns; do not substitute old Reels."
 out["errors"]["pinterest"]="Art hosted; Pinterest account publishing handled via connected Pinterest app, not Meta pipeline."
 save()
if __name__=="__main__":
 if len(sys.argv)>1 and sys.argv[1]=="art":art()
 elif len(sys.argv)>1 and sys.argv[1]=="publish":main()
 else:raise SystemExit("art|publish")
