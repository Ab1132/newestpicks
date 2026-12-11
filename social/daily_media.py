"""Generate original educational assets for NewestPicks; no third-party media."""
import pathlib, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

OUT=pathlib.Path("daily-media")
OUT.mkdir(exist_ok=True)
GREEN="#084936"
INK="#112C22"
PAPER="#F4F9F1"
GOLD="#FFCD4A"
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
def font(size,bold=False):
    return ImageFont.truetype(FONT+("-Bold" if bold else "")+".ttf",size)
def wrap(draw,text,f,width):
    lines=[]
    line=""
    for word in text.split():
        candidate=(line+" "+word).strip()
        if line and draw.textlength(candidate,font=f)>width:
            lines.append(line); line=word
        else: line=candidate
    if line: lines.append(line)
    return lines
def block(draw,text,x,y,width,size,color,bold=False,gap=10):
    f=font(size,bold)
    for line in wrap(draw,text,f,width):
        draw.text((x,y),line,font=f,fill=color)
        y+=size+gap
    return y
def card():
    im=Image.new("RGB",(1080,1080),GREEN); d=ImageDraw.Draw(im)
    d.rounded_rectangle((54,54,1026,1026),radius=44,fill=PAPER)
    d.text((105,100),"NewestPicks",font=font(48,True),fill=GREEN)
    d.text((107,178),"SMARTER KITCHEN SHOPPING",font=font(26,True),fill="#09744F")
    y=block(d,"3 checks before buying a kitchen gadget",105,233,870,62,INK,True)
    y+=25
    for num,txt in [("01","Measure your available counter or storage space."),("02","Check cleaning instructions and removable parts."),("03","Compare the total price and replacement costs.")]:
        d.rounded_rectangle((105,y,174,y+53),radius=13,fill=GOLD)
        d.text((139,y+26),num,font=font(25,True),fill=INK,anchor="mm")
        y2=block(d,txt,198,y,765,31,INK,False,6)
        y=max(y+53,y2)+22
    assert y<895,y
    d.text((540,915),"More shopping guides at newestpicks.com",font=font(31,True),fill=GREEN,anchor="mm")
    d.text((540,967),"Affiliate site • We may earn from qualifying purchases.",font=font(22),fill=INK,anchor="mm")
    im.save(OUT/"kitchen-checklist.jpg",quality=94,optimize=True)
def slide(n,title,body):
    im=Image.new("RGB",(720,1280),GREEN); d=ImageDraw.Draw(im)
    d.rounded_rectangle((44,76,676,1180),radius=36,fill=PAPER)
    d.text((80,120),"NewestPicks",font=font(38,True),fill=GREEN)
    d.text((82,189),"SMART SHOPPING GUIDE",font=font(21,True),fill="#09744F")
    d.rounded_rectangle((80,282,190,352),radius=20,fill=GOLD)
    d.text((135,316),str(n)+"/4",font=font(32,True),fill=INK,anchor="mm")
    y=block(d,title,80,408,560,57,INK,True,10)+34
    y=block(d,body,80,y,560,34,INK,False,13)
    assert y<1030,y
    d.text((360,1094),"newestpicks.com",font=font(30,True),fill=GREEN,anchor="mm")
    d.text((360,1142),"Affiliate site • qualifying purchases may earn commission",font=font(17),fill=INK,anchor="mm")
    for j in range(4):
        d.rounded_rectangle((90+j*138,1210,214+j*138,1223),radius=6,fill=GOLD if j<n else "#407C67")
    im.save(OUT/f"slide-{n}.png")
def video():
    slides=[
        ("Before you buy a kitchen gadget","Three small checks can help you avoid buying something you will not use."),
        ("1. Check the size","Measure your counter and storage space. Compare the measurements with the product dimensions."),
        ("2. Check the cleanup","Look for removable parts. Verify which parts are dishwasher-safe and which need hand washing."),
        ("3. Check the real cost","Compare the exact model and total checkout price. Check replacement parts and return terms.")
    ]
    for n,(t,b) in enumerate(slides,1): slide(n,t,b)
    exe=imageio_ffmpeg.get_ffmpeg_exe()
    for n in range(1,5):
        subprocess.run([exe,"-hide_banner","-loglevel","error","-y","-loop","1","-framerate","24","-i",str(OUT/f"slide-{n}.png"),"-t","6","-c:v","libx264","-pix_fmt","yuv420p","-preset","fast","-r","24",str(OUT/f"part-{n}.mp4")],check=True)
    (OUT/"concat.txt").write_text("".join(f"file 'part-{n}.mp4'\n" for n in range(1,5)))
    subprocess.run([exe,"-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(OUT/"concat.txt"),"-c","copy","-movflags","+faststart",str(OUT/"kitchen-shopping-checklist.mp4")],check=True)
    assert (OUT/"kitchen-shopping-checklist.mp4").stat().st_size>10000
if __name__=="__main__":
    card(); video()
    print("Original 1080x1080 card and 24-second 720x1280 educational video generated.")
