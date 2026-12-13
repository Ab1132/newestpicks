"""Publish one UNLISTED review pilot, never public or deleting originals."""
import json
from pathlib import Path
from urllib.parse import urlencode
from daily_publish_media import request,required,assert_id
P=Path("coffee-pilot-v2")
def main():
    history=Path("social/history/2026-12-12-coffee-pilot-v2.json")
    assert not history.exists(),"Pilot already exists; inspect before repeating"
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    token=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})["access_token"]
    root="https://www.googleapis.com/youtube/v3/"
    channel="UCJVCc6oO3Pz_GEqMB2XctXg"
    ch=request(root+"channels?part=id&mine=true",token)
    assert any(v.get("id")==channel for v in ch.get("items",[])),"Unexpected channel"
    title="Your Cheap Coffee Maker Might Cost You MORE | Keurig K-Express Review | Caption Preview"
    desc="Full review: https://www.newestpicks.com/reviews/keurig-k-express-review/\n\nIs single-serve convenience worth the recurring cost? Compare Keurig K-Express features, pod expenses and drip brewing. The 25-cent example is hypothetical, not a verified price. AI-generated illustrative visuals show generic coffee makers, not exact product photography. Based on published specifications, not hands-on testing.\n\nManufacturer: https://www.keurig.com/kexpress\nAs an Amazon Associate, we earn from qualifying purchases.\n#Shorts #Coffee #NewestPicks"
    md={"snippet":{"title":title,"description":desc,"categoryId":"26","defaultLanguage":"en-US"},"status":{"privacyStatus":"unlisted","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
    b="NewestPicksCoffeePilotV2"
    body=(f"--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(md).encode()+f"\r\n--{b}\r\nContent-Type: video/mp4\r\n\r\n".encode()+(P/"keurig-review-pilot.mp4").read_bytes()+f"\r\n--{b}--\r\n".encode())
    r=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=body,content_type="multipart/related; boundary="+b,method="POST")
    vid=assert_id(r,r"[A-Za-z0-9_-]{11}")
    row={"id":vid,"url":"https://www.youtube.com/watch?v="+vid,"status":"returned_id","title":title}
    history.write_text(json.dumps(row,indent=2)+"\n")
    v=request(root+"videos?"+urlencode(dict(part="snippet,status",id=vid)),token).get("items",[])
    assert v and v[0]["snippet"]["channelId"]==channel and v[0]["status"]["privacyStatus"]=="unlisted"
    row.update(status="unlisted",processing=v[0]["status"].get("uploadStatus"));history.write_text(json.dumps(row,indent=2)+"\n")
    print("PILOT_CONFIRMED",json.dumps(row),flush=True)
if __name__=="__main__":main()
