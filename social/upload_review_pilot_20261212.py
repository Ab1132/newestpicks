"""Publish one UNLISTED review pilot, never public or deleting originals."""
import json
from pathlib import Path
from urllib.parse import urlencode
from daily_publish_media import request,required,assert_id
P=Path("review-pilot")
def main():
    history=Path("social/history/2026-12-12-review-pilot.json")
    assert not history.exists(),"Pilot already exists; inspect before repeating"
    c=json.loads(required("YOUTUBE_TOKEN_JSON"))
    token=request("https://oauth2.googleapis.com/token",form={"client_id":c["client_id"],"client_secret":c["client_secret"],"refresh_token":c["refresh_token"],"grant_type":"refresh_token"})["access_token"]
    root="https://www.googleapis.com/youtube/v3/"
    channel="UCJVCc6oO3Pz_GEqMB2XctXg"
    ch=request(root+"channels?part=id&mine=true",token)
    assert any(v.get("id")==channel for v in ch.get("items",[])),"Unexpected channel"
    title="AirPods Pro 3 vs Beats Solo 4 | NewestPicks Review Preview"
    desc="A research-based comparison of noise control, battery claims, fit and wired connections. Original illustrations; no hands-on test claimed.\n\nFull guide: https://www.newestpicks.com/comparisons/airpods-pro-3-vs-beats-solo-4/?utm_source=youtube&utm_medium=social&utm_campaign=review_preview\n\nSources: https://www.apple.com/airpods-pro/specs/ and https://www.beatsbydre.com/support/headphones/solo4\nAs an Amazon Associate, we earn from qualifying purchases."
    md={"snippet":{"title":title,"description":desc,"categoryId":"26","defaultLanguage":"en-US"},"status":{"privacyStatus":"unlisted","selfDeclaredMadeForKids":False}}
    b="NewestPicksPilot20261212"
    body=(f"--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()+json.dumps(md).encode()+f"\r\n--{b}\r\nContent-Type: video/mp4\r\n\r\n".encode()+(P/"airpods-vs-beats-review.mp4").read_bytes()+f"\r\n--{b}--\r\n".encode())
    r=request("https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart",token,body=body,content_type="multipart/related; boundary="+b,method="POST")
    vid=assert_id(r,r"[A-Za-z0-9_-]{11}")
    row={"id":vid,"url":"https://www.youtube.com/watch?v="+vid,"status":"returned_id","title":title}
    history.write_text(json.dumps(row,indent=2)+"\n")
    v=request(root+"videos?"+urlencode(dict(part="snippet,status",id=vid)),token).get("items",[])
    assert v and v[0]["snippet"]["channelId"]==channel and v[0]["status"]["privacyStatus"]=="unlisted"
    row.update(status="unlisted",processing=v[0]["status"].get("uploadStatus"));history.write_text(json.dumps(row,indent=2)+"\n")
    print("PILOT_CONFIRMED",json.dumps(row),flush=True)
if __name__=="__main__":main()
