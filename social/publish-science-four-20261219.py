import json,datetime as dt,subprocess,hashlib,os,time,urllib.request as ur,urllib.parse as up,re
from pathlib import Path
from daily_publish_media import request,required,assert_id
from publish import NoRedirect
ITEMS=[{"key":"coin","title":"How Can a Metal Detector Hear a Buried Coin? #Shorts","desc":"A coin under dry sand can answer a changing magnetic field. Watch what happens to the signal when the very same coin moves closer. Would you dig for it?","product":"GoGonova metal detector","asin":"B0CXPXZKB7","file":"NPShort_Hidden_Coin_EN.mp4","blob":"07f67d11a08d28e223fa218c5c056b635fa32eee","digest":"d82071bf9b4f277db27b069df27a69eae7ebb735de4494eac9c65b40f271c001"},{"key":"screen","title":"Why Do Sunglasses Turn Your Screen Black? #Shorts","desc":"Rotate a polarized lens over an LCD and the image can disappear. Now hold the lens still and rotate the screen. What happens on yours?","product":"Polarized sunglasses","asin":"B0FWJFFRJH","file":"NPShort_Black_Screen_EN.mp4","blob":"08b68372864735293e71158acad364ee98b93617","digest":"56bbe9966790552ef3657958440857a7e45fe82b51580744c77c2e889e528642"},{"key":"bridge","title":"How Does a 3D Printer Print in Thin Air? #Shorts","desc":"Watch the first strand cross an empty gap. The nozzle anchors the plastic on one side, and cooling helps it hold its shape. How far would you try to bridge?","product":"ELEGOO 3D printer filament","asin":"B0C14M5HR9","file":"NPShort_Printing_Air_EN.mp4","blob":"28c23c84655f98b9d5fdd10eebc0aa12dd6d0af5","digest":"f764029e0b97f07a85ed5f0e1dde2af7b5c52da58e191fc958d2b7fe3bef3342"},{"key":"piston","title":"The Piston Stops. Why Does the Wheel Keep Turning? #Shorts","desc":"Freeze the piston right at the top and follow the yellow pin. One cylinder gets a power stroke every two turns in this four-stroke engine. So what carries it through the rest?","product":"V8 engine model","asin":"B07QCQNKG7","file":"NPShort_Frozen_Piston_EN.mp4","blob":"9646e32679265e44c2a8cb65446da4e22210af7d","digest":"b31da6b83a7e1f2dd21650cf2d4043de4941fedd1c190f60a6a945fadf699b03"}]
sha=os.environ['GITHUB_SHA']
for x in ITEMS:x['url']='https://raw.githubusercontent.com/Ab1132/newestpicks/'+sha+'/review-videos/science-20261219/'+x['file']
H=Path('social/history/2026-12-19-science-four.json')
assert not H.exists(),'Existing ledger: reconcile, never re-run blindly'
H.parent.mkdir(parents=True,exist_ok=True)
ledger={'date':'2026-12-19','items':{},'errors':[]}
def save():
 H.write_text(json.dumps(ledger,indent=2)+'\n')
def log(*a):print(*a,flush=True)
def err(e):return ('HTTP '+str(e.code)) if hasattr(e,'code') else str(e)[:160] if isinstance(e,RuntimeError) else type(e).__name__
def day(s):
 try:return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone(dt.timedelta(hours=-3))).date()
 except:return None
today=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()
assert today.isoformat()=='2026-12-19','Date changed; reconcile new daily limits'
save()
def link(x,net):
 return 'https://www.newestpicks.com/product/'+x['asin'].lower()+'/?'+up.urlencode({'utm_source':net,'utm_medium':'social','utm_campaign':'np_science_20261219','utm_content':marker(x)})
def caption(x,net):
 return x['desc']+'\n\n'+(x['product']+' on NewestPicks.com' if net=='instagram' else x['product']+'  '+link(x,net))+'\n\nIllustrative animation with AI narration. As an Amazon Associate I earn from qualifying purchases. #NewestPicks #HowItWorks'
def marker(x):return 'np_20261219_'+x['key']+'_v3'
def hasmatch(text,x):return x['desc'][:56].lower() in text.lower() or marker(x) in text.lower() or x['asin'].lower() in text.lower() or x['title'].lower().replace(' #shorts','') in text.lower()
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
  assert x['asin'].lower() in html.lower() and 'NewestPicks' in html,'Product page not verified'
  data=(Path('review-videos/science-20261219')/x['file']).read_bytes()
  assert hashlib.sha256(data).hexdigest()==x['digest']
  assert 100000<len(data)<45*1024*1024 and data[4:8]==b'ftyp'
  p=Path('/tmp/'+x['key']+'.mp4');p.write_bytes(data)
  meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height:format=duration','-of','json',str(p)]))
  assert 50<=float(meta['format']['duration'])<=180 and any(s['codec_type']=='audio' for s in meta['streams']) and any(s.get('width')==1080 and s.get('height')==1920 for s in meta['streams'])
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
    md={'snippet':{'title':x['title'],'description':caption(x,'youtube'),'categoryId':'27','defaultLanguage':'en-US','tags':['NewestPicks','HowItWorks','Shorts']},'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False}}
    b='NewestPicksApproved20261219'+x['key']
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
for net in ['facebook','instagram']:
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
  for x in ready:
   rec=ledger['items'][x['key']]
   prior=next((v for v in recent if hasmatch(v.get('caption',v.get('description','')) or '',x)),None)
   if prior:
    rec[net]={'status':'existing','id':prior['id'],'url':prior.get('permalink',prior.get('permalink_url'))};save();continue
   if count>=6:rec[net]={'status':'daily_cap'};save();continue
   cap=caption(x,net)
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
for key,rec in ledger['items'].items():
 try:
  if rec.get('youtube',{}).get('id'):
   y=rec['youtube'];info=request(root+'videos?part=snippet,status&id='+y['id'],yt)['items'][0];assert info['snippet']['channelId']==channel
   y.update(processing=info['status']['uploadStatus'],status=info['status']['privacyStatus'])
  fb=rec.get('facebook',{})
  if fb.get('id'):
   z=request(graph+fb['id']+'?fields=id,permalink_url,status',required('FB_PAGE_TOKEN'))
   fb.update(provider_status=z['status'],url=z.get('permalink_url'))
   if z['status'].get('video_status')=='ready':fb['status']='ready'
 except Exception as e:log('FINAL_CHECK',key,err(e))
save()
log('RESULT',json.dumps(ledger))
