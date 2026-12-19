import json,datetime as dt,subprocess,hashlib,os,time,urllib.request as ur,urllib.parse as up,re,base64,concurrent.futures as cf
from pathlib import Path
from daily_publish_media import request,required,assert_id
from publish import NoRedirect
ITEMS=[{"key":"coin","title":"How Can a Metal Detector Hear a Buried Coin? #Shorts","desc":"A coin under dry sand can answer a changing magnetic field. Watch what happens to the signal when the very same coin moves closer. Would you dig for it?","product":"GoGonova metal detector","asin":"B0CXPXZKB7","file":"NPShort_Hidden_Coin_EN.mp4","blob":"07f67d11a08d28e223fa218c5c056b635fa32eee","digest":"d82071bf9b4f277db27b069df27a69eae7ebb735de4494eac9c65b40f271c001"},{"key":"screen","title":"Why Do Sunglasses Turn Your Screen Black? #Shorts","desc":"Rotate a polarized lens over an LCD and the image can disappear. Now hold the lens still and rotate the screen. What happens on yours?","product":"Polarized sunglasses","asin":"B0FWJFFRJH","file":"NPShort_Black_Screen_EN.mp4","blob":"08b68372864735293e71158acad364ee98b93617","digest":"56bbe9966790552ef3657958440857a7e45fe82b51580744c77c2e889e528642"},{"key":"bridge","title":"How Does a 3D Printer Print in Thin Air? #Shorts","desc":"Watch the first strand cross an empty gap. The nozzle anchors the plastic on one side, and cooling helps it hold its shape. How far would you try to bridge?","product":"ELEGOO 3D printer filament","asin":"B0C14M5HR9","file":"NPShort_Printing_Air_EN.mp4","blob":"28c23c84655f98b9d5fdd10eebc0aa12dd6d0af5","digest":"f764029e0b97f07a85ed5f0e1dde2af7b5c52da58e191fc958d2b7fe3bef3342"},{"key":"piston","title":"The Piston Stops. Why Does the Wheel Keep Turning? #Shorts","desc":"Freeze the piston right at the top and follow the yellow pin. One cylinder gets a power stroke every two turns in this four-stroke engine. So what carries it through the rest?","product":"V8 engine model","asin":"B07QCQNKG7","file":"NPShort_Frozen_Piston_EN.mp4","blob":"9646e32679265e44c2a8cb65446da4e22210af7d","digest":"b31da6b83a7e1f2dd21650cf2d4043de4941fedd1c190f60a6a945fadf699b03"}]
DIR='review-videos/science-20261219/'
src='https://raw.githubusercontent.com/Ab1132/newestpicks/0cd5fde1a4c2e8ce9db5f44c256df1b116a3b1b6/'+DIR
covers='https://raw.githubusercontent.com/Ab1132/newestpicks/'+os.environ['GITHUB_SHA']+'/'+DIR
H=Path('social/history/2026-12-19-lab-social.json')
assert not H.exists()
ledger={'date':'2026-12-19','items':{x['key']:{'title':x['title'],'asin':x['asin']} for x in ITEMS},'errors':[]}
def err(e):return str(e)[:155] if isinstance(e,RuntimeError) else type(e).__name__
def log(*args):print(*args,flush=True)
def link(x,net):
 return 'https://www.newestpicks.com/product/'+x['asin'].lower()+'/?utm_source='+net+'&utm_medium=social&utm_campaign=np_science_20261219'
def caption(x):
 return x['desc']+'\n\n'+x['product']+'. Illustrative animation with AI narration. As an Amazon Associate I earn from qualifying purchases.'
def validate(x):
 b=(Path(DIR)/x['file']).read_bytes()
 assert hashlib.sha256(b).hexdigest()==x['digest']
 return b
def threads():
 root='https://graph.threads.net/v1.0/';tok=required('THREADS_ACCESS_TOKEN');me=request(root+'me?fields=id,username',tok)
 assert me['username'].lower()=='newestpicks'
 uid=assert_id(me);recent=request(root+uid+'/threads?fields=id,text,permalink,media_type&limit=100',tok)['data']
 queue=[]
 for x in ITEMS:
  rec=ledger['items'][x['key']]['threads']={}
  old=next((v for v in recent if x['desc'][:50] in (v.get('text') or '') or x['asin'].lower() in (v.get('text') or '').lower()),None)
  if old:rec.update(status='existing',url=old.get('permalink'));continue
  try:
   validate(x)
   c=caption(x)+'\n'+link(x,'threads');assert len(c)<500
   cid=assert_id(request(root+uid+'/threads',tok,form={'media_type':'VIDEO','video_url':src+x['file'],'text':c}))
   rec.update(status='container',container=cid);queue.append((x,cid,rec))
  except Exception as e:rec.update(status='container_failed',error=err(e))
 for x,cid,rec in queue:
  try:
   for _ in range(24):
    st=request(root+cid+'?fields=status',tok)['status']
    if st=='FINISHED':break
    if st!='IN_PROGRESS':raise RuntimeError('container '+st)
    time.sleep(5)
   else:raise RuntimeError('processing timeout')
   rec.update(status='sending')
   pid=assert_id(request(root+uid+'/threads_publish',tok,form={'creation_id':cid}))
   rec.update(id=pid,status='accepted')
   time.sleep(2)
   info=request(root+pid+'?fields=id,media_type,permalink',tok)
   assert info['media_type']=='VIDEO' and info['permalink']
   rec.update(status='published',url=info['permalink'])
  except Exception as e:rec['error']=err(e)
  log('THREADS',x['key'],rec)
def pinterest():
 root='https://api.pinterest.com/v5/';tok=required('PINTEREST_ACCESS_TOKEN')
 def api(path,b=None):
  if not b:return request(root+path,tok)
  return request(root+path,tok,body=json.dumps(b).encode(),method='POST',content_type='application/json')
 profile=api('user_account')
 assert 'newestpicks' in re.sub('[^a-z0-9]','',profile.get('username','').lower())
 prev=api('pins/222365300350885876')
 board=prev['board_id']
 assert board.isnumeric()
 recent=api('boards/'+board+'/pins?page_size=60')['items']
 queue=[]
 for x in ITEMS:
  rec=ledger['items'][x['key']]['pinterest']={}
  title=x['title'].replace(' #Shorts','')
  if any(z.get('title')==title or x['asin'].lower() in (z.get('link') or '').lower() for z in recent):
   rec.update(status='existing');continue
  try:
   data=validate(x);m=api('media',{'media_type':'video'})
   host=up.urlsplit(m['upload_url']);assert host.scheme=='https' and (host.hostname.endswith('.amazonaws.com') or host.hostname.endswith('.pinterest.com'))
   B='np20261219file'
   body=b''
   for k,v in m['upload_parameters'].items():
    body+=f'--{B}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
   body+=f'--{B}\r\nContent-Disposition: form-data; name="file"; filename="{x["file"]}"\r\nContent-Type: video/mp4\r\n\r\n'.encode()+data+f'\r\n--{B}--\r\n'.encode()
   req=ur.Request(m['upload_url'],data=body,headers={'Content-Type':'multipart/form-data; boundary='+B},method='POST')
   with ur.build_opener(NoRedirect()).open(req,timeout=85) as resp:assert 200<=resp.status<300
   rec.update(status='processing',media=m['media_id']);queue.append((x,title,m['media_id'],rec))
  except Exception as e:rec.update(status='upload_failed',error=err(e))
 for x,title,mid,rec in queue:
  try:
   for _ in range(25):
    status=api('media/'+mid)['status'].lower()
    if status=='succeeded':break
    if status in ('failed','failure'):raise RuntimeError('video processing failed')
    time.sleep(4)
   else:raise RuntimeError('Pinterest video pending')
   rec.update(status='sending')
   pin=api('pins',{'board_id':board,'title':title,'link':link(x,'pinterest'),'description':caption(x),'media_source':{'source_type':'video_id','media_id':mid,'cover_image_url':covers+x['key']+'.jpg'}})
   pid=assert_id(pin);rec.update(status='accepted',id=pid,url='https://www.pinterest.com/pin/'+pid+'/')
   info=api('pins/'+pid)
   assert info['board_id']==board
   rec.update(status='published')
  except Exception as e:rec['error']=err(e)
  log('PIN',x['key'],rec)
with cf.ThreadPoolExecutor(2) as ex:
 tasks={ex.submit(fn):fn.__name__ for fn in [threads,pinterest]}
 for f in cf.as_completed(tasks):
  try:f.result()
  except Exception as e:ledger['errors'].append(tasks[f]+' '+err(e))
  H.write_text(json.dumps(ledger,indent=2)+'\n')
log('RESULT',json.dumps(ledger))
