from pathlib import Path
import json, re, shutil
from datetime import datetime, date, timedelta
from picks import BR,US
ROOT=Path(__file__).parent

def daily():
    return json.loads((ROOT/'daily-market.json').read_text())

def brazil(observations):
    def day(v):
        try:return datetime.strptime(v,'%d/%m/%Y').date()
        except (ValueError,TypeError):return date.min
    for key,row in daily()['BR'].items():
        src=row.get('source','')
        if key not in BR or not src.startswith('https://farejapreco.com.br/p/amazon-'+key+'/'):continue
        if not (date.min<day(row.get('date'))<=date.today() and day(row['date'])>day(observations.get(key,{}).get('date'))):continue
        if type(row.get('price')) is int and 0<row['price']<=100000000: observations[key]=row

def stock_alerts(market):
    result={}
    for key,record in daily().get("stockWarnings",{}).get(market,{}).items():
        if key not in (US if market=="US" else BR):continue
        source=record.get("source","")
        if market=="US" and source!="https://trackpin.co/p/"+key:continue
        if market=="BR" and not source.startswith("https://farejapreco.com.br/p/amazon-"+key+"/"):continue
        try:day=date.fromisoformat(record.get("observed",""))
        except (TypeError,ValueError):continue
        if 0<=(date.today()-day).days<=1:result[key]=day.isoformat()
    return result

def publish(root):
    stats=daily()['ranking']
    script=root/'affiliate-analytics.js'
    code=script.read_text()
    # Use only fixed IDs to bound GA4 event cardinality.
    code=code.replace('/*PICK_IDS*/null',json.dumps({'BR':list(BR),'US':list(US)}))
    alerts={m:stock_alerts(m) for m in ('US','BR')}
    if any(alerts.values()):
        code+='\n;'+(ROOT/'availability.js').read_text().replace('/*WARNINGS*/{}',json.dumps(alerts))
    script.write_text(code)
    shutil.copyfile(ROOT/'watch.js',root/'watch.js')
    for market,names in [('BR',BR),('US',US)]:
        br=market=='BR'
        folder=root/'br' if br else root
        data=json.loads((folder/'catalogo.json').read_text())
        items={}
        for row in data if br else data['items']:
            key=row['id' if br else 'asin']
            if not re.fullmatch('[A-Za-z0-9_-]{1,80}',key):continue
            if br:
                if row.get('priceBasis')=='amazon_api':continue
                cents=row.get('price')
                stamp=str(row.get('date') or '')[:10]
                if '/' in stamp:stamp='-'.join(reversed(stamp.split('/')))
            else:
                p=row.get('historicalPrice') or {}
                if p.get('code'):continue
                cents=p.get('amountCents')
                stamp=str(p.get('checkedAt',''))[:10]
            try:date.fromisoformat(stamp)
            except ValueError:continue
            if type(cents) is int and cents>0:items[key]=[names.get(key,row['t'])[:100],cents,stamp]
        scores=stats[market]
        top=sorted((k for k in scores if k in names and k not in alerts[market] and type(scores[k]) is int and scores[k]>0),key=lambda k:-scores[k])[:5]
        payload=dict(items=items,end=stats['end'],top=[[k,names[k],scores[k]] for k in top])
        (folder/'watch.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')))
        page=folder/'index.html'
        flag=' data-top' if top else ''
        page.write_text(page.read_text().replace('</head>',f'<script defer{flag} src="/watch.js"></script></head>',1))
