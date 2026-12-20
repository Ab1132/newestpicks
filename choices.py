"""Render original decision guides, keyed by exact catalog IDs."""
import json
import re
import xml.etree.ElementTree as ET
from html import escape as e
from pathlib import Path
from build_seo import GTM_HEAD, GTM_BODY
from picks import US,BR
from guide_links import LINKS, power_panel

ROOT=Path(__file__).parent
BASE="https://www.newestpicks.com"
DATE="2026-12-18"
FRYERS={'air-fryer-4-ou-6-litros','air-fryer-dois-cestos-ou-visor','duas-air-fryers-220v'}
NS="{http://www.sitemaps.org/schemas/sitemap/0.9}"

def build(dest):
    lines=(ROOT/'guidebook.txt').read_text(encoding='utf-8').splitlines()
    assert len(lines)==120
    book=[]
    for i in range(0,len(lines),4):
        market,topic,slug,title,ids=lines[i].split('|')
        assert market in ('US','BR') and re.fullmatch('[a-z0-9-]+',slug)
        book.append(dict(market=market,topic=topic,slug=slug,title=title,ids=ids.split(),
                         dek=lines[i+1],sections=[line.split('|') for line in lines[i+2:i+4]]))
    sitemap=dest/'sitemap.xml'
    ET.register_namespace('',NS[1:-1])
    tree=ET.parse(sitemap)
    urls={u.find(NS+'loc').text for u in tree.getroot()}
    campaigns=json.loads((dest/'social-campaigns.json').read_text())
    for br in (False,True):
        def t(pt,en):return pt if br else en
        market=t('BR','US')
        lang=t('pt-BR','en-US')
        index=t('/br/escolhas/','/choose/')
        home=t('/br/','/')
        guide_dir=t('/br/guias/','/blog/')
        coupons=t('/br/cupons/','/amazon-coupons/')
        calc=t('/br/comparar-precos/','/amazon-deal-calculator/')
        names=BR if br else US
        raw=json.loads((dest/home.strip('/')/'catalogo.json').read_text())
        data={p[t('id','asin')]:p for p in (raw if br else raw['items'])}
        guides=[a for a in book if a['market']==market]
        assert len(guides)==15 and len(names)==25
        from collections import defaultdict
        context=defaultdict(list)
        finder=[]
        for a in guides:
            keywords,sections,tips=LINKS[a['slug']]
            assert len(tips)==len(a['ids'])
            a['tips']=dict(zip(a['ids'],tips))
            for section in sections.split():
                context[home+section+'/'].append(a)
            finder.append(dict(path=index+a['slug']+'/',title=a['title'],terms=keywords,ids=a['ids']))
        heading=t('Antes de comprar','Before you buy')
        nav=f'<nav><div class="wrap"><a class="brand" href="{home}">Newest<span>Picks</span></a><a href="{index}">{t("Escolhas","Picks")}</a><a href="{coupons}">{t("Cupons","Coupons")}</a><a href="{home}#/{t("catalogo","all")}">{t("Catálogo","Catalog")}</a></div></nav>'
        notice=t('Como associado da Amazon, ganho com compras qualificadas. Também posso receber comissão do Mercado Livre.','As an Amazon Associate I earn from qualifying purchases.')
        def path(a):return index+a['slug']+'/'
        def write(route,title,desc,body,img,article=False):
            url=BASE+route
            assert url not in urls and len(title)<=60,(url,title)
            urls.add(url)
            schema={'@context':'https://schema.org','@type':'Article' if article else 'CollectionPage','name':title,'url':url,'description':desc,'inLanguage':lang,'image':img,'dateModified':DATE}
            if route.strip('/').split('/')[-1] in FRYERS:
                schema['dateModified']='2026-12-19'
            if article:
                schema.update(headline=title,datePublished=DATE,author={'@type':'Organization','name':'NewestPicks','url':BASE+'/about/'},mainEntityOfPage=url)
            content=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}"><link rel="icon" type="image/png" sizes="96x96" href="/favicon.png">
<meta property="og:url" content="{url}"><meta property="og:image" content="{e(img)}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="{'article' if article else 'website'}"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/choices.css">{GTM_HEAD}<script src="/affiliate-analytics.js" defer></script><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False).replace('<','&lt;')}</script></head>
<body>{GTM_BODY}{nav}<main class="wrap">{body}</main>
<footer><div class="wrap"><p>{notice}</p><a href="{guide_dir}">{t("Guias de compras","Buying guides")}</a> · <a href="/privacy/">{t("Privacidade","Privacy")}</a> · <a href="/affiliate-disclosure/">{t("Afiliados","Affiliate disclosure")}</a></div></footer><script src="/pinterest-web.js" defer></script></body></html>'''
            target=dest/route.strip('/')/'index.html'
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_text(content,encoding='utf-8')
            item=ET.SubElement(tree.getroot(),NS+'url')
            ET.SubElement(item,NS+'loc').text=url
            ET.SubElement(item,NS+'lastmod').text=schema['dateModified']
        from price_history import historical_block
        def image(key,lazy=True):
            return f'<img src="{e(data[key]["img"])}" alt="{e(names.get(key) or data[key]["t"])}" loading="{"lazy" if lazy else "eager"}" width="200" height="160" referrerpolicy="no-referrer">'
        def tile(a):
            return f'<a class="tile" href="{path(a)}">{image(a["ids"][0])}<div><small>{e(a["topic"])}</small><h3>{e(a["title"])} →</h3></div></a>'
        def product(key,tips):
            d=data[key]
            assert d['img'] and d[t('affiliate','imageAuthorized')]
            ml=d.get("store")=="ml"
            label="Mercado Livre" if ml else 'Amazon'
            link=d['url']
            if not ml:assert '/dp/'+key in link
            detail='/br/#/produto/'+key if br else '/product/'+key.lower()+'/'
            hint='<span class="fit-note">'+e(tips[key])+'</span>' if tips else ''
            return f'''<article><a class="item" href="{detail}">{image(key,False)}<strong>{e(names.get(key) or data[key]["t"])}</strong>{hint}</a>{historical_block(d,br)}
<a class="shop" href="{e(link)}" target="_blank" rel="sponsored nofollow noopener" data-affiliate="true" data-store="{'ml' if ml else 'amazon'}" data-product-id="{key}">{t('Ver preço no ' if ml else 'Ver preço na ','Check price on ')}{label} ↗</a></article>'''
        def row(ids,tips=None):return '<div class="choice-products">'+''.join(product(k,tips) for k in ids)+'</div>'
        for a in guides:
            first=a['ids'][0]
            body=f'<p class="crumb"><a href="{index}">{heading}</a> / {e(a["topic"])}</p><h1>{e(a["title"])}</h1><p class="lead">{e(a["dek"])}</p>'
            body+='<p class="note">'+notice+'</p>'
            if br and a['slug'] in FRYERS:
                # Leave the original pair available without JavaScript.
                body+='''<section class="np-voltage">
<div hidden class="np-volt-switch" role="group" aria-label="Comparar por tensão">
<strong>Qual voltagem você procura?</strong>
<button type="button" aria-pressed="true" data-volt="original">Do guia</button>
<button type="button" aria-pressed="false" data-volt="110">110 V</button>
<button type="button" aria-pressed="false" data-volt="220">220 V</button></div>
<p class="np-volt-status" aria-live="polite">Confira a tensão da versão selecionada antes da compra.</p>'''
                body+='<div data-group="original">'+row(a['ids'],a['tips'])+'</div>'
                for volts,ids in [('110',['B0D98VK8PP','B0DY2MB9WT']),('220',['B076PQYBN3','B0F99ZZV44','B0DY364D4K'])]:
                    assert all(volts+'V' in data[k]['t'].replace(' ','') for k in ids)
                    tips={'B0D98VK8PP':'6,2 L para uma receita por vez. Confira as medidas do fundo.',
                          'B0DY2MB9WT':'Dois cestos para preparos separados. Compare o espaço de cada lado.',
                          'B076PQYBN3':'4 L para porções menores. Consulte o preço atual na loja.',
                          'B0F99ZZV44':'6,5 L com visor para acompanhar o preparo.',
                          'B0DY364D4K':'7,2 L para porções maiores. Meça o espaço para abrir a gaveta.'}
                    body+=f'<template data-volt-list="{volts}">'+row(ids,tips)+'</template>'
                body+='</section>'
            else:
                body+=row(a['ids'],a['tips'])
            body+='<div class="reading">'+''.join('<h2>'+e(h)+'</h2><p>'+e(v)+'</p>' for h,v in a['sections'])
            if not br and a['slug']=='tilt-head-or-bowl-lift':
                body+='''<section id="mixer-video" aria-labelledby="mixer-video-title">
<h2 id="mixer-video-title">Will your mixer open under the cabinet?</h2>
<p>Watch the two mechanisms side by side in 52 seconds. The animation illustrates clearance. Check the measurements for your exact model.</p>
<iframe title="Tilt-head vs bowl-lift stand mixer clearance" src="https://www.youtube-nocookie.com/embed/aN-8xXwJQNY" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen style="display:block;width:100%;max-width:340px;aspect-ratio:9/16;border:0;border-radius:12px;background:#161616"></iframe>
<p><a href="https://www.youtube.com/shorts/aN-8xXwJQNY" target="_blank" rel="noopener noreferrer">Watch on YouTube ↗</a></p></section>'''
            if a['slug']=='ssd-2230-ou-2280':
                body+='<p><a href="https://www.kingston.com/datasheets/SNV3S_br.pdf">Ficha técnica da Kingston com formatos e códigos de peça (PDF)</a></p>'
            body+=f'<a class="calc" href="{calc}">{t("Calcular preço com desconto e frete","Compare total cost and unit prices")} →</a></div>'
            related=sorted([b for b in guides if b!=a and b['topic']==a['topic']],key=lambda b:(b['topic']==a['topic'],len(set(a['ids'])&set(b['ids']))),reverse=True)
            if related:body+='<h2>'+t("Outras escolhas","More buying decisions")+'</h2><div class="tiles">'+''.join(map(tile,related[:3]))+'</div>'
            body+=f'<p><a class="calc" href="{index}">{t("Todos os guias de escolha","Browse all buying decisions")} →</a></p>'
            write(path(a),a['title'],a['dek'],body,data[first]['img'],True)
        title=t("15 guias para escolher antes de comprar","15 practical guides for choosing the right model")
        intro=t("Compare tamanho, encaixe e custo de uso. Veja 25 produtos da Amazon Brasil e do Mercado Livre e confira os preços direto nas lojas.","Check fit, compare running costs and narrow down 25 Amazon picks by the jobs you need them to do.")
        body='<small>NewestPicks / '+heading+'</small><h1>'+title+'</h1><p class="lead">'+intro+'</p>'
        topics=list(dict.fromkeys(a['topic'] for a in guides))
        body+='<div class="topics">'+''.join(f'<a href="#topic-{i}">{topic}</a>' for i,topic in enumerate(topics))+'<a href="#models">'+t("25 produtos","25 products")+'</a></div>'
        for i,topic in enumerate(topics):
            body+=f'<h2 id="topic-{i}">{topic}</h2><div class="tiles">'+''.join(tile(a) for a in guides if a['topic']==topic)+'</div>'
        body+='<h2 id="models">'+t("Os 25 produtos selecionados","All 25 picks")+'</h2><p class="note">'+notice+'</p>'+row(names)
        write(index,title,intro,body,data[next(iter(names))]['img'])
        for item in campaigns['products']:
            if item['market']==market:
                key=item['productId']
                assert key in names
                item['name']=names[key]
                related=[path(a) for a in guides if key in a['ids']]
                if related:item['guideUrl']=BASE+related[0]
                else:item['guideUrl']=item['landingUrl']
                item['guideLinks']={channel:item['guideUrl'].split('#')[0]+'?utm_source='+channel+'&utm_medium=social&utm_campaign=decision_guides&utm_content='+key for channel in item['links']}
        def links(group):
            label=t('Compare antes de escolher','Compare your options')
            items=''.join(f'<a href="{path(b)}" style="display:block;color:#075e50;text-decoration:underline;text-underline-offset:3px;padding:7px 0;font:650 16px/1.45 system-ui">{e(b["title"])} →</a>' for b in group)
            return f'<aside class="np-related-guides" style="background:#edf8f2;border-inline-start:4px solid #148569;margin:22px auto;padding:14px 20px;border-radius:10px;max-width:1100px;grid-column:1/-1"><strong style="color:#204239;font:750 17px/1.4 system-ui">{label}</strong>{items}</aside>'
        power_route=t('/br/guias/carregador-usb-c-como-escolher/','/shopping/usb-c-chargers/')
        context.setdefault(power_route,[])
        for route,group in context.items():
            page=dest/route.strip('/')/'index.html'
            html=page.read_text()
            anchor='</main>'
            if '/shopping/' in route:anchor='<section><h2>Continue your research'
            elif '/br/ofertas/' in route:anchor='<h2>Produtos para comparar'
            elif '/br/guias/' in route:anchor='<h2>Produtos do catálogo para comparar'
            if anchor not in html:anchor='</main>'
            assert anchor in html
            if group:html=html.replace(anchor,links(group)+anchor,1)
            if route==power_route:
                marker=t('<section><h2>Carregadores com várias portas','<section class="shop-products review-storefront" id="topic-products"')
                assert marker in html
                html=html.replace(marker,power_panel(br)+marker,1)
            page.write_text(html)
            for node in tree.getroot():
                if node.findtext(NS+'loc')==BASE+route:
                    last=node.find(NS+'lastmod')
                    if last is None:last=ET.SubElement(node,NS+'lastmod')
                    last.text=DATE
        if not br:
            for key in names:
                group=[a for a in guides if key in a['ids']]
                if not group:continue
                page=dest/'product'/key.lower()/'index.html'
                html=page.read_text()
                assert '</section>' in html
                pos=html.index('</section>',html.index('<h1'))+len('</section>')
                page.write_text(html[:pos]+links(group)+html[pos:])
        print(market,len(context),'contextual buying guide sections')
        # Put one crawlable entry in existing directories and next to the carousel.
        for loc in [home,guide_dir]+([] if br else ['/featured-picks/','/comparisons/']):
            page=dest/loc.strip('/')/'index.html'
            raw=page.read_text()
            cta=f'<a href="{index}" style="color:#075e50;font-weight:750;text-decoration:underline">{t("15 guias para escolher melhor","Explore 15 buying guides")} →</a>'
            if loc==home:
                lookup=json.dumps(finder,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
                raw=raw.replace('</head>',f'<script id="np-guide-list" type="application/json">{lookup}</script></head>')
                pos=raw.index('</p>',raw.index('id="featured-strip"'))
                raw=raw[:pos]+' · '+cta+raw[pos:]
            else:
                lookup=json.dumps(finder,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
                raw=raw.replace('</head>',f'<script id="np-guide-list" type="application/json">{lookup}</script></head>')
                pos=raw.index('</h1>')+5
                raw=raw[:pos]+'<p>'+cta+'</p>'+raw[pos:]
            page.write_text(raw)
    (dest/'social-campaigns.json').write_text(json.dumps(campaigns,ensure_ascii=False,separators=(',',':')))
    (dest/'watts.js').write_text((ROOT/'watts.js').read_text())
    (dest/'choices.css').write_text((ROOT/'choices.css').read_text()+'\n'+(ROOT/'price-history.css').read_text())
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
    print('Decision guides: 30 original articles, two directories, 50 linked products')
