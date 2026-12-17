import json,datetime as dt,subprocess,hashlib,os,time,urllib.request as ur,urllib.parse as up,re
from pathlib import Path
from daily_publish_media import request,required,assert_id
from publish import NoRedirect
ITEMS=[{"key":"mooka","asin":"B0CXJ97TV1","title":"Why Your Air Purifier May Not Clean the Whole Room #Shorts","desc":"Follow the airflow through an illustrative particle filter and learn what to check before buying a MOOKA purifier.","media":"18658515013051090"},{"key":"samsung","asin":"B0DHLFWBQ1","title":"Why Two M.2 SSDs Can Be Incompatible #Shorts","desc":"See how an NVMe SSD works and compare compatibility before buying a Samsung 990 EVO Plus.","media":"18112321460320555"},{"key":"workpro","asin":"B0C2PKGB1X","title":"How a Portable Tire Inflator Compresses Air #Shorts","desc":"See how the motor, crank, piston and valves work together in a portable compressor.","media":"18118001792335634"},{"key":"thermomaven","asin":"B0DJY2PWTY","title":"How a Digital Food Thermometer Measures Heat #Shorts","desc":"Learn how a probe measures internal temperature and why placement matters.","media":"18436544653144686"},{"key":"sarmert","asin":"B0FDWNKP43","title":"How Dash Cameras Keep Recording When Storage Fills #Shorts","desc":"Explore the lens, sensor and loop recording mechanism of a dash camera.","media":"18117991436621570"}]
H=Path('social/history/2026-12-17-doctor-youtube-reconciliation.json')
assert not H.exists(),'Existing ledger: reconcile, never re-run blindly'
H.parent.mkdir(parents=True,exist_ok=True)
ledger={'date':'2026-12-17','items':{},'errors':[]}
def save():
 H.write_text(json.dumps(ledger,indent=2)+'\n')
def log(*a):print(*a,flush=True)
def err(e):return ('HTTP '+str(e.code)) if hasattr(e,'code') else str(e)[:160] if isinstance(e,RuntimeError) else type(e).__name__
def day(s):
 try:return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone(dt.timedelta(hours=-3))).date()
 except:return None
today=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()
assert today.isoformat()=='2026-12-17','Date changed; reconcile new daily limits'
save()
def link(x,net):
 return 'https://www.newestpicks.com/product/'+x['asin'].lower()+'/?'+up.urlencode({'utm_source':net,'utm_medium':'social','utm_campaign':'newestpicks_us_products','utm_content':x['asin']})
def caption(x,net):
 return x['desc']+'\n\n'+('See the product: ' if net!='instagram' else 'Find the product at NewestPicks.com: ')+link(x,net)+'\n\nOriginal educational animation with AI narration; not a hands-on test. As an Amazon Associate, we earn from qualifying purchases. #NewestPicks #HowItWorks'
def marker(x):return 'np_20261217_'+x['key']+'_v3'
def hasmatch(text,x):return marker(x) in text.lower() or x['title'].lower().replace(' #shorts','') in text.lower()
def fetch(url,limit):
 with ur.urlopen(ur.Request(url,headers={'User-Agent':'NewestPicks-social/1.0'}),timeout=40) as r:
  assert r.status==200
  return r.read(limit+1)
ready=[]
graph='https://graph.facebook.com/v27.0/'
igtoken=required('IG_ACCESS_TOKEN')
iguser='17841450512860348'
assert request(graph+iguser+'?fields=id,username',igtoken)['id']==iguser
recent=request(graph+iguser+'/media?fields=id,caption,media_url,media_product_type,permalink&limit=100',igtoken)['data']
for x in ITEMS:
 rec={'asin':x['asin'],'title':x['title'],'source_instagram_media_id':x['media']};ledger['items'][x['key']]=rec;save()
 try:
  landing=link(x,'youtube')
  html=fetch(landing,12*1024*1024).decode('utf-8','replace')
  assert x['asin'] in html and 'NewestPicks' in html and ('amazon.com' in html.lower()),'Product page not verified'
  m=next((v for v in recent if v['id']==x['media']),None)
  assert m and m.get('media_product_type')=='REELS' and x['asin'].lower() in m.get('caption','').lower(),'Source reel not verified'
  u=up.urlsplit(m['media_url'])
  assert u.scheme=='https' and (u.hostname.endswith('.cdninstagram.com') or u.hostname.endswith('.fbcdn.net') or u.hostname.endswith('.fbsbx.com')),'Unexpected source CDN'
  data=fetch(m['media_url'],45*1024*1024)
  assert 100000<len(data)<45*1024*1024 and data[4:8]==b'ftyp'
  p=Path('/tmp/'+x['key']+'.mp4');p.write_bytes(data)
  meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height:format=duration','-of','json',str(p)]))
  assert 50<=float(meta['format']['duration'])<=180 and any(s['codec_type']=='audio' for s in meta['streams']) and any(s.get('width',0)>=540 and s.get('height',0)>s.get('width',0) for s in meta['streams'])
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
    md={'snippet':{'title':x['title'],'description':caption(x,'youtube')+'\n'+marker(x),'categoryId':'27','defaultLanguage':'en-US','tags':['NewestPicks','HowItWorks','Shorts']},'status':{'privacyStatus':'public'}}
    b='NewestPicksApproved20261217'+x['key']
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

log('RESULT',json.dumps(ledger))
