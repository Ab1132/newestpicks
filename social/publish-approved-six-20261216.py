import json,datetime as dt,subprocess,hashlib,os,time,urllib.request as ur,urllib.parse as up,re
from pathlib import Path
from daily_publish_media import request,required,assert_id
from publish import NoRedirect
ITEMS=[{"key":"knaon","asin":"B0F7K15ST2","title":"How a Thermal Printer Prints Without Ink #Shorts","desc":"Discover how tiny heating elements create shipping labels without ink, and what to check before choosing a KNAON printer.","url":"https://raw.githubusercontent.com/Ab1132/newestpicks/784f2bc96f702a343a635fb12e7ef4496143a72a/review-videos/2026-12-16-v3/NewestPicks-KNAON.mp4"},{"key":"govee","asin":"B0CGHVYLYF","title":"Why Outdoor LED Lights Create Bright Spots #Shorts","desc":"See how spacing, beam spread and mounting affect the look of Govee outdoor lights.","url":"https://raw.githubusercontent.com/Ab1132/newestpicks/784f2bc96f702a343a635fb12e7ef4496143a72a/review-videos/2026-12-16-v3/NewestPicks-Govee.mp4"},{"key":"aurzen","asin":"B0FKMHPCCB","title":"Why a Bigger Projector Image Can Look Worse #Shorts","desc":"See how image size and room lighting affect a projector picture, and what to check before buying an Aurzen projector.","url":"https://raw.githubusercontent.com/Ab1132/newestpicks/0b5fb2c296d4f02c3c1d7935391d2c413b08318b/review-videos/2026-12-16-v3/NewestPicks-Aurzen.mp4"},{"key":"ps5","asin":"B0H9RP5H2Q","title":"How Console Cooling Really Works #Shorts","desc":"See how heat and airflow interact inside a console. External cooling stands cannot replace built-in cooling.","url":"https://raw.githubusercontent.com/Ab1132/newestpicks/784f2bc96f702a343a635fb12e7ef4496143a72a/review-videos/2026-12-16-v3/NewestPicks-PS5.mp4"},{"key":"lock","asin":"B0HMWG9BLW","title":"How a Fingerprint Door Lock Recognizes Your Finger #Shorts","desc":"See how fingerprint sensing, matching and the latch mechanism work. Check model compatibility and backup access.","url":"https://raw.githubusercontent.com/Ab1132/newestpicks/784f2bc96f702a343a635fb12e7ef4496143a72a/review-videos/2026-12-16-v3/NewestPicks-Fechadura.mp4"},{"key":"foodsaver","asin":"B00DI342B4","title":"Why Vacuum Sealed Bags Shrink Around Food #Shorts","desc":"See how air pressure and a heat sealing strip work together in a FoodSaver vacuum sealer. Vacuum sealing does not sterilize food; keep perishables properly refrigerated or frozen.","url":"https://raw.githubusercontent.com/Ab1132/newestpicks/fc1aef7ddcf15253161a4ba66179d045c04dd9fe/review-videos/2026-12-16-v3/NewestPicks-FoodSaver.mp4"}]
H=Path('social/history/2026-12-16-approved-six-reconciliation.json')
assert not H.exists(),'Existing ledger: reconcile, never re-run blindly'
H.parent.mkdir(parents=True,exist_ok=True)
ledger={'date':'2026-12-16','items':{},'errors':[]}
def save():
 H.write_text(json.dumps(ledger,indent=2)+'\n')
def log(*a):print(*a,flush=True)
def err(e):return ('HTTP '+str(e.code)) if hasattr(e,'code') else str(e)[:160] if isinstance(e,RuntimeError) else type(e).__name__
def day(s):
 try:return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone(dt.timedelta(hours=-3))).date()
 except:return None
today=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()
assert today.isoformat()=='2026-12-16','Date changed; reconcile new daily limits'
save()
def link(x,net):
 return 'https://www.newestpicks.com/product/'+x['asin'].lower()+'/?'+up.urlencode({'utm_source':net,'utm_medium':'social','utm_campaign':'newestpicks_us_products','utm_content':x['asin']})
def caption(x,net):
 return x['desc']+'\n\n'+('See the product: ' if net!='instagram' else 'Find the product at NewestPicks.com: ')+link(x,net)+'\n\nOriginal educational animation with AI narration; not a hands-on test. As an Amazon Associate, we earn from qualifying purchases. #NewestPicks #HowItWorks'
def marker(x):return 'np_20261216_'+x['key']+'_v3'
def hasmatch(text,x):return marker(x) in text.lower() or x['asin'].lower() in text.lower() or x['title'].lower().replace(' #shorts','') in text.lower()
def fetch(url,limit):
 with ur.urlopen(ur.Request(url,headers={'User-Agent':'NewestPicks-social/1.0'}),timeout=40) as r:
  assert r.status==200
  return r.read(limit+1)
ready=[]
for x in ITEMS:
 rec={'asin':x['asin'],'title':x['title'],'source':x['url']};ledger['items'][x['key']]=rec;save()
 try:
  landing=link(x,'youtube')
  html=fetch(landing,12*1024*1024).decode('utf-8','replace')
  assert x['asin'] in html and 'NewestPicks' in html and ('amazon.com' in html.lower()),'Product page not verified'
  data=fetch(x['url'],45*1024*1024)
  assert 100000<len(data)<45*1024*1024 and data[4:8]==b'ftyp'
  p=Path('/tmp/'+x['key']+'.mp4');p.write_bytes(data)
  meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height:format=duration','-of','json',str(p)]))
  assert 50<=float(meta['format']['duration'])<=180 and any(s['codec_type']=='audio' for s in meta['streams']) and any(s.get('width')==720 and s.get('height')==1280 for s in meta['streams'])
  rec.update(sha256=hashlib.sha256(data).hexdigest(),landing=landing,preflight='verified')
  ready.append(x);log('PREFLIGHT_OK',x['key'])
 except Exception as e:rec['preflight']='blocked';rec['error']=err(e);log('PREFLIGHT_BLOCKED',x['key'],err(e))
 save()
root='https://www.googleapis.com/youtube/v3/'
public=[]
try:
 c=json.loads(required('YOUTUBE_TOKEN_JSON'));yt=request('https://oauth2.googleapis.com/token',form={k:c[k] for k in ('client_id','client_secret','refresh_token')}|{'grant_type':'refresh_token'})['access_token']
 channel='UCJVCc6oO3Pz_GEqMB2XctXg'
 ch=next((x for x in request(root+'channels?part=id,contentDetails&mine=true',yt).get('items',[]) if x['id']==channel),None);assert ch,'Wrong channel'
 pl=ch['contentDetails']['relatedPlaylists']['uploads'];old=[];page=None
 while True:
  q={'part':'snippet','playlistId':pl,'maxResults':50}
  if page:q['pageToken']=page
  rows=request(root+'playlistItems?'+up.urlencode(q),yt);assert 'items' in rows
  old.extend(rows['items']);page=rows.get('nextPageToken')
  if not page:break
 n=sum(day(v['snippet'].get('publishedAt',''))==today for v in old)
 log('YT_DAILY_COUNT',n)
 for x in ready:
  rec=ledger['items'][x['key']]
  prev=next((v for v in old if hasmatch(v['snippet'].get('title','')+' '+v['snippet'].get('description',''),x)),None)
  if prev:
   vid=prev['snippet']['resourceId']['videoId']
  else:
   if n>=6:rec['youtube']={'status':'daily_cap'};save();continue
   rec['youtube']={'status':'sending'};save()
   try:
    md={'snippet':{'title':x['title'],'description':caption(x,'youtube')+'\n'+marker(x),'categoryId':'27','defaultLanguage':'en-US','tags':['NewestPicks','HowItWorks','Shorts']},'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False}}
    b='NewestPicksApproved20261216'+x['key']
    data=Path('/tmp/'+x['key']+'.mp4').read_bytes()
    body=(f'--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'.encode()+json.dumps(md).encode()+f'\r\n--{b}\r\nContent-Type: video/mp4\r\n\r\n'.encode()+data+f'\r\n--{b}--\r\n'.encode())
    res=request('https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart',yt,body=body,content_type='multipart/related; boundary='+b,method='POST')
    vid=assert_id(res,r'[A-Za-z0-9_-]{11}');n+=1
    rec['youtube']={'id':vid,'status':'upload_accepted'};save();log('YT_UPLOAD_ID',x['key'],vid)
   except Exception as e:
    rec['youtube']={'status':'blocked_or_ambiguous','error':err(e)};save();log('YT_STOP',x['key'],err(e));break
  info=request(root+'videos?'+up.urlencode({'part':'snippet,status','id':vid}),yt).get('items',[])
  if info and info[0]['snippet']['channelId']==channel and info[0]['status']['privacyStatus']=='public':
   st=info[0]['status'].get('uploadStatus');rec['youtube']={'id':vid,'status':'public','processing':st,'url':'https://www.youtube.com/shorts/'+vid};save()
   if st not in ('failed','rejected','deleted'):public.append(x)
   log('YT_CONFIRMED',x['key'],vid,st)
  else:rec['youtube']={'id':vid,'status':'not_public_confirmed'};save()
except Exception as e:ledger['errors'].append('YouTube '+err(e));save();log('YT_BLOCKED',err(e))
# Reuse original approved public Shorts only. Never repeat ambiguous writes.
for net in ['instagram','facebook']:
 try:
  graph='https://graph.facebook.com/v27.0/'
  if net=='instagram':
   uid=required('IG_USER_ID');tok=required('IG_ACCESS_TOKEN');assert uid=='17841450512860348'
   me=request(graph+uid+'?fields=id,username',tok);assert me['id']==uid and me['username'].lower()=='newestpicks'
   recent=request(graph+uid+'/media?fields=id,caption,permalink,timestamp,media_product_type&limit=100',tok)['data']
   count=sum(v.get('media_product_type')=='REELS' and day(v.get('timestamp',''))==today for v in recent)
  else:
   uid=required('FB_PAGE_ID');tok=required('FB_PAGE_TOKEN');assert uid=='1451697621368544'
   assert request(graph+uid+'?fields=id,name',tok)['id']==uid
   recent=request(graph+uid+'/videos?fields=id,description,created_time,permalink_url&limit=100',tok)['data']
   count=sum(day(v.get('created_time',''))==today for v in recent)
  log(net,'DAILY_COUNT',count)
  for x in public:
   rec=ledger['items'][x['key']]
   if net=='facebook' and x['key'] in ('knaon','govee'):
    vid={'knaon':'5040047092948216','govee':'2249222215970338'}[x['key']]
    rec[net]={'id':vid,'status':'previous_finish_accepted_no_duplicate'}
    try:
     info=request(graph+vid+'?fields=id,permalink_url,status',tok)
     rec[net].update(url=info.get('permalink_url'),provider_status=info.get('status'))
     log('FB_PREVIOUS_READBACK',x['key'],json.dumps(rec[net]))
    except Exception as e:rec[net]['error']=err(e);log('FB_PREVIOUS_PENDING',x['key'],err(e))
    save();continue
   prior=next((v for v in recent if hasmatch(v.get('caption',v.get('description','')) or '',x)),None)
   if prior:
    rec[net]={'status':'existing','id':prior['id'],'url':prior.get('permalink',prior.get('permalink_url'))};save();continue
   if count>=6:rec[net]={'status':'daily_cap'};save();continue
   cap=caption(x,net)+'\n'+marker(x)
   rec[net]={'status':'creating_container'};save()
   try:
    if net=='instagram':
     cid=assert_id(request(graph+uid+'/media',tok,form={'media_type':'REELS','video_url':x['url'],'caption':cap,'share_to_feed':'true'}))
     rec[net].update(container_id=cid);save()
     for _ in range(20):
      st=request(graph+cid+'?fields=status_code',tok).get('status_code')
      if st=='FINISHED':break
      if st in ('ERROR','EXPIRED','PUBLISHED'):raise RuntimeError('Container '+str(st))
      time.sleep(5)
     else:raise RuntimeError('Container not ready')
     pid=assert_id(request(graph+uid+'/media_publish',tok,form={'creation_id':cid}));rec[net].update(id=pid,status='accepted');save()
     info=request(graph+pid+'?fields=id,permalink,media_product_type',tok);assert info['media_product_type']=='REELS' and info['permalink']
     rec[net].update(status='published',url=info['permalink']);count+=1
    else:
     start=request(graph+uid+'/video_reels',tok,form={'upload_phase':'start'})
     vid=str(start['video_id']);u=start['upload_url'];p=up.urlsplit(u)
     assert re.fullmatch('[0-9]+',vid) and p.scheme=='https' and p.hostname=='rupload.facebook.com' and p.path.endswith('/'+vid)
     rec[net].update(id=vid,status='container_created');save()
     data=Path('/tmp/'+x['key']+'.mp4').read_bytes()
     rq=ur.Request(u,data=data,headers={'Authorization':'OAuth '+tok,'offset':'0','file_size':str(len(data)),'Content-Type':'application/octet-stream'},method='POST')
     with ur.build_opener(NoRedirect()).open(rq,timeout=90) as res: uploaded=json.load(res)
     assert uploaded.get('success') is True
     end=request(graph+uid+'/video_reels',tok,form={'video_id':vid,'upload_phase':'finish','video_state':'PUBLISHED','title':x['title'].replace(' #Shorts',''),'description':cap})
     assert end.get('success') is True
     rec[net].update(status='finish_accepted');save();count+=1
     info=request(graph+vid+'?fields=id,permalink_url,status',tok);rec[net].update(url=info.get('permalink_url'),provider_status=info.get('status'))
     if info.get('permalink_url'):rec[net]['status']='published_link_confirmed'
    save();log('REEL_RESULT',net,x['key'],json.dumps(rec[net]))
   except Exception as e:
    rec[net].update(error=err(e));save();log('REEL_STOP',net,x['key'],err(e));break
 except Exception as e:ledger['errors'].append(net+' '+err(e));save();log('NETWORK_BLOCKED',net,err(e))
log('RESULT',json.dumps(ledger))
