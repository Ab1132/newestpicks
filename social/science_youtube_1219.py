from daily_publish_media import request, required, assert_id
import sys, json, hashlib, time, os, urllib.parse as up, re, unicodedata
from pathlib import Path
ITEMS=[{"key":"coin","title":"How Can a Metal Detector Hear a Buried Coin? #Shorts","desc":"A coin under dry sand can answer a changing magnetic field. Watch what happens to the signal when the very same coin moves closer. Would you dig for it?","product":"GoGonova metal detector","asin":"B0CXPXZKB7","file":"NPShort_Hidden_Coin_EN.mp4","blob":"07f67d11a08d28e223fa218c5c056b635fa32eee","digest":"d82071bf9b4f277db27b069df27a69eae7ebb735de4494eac9c65b40f271c001"},{"key":"screen","title":"Why Do Sunglasses Turn Your Screen Black? #Shorts","desc":"Rotate a polarized lens over an LCD and the image can disappear. Now hold the lens still and rotate the screen. What happens on yours?","product":"Polarized sunglasses","asin":"B0FWJFFRJH","file":"NPShort_Black_Screen_EN.mp4","blob":"08b68372864735293e71158acad364ee98b93617","digest":"56bbe9966790552ef3657958440857a7e45fe82b51580744c77c2e889e528642"},{"key":"bridge","title":"How Does a 3D Printer Print in Thin Air? #Shorts","desc":"Watch the first strand cross an empty gap. The nozzle anchors the plastic on one side, and cooling helps it hold its shape. How far would you try to bridge?","product":"ELEGOO 3D printer filament","asin":"B0C14M5HR9","file":"NPShort_Printing_Air_EN.mp4","blob":"28c23c84655f98b9d5fdd10eebc0aa12dd6d0af5","digest":"f764029e0b97f07a85ed5f0e1dde2af7b5c52da58e191fc958d2b7fe3bef3342"},{"key":"piston","title":"The Piston Stops. Why Does the Wheel Keep Turning? #Shorts","desc":"Freeze the piston right at the top and follow the yellow pin. One cylinder gets a power stroke every two turns in this four-stroke engine. So what carries it through the rest?","product":"V8 engine model","asin":"B07QCQNKG7","file":"NPShort_Frozen_Piston_EN.mp4","blob":"9646e32679265e44c2a8cb65446da4e22210af7d","digest":"b31da6b83a7e1f2dd21650cf2d4043de4941fedd1c190f60a6a945fadf699b03"}]
pt = sys.argv[1]=='br'
assert sys.argv[1] in ('us','br')
lang, target = ('pt-BR','UC9u0cs3FruOD35SKBnXv-1w') if pt else ('en-US','UCJVCc6oO3Pz_GEqMB2XctXg')
translations=[
 ('Como o detector acha uma moeda enterrada na areia?', 'Um apito mais forte significa um tesouro maior? Veja o que muda quando a mesma moeda se aproxima da bobina do detector de metais.'),
 ('Por que a tela fica preta quando você gira os óculos?', 'Gire uma lente polarizada na frente de uma tela de LCD. Agora segure a lente e gire a tela. O que acontece no seu celular?'),
 ('Como uma impressora 3D imprime no ar?', 'O primeiro fio de plástico precisa atravessar um vão sem cair. Veja por que a distância e o resfriamento fazem tanta diferença na impressão 3D.'),
 ('O pistão parou. Por que a roda continua girando?', 'Acompanhe o pino amarelo quando o pistão chega ao topo. Ele ajuda a entender como a biela e o volante mantêm o motor em movimento.')]
def log(*a):print(*a,flush=True)
def norm(s):return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s.casefold()).encode('ascii','ignore').decode())).replace(' shorts','')
def metadata(i,x):
    marker='np_20261219_'+x['key']+'_v3'
    tail='?utm_source=youtube&utm_medium=social&utm_campaign=np_science_20261219&utm_content='+marker
    if pt:
        title,desc=translations[i]
        desc+='\n\nConfira as ofertas no NewestPicks Brasil\nhttps://www.newestpicks.com/br/'+tail+'\n\nAnimação com narração por IA. Podemos receber comissão por compras feitas pelos nossos links de afiliado.\n#NewestPicksBR #ComoFunciona #Shorts'
        return title+' #Shorts',desc
    return x['title'], x['desc']+'\n\n'+x['product']+' on NewestPicks\nhttps://www.newestpicks.com/product/'+x['asin'].lower()+'/'+tail+'\n\nAnimation with AI narration. As an Amazon Associate I earn from qualifying purchases.\n#NewestPicks #HowItWorks #Shorts'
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
for i,x in enumerate(ITEMS):
    k=x['key']
    title,desc=metadata(i,x)
    marker='np_20261219_'+k+'_v3'
    matches=[r for r in old if marker in r.get('description','') or norm(r['title']) in {norm(title),norm(x['title']),norm(translations[i][0])} or x['desc'][:55] in r.get('description','') or translations[i][1][:55] in r.get('description','')]
    if matches:
        log('YT_EXISTING',k,matches[0]['resourceId']['videoId'])
        continue
    if len(sys.argv)>2:continue
    p=Path('ptout')/(k+'.mp4') if pt else Path('review-videos/science-20261219')/x['file']
    digest=hashlib.sha256(p.read_bytes()).hexdigest()
    assert digest==(json.loads(required('APPROVED_DIGESTS'))[k] if pt else x['digest'])
    ready.append((k,title,desc,p))
if len(sys.argv)>2:sys.exit()
sent={}
for k,title,desc,p in ready:
    md={'snippet':{'title':title,'description':desc,'categoryId':'27','defaultLanguage':lang,'defaultAudioLanguage':lang,'tags':['NewestPicksBR','ComoFunciona','Shorts'] if pt else ['NewestPicks','HowItWorks','Shorts']},'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False}}
    b='NPShorts'+k+'20261219'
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
