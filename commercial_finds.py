"""Commercial landing pages from existing public catalog records.

No invented present-day offers, extra image sources, or merchant feed imports.
New collections do not repeat records explicitly marked as lacking reuse permission.
Amazon prices remain on the existing dated research surfaces; new collection cards
link to the exact Amazon listing to check its current price.
"""
from datetime import date, datetime, timezone
from collections import defaultdict, deque
from html import escape as esc
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import json
import re
import unicodedata
from xml.etree import ElementTree as ET
from market_tools import stock_alerts
from retention import controls, assets, saved_route

BASE = 'https://www.newestpicks.com'
PAGE_SIZE = 36
MAX_PAGES = 3
CSS = '''
:root{--pine:#07513e;--gold:#ffce52;--muted:#52665d;--border:#d6e4dc}*{box-sizing:border-box}body{margin:0;background:#f2f6f3;color:#18382e;font:15px/1.45 system-ui,sans-serif}a{color:inherit}a:focus-visible{outline:3px solid #a15c00;outline-offset:3px}.find-nav{background:#064737;color:white;position:sticky;top:0;z-index:5}.find-nav-inner,.find-wrap{width:min(1260px,calc(100% - 28px));margin:auto}.find-nav-inner{display:flex;align-items:center;gap:16px;min-height:60px;flex-wrap:wrap;padding:8px 0}.find-logo{font-size:23px;font-weight:850;text-decoration:none;letter-spacing:-.7px}.find-nav-inner a:not(.find-logo){font-weight:650;text-decoration:none;font-size:14px}.find-nav-inner .market-switch{margin-left:auto}.find-wrap{padding:24px 0 40px}.find-wrap h1{font-size:clamp(27px,4vw,42px);line-height:1.08;letter-spacing:-1.7px;margin:0 0 8px;color:var(--pine)}.find-intro{max-width:78ch;margin:0 0 12px;color:var(--muted)}.find-chips{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0}.find-chips a,.find-pages a,.find-pages strong{display:inline-flex;align-items:center;min-height:42px;padding:7px 13px;border:1px solid #bad4c7;border-radius:9px;background:white;color:var(--pine);font-weight:700;text-decoration:none}.find-chips a:hover,.find-pages a:hover{background:#e1f1e8}.find-chips a[aria-current],.find-pages strong{background:var(--pine);color:white}.find-meta{font-size:13px;color:var(--muted);margin:10px 0}.find-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}.find-card{background:white;border:1px solid var(--border);border-radius:13px;overflow:hidden;display:flex;flex-direction:column;min-width:0}.find-card:hover{border-color:#8bb9a7;box-shadow:0 4px 14px #123b2610}.find-photo{display:block;aspect-ratio:1.1;background:white}.find-photo img{width:100%;height:100%;object-fit:contain;padding:12px}.find-content{padding:11px;display:flex;flex-direction:column;flex:1;gap:7px}.find-store{font-size:11px;color:#26644c;text-transform:uppercase;font-weight:800;letter-spacing:.035em}.find-name{font-size:15px;line-height:1.3;font-weight:750;text-decoration:none;margin:0;overflow-wrap:anywhere}.find-name:hover{text-decoration:underline}.find-record{font-size:12px;color:#56685f;margin:0}.find-price{font-size:19px;color:#07513e;font-weight:800}.find-buy{display:flex;justify-content:center;align-items:center;min-height:44px;background:var(--gold);color:#253226;font-weight:800;text-decoration:none;border-radius:8px;padding:8px;text-align:center;margin-top:auto}.find-buy:hover{background:#f7b923}.find-pages{display:flex;justify-content:center;gap:8px;flex-wrap:wrap;margin:20px 0}.find-foot{border-top:1px solid var(--border);padding-top:16px;font-size:13px;color:var(--muted)}.find-note{background:white;padding:14px;border:1px solid var(--border);border-radius:10px;margin:22px 0}.find-note h2{margin:0 0 5px;font-size:19px}.find-note p{margin:0}.find-card .find-date{font-size:11px;color:#536d5f}.find-source{font-size:12px;color:#315d4e}.find-record s{margin-left:5px;font-size:12px}.find-record b{margin-left:5px;color:#a12732;font-size:12px}@media(max-width:1050px){.find-grid{grid-template-columns:repeat(4,minmax(0,1fr))}}@media(max-width:750px){.find-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:510px){.find-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.find-photo img{padding:9px}.find-content{padding:9px}.find-name{font-size:14px}.find-buy{font-size:13px}.find-nav-inner{gap:12px}.find-logo{font-size:20px}}
'''
HOME_CSS = '''
.np-shop #brand-hero.np-cover{margin-top:16px}.np-cover .np-commercial-chips{display:flex;flex-wrap:wrap;gap:7px;margin:10px 0 14px}.np-cover .np-commercial-chips a{display:inline-flex;align-items:center;padding:9px 13px;min-height:42px;border:1px solid #cadfd3;border-radius:10px;background:#fff;color:#07513e;text-decoration:none;font-weight:750;font-size:14px}.np-cover .np-commercial-chips a:first-child{background:#07513e;color:white}.np-cover #featured-strip{width:100%;margin:10px 0 24px}.np-cover .pick-row{margin-top:8px}.np-cover .pick-links{margin-top:16px}.np-cover .np-collection-title{font-size:22px;margin:12px 0 4px}.np-cover .np-deal-teasers{display:none}.np-shop .np-scroll>a{white-space:nowrap}
'''

def day_value(row, br):
    raw = row.get('date') if br else (row.get('historicalPrice') or {}).get('observationDayUTC') or (row.get('historicalPrice') or {}).get('checkedAt')
    try:
        return datetime.strptime(raw[:10], '%d/%m/%Y' if br and '/' in raw else '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None

def normalized(s):
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFKC', s).casefold()))

def family_key(title, br):
    key=normalized(title)
    if not br:return key
    key=''.join(c for c in unicodedata.normalize('NFKD',key) if not unicodedata.combining(c))
    key=re.sub(r'\buniv\b','universitario',key)
    # Merge only simple color variants; keep quantity, dimensions, brand and model.
    key=re.sub(r'\b(?:cor\s+)?(?:branco|branca|preto|preta|azul|vermelho|vermelha|cinza|rosa|verde|amarelo|amarela|multicolor|grafite|pistache|prata|dourado|dourada|black|white|blue|pink|titanium)\b',' ',key)
    # Exact observed models whose seller titles use different feature wording.
    # Only merge the same hardware model, not adjacent model numbers.
    if 'kabum' in key and 'aspirador' in key and re.search(r'\bk800\s+pro\b',key):
        return 'kabum aspirador k800 pro'
    if 'logitech' in key and 'webcam' in key and re.search(r'\bbrio\s+500\b',key):
        return 'logitech webcam brio 500'
    return ' '.join(key.split())

def diverse_budget(records, cap):
    groups=defaultdict(lambda:defaultdict(deque))
    def priority(pair):
        stamp,r=pair
        v=amount(r,True)
        ref=r.get('reference')
        saving=(ref-v)/ref if type(ref) is int and ref>v else 0
        return (-stamp.toordinal(),-saving,v,r['id'])
    # Mix product categories within each day. A small budget is not a list
    # of the very cheapest stationery items; preserve freshness first.
    for d,r in sorted(records,key=priority):
        if r['store']=='ml' and amount(r,True)<=cap*100:
            groups[d][r.get('cat') or 'Outros'].append((d,r))
    chosen=[]
    for d in sorted(groups,reverse=True):
        queues=sorted(groups[d].values(),key=lambda q:priority(q[0]))
        while queues:
            for q in queues:
                chosen.append(q.popleft())
                if len(chosen)==PAGE_SIZE:return chosen
            queues=[q for q in queues if q]
    return chosen

def amount(row, br):
    val = row.get('price') if br else (row.get('historicalPrice') or {}).get('amountCents')
    return val if type(val) is int and val > 0 else None

def select(rows, br, now):
    seen_ids, seen_titles, seen_urls, seen_images = set(), set(), set(), set()
    keyname = 'id' if br else 'asin'
    warnings = stock_alerts('BR' if br else 'US')
    candidates = []
    for r in rows:
        key = r.get(keyname)
        stamp = day_value(r, br)
        if not key or key in warnings or not stamp or stamp > now or not amount(r, br):
            continue
        if not r.get('img') or r.get('imgExpiry') or r.get('linkOnly') or r.get('imageReusePermission') == 'not established':
            continue
        if br and (not r.get('affiliate') or r.get('kind') != 'product' or r.get('priceBasis') == 'amazon_api'):
            continue
        if not br and (not r.get('enabled') or not r.get('imageAuthorized')):
            continue
        title = normalized(r.get('t',''))
        link = r.get('url','')
        u = urlsplit(link)
        ml = br and r.get('store') == 'ml'
        if u.scheme != 'https' or not title:
            continue
        if ml:
            if u.hostname not in ('meli.la','www.mercadolivre.com.br','mercadolivre.com.br','produto.mercadolivre.com.br'):continue
        else:
            expected = 'www.amazon.com.br' if br else 'www.amazon.com'
            expected_tag = 'newestpicks-20' if br else 'newestpicks20-20'
            if u.hostname != expected or parse_qs(u.query).get('tag') != [expected_tag] or u.path.upper() != '/DP/'+key.upper():continue
        candidates.append((stamp, r))
    # Rank by dated observation, then value band and product ID; do not claim sales rank.
    candidates.sort(key=lambda p:(-p[0].toordinal(),amount(p[1],br),p[1][keyname]))
    unique=[]
    for stamp,r in candidates:
        key=r[keyname];title=family_key(r['t'],br);url=r['url']; img=r['img']
        if key in seen_ids or title in seen_titles or url in seen_urls or img in seen_images:continue
        seen_ids.add(key);seen_titles.add(title);seen_urls.add(url);seen_images.add(img);unique.append((stamp,r))
    return unique

def money(v):
    return 'R$ '+format(v/100, ',.2f').translate(str.maketrans(',.','.,'))

def card(root, stamp, r, br, now, eager=False, watches=()):
    key=r['id' if br else 'asin']; ml=br and r['store']=='ml'
    title=r['t']; url=r['url']; store='Mercado Livre' if ml else ('Amazon Brasil' if br else 'Amazon')
    route=('/br/produto/' if br else '/product/')+key.lower()+'/'
    if not (root/route.strip('/')/'index.html').is_file():
        route=('/br/#/produto/' if br else '/#/deal/')+key
    shown=stamp.strftime('%d/%m/%Y' if br else '%b %d, %Y')
    rec= ('Registro de preço: ' if br else 'Price record: ')+shown
    age=(now-stamp).days
    recent=(' · últimos 7 dias' if br else ' · within 7 days') if age<=7 else ''
    # Do not expand Amazon price/discount claims beyond existing research pages.
    price=''
    if ml:
        n=amount(r,br); ref=r.get('reference')
        price=f'<p class="find-record"><span class="find-price">{money(n)}</span>'
        if type(ref) is int and ref>n:
            pct=min(99,round(100*(ref-n)/ref))
            price+=f'<s aria-label="Referência {money(ref)}">{money(ref)}</s><b>−{pct}%</b>'
        from br_price_sources import credit_html
        credit=credit_html(r)
        price+='</p><span class="find-date">Valor registrado; não é preço atual.</span>'+ (f'<span class="find-source">{credit}</span>' if credit else '')
    cta=('Ver no '+store if ml else 'Ver preço na Amazon') if br else 'Check price on Amazon'
    actions=controls(key,title,route,br,key in watches)
    return f'''<article class="find-card" data-find-id="{esc(key)}" data-record-date="{stamp.isoformat()}"><a class="find-photo" href="{esc(route)}"><img width="240" height="220" loading="{'eager' if eager else 'lazy'}" decoding="async" src="{esc(r['img'])}" alt="{esc(title)}" referrerpolicy="no-referrer"></a><div class="find-content"><span class="find-store">{store}</span><h2 class="find-name"><a href="{esc(route)}">{esc(title)}</a></h2><p class="find-record">{rec}{recent}</p>{price}<a class="find-buy" href="{esc(url)}" data-store="{'ml' if ml else 'amazon'}" data-product-id="{esc(key)}" data-affiliate="true" rel="sponsored nofollow noopener" target="_blank">{cta} ↗</a>{actions}</div></article>'''

def collection(root, route, rows, br, now, page_no=1, total_pages=1, budget=None):
    base='br/achadinhos/' if br else 'finds/'
    path=route if page_no==1 else route+f'pagina/{page_no}/' if br else route+f'page/{page_no}/'
    home='/br/' if br else '/'
    coupon='/br/cupons/' if br else '/amazon-coupons/'
    hub='/'+base
    record='/br/precos-registrados/' if br else '/price-checks/'
    market='pt-BR' if br else 'en-US'
    heading=('Achadinhos até R$ '+str(budget)) if budget else ('Achadinhos da Amazon e Mercado Livre' if br else 'Amazon finds: recently recorded products')
    if page_no>1:heading+=(' — Página ' if br else ' — Page ')+str(page_no)
    desc=('Confira produtos com preços registrados, veja a data e confirme o valor final na loja. Seleção por registros recentes.' if br else 'Discover Amazon products ordered by the latest dated price records. Compare models, check the current price and browse coupons.')
    if budget:desc=f'Mercado Livre: seleção de produtos com valor registrado de até R$ {budget}. Confirme o preço atual e o frete antes de comprar.'
    notice=('Como associado da Amazon, ganho com compras qualificadas. Podemos receber comissão pelas compras no Mercado Livre.' if br else 'As an Amazon Associate I earn from qualifying purchases.')
    intro=('Os achadinhos aparecem por data de registro mais recente. Um registro antigo não garante desconto vigente. Consulte o preço, o frete e o estoque na loja.' if br else 'Browse our newest dated records first. Products are not ranked by sales or guaranteed live discounts. Check the price, seller and availability on Amazon before ordering.')
    if budget:intro=f'Produtos do Mercado Livre que custavam até R$ {budget} na data registrada, sem presumir o preço atual. Compare o valor final e o frete.'
    cats=([('Todos os achadinhos',hub),('Até R$ 50','/br/achadinhos/ate-50/'),('Até R$ 100','/br/achadinhos/ate-100/'),('Até R$ 200','/br/achadinhos/ate-200/'),('Casa e cozinha','/br/ofertas/casa-e-cozinha/'),('Informática','/br/ofertas/informatica/'),('Cupons Amazon',coupon)] if br else [('Newest finds',hub),('Under $25','/deals-under-25/'),('Under $50','/deals-under-50/'),('Kitchen','/kitchen-deals/'),('Tech','/electronics-deals/'),('Home','/home-deals/'),('Coupons',coupon)])
    chips=''.join(f'<a href="{u}"'+(' aria-current="page"' if u=='/'+path else '')+f'>{esc(n)}</a>' for n,u in cats)
    pager=[]
    for n in range(1,total_pages+1):
        dest='/'+route if n==1 else '/'+route+('pagina/' if br else 'page/')+str(n)+'/'
        pager.append(f'<strong aria-current="page">{n}</strong>' if n==page_no else f'<a href="{dest}">{n}</a>')
    nav=f'<nav class="find-pages" aria-label="{"Páginas de produtos" if br else "Product pages"}">{"".join(pager)}</nav>' if total_pages>1 else ''
    watches=json.loads((root/('br/watch.json' if br else 'watch.json')).read_text())['items']
    html_cards=''.join(card(root,stamp,r,br,now,i<4,watches) for i,(stamp,r) in enumerate(rows))
    follow=f'<div class="find-follow"><a href="{esc(saved_route(br))}" data-np-saved-count>{"Seus favoritos" if br else "Your saved products"}</a><a href="{home}?market={"br" if br else "us"}&amp;watch=1" data-np-shortcut="watch">{"Acompanhar preços" if br else "Track prices"}</a><a href="{home}{"achadinhos.xml" if br else "daily-finds.xml"}">RSS</a></div>'
    count_recent=sum((now-s).days<=7 for s,_ in rows)
    stats=(f'{len(rows)} produtos nesta página · {count_recent} registros dos últimos 7 dias' if br else f'{len(rows)} products on this page · {count_recent} records from the last 7 days')
    if not rows:html_cards='<p>'+('Nenhum registro disponível nesta faixa. Consulte outras categorias.' if br else 'No records in this selection yet. Browse other categories.')+'</p>'
    title=(('Achadinhos' if br else 'Amazon Finds')+(' – Página ' if br else ' – Page ')+str(page_no)+' | NewestPicks') if page_no>1 else heading+' | NewestPicks'
    canonical=BASE+'/'+path
    schema={'@context':'https://schema.org','@type':'CollectionPage','url':canonical,'name':heading,'description':desc,'inLanguage':market,'isPartOf':{'@type':'WebSite','name':'NewestPicks','url':BASE+home}}
    ld=json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')
    from build_seo import GTM_HEAD,GTM_BODY
    page=f'''<!doctype html><html lang="{market}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><meta name="robots" content="index,follow"><link rel="canonical" href="{canonical}"><link rel="icon" type="image/png" sizes="96x96" href="/favicon.png"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{canonical}"><meta property="og:type" content="website"><meta property="og:image" content="{BASE}/brand-logo.png"><script type="application/ld+json">{ld}</script><link rel="stylesheet" href="/commercial-finds.css">{GTM_HEAD}<script src="/affiliate-analytics.js" defer></script>{assets()}</head><body>{GTM_BODY}<nav class="find-nav"><div class="find-nav-inner"><a class="find-logo" href="{home}">NewestPicks</a><a href="{hub}">{"Achadinhos" if br else "Finds"}</a><a href="{coupon}">{"Cupons" if br else "Coupons"}</a><a href="{record}">{"Registros de preço" if br else "Price records"}</a><a class="market-switch" href="{'/finds/' if br else '/br/achadinhos/'}">{"US" if br else "BR"}</a></div></nav><main class="find-wrap"><h1>{esc(heading)}</h1><p class="find-intro">{esc(intro)}</p><p class="find-meta">{esc(notice)}</p><nav class="find-chips" aria-label="{"Comprar por categoria ou orçamento" if br else "Shop by category or budget"}">{chips}</nav>{follow}<p class="find-meta">{stats}</p><section class="find-grid" aria-label="{"Produtos" if br else "Products"}">{html_cards}</section>{nav}<aside class="find-note"><h2>{"Como saber se compensa?" if br else "How to check a find"}</h2><p>{"Compare o mesmo modelo, a quantidade, o vendedor e o preço com frete. Confira cupons no checkout e não use um preço de referência como garantia de menor preço histórico." if br else "Compare the exact model, quantity, seller and delivered total. A reference-price discount does not establish a historical low; confirm eligibility at checkout."} <a href="{record}">{"Ver registros e fontes" if br else "See dated price records and sources"}</a>.</p></aside><footer class="find-foot"><a href="{home}">{"Ver catálogo completo" if br else "Browse the full catalog"}</a> · <a href="{coupon}">{"Cupons Amazon" if br else "Amazon coupons"}</a> · <a href="/affiliate-disclosure/">{"Divulgação de afiliados" if br else "Affiliate disclosure"}</a></footer></main></body></html>'''
    file=root/path/'index.html';file.parent.mkdir(parents=True,exist_ok=True);file.write_text(page,encoding='utf8')
    return canonical

def improve_home(root,br):
    folder=root/('br' if br else '')
    file=folder/'index.html';html=file.read_text(encoding='utf8')
    hero=html.index('id="brand-hero"')
    guides_start=html.index('<div class="pick-links">',hero)
    guides_end=html.index('</div>',guides_start)+len('</div>')
    guides=html[guides_start:guides_end]
    html=html[:guides_start]+html[guides_end:]
    row=html.index('<div class="pick-row"',hero)
    strip=html.index('<section class="wrap featured-strip"',row)
    end=html.index('</section>',strip)+len('</section>')
    shelf=html[strip:end]
    if br:shelf=shelf.replace('Escolhas da equipe','Achadinhos em destaque',1)
    else:shelf=shelf.replace('Editor picks','Featured finds',1)
    # Move the existing, unique 15-product shelf ahead of the editorial recommendations.
    # It remains the same DOM node and the existing carousel/route scripts keep working.
    html=html[:strip]+html[end:]
    # Move existing budget/filter links before the product shelf.
    chips=([('Achadinhos recentes','/br/achadinhos/'),('Até R$ 50','/br/achadinhos/ate-50/'),('Até R$ 100','/br/achadinhos/ate-100/'),('Casa e cozinha','/br/ofertas/casa-e-cozinha/'),('Informática','/br/ofertas/informatica/'),('Cupons','/br/cupons/')] if br else [('Latest finds','/finds/'),('Under $25','/deals-under-25/'),('Under $50','/deals-under-50/'),('Kitchen','/kitchen-deals/'),('Electronics','/electronics-deals/'),('Coupons','/amazon-coupons/')])
    links=''.join(f'<a data-np-shortcut="{u.strip("/")}" href="{u}">{esc(n)}</a>' for n,u in chips)
    markup='<nav class="np-commercial-chips" aria-label="'+('Atalhos de compra' if br else 'Shopping shortcuts')+'">'+links+'</nav>'
    title='Escolhas para comparar' if br else 'Shopping picks and comparisons'
    html=html[:row]+markup+shelf+f'<h2 class="np-collection-title">{title}</h2>'+guides+html[row:]
    # The small teaser repeated products in the shelf; replace with one link to its existing board.
    board='/br/precos-registrados/' if br else '/price-checks/'
    html=re.sub(r'<aside class="np-deal-teasers".*?</aside>',f'<p><a data-np-shortcut="{board.strip("/")}" href="{board}">'+('Ver registros de preços e fontes →' if br else 'See dated price records and sources →')+'</a></p>',html,count=1,flags=re.S)
    # Commercial intent is unambiguous in the search snippet and first screen.
    heading='Achadinhos da Amazon e Mercado Livre' if br else 'Amazon deals, coupons & everyday finds'
    sub='Descubra produtos por categoria e orçamento. Confira o valor atual e as condições na loja.' if br else 'Discover useful products, browse by budget and check today’s price or coupon eligibility on Amazon.'
    new_title='Achadinhos, ofertas e cupons | NewestPicks Brasil' if br else 'Amazon Deals, Coupons & Finds | NewestPicks'
    desc='Encontre achadinhos da Amazon Brasil e do Mercado Livre por categoria e orçamento, confira cupons informados e compare preços registrados.' if br else 'Explore Amazon finds by budget and category, browse reported coupons, and check dated price records before you buy.'
    html=re.sub(r'<header><h1>.*?</h1><p>.*?</p></header>',f'<header><h1>{heading}</h1><p>{sub}</p></header>',html,count=1,flags=re.S)
    html=re.sub(r'<title>.*?</title>',f'<title>{esc(new_title)}</title>',html,count=1)
    for key,val in [('description',desc),('og:description',desc),('og:title',new_title)]:
        html=re.sub(r'(<meta (?:name|property)="'+key+r'" content=")[^"]*"',lambda m:m[1]+esc(val)+'"',html)
    def update_schema(m):
        data=json.loads(m[1])
        for node in data.get('@graph',[data]):
            if node.get('@type') in ('WebPage','CollectionPage'):
                node.update(name=new_title,description=desc)
        return '<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False).replace('<','\\u003c')+'</script>'
    html=re.sub(r'<script type="application/ld\+json">(.*?)</script>',update_schema,html,flags=re.S)
    html=html.replace('</head>','<link rel="stylesheet" href="/commercial-home.css"></head>',1)
    file.write_text(html,encoding='utf8')

def publish(root):
    now=datetime.now(timezone.utc).date()
    root.joinpath('commercial-finds.css').write_text(CSS,encoding='utf8')
    root.joinpath('commercial-home.css').write_text(HOME_CSS,encoding='utf8')
    sitemap=root/'sitemap.xml'; xml=sitemap.read_text(encoding='utf8')
    urls=[]
    for br in (False,True):
        raw=json.loads((root/('br/catalogo.json' if br else 'catalogo.json')).read_text())
        records=select(raw if br else raw['items'],br,now)
        base='br/achadinhos/' if br else 'finds/'
        records=records[:PAGE_SIZE*MAX_PAGES]
        count=max(1,(len(records)+PAGE_SIZE-1)//PAGE_SIZE)
        for i in range(count):
            urls.append(collection(root,base,records[i*PAGE_SIZE:(i+1)*PAGE_SIZE],br,now,i+1,count))
        if br:
            # Budget pages use the exact Mercado Livre record, never hypothetical Amazon prices.
            full=select(raw,br,now)
            for cap in (50,100,200):
                picks=diverse_budget(full,cap)
                urls.append(collection(root,base+f'ate-{cap}/',picks,True,now,budget=cap))
        improve_home(root,br)
        # Link the commercial collection from existing editorial entry points.
        links=(('br/cupons/','br/ofertas/informatica/','br/ofertas/casa-e-cozinha/','br/precos-registrados/') if br else ('deals/','amazon-coupons/','deals-under-25/','deals-under-50/','price-checks/','electronics-deals/','kitchen-deals/'))
        for route in links:
            page=root/route/'index.html'
            html=page.read_text(encoding='utf8')
            text='Explore os achadinhos por orçamento →' if br else 'Browse recently recorded finds →'
            html=html.replace('</h1>','</h1><p><a data-np-shortcut="'+base.strip('/')+'" href="/'+base+'">'+text+'</a></p>',1)
            page.write_text(html,encoding='utf8')
        print(('BR' if br else 'US')+f' commercial collection: {len(records)} distinct dated products over {count} pages')
    for u in urls:
        assert '<loc>'+u+'</loc>' not in xml
        xml=xml.replace('</urlset>',f'<url><loc>{u}</loc></url></urlset>')
    sitemap.write_text(xml,encoding='utf8')
    ET.fromstring(xml)
    print('Commercial collection URLs:',len(urls))
