import json,subprocess,urllib.request as ur
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
items=json.loads(Path('social/posts-20261216.json').read_text())
out=Path('social-assets');out.mkdir(exist_ok=True)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def f(n,b=True):return ImageFont.truetype(bold if b else font,n)
def wrap(d,txt,ft,width):
 lines=[];line=''
 for w in txt.split():
  test=(line+' '+w).strip()
  if line and d.textlength(test,font=ft)>width:lines.append(line);line=w
  else:line=test
 if line:lines.append(line)
 return lines
def put(d,text,x,y,size,width,color,b=True,gap=9):
 ft=f(size,b);lines=wrap(d,text,ft,width)
 for line in lines:
  d.text((x,y),line,font=ft,fill=color);y+=size+gap
 return y
for i in items:
 with ur.urlopen(ur.Request(i['source'],headers={'User-Agent':'NewestPicks/1.0'}),timeout=45) as r: data=r.read(40*1024*1024)
 assert data[4:8]==b'ftyp'
 p=Path('/tmp/'+i['key']+'.mp4');p.write_bytes(data)
 frame='/tmp/'+i['key']+'.png'
 subprocess.run(['ffmpeg','-v','error','-y','-ss','1.2','-i',str(p),'-frames:v','1',frame],check=True)
 with Image.open(frame) as im: art=im.convert('RGB').crop((0,225,720,990))
 for tag,W,H in [('feed',1080,1350),('pin',1000,1500),('community',1080,1080)]:
  im=Image.new('RGB',(W,H),'#f8f6ef');d=ImageDraw.Draw(im);m=55;accent=i['color'];dark='#183642'
  d.rectangle((0,0,W,16),fill=accent)
  d.text((m,41),'NEWESTPICKS   /   HOW IT WORKS',font=f(26),fill=accent)
  y=put(d,i['hook'],m,102,54 if tag!='community' else 49,W-2*m,dark,gap=7)
  y=put(d,i['sub'],m,y+12,31,W-2*m,accent,False)
  top=y+28
  bottom=H-(260 if tag=='pin' else 220 if tag=='feed' else 160)
  pic=ImageOps.contain(art,(W-2*m,bottom-top-6),Image.Resampling.LANCZOS)
  d.rounded_rectangle((m,top,W-m,bottom),radius=24,fill='#dcece8')
  im.paste(pic,((W-pic.width)//2,top+(bottom-top-pic.height)//2))
  d=ImageDraw.Draw(im)
  y=put(d,i['name'],m,bottom+23,34,W-2*m,dark)
  if tag!='community':put(d,i['tip'],m,y+9,26,W-2*m,dark,False,gap=4)
  d.rectangle((0,H-79,W,H),fill=accent)
  d.text((m,H-57),'Explore the product  •  NewestPicks.com',font=f(26),fill='white')
  dest=out/('2026-12-16-'+i['key']+'-'+tag+'.jpg');im.save(dest,quality=94,optimize=True)
  assert dest.stat().st_size>30000
  print('ART',dest,im.size,flush=True)
