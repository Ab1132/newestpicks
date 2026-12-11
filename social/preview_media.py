"""Original typography-only assets. Does not upload or use merchant photos."""
import json, textwrap, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def font(size,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
def create(post, output, vertical=False):
    w,h=(1080,1920) if vertical else (1080,1080)
    im=Image.new("RGB",(w,h),"#084936")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((60,60,w-60,h-60),radius=45,fill="#eef7f0")
    d.text((110,110),"NewestPicks",font=font(52,True),fill="#084936")
    d.text((110,205),"SHOPPING FIND",font=font(30,True),fill="#087550")
    lines=textwrap.wrap(post["title"],width=23,break_long_words=True)
    f=font(56,True)
    while any(d.textlength(l,font=f)>w-220 for l in lines):
        f=font(f.size-2,True)
    top=300 if not vertical else 470
    for line in lines:
        d.text((110,top),line,font=f,fill="#102b21")
        top+=f.size+14
    y=h-290
    d.rounded_rectangle((110,y,w-110,y+95),radius=24,fill="#ffce43")
    d.text((w/2,y+48),"Explore on NewestPicks",font=font(37,True),fill="#102b21",anchor="mm")
    d.text((w/2,h-150),"newestpicks.com",font=font(34,True),fill="#084936",anchor="mm")
    d.text((w/2,h-100),"Affiliate site • qualifying purchases may earn commission",font=font(22),fill="#365146",anchor="mm")
    im.save(output,quality=90,optimize=True)
def main():
    posts=json.loads(Path("social-preview.json").read_text())
    out=Path("social-preview-assets")
    out.mkdir(exist_ok=True)
    for post in posts:
        a=post["asin"]
        if post["platform"]=="instagram":
            create(post,out/(a+".jpg"))
        elif post["platform"]=="youtube":
            cover=out/(a+"-vertical.jpg")
            create(post,cover,True)
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-loop","1","-i",str(cover),"-t","8","-vf","scale=720:1280,format=yuv420p","-r","24","-c:v","libx264","-preset","fast","-movflags","+faststart",str(out/(a+".mp4"))],check=True)
    print("Original image and silent vertical video previews generated; no uploads.")
if __name__=="__main__": main()
