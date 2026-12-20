from daily_publish_media import request, required, assert_id
import sys, json, hashlib, time, os, urllib.parse as up, re, unicodedata
from pathlib import Path
pt=sys.argv[1]=='br'
lang, target = ('pt-BR','UC9u0cs3FruOD35SKBnXv-1w') if pt else ('en-US','UCJVCc6oO3Pz_GEqMB2XctXg')
def log(*a):print(*a,flush=True)
def norm(s):return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s.casefold()).encode('ascii','ignore').decode())).replace(' shorts','')
ITEMS=[('br0','Você abre a air fryer toda hora? Olha esse visor! #Shorts','Você prefere acompanhar pelo visor ou abrir a cesta?'),('br1','Esse aspirador vira portátil! Veja o teste no tapete #Shorts','Tapete, sofá ou escada? Onde você testaria esse aspirador 2 em 1?')] if pt else [('us1','One Pass on a Messy Rug! This Vacuum Goes Handheld #Shorts','From the rug to the stairs in handheld mode. Where would you try it first?')]
c=json.loads(required('YT_JSON'))
c=c.get('web',c)
token=request('https://oauth2.googleapis.com/token',form={k:c[k] for k in ('client_id','client_secret','refresh_token')}|{'grant_type':'refresh_token'})['access_token']
def api(path,**q):return request('https://www.googleapis.com/youtube/v3/'+path+'?'+up.urlencode(q),token)['items']
ch,=api('channels',part='id,contentDetails',mine='true')
assert ch['id']==target
log('YT_CONFIRMED',target,lang)
old=[]; page=''
while True:
    args=dict(part='snippet',playlistId=ch['contentDetails']['relatedPlaylists']['uploads'],maxResults=50)
    if page:args['pageToken']=page
    rows=request('https://www.googleapis.com/youtube/v3/playlistItems?'+up.urlencode(args),token)
    old.extend(a['snippet'] for a in rows['items'])
    page=rows.get('nextPageToken')
    if not page:break
log('YT_HISTORY',len(old))
ready=[]
if not pt:
    for v in api('videos',part='snippet,status',id='nIdbq-Jf1zo'):
        log('YT_US_AIR',v['snippet']['channelId'],v['status']['privacyStatus'],v['status']['uploadStatus'])
for k,title,desc in ITEMS:
    desc+=('\n\nConfira modelos em https://www.newestpicks.com/br/\nPodemos receber comissão por compras qualificadas.' if pt else '\n\nExplore more picks at https://www.newestpicks.com/\nAs an Amazon Associate we earn from qualifying purchases. English dub with AI narration.')
    matches=[r for r in old if norm(r['title'])==norm(title)]
    if matches:
        log('YT_EXISTING',k,matches[0]['resourceId']['videoId'])
        continue
    p=Path('ugc1220')/(k+'.mp4')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==json.loads(required('APPROVED_DIGESTS'))[k]
    ready.append((k,title,desc,p))
sent={}
for k,title,desc,p in ready:
    md={'snippet':{'title':title,'description':desc,'categoryId':'26','defaultLanguage':lang,'defaultAudioLanguage':lang,'tags':['NewestPicksBR','Casa','Shorts'] if pt else ['NewestPicks','Home','Shorts']},'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False}}
    b='NPShorts'+k+'20261220'
    body=(f'--{b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'.encode()+json.dumps(md).encode()+f'\r\n--{b}\r\nContent-Type: video/mp4\r\n\r\n'.encode()+p.read_bytes()+f'\r\n--{b}--\r\n'.encode())
    res=request('https://youtube.googleapis.com/upload/youtube/v3/videos?part=snippet,status&uploadType=multipart',token,body=body,content_type='multipart/related; boundary='+b,method='POST')
    vid=assert_id(res,r'[A-Za-z0-9_-]{11}')
    sent[vid]=k
    log('YT_ACCEPTED',k,vid)
    time.sleep(2)
for n in range(32):
    if not sent:break
    for v in api('videos',part='id,snippet,status',id=','.join(sent)):
        s=v['status']; sn=v['snippet']; vid=v['id']
        assert sn['channelId']==target
        log('YT_STATUS',sent[vid],vid,s['privacyStatus'],s['uploadStatus'],sn.get('defaultAudioLanguage'))
        if s['uploadStatus']=='processed' and s['privacyStatus']=='public':del sent[vid]
        elif s['uploadStatus'] in ('failed','rejected','deleted'):raise RuntimeError(s['uploadStatus'])
    if sent:time.sleep(8)
assert not sent,'Review upload status'
