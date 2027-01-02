"""Small, on-demand product lookups for the comparison drawer."""
import json, re, shutil, subprocess
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path(__file__).parent

def bucket(key):
    return str(sum((i+1)*ord(c) for i,c in enumerate(key))%96)

def record(row,br):
    key=row['id' if br else 'asin']
    if not re.fullmatch(r'[A-Za-z0-9_-]{3,42}',key) or not row.get('img'):return
    if not br and not (row.get('imageAuthorized') and row.get('enabled')):return
    ml=br and row.get('store')=='ml'
    url=row.get('url','')
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname:return
    if ml:
        if not any(u.hostname==h or u.hostname.endswith('.'+h) for h in ('mercadolivre.com.br','mercadolivre.com','meli.la')):return
    else:
        host,tag=('www.amazon.com.br','newestpicks-20') if br else ('www.amazon.com','newestpicks20-20')
        if u.hostname!=host or u.path.rstrip('/')!='/dp/'+key or parse_qs(u.query).get('tag')!=[tag]:return
    data=dict(name=row['t'],img=row['img'],url=url,store='ml' if ml else 'amazon',affiliate=bool(row.get('affiliate')) if br else True)
    if row.get('imgExpiry'):data['expires']=row['imgExpiry']
    if br:
        amount=row.get('price') if row.get('priceBasis')!='amazon_api' else None
        date=row.get('date')
    else:
        p=row.get('historicalPrice') or {}
        amount=p.get('amountCents')
        date=p.get('checkedAt')
        if date:date=datetime.fromisoformat(date.replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).strftime('%b %d, %Y')
        if p.get('observationDayUTC'):date=p['observationDayUTC'][:10]+' UTC'
        if p.get('code'):data['conditional']=True
    if date and isinstance(amount,int) and amount>0:data.update(cents=amount,date=date)
    return data

def publish(root):
    for name in ('compare.js','compare.css'):
        shutil.copyfile(ROOT/name,root/name)
    subprocess.run(['node',str(ROOT/'compare-test.cjs')],check=True)
    ids_by_market={}
    for br in [False,True]:
        folder=root/'br' if br else root
        raw=json.loads((folder/'catalogo.json').read_text())
        batches=[{} for _ in range(96)]
        for row in raw if br else raw['items']:
            info=record(row,br)
            if not info:continue
            key=row['id' if br else 'asin']
            batches[int(bucket(key))][key]=info
        # Editorial guides sometimes have an exact listing but no licensed image.
        # Keep the original name and purchase link. Never borrow another model's photo.
        if not br:
            missing=0
            for article in json.loads((ROOT/'editorial.json').read_text()):
                if not article.get('products'):continue
                guide=(root/article['section']/article['slug']/'index.html').read_text()
                for name,key in article['products']:
                    assert re.fullmatch('[A-Z0-9]{10}',key)
                    batch=batches[int(bucket(key))]
                    url='https://www.amazon.com/dp/'+key+'?tag=newestpicks20-20'
                    assert url in guide
                    if key not in batch:
                        batch[key]=dict(name=name,url=url,store='amazon',affiliate=True)
                        missing+=1
            print('Exact editorial listings without catalog images:',missing)
        ids_by_market[br]={key for batch in batches for key in batch}
        out=folder/'compare-data'
        out.mkdir(exist_ok=True)
        for i,b in enumerate(batches):
            (out/f'{i}.json').write_text(json.dumps(b,ensure_ascii=False,separators=(',',':')))
        print('Comparison lookup',folder,sum(map(len,batches)),'items in 96 lazy chunks')
        home=folder/"index.html"
        home.write_text(shopping_form(home.read_text(),br,raw if br else raw["items"]))
    count=0
    for page in root.rglob('index.html'):
        doc=page.read_text()
        if not any(k in doc for k in ('id="brand-hero"','class="np-product-detail','np-product-detail">','class="np-offer"','class="quick-buy exact-models"','class="shop-product"','class="find-card"','class="choice-products"','class="np-category-grid"','class="np-topic-buy"')):continue
        if 'data-model="' in doc and 'class="quick-buy-row"' in doc:
            for code in re.findall(r'class="quick-buy-row" data-model="([A-Z0-9]+)"',doc):
                assert code in ids_by_market[page.relative_to(root).parts[0]=="br"],(page,code)
        doc=doc.replace('</head>','<link rel="stylesheet" href="/compare.css"><script defer src="/compare.js"></script></head>',1)
        page.write_text(doc)
        count+=1
    print('Comparison enabled on',count,'pages')

def shopping_form(doc,br,rows):
    from html import escape as e
    from commercial_finds import amount
    from collections import Counter
    def t(pt,en):return pt if br else en
    caps=[50,100,500] if br else [10,25,50,100,200]
    categories=Counter()
    for row in rows:
        if not row.get('cat') or not row.get('img') or (not br and not row.get('enabled')):continue
        cat=row['cat']
        categories[cat,0]+=1
        n=amount(row,br)
        if n:
            for cap in caps:
                if n<=cap*100:categories[cat,cap]+=1
    options=''
    for cat in sorted(set(k for k,v in categories),key=lambda k:-categories[k,0]):
        mask=','.join(str(cap) for cap in caps if categories[cat,cap])
        label=cat if br else cat.replace('-',' ').title()
        options+=f'<option value="{e(cat)}" data-caps="{mask}">{e(label)}</option>'
    budgets=''.join(f'<option value="{v}">{t("Até R$ ","Up to $")}{v}</option>' for v in caps)
    title=t('Achadinhos da Amazon e Mercado Livre','Amazon deals, coupons & everyday finds')
    block=f'''<header class="nc-hero"><div><h1>{title}</h1><p>{t("Escolha até três produtos e compare o total com frete e desconto.","Pick up to three products and compare totals with shipping and discounts.")}</p></div>
<form id="nc-shop" hidden><label>{t("Categoria","Category")}<select name="cat"><option value="">{t("Todas","All categories")}</option>{options}</select></label><label>{t("Preço registrado","Past price")}<select name="budget"><option value="">{t("Qualquer valor","Any price")}</option>{budgets}</select></label><button type="submit">{t("Ver produtos","Shop now")} →</button></form></header>'''
    return re.sub(r'<header><h1>.*?</h1><p>.*?</p></header>',lambda m:block,doc,count=1,flags=re.S)
