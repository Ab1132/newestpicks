from pathlib import Path
import json, os, hashlib, time, sys, re, urllib.request as http, urllib.parse as url, urllib.error as err, unicodedata
pt = sys.argv[1]=='BR'
target,lang=('UC9u0cs3FruOD35SKBnXv-1w','pt-BR') if pt else ('UCJVCc6oO3Pz_GEqMB2XctXg','en-US')
items=json.loads(Path("delivery/queue.json").read_text())
items=[i for i in items if i['k'].startswith(sys.argv[1])]
assert len(items)==(5 if pt else 4) and len(set(x['k'] for x in items))==len(items)
def log(*args): print('NP3012',*args,flush=True)
def call(req):
    try:
        with http.urlopen(req,timeout=105) as r: return json.load(r)
    except err.HTTPError as e:
        try:
            fault=json.load(e)['error']
            value=fault if isinstance(fault,str) else fault['errors'][0]['reason']
            reason=value if re.fullmatch(r'[\w.-]{1,55}',value) else 'unknown'
        except Exception: reason='unknown'
        sys.exit('NP3012 HTTP '+str(e.code)+' '+reason)
    except (err.URLError,ValueError,OSError):
        sys.exit('NP3012 network error. Check published items before any new attempt.')
def api(path,**kw):
    return call(http.Request('https://www.googleapis.com/youtube/v3/'+path+'?'+url.urlencode(kw),headers=auth))
def norm(s):return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s.casefold()).encode('ascii','ignore').decode())).replace(' shorts','')
for it in items:
    file=Path('delivery')/(it['k']+'.mp4')
    assert hashlib.sha256(file.read_bytes()).hexdigest()==it['sha256'] and len(it['title'])<=100
log('MEDIA_OK',sys.argv[1],len(items))
cfg=json.loads(os.environ['YT_JSON'])
cfg=cfg.get('web',cfg)
token=call(http.Request('https://oauth2.googleapis.com/token',data=url.urlencode({k:cfg[k] for k in ('client_id','client_secret','refresh_token')}|{'grant_type':'refresh_token'}).encode()))['access_token']
auth={'Authorization':'Bearer '+token}
ch,=api('channels',part='id,contentDetails',mine='true')['items']
assert ch['id']==target
log('CHANNEL',target,lang)
old={};page=''
while True:
    params=dict(part='snippet',playlistId=ch['contentDetails']['relatedPlaylists']['uploads'],maxResults=50)
    if page:params['pageToken']=page
    rows=api('playlistItems',**params)
    for a in rows['items']:
        s=a['snippet']
        old[norm(s['title'])]=s['resourceId']['videoId']
    page=rows.get('nextPageToken')
    if not page:break
ids={} if pt else {'Pzw5CN85UWs':'US3'}
for item in items:
    k=item['k']
    if norm(item['title']) in old:
        vid=old[norm(item['title'])]
        log('EXISTING',k,vid)
    else:
        mp4=Path('delivery',k+'.mp4').read_bytes()
        meta={'snippet':{'title':item['title'],'description':item['caption'],'categoryId':'26','defaultLanguage':lang,'defaultAudioLanguage':lang},'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False}}
        b='NewestPicks30Dec2026'+k
        body=(f'--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'.encode()+json.dumps(meta).encode()+f'\r\n--{b}\r\nContent-Type: video/mp4\r\n\r\n'.encode()+mp4+f'\r\n--{b}--\r\n'.encode())
        log('SENDING',k)
        vid=call(http.Request('https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart',data=body,headers={**auth,'Content-Type':'multipart/related; boundary='+b}))['id']
        assert re.fullmatch('[A-Za-z0-9_-]{11}',vid)
        log('ACCEPTED',k,vid)
    ids[vid]=k
for attempt in range(30):
    ready=0
    for x in api('videos',part='snippet,status',id=','.join(ids))['items']:
        assert x['snippet']['channelId']==target
        status=x['status']
        log('CHECK',ids[x['id']],x['id'],status['privacyStatus'],status['uploadStatus'])
        ready+=int(status['uploadStatus']=='processed' and status['privacyStatus']=='public')
    if ready==5:
        log('DONE',sys.argv[1],ready)
        break
    time.sleep(7)
else:
    sys.exit('NP3012 check processing status on channel')
