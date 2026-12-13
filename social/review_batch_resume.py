"""One-time authorized batch uploader; never delete or repeat ambiguous writes."""
import json, time, urllib.parse as up, urllib.request as ur, datetime
from pathlib import Path
from daily_publish_media import request,required,assert_id
ROOT="https://www.googleapis.com/youtube/v3/"
CHANNEL="UCJVCc6oO3Pz_GEqMB2XctXg"
H=Path("social/history/2026-12-12-ten-review-batch-resume.json")
ORIGINAL=Path("social/history/2026-12-12-ten-review-batch.json")
BASE="https://www.newestpicks.com"
def save(result):
    H.parent.mkdir(exist_ok=True);H.write_text(json.dumps(result,indent=2)+"\n")
def fetch(token,ids):
    return {x["id"]:x for x in request(ROOT+"videos?"+up.urlencode(dict(part="snippet,status",id=",".join(ids))),token).get("items",[])}
def main():
    assert not H.exists(),"Batch history exists; inspect before retrying"
    rows=json.loads(Path("social/review_batch_20261212.json").read_text())
    assert len(rows)==10 and len({r["slug"] for r in rows})==10
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    token=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})["access_token"]
    chs=request(ROOT+"channels?part=id,contentDetails&mine=true",token)
    ch=next((v for v in chs.get("items",[]) if v["id"]==CHANNEL),None)
    assert ch,"Unexpected channel"
    # Reconcile recent uploads before any write.
    playlist=ch["contentDetails"]["relatedPlaylists"]["uploads"]
    prior=request(ROOT+"playlistItems?"+up.urlencode(dict(part="snippet",playlistId=playlist,maxResults=50)),token)
    known={v["snippet"]["title"] for v in prior.get("items",[])}
    original=json.loads(ORIGINAL.read_text())
    confirmed={r["slug"] for r in original["confirmed"] if r["status"]=="public"}
    rows=[r for r in rows if r["slug"] not in confirmed]
    assert len(rows)==8,"Unexpected remaining count"
    assert all(row["title"] not in known for row in rows),"Remaining title already exists; inspect manually"
    for row in rows:
        with ur.urlopen(ur.Request(BASE+row["page"],headers={"User-Agent":"NewestPicks/1.0"}),timeout=20) as response:
            assert response.status==200 and "NewestPicks" in response.read(250000).decode(errors="replace"),"Destination unavailable"
        assert Path("review-batch",row["slug"],row["slug"]+".mp4").stat().st_size>100000
    result={"requested":8,"confirmed":[],"errors":[]};save(result)
    for row in rows:
        slug=row["slug"]
        try:
            url=BASE+row["page"]
            desc="Full guide: "+url+"\n\n"+" ".join(p[1] for p in row["beats"][1:5])+"\n\nResearch-based buying guide, not a hands-on test. AI-generated illustrations depict generic objects and are not photographs of specific branded products. As an Amazon Associate, we earn from qualifying purchases."
            if row.get("source"):desc+="\nSource: "+row["source"]
            desc+="\n#NewestPicks #Shorts #Shopping"
            md={"snippet":{"title":row["title"],"description":desc,"categoryId":"26","defaultLanguage":"en-US"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
            boundary="NewestPicksReviewBatch"+slug
            body=(f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(md).encode()+f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode()+Path("review-batch",slug,slug+".mp4").read_bytes()+f"\r\n--{boundary}--\r\n".encode())
            response=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=body,content_type="multipart/related; boundary="+boundary,method="POST")
            vid=assert_id(response,r"[A-Za-z0-9_-]{11}")
            item=dict(id=vid,title=row["title"],page=row["page"],slug=slug,url="https://www.youtube.com/watch?v="+vid,status="returned_id")
            result["confirmed"].append(item);save(result)
            v=fetch(token,[vid]).get(vid,{})
            assert v.get("snippet",{}).get("channelId")==CHANNEL and v.get("status",{}).get("privacyStatus")=="public" and url in v.get("snippet",{}).get("description",""),"Upload status or description not verified"
            item.update(status="public",processing=v["status"].get("uploadStatus"));save(result)
            print("CONFIRMED",json.dumps(item),flush=True)
        except Exception as exc:
            reason=str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__
            result["errors"].append({"slug":slug,"error":reason,"note":"Stopped on failure to respect provider limits and avoid duplicates."});save(result)
            print("STOPPED",slug,reason,flush=True);break
    public=[x for x in result["confirmed"] if x["status"]=="public"]
    if public:
        for _ in range(8):
            vv=fetch(token,[x["id"] for x in public])
            for x in public:x["processing"]=vv.get(x["id"],{}).get("status",{}).get("uploadStatus")
            save(result)
            if all(x["processing"]=="processed" for x in public):break
            time.sleep(5)
    print("BATCH_RESULT",json.dumps(result),flush=True)
if __name__=="__main__":main()
