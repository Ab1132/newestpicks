import json,datetime as dt,os,urllib.parse as up,urllib.request as ur,time
from pathlib import Path
from daily_publish_media import request,required,assert_id
from publish import publish
items=json.loads(Path('social/posts-20261216.json').read_text())
H=Path('social/history/2026-12-16-static-posts.json')
assert not H.exists()
ledger={'posts':{},'blocked':{}}
def save(): H.write_text(json.dumps(ledger,indent=2)+'\n')
save()
def err(e):return str(e)[:180] if isinstance(e,RuntimeError) else type(e).__name__
def day(s):
 try:return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone(dt.timedelta(hours=-3))).date()
 except:return None
today=dt.date(2026,12,16)
assert dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()==today
def link(i,net):return 'https://www.newestpicks.com/product/'+i['asin'].lower()+'/?'+up.urlencode({'utm_source':net,'utm_medium':'social','utm_campaign':'newestpicks_us_posts','utm_content':i['asin']})
def caption(i,net):
 return (i['question'] if net in ('threads','youtube') else i['hook']+'\n'+i['tip'])+'\n\n'+('Watch: '+i['yt']+'\n' if net=='youtube' else '')+'Explore the product: '+link(i,net)+'\n\nAs an Amazon Associate, we earn from qualifying purchases. Original illustration. #NewestPicks #SmartShopping'
def image(i,tag='feed'):return 'https://raw.githubusercontent.com/Ab1132/newestpicks/'+required('ASSET_SHA')+'/social-assets/2026-12-16-'+i['key']+'-'+tag+'.jpg'
ready=[]
for i in items:
 try:
  with ur.urlopen(ur.Request(link(i,'facebook'),headers={'User-Agent':'NewestPicks/1.0'}),timeout=20) as r:
   h=r.read(12*1024*1024).decode('utf8','replace');assert r.status==200 and i['asin'] in h and 'amazon.com' in h.lower()
  ready.append(i)
 except Exception as e:ledger['blocked'][i['key']]=err(e);save()
for net in ('instagram','facebook','threads','youtube'):
 ledger['posts'][net]=[];save()
 try:
  if net=='instagram':
   root='https://graph.facebook.com/v27.0/';uid=required('IG_USER_ID');tok=required('IG_ACCESS_TOKEN')
   assert uid=='17841450512860348' and request(root+uid+'?fields=id,username',tok)['username'].lower()=='newestpicks'
   recent=request(root+uid+'/media?fields=id,caption,permalink,timestamp,media_type,media_product_type&limit=100',tok)['data']
   recent=[p for p in recent if p.get('media_type') in ('IMAGE','CAROUSEL_ALBUM')];count=sum(day(p.get('timestamp',''))==today for p in recent)
  elif net=='facebook':
   root='https://graph.facebook.com/v27.0/';uid=required('FB_PAGE_ID');tok=required('FB_PAGE_TOKEN')
   assert uid=='1451697621368544' and request(root+uid+'?fields=id',tok)['id']==uid
   recent=request(root+uid+'/published_posts?fields=id,message,created_time,permalink_url,attachments{media_type,type}&limit=100',tok)['data']
   recent=[p for p in recent if any(a.get('media_type') in ('photo','album') or a.get('type') in ('photo','album') for a in p.get('attachments',{}).get('data',[]))];count=sum(day(p.get('created_time',''))==today for p in recent)
  elif net=='threads':
   root='https://graph.threads.net/v1.0/';tok=required('THREADS_ACCESS_TOKEN');me=request(root+'me?fields=id,username',tok)
   assert me['username'].lower()=='newestpicks';uid=str(me['id']);os.environ['THREADS_USER_ID']=uid
   recent=request(root+uid+'/threads?fields=id,text,permalink,timestamp,media_type&limit=100',tok)['data'];count=sum(day(p.get('timestamp',''))==today for p in recent)
  else:
   root='https://youtube.googleapis.com/youtube/v3/';uid='UCJVCc6oO3Pz_GEqMB2XctXg';c=json.loads(required('YOUTUBE_TOKEN_JSON'));tok=request('https://oauth2.googleapis.com/token',form={k:c[k] for k in ('client_id','client_secret','refresh_token')}|{'grant_type':'refresh_token'})['access_token']
   assert any(p['id']==uid for p in request(root+'channels?part=id&mine=true',tok)['items'])
   recent=request(root+'posts?'+up.urlencode({'part':'id,snippet,status','channelId':uid,'maxResults':50}),tok)['items']
   count=sum(day(p.get('snippet',{}).get('publishedAt',''))==today for p in recent)
  print('DAILY',net,count,flush=True)
  for i in ready:
   if count>=5:break
   existing=next((p for p in recent if i['asin'].lower() in (p.get('caption') or p.get('message') or p.get('text') or p.get('snippet',{}).get('textDisplay') or '').lower()),None)
   if existing:ledger['posts'][net].append({'key':i['key'],'status':'existing','id':existing.get('id'),'url':existing.get('permalink',existing.get('permalink_url'))});save();continue
   rec={'key':i['key'],'status':'sending'};ledger['posts'][net].append(rec);save()
   try:
    cap=caption(i,net);url=link(i,net)
    if net=='youtube':
     data=Path('social-assets/2026-12-16-'+i['key']+'-community.jpg').read_bytes()
     ut=request('https://youtube.googleapis.com/upload/youtube/v3/posts/image?channelId='+uid,tok,body=data,content_type='image/jpeg',method='POST')['imageUploadToken']
     body={'snippet':{'channelId':uid,'textDisplay':cap},'attachments':{'imageAttachments':[{'uploadToken':ut}]}}
     res=request(root+'posts?part=id,snippet,attachments,status',tok,body=json.dumps(body).encode(),content_type='application/json',method='POST')
     pid=res['id'];rec.update(id=pid,status='accepted');save()
     rows=request(root+'posts?'+up.urlencode({'part':'id,snippet,status','postId':pid}),tok)['items'];assert any(v['id']==pid for v in rows)
     rec.update(status='verified',url='https://www.youtube.com/post/'+pid)
    else:
     pid=publish({'platform':net,'text':cap if net=='instagram' else cap.replace(url,''),'url':url},image(i),True)
     rec.update(id=pid,status='accepted');save()
     fields={'instagram':'id,permalink,media_type','facebook':'id,permalink_url,attachments','threads':'id,permalink,media_type'}[net]
     res=request(root+pid+'?fields='+fields,tok)
     perm=res.get('permalink') or res.get('permalink_url');assert perm
     if net in ('instagram','threads'):assert res.get('media_type')=='IMAGE'
     else:assert res.get('attachments',{}).get('data')
     rec.update(status='published',url=perm)
    count+=1;save();print('CONFIRMED',net,json.dumps(rec),flush=True)
   except Exception as e:rec['error']=err(e);save();print('STOP',net,i['key'],err(e),flush=True);break
 except Exception as e:ledger['blocked'][net]=err(e);save();print('BLOCKED',net,err(e),flush=True)
print('RESULT',json.dumps(ledger),flush=True)
