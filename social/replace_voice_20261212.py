"""Replace only the five videos explicitly selected for narration revision."""
import json, os, time, urllib.request as ur, urllib.parse as up, urllib.error as ue
from pathlib import Path
from daily_publish_media import request, required, assert_id
from research_media_20261212 import ITEMS, BASE
OLD={"airpods-beats":"zJbGX5kSZ48","owala-hydrojug":"JGDMYUvo-lo","keurig-express":"XUDDGxGJkRM","beats-solo":"8Djw4B_Rjnw","owala-freesip":"KKcyjdmQvxY"}
H=Path("social/history/2026-12-12-voice-replacement.json")
ROOT="https://www.googleapis.com/youtube/v3/"
CHANNEL="UCJVCc6oO3Pz_GEqMB2XctXg"
def save(rows):
    H.write_text(json.dumps(rows,indent=2)+"\n")
def fetch(token,ids):
    return {v["id"]:v for v in request(ROOT+"videos?"+up.urlencode(dict(part="snippet,status",id=",".join(ids))),token).get("items",[])}
def auth():
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    a=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})
    token=a["access_token"]
    channels=request(ROOT+"channels?part=id,contentDetails&mine=true",token).get("items",[])
    assert any(x.get("id")==CHANNEL for x in channels),"Wrong channel"
    return token
def upload():
    assert not H.exists(),"Replacement history exists; inspect before retrying"
    token=auth()
    old=fetch(token,list(OLD.values()))
    assert len(old)==5 and all(v["snippet"]["channelId"]==CHANNEL for v in old.values()),"Old video ownership mismatch"
    rows=[]
    for it in ITEMS:
        slug=it["slug"]; oid=OLD[slug]; original=old[oid]
        assert original["snippet"]["title"]==it["title"],"Old video title mismatch"
        desc=original["snippet"]["description"]
        assert BASE+it["route"] in desc,"Wrong article destination"
        desc=desc.replace("Illustrations and synthetic narration.","Original illustrations and neural AI narration.")
        md={"snippet":{"title":it["title"],"description":desc,"categoryId":"26","defaultLanguage":"en-US"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False}}
        boundary="NewestPicksNeuralVoiceRevision"
        body=(f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(md).encode()+f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode()+Path("daily-media-20261212",slug+".mp4").read_bytes()+f"\r\n--{boundary}--\r\n".encode())
        resp=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=body,content_type="multipart/related; boundary="+boundary,method="POST")
        vid=assert_id(resp,r"[A-Za-z0-9_-]{11}")
        row=dict(slug=slug,old_id=oid,id=vid,title=it["title"],page=it["route"],url="https://www.youtube.com/watch?v="+vid,voice="Kokoro af_heart",status="returned_id")
        rows.append(row);save(rows)
        v=fetch(token,[vid]).get(vid,{})
        assert v.get("snippet",{}).get("channelId")==CHANNEL and v.get("status",{}).get("privacyStatus")=="public","New video public status unverified"
        row["status"]="public";row["processing"]=v["status"].get("uploadStatus");save(rows)
        print("REPLACEMENT",json.dumps(row),flush=True)
    # Keep old videos until new embeds can be updated and processing verified.
    for _ in range(12):
        vv=fetch(token,[r["id"] for r in rows])
        for r in rows:r["processing"]=vv.get(r["id"],{}).get("status",{}).get("uploadStatus")
        save(rows)
        if all(r["processing"]=="processed" for r in rows):break
        time.sleep(5)
    print("RENDER_AND_UPLOAD_RESULT",json.dumps(rows),flush=True)
if __name__=="__main__":upload()
