"""Publish only products with an original, reviewed buying note."""
import json
import re
import shutil
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit
from build_seo import GTM_HEAD, GTM_BODY
from price_history import historical_block

ROOT = Path(__file__).parent
BASE = 'https://www.newestpicks.com'
NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
DATE = '2026-12-19'


UPDATED = {'B0CLDRS18S','B0F8BR2H6Z','B0DJMP6T3N','B0DLHGL25T'}
UPDATED_PATHS = {'/', '/br/', '/models/', '/br/modelos/'} | {
    ('/br/produto/' if key in {'B0CLDRS18S','B0F8BR2H6Z'} else '/product/')+key.lower()+'/' for key in UPDATED
}


def notes(br):
    rows = {}
    for line in (ROOT / ('modelos-br.txt' if br else 'model-notes.txt')).read_text().splitlines():
        key, name, question, fit, check, other = line.split('|')
        assert re.fullmatch('[A-Z0-9]{10}', key) and key not in rows and len(fit+check)>190
        rows[key] = (name, question, fit, check, other)
    assert len(rows)>=(25 if br else 29) and len({r[1] for r in rows.values()})==len(rows)
    return rows


def route(key,br):
    return ('/br/produto/' if br else '/product/')+key.lower()+'/'


def metadata(body,title,desc):
    assert len(title)<=60
    body=re.sub(r'<title>.*?</title>',lambda m:'<title>'+e(title)+'</title>',body,count=1)
    for field in ['name="description"','property="og:description"','name="twitter:description"',
                  'property="og:title"','name="twitter:title"']:
        value=e(title if 'title' in field else desc)
        body=re.sub('(<meta '+field+' content=")[^"]*"',lambda m:m[1]+value+'"',body)
    return body


def publish(dest):
    for name in ('shopper.js','shopper.css','price-history.css'):
        shutil.copyfile(ROOT/name,dest/name)
    ET.register_namespace('',NS[1:-1])
    sm=ET.parse(dest/'sitemap.xml')
    listed={n.findtext(NS+'loc'):n for n in sm.getroot()}
    def include(path):
        url=BASE+path
        stamp_date=DATE
        if path in ('/','/br/','/models/','/br/modelos/','/videos/','/br/videos/','/amazon-deal-calculator/','/product/b07qcqnkg7/','/product/b0c14m5hr9/','/product/b0cxpxzkb7/','/product/b0fwjffrjh/'):
            stamp_date='2026-12-20'
        if url not in listed:
            node=ET.SubElement(sm.getroot(),NS+'url')
            ET.SubElement(node,NS+'loc').text=url
            ET.SubElement(node,NS+'lastmod')
            listed[url]=node
        stamp=listed[url].find(NS+'lastmod')
        if stamp is None: stamp=ET.SubElement(listed[url],NS+'lastmod')
        stamp.text='2026-12-22' if path in UPDATED_PATHS else stamp_date
    def put(path,content):
        include(path)
        file=dest/path.strip('/')/'index.html'
        file.parent.mkdir(exist_ok=True,parents=True)
        file.write_text(content)
    def get(path):
        return (dest/path.strip('/')/'index.html').read_text()

    campaigns=json.loads((dest/'social-campaigns.json').read_text())
    for br in (False,True):
        models=notes(br)
        home='/br/' if br else '/'
        hub='/br/modelos/' if br else '/models/'
        lang='pt-BR' if br else 'en-US'
        def t(pt,en):return pt if br else en
        catalog=json.loads((dest/home.strip('/')/'catalogo.json').read_text())
        rows={r['id' if br else 'asin']:r for r in (catalog if br else catalog['items'])}
        notice=t('Como associado da Amazon, ganho com compras qualificadas. Confira vendedor, frete e preço atual na loja.',
                 'As an Amazon Associate I earn from qualifying purchases. Check the current price, seller and delivery terms on Amazon.')
        nav=f'''<nav><div class="wrap"><a class="brand" href="{home}">Newest<span>Picks</span></a>
<a href="{hub}">{t('Modelos','Models')}</a><a href="{t('/br/cupons/','/amazon-coupons/')}">{t('Cupons','Coupons')}</a>
<a href="{t('/?market=us','/br/')}">{t('US','BR')}</a></div></nav>'''
        def layout(path,title,desc,body,image,detail=False):
            assert len(title)<=60
            url=BASE+path
            schema={'@context':'https://schema.org','@type':'Article' if detail else 'CollectionPage',
                    'headline':title,'name':title,'url':url,'description':desc,'image':image,
                    'inLanguage':lang,'dateModified':'2026-12-22' if path in UPDATED_PATHS else ('2026-12-20' if not detail else DATE),'author':{'@type':'Organization','name':'NewestPicks'}}
            extras='<link rel="stylesheet" href="/np-mobile-buy.css"><script defer src="/np-mobile-buy.js"></script>' if detail else ''
            return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="index,follow"><link rel="canonical" href="{url}">
<link rel="icon" type="image/png" sizes="96x96" href="/favicon.png"><meta property="og:url" content="{url}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{e(image)}"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/choices.css"><link rel="stylesheet" href="/price-history.css">{extras}{GTM_HEAD}<script src="/affiliate-analytics.js" defer></script><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script></head>
<body>{GTM_BODY}{nav}<main class="wrap">{body}</main><footer><div class="wrap"><p>{notice}</p><a href="/affiliate-disclosure/">{t('Afiliados','Affiliate disclosure')}</a> · <a href="/privacy/">{t('Privacidade','Privacy')}</a></div></footer><script src="/pinterest-web.js" defer></script></body></html>'''
        from video_topics import publish as publish_topics
        publish_topics(br,rows,models,layout,put)
        cards=[]
        for key,(name,question,fit,check,other) in models.items():
            d=rows[key]
            assert d['img'] and d.get('affiliate' if br else 'imageAuthorized') and '/dp/'+key in d['url']
            path=route(key,br)
            img=e(d['img'])
            amount=d.get('price') if br else d.get('historicalPrice',{}).get('amountCents')
            record=historical_block(d,br)
            compare=''
            if amount:
                compare=f'''<div class="np-compare" data-check-price="{amount}">
<label for="np-total">{t('Quanto ficou com o frete e o cupom? (R$)','Total after shipping and coupons (USD)')}</label>
<input id="np-total" type="text" inputmode="decimal" autocomplete="off" maxlength="12" placeholder="{t('Ex. 249,90','e.g. 49.95')}">
<button type="button">{t('Comparar com o registro','Compare with past price')}</button><output for="np-total" aria-live="polite"></output></div>'''
            previous=d.get('previousObservation')
            if previous:
                when=datetime.fromisoformat(previous['checkedAt'].replace('Z','+00:00')).strftime('%b %d, %Y')
                compare+=f'<p>Earlier observation on {when} — ${previous["amountCents"]/100:,.2f}.</p>'
            topic=f'''<section class="np-notes"><h2>{e(question)}</h2><p>{e(fit)}</p><p>{e(check)}</p>{compare}
<div class="np-paths"><a href="{route(other,br)}">{t('Veja também','Also worth a look')} • {e(models[other][0])}</a>
<a href="{hub}">{t('Ver todos os modelos','All model guides')}</a></div></section>'''
            if not br and key in {'B0G8ZPL1MH','B089F7N4XF','B0CF88RN17','B0D5N9L8XC'}:
                replacement={'B0G8ZPL1MH':('/tools-deals/','Browse tools'),
                             'B089F7N4XF':('/choose/oral-b-io-refill-pack-size/','Compare brush head pack sizes'),
                             'B0CF88RN17':('/choose/steamer-for-travel/','Check travel requirements'),
                             'B0D5N9L8XC':('/comparisons/airpods-pro-3-vs-beats-solo-4/','Compare in-ear and on-ear options')}[key]
                topic=re.sub(r'<a href="/product/[^"]+">[^<]+</a>',f'<a href="{replacement[0]}">{replacement[1]}</a>',topic)
            if key=='B0CLDRS18S':
                topic=re.sub(r'<a href="/br/produto/[^"]+">[^<]+</a>', '<a href="/br/#/catalogo?q=aspirador">Comparar outros aspiradores</a>',topic)
            if key in {'B07QCQNKG7','B0C14M5HR9','B0CXPXZKB7','B0FWJFFRJH'}:
                topic=re.sub(r'<a href="/product/[^"]+">[^<]+</a>', '<a href="/amazon-coupons/">Explore coupon codes</a>',topic)
            if not br and amount and not d.get('historicalPrice',{}).get('code'):
                topic=topic.replace('<a href="/models/">',f'<a href="/amazon-deal-calculator/?model={key}">Check a coupon with this past price</a><a href="/models/">')
            title=name+t(' | Guia de compra',' | Buying guide')
            if len(title)>60: title=name
            desc=name+' — '+question+' '+fit.split('. ')[0].rstrip('.')+'.'
            if len(desc)>165:desc=name+' — '+question+' '+t('Compare o preço registrado e confira a versão antes da compra.','Check the exact version and compare costs before buying.')
            if not amount:
                desc=name+' — '+question+' Check the version and the latest price on Amazon.'
            if br:
                assert d['store']=='amazon'
                body=f'''<section class="np-offer"><img src="{img}" alt="{e(name)}" width="380" height="270" fetchpriority="high" referrerpolicy="no-referrer">
<div><small>Amazon Brasil</small><h1>{e(name)}</h1>{record}<a class="shop merchant" href="{e(d["url"])}" target="_blank" rel="sponsored nofollow noopener" data-affiliate="true" data-store="amazon" data-product-id="{key}">Ver na Amazon Brasil ↗</a>
<p class="note">Link de afiliado. Confira o preço atual na loja.</p><a href="/br/#/produto/{key}">Ver ficha e similares no catálogo</a></div></section>'''
                html=layout(path,title,desc,body+topic,d['img'],True)
            else:
                html=get(path)
                assert 'noindex,follow' in html and 'np-product-detail' in html
                html=metadata(html.replace('noindex,follow','index,follow',1),title,desc)
                html=re.sub(r'<h1>.*?</h1>',lambda m:'<h1>'+e(name)+'</h1>',html,count=1)
                idx=html.index('</section>',html.index('np-product-detail"'))+10
                html=html[:idx]+topic+html[idx:]
            put(path,html)
            cards.append(f'''<a class="np-card" href="{path}"><img src="{img}" width="200" height="142" loading="lazy" alt="" referrerpolicy="no-referrer"><strong>{e(name)}</strong><span>{e(question)}</span>{record}</a>''')
        title=t('Amazon Brasil | Compare modelos e preços registrados','Amazon US | Compare models and past prices')
        desc=t('Confira a voltagem, o tamanho e a compatibilidade de cada modelo. Compare o total no carrinho com os preços registrados em reais.',
               'Check dimensions, compatibility and running costs. Compare the total in your cart with dated price records for selected US models.')
        more=t('<a href="/br/#/catalogo?store=amazon">Todos da Amazon Brasil</a><a href="/br/#/catalogo?store=ml">Mercado Livre</a><a href="/br/comparar-precos/">Calcular frete e desconto</a>',
               '<a href="/#/all">Browse all products</a><a href="/comparisons/">Head-to-head comparisons</a><a href="/amazon-deal-calculator/">Calculate savings</a>')
        more+=t('<a href="/br/videos/">Produtos dos vídeos</a>','<a href="/videos/">Shop by video topic</a>')
        body=f'''<h1>{t('Qual modelo comprar na Amazon Brasil?','Which model fits your needs?')}</h1><p class="lead">{desc}</p><div class="np-paths">{more}</div><div class="np-models">{"".join(cards)}</div>'''
        put(hub,layout(hub,title,desc,body,rows[next(iter(models))]['img']))
        include(home)
        # Also link the original interactive detail routes to their exact model notes.
        homefile=dest/home.strip('/')/'index.html'
        homefile.write_text(homefile.read_text().replace('</head>','<meta name="np-models" content="'+' '.join(models)+'"></head>',1))
        if br:
            for item in campaigns['products']:
                key=item['productId']
                if item['market']=='BR' and key in models:
                    item['landingUrl']=BASE+route(key,True)
                    for channel,link in item['links'].items():
                        item['links'][channel]=item['landingUrl']+'?'+urlsplit(link).query
            for file in (dest/'br/escolhas').glob('*/index.html'):
                content=file.read_text()
                for key in models:
                    content=content.replace('href="/br/#/produto/'+key+'"','href="'+route(key,True)+'"')
                file.write_text(content)
    (dest/'social-campaigns.json').write_text(json.dumps(campaigns,ensure_ascii=False,separators=(',',':')))
    articles={
    '/comparisons/owala-freesip-vs-hydrojug-traveler/':(
        'Owala FreeSip vs HydroJug Traveler | 24 oz or 40 oz?',
        'The HydroJug holds 16 oz more. Compare full carrying weight, one-handed drinking and bag fit before choosing the 24 oz FreeSip or 40 oz Traveler.',
        'How often will you need a refill?',
        'For a 72 oz day, start with a full bottle. The 24 oz FreeSip needs two refills. The 40 oz Traveler needs one refill of 32 oz. If your nearest fountain is a long walk from your desk, that difference can matter.',
        'For a commute, weigh the extra 16 oz of water against the time saved. It adds about a pound before accounting for either container. For a middle size, look at the <a href="/product/b085dvnhhk/">32 oz FreeSip</a>.'),
    '/comparisons/airpods-pro-3-vs-beats-solo-4/':(
        'AirPods Pro 3 vs Beats Solo 4 | Noise, fit and cables',
        'AirPods Pro 3 offer in-ear noise cancellation. Beats Solo 4 sit on your ears and support wired listening. Compare fit for flights, work and commuting.',
        'Which pair works with the device you use most?',
        'For a seatback screen with a headphone jack, the Solo 4 wired option is useful. For a crowded train where reducing background sound matters more, start with the AirPods Pro 3 and check ear-tip fit.',
        'If you wear glasses, try the headband with them on and check pressure at the temples. If you dislike a sealed ear tip, decide that before paying extra for in-ear noise cancellation.'),
    '/shopping/usb-c-chargers/':(
        'USB-C charger guide | Power for two devices at once',
        'Compare USB-C chargers by the output per port when two devices charge together. Work through a 45 W laptop and 20 W phone example before buying.',
        'Will a 65 W charger handle a laptop and phone?',
        'For a laptop that needs 45 W and a phone that accepts 20 W, look for a simultaneous 45 W + 20 W allocation. A charger rated 65 W on one port may use a different split with two devices attached.',
        'Check the output table for the exact pair of ports. If the split is 30 W + 30 W, the laptop gets up to 30 W even if the phone uses only 20 W. Verify your device protocols and cable rating too.')}
    for path,(title,desc,question,answer,tip) in articles.items():
        html=metadata(get(path),title,desc)
        html=re.sub(r'("dateModified":\s*")[^"]+',lambda m:m[1]+DATE,html)
        idx=html.index('</section>',html.index('id="product-picks"') if 'id="product-picks"' in html else html.index('<main'))+10
        block=f'<section class="np-notes"><h2>{question}</h2><p>{answer}</p><p>{tip}</p><a href="/amazon-deal-calculator/">Compare the delivered prices →</a></section>'
        put(path,html[:idx]+block+html[idx:])
    path='/amazon-deal-calculator/'
    html=get(path)
    # Only allow known model IDs. The browser never receives a price via query parameters.
    data={r['asin']:r.get('historicalPrice',{}) for r in json.loads((dest/'catalogo.json').read_text())['items']}
    options=[]
    for key,(name,*_) in notes(False).items():
        price=data[key]
        if not price.get('amountCents') or price.get('code'):continue
        cents=price['amountCents']
        day=price.get('observationDayUTC') or datetime.fromisoformat(price['checkedAt'].replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).date().isoformat()
        options.append(f'<option value="{key}" data-cents="{cents}">{e(name)} · ${cents/100:.2f} · {day[:10]}</option>')
    assert options and '<!-- model-options -->' in html
    html=html.replace('<!-- model-options -->',''.join(options))
    marker='<section class="panel calculator-checklist">'
    assert marker in html
    put(path,html.replace(marker,'''<section class="np-more"><h2>What are you comparing?</h2>
<div class="np-paths"><a href="/models/">Check past prices by model</a><a href="/amazon-coupons/">Browse coupon codes</a>
<a href="/comparisons/owala-freesip-vs-hydrojug-traveler/">Compare bottles</a>
<a href="/comparisons/airpods-pro-3-vs-beats-solo-4/">Compare headphones</a></div></section>'''+marker))
    sm.write(dest/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    for file in dest.rglob('index.html'):
        html=file.read_text()
        if '<main' in html and '/affiliate-analytics.js' in html:
            file.write_text(html.replace('</head>','<link rel="stylesheet" href="/shopper.css"><script src="/shopper.js" defer></script></head>',1))
    print('Published',len(notes(False))+len(notes(True)),'model guides and 2 directories, sitemap URLs:',len(listed))