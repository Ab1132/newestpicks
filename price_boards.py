"""Build linked, dated shortlists using only records available to price watches."""
from html import escape
from market_tools import stock_alerts, daily
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlencode
import shutil
from email.utils import format_datetime
from datetime import datetime, timezone
from xml.etree import ElementTree as ET
import json
from picks import BR, US
from build_seo import GTM_HEAD, GTM_BODY
from price_history import historical_block

BASE='https://www.newestpicks.com/'
PAIRS={
 'samsung-990-evo-plus-vs-kingston-nv3-1tb/':('B0DHLFWBQ1 B0DBR3DZWG','Samsung vs Kingston'),
 'kitchenaid-artisan-vs-bowl-lift/':('B0000635XA B0G8HN99MK','Compare mixers'),
 'owala-32-vs-hydrojug-40-refills/':('B085DVNHHK B0CQVWW5QK','Compare bottles'),
 'br/kingston-nv2-vs-nv3-1tb/':('B0BBWH1R8H B0DBR3DZWG','NV2 ou NV3?'),
 'br/logitech-m170-vs-mx-master-3s/':('B0BPP8DRKL B0FNV6GP6K','Comparar mouses'),
 'br/air-fryer-walita-62-vs-duplo-cesto/':('B0D98VK8PP B0DY2MB9WT','Comparar air fryers'),
}

def publish(root):
    shutil.copyfile(Path(__file__).with_name("deal_board.js"),root/"deal-board.js")
    sitemap=root/'sitemap.xml'
    xml=sitemap.read_text()
    for br,names in [(False,US),(True,BR)]:
        def t(pt,en):return pt if br else en
        home=t('br/','')
        path=t('br/precos-registrados/','price-checks/')
        url=BASE+path
        title=t('Achadinhos e preços registrados no Brasil','Latest Amazon Finds & Recorded Prices')
        desc=t('Confira achadinhos selecionados da Amazon Brasil e do Mercado Livre, filtre pelo orçamento e compare preços registrados com data e fonte.','Browse selected Amazon finds, filter by recorded budget and compare dated prices before buying. Check the current price on Amazon.')
        raw=json.loads((root/home/'catalogo.json').read_text())
        rows={d['id' if br else 'asin']:d for d in (raw if br else raw['items'])}
        watch=json.loads((root/home/'watch.json').read_text())
        prices=watch['items']
        try:
            ranking_date=date.fromisoformat(watch.get('end',''))
        except (ValueError, TypeError):
            ranking_date=date.min
        ranked={key:count for key,_,count in watch.get('top',[]) if type(count) is int and count>0}
        if not (0<=(date.today()-ranking_date).days<=7 and len(ranked)>=2 and sum(ranked.values())>=5):
            ranked={}
        feed_items=[]
        visible_ranked={}
        compare={k:(route,label) for route,(keys,label) in PAIRS.items() if route.startswith('br/')==br for k in keys.split()}
        warnings=stock_alerts('BR' if br else 'US')
        if not br:
            names={**names,'B09715G57M':'Keurig K-Express','B0CZPLV566':'Beats Solo 4','B0FQFB8FMG':'Apple AirPods Pro 3'}
            compare.update({key:('comparisons/airpods-pro-3-vs-beats-solo-4/','AirPods vs Beats') for key in ('B0CZPLV566','B0FQFB8FMG')})
            compare['B09715G57M']=('blog/single-serve-coffee-maker-cost-guide/','Estimate yearly cost')
        cards=[]
        teasers=[]
        recent_count=0
        seen_dates=[]
        for key in sorted((k for k in names if k in prices),key=lambda k:prices[k][2],reverse=True):
            if key in warnings:continue
            row=rows[key]
            if not row.get('img') or row.get('imgExpiry') or row.get('linkOnly'):continue
            if br and not row.get('affiliate'):continue
            ml=br and row['store']=='ml'
            store='Mercado Livre' if ml else 'Amazon'
            link=row['url'] if br else 'https://www.amazon.com/dp/'+key+'?tag=newestpicks20-20'
            detail='/br/#/produto/'+key if br else '/product/'+key.lower()+'/'
            target=f'/{home}?market={t("br","us")}&amp;track={key}'
            alert=f'<a data-np-shortcut="watch" href="{target}">{t("Definir preço-alvo","Set a price alert")}</a>'
            related=''
            if key in compare:
                route,label=compare[key]
                related=f'<a data-np-shortcut="compare" href="/{route}">{label} →</a>'
            product=root/(home+('produto/' if br else 'product/')+key.lower())/'index.html'
            if not br and not product.is_file():detail='/#/deal/'+key
            if product.is_file():
                doc=product.read_text()
                if '</h1>' in doc:
                    product.write_text(doc.replace('</h1>','</h1><p class="np-price-path">'+alert+(' · '+related if related else '')+'</p>',1))
            name=escape(names[key])
            record=historical_block(row,br)
            if not record:continue
            amount, stamp = prices[key][1:]
            observed_day=date.fromisoformat(stamp)
            recent=0<=(date.today()-observed_day).days<=7
            recent_count+=int(recent)
            seen_dates.append(observed_day)
            # A price is a dated observation, never a claim that the offer is live.
            source=(row.get('priceSource') if br else (row.get('historicalPrice') or {}).get('source')) or ''
            u=urlsplit(source)
            evidence=(f'<a class="deal-source" href="{escape(source,quote=True)}" target="_blank" rel="noopener nofollow">{t("Fonte do registro","Price record source")} ↗</a>'
                      if u.scheme=='https' and u.hostname and not u.username and not u.password else '')
            share_path=BASE+path
            share_query=lambda channel:share_path+'?'+urlencode(dict(utm_source=channel,utm_medium='social_share',utm_campaign='daily_finds'))+'#pick-'+key
            # Share only an editorial destination, not a tracking redirect or a price claim.
            share_label=t('Veja este achadinho no NewestPicks: ','See this find on NewestPicks: ')+names[key]
            whatsapp='https://wa.me/?'+urlencode({'text':share_label+' '+share_query('whatsapp')})
            telegram='https://t.me/share/url?'+urlencode({'url':share_query('telegram'),'text':share_label})
            share=f'<div class="deal-share"><a href="{escape(whatsapp,quote=True)}" target="_blank" rel="noopener noreferrer" aria-label="{t("Compartilhar no WhatsApp","Share on WhatsApp")}">WhatsApp</a><a href="{escape(telegram,quote=True)}" target="_blank" rel="noopener noreferrer" aria-label="{t("Compartilhar no Telegram","Share on Telegram")}">Telegram</a></div>'
            if recent:
                feed_items.append((key,names[key],observed_day))
            if key in ranked:
                visible_ranked[key]=ranked[key]
            recent_label=f'<span class="deal-recent">{t("Registro recente","Recent record")}</span>' if recent else ''
            cards.append(f"""<article id="pick-{key}" data-deal-amount="{amount}" data-deal-recent="{int(recent)}" data-deal-demand="{ranked.get(key,0)}"><a href="{detail}"><img alt="" width="160" height="120" loading="{'eager' if len(cards)<3 else 'lazy'}" referrerpolicy="no-referrer" src="{escape(row['img'])}"><h2>{name}</h2></a>
            {recent_label}{record}{evidence}{share}<div class="links">{alert}{related}<button class="copy-pick" type="button" data-copy-pick hidden>{t("Copiar link","Copy pick link")}</button></div>
            <a class="buy" data-store="{'ml' if ml else 'amazon'}" data-affiliate="true" data-product-id="{key}" href="{escape(link)}" target="_blank" rel="sponsored nofollow noopener">{t('Conferir preço na','Check price on')} {store} ↗</a></article>""")
            if recent and len(teasers)<3:
                price=('R$ '+format(amount/100,',.2f').translate(str.maketrans(',.','.,'))) if br else '$'+format(amount/100,',.2f')
                shown_date=observed_day.strftime('%d/%m/%Y' if br else '%b %d, %Y')
                teasers.append(f'<a class="np-deal-teaser" href="/{path}#pick-{key}"><img src="{escape(row["img"],quote=True)}" width="56" height="56" alt="" loading="lazy" referrerpolicy="no-referrer"><span><strong>{name}</strong><small>{price} · {t("Registro","Recorded")} {shown_date}</small></span></a>')
        assert cards
        recent_text=t(f'{recent_count} registros dos últimos 7 dias',f'{recent_count} records from the last 7 days')
        options=t([('all','Mais recentes / todos'),('recent','Últimos 7 dias'),('lowest','Menor preço registrado'),('budget:10000','Até R$ 100'),('budget:30000','Até R$ 300')],
                  [('all','Newest records / all'),('recent','Last 7 days'),('lowest','Lowest recorded price'),('budget:2500','Under $25'),('budget:10000','Under $100')])
        if len(visible_ranked)<2 or sum(visible_ranked.values())<5:
            ranked={}
        if ranked:
            options.append(('demand',t('Mais clicados (registros de 7 dias)','Most clicked (7-day records)')))
        choices=''.join(f'<option value="{v}">{label}</option>' for v,label in options)
        controls=f'<div id="np-deal-controls" class="deal-controls" hidden><label for="deal-sort">{t("Escolher filtro","Choose a filter")}</label><select id="deal-sort">{choices}</select><span id="np-deal-status" role="status" aria-live="polite"></span></div>'
        feed_name='achadinhos.xml' if br else 'daily-finds.xml'
        feed_url=BASE+home+feed_name
        rss=ET.Element('rss',{'version':'2.0'})
        channel=ET.SubElement(rss,'channel')
        ET.SubElement(channel,'title').text=t('Achadinhos recentes | NewestPicks','Recent finds | NewestPicks')
        ET.SubElement(channel,'link').text=url
        ET.SubElement(channel,'description').text=t('Seleções com registros recentes; confira o preço na loja. Podemos receber comissão.','Recent recorded finds; check the retailer for current price. We may earn a commission.')
        ET.SubElement(channel,'language').text=t('pt-BR','en-US')
        for key, label, day in feed_items:
            item=ET.SubElement(channel,'item')
            ET.SubElement(item,'title').text=label
            canonical=url+'#pick-'+key
            ET.SubElement(item,'guid',{'isPermaLink':'false'}).text=canonical+'@'+day.isoformat()
            ET.SubElement(item,'link').text=url+'?utm_source=rss&utm_medium=feed&utm_campaign=daily_finds#pick-'+key
            ET.SubElement(item,'pubDate').text=format_datetime(datetime.combine(day,datetime.min.time(),tzinfo=timezone.utc),usegmt=True)
            ET.SubElement(item,'description').text=t('Preço registrado em ','Price record dated ')+day.isoformat()+t('. Confira valor, frete e estoque atuais na loja.','. Check the current price, shipping and stock at the retailer.')
        ET.ElementTree(rss).write(root/home/feed_name,encoding='utf-8',xml_declaration=True)
        demand_note=(t(' Ordem de cliques reais nos últimos 7 dias até ',' Real tracked store clicks over 7 days through ')+ranking_date.isoformat()+t(' (não são vendas).',' (not sales).')) if ranked else ''
        latest=max(seen_dates).strftime('%d/%m/%Y' if br else '%b %d, %Y')
        references=''
        if not br:
            observed=daily()['US']
            groups={}
            for key in ('B0FQFB8FMG','B0CZPLV566','B09715G57M'):
                p=observed.get(key,{})
                if p.get('source')!='https://trackpin.co/p/'+key or p.get('code') or key in warnings:continue
                day=date.fromisoformat(p['checkedAt'][:10])
                if day>date.today() or type(p.get('amountCents')) is not int or p['amountCents']<=0:continue
                route,label=compare[key]
                entry=f'<strong>{escape(names[key])}</strong> · $' + format(p['amountCents']/100,',.2f') + f' · {day.strftime("%b %d, %Y")} · <a href="{p["source"]}" rel="noopener" target="_blank">TrackPin</a>'
                groups.setdefault(route,[]).append((key, f'<div class="np-record"><strong>${p["amountCents"]/100:,.2f}</strong><small>Past price · {day.strftime("%b %d, %Y")}</small></div>'))
                references+=f'<li>{entry} · <a data-np-shortcut="guide" href="/{route}">{label}</a></li>'
            for route,lines in groups.items():
                article=root/route/'index.html'
                doc=article.read_text()
                for model, record in lines:
                    token=f'data-model="{model}"'
                    if token not in doc:continue
                    start=doc.index(token)
                    pos=doc.index('<div class="quick-action">',start)
                    if 'class="np-record"' not in doc[start:pos]:
                        doc=doc[:pos]+record+doc[pos:]
                article.write_text(doc)
            if references:
                references='<aside><h2>Prices from our buying guides</h2><ul>'+references+'</ul></aside>'
        else:
            references='<aside><h2>Qual loja sai mais barata?</h2><p>Compare a mesma versão e voltagem. Um produto de R$ 189 com frete de R$ 24 sai por R$ 213. Outra loja que cobra R$ 205 com entrega grátis economiza R$ 8. Só desconte o cupom se ele aparecer no fechamento do pedido.</p><a href="/br/comparar-precos/">Calcular com meus valores →</a></aside>'
        page=root/path/'index.html'
        page.parent.mkdir(exist_ok=True)
        page.write_text(f"""<!doctype html><html lang="{t('pt-BR','en-US')}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
        <title>{title} | NewestPicks</title><meta name="robots" content="index,follow"><meta name="description" content="{desc}"><link rel="canonical" href="{url}">
        <link rel="alternate" type="application/rss+xml" title="{t('Achadinhos recentes','Recent finds')}" href="{feed_url}"><meta property="og:title" content="{title}"><meta property="og:url" content="{url}"><meta property="og:description" content="{desc}"><meta property="og:image" content="{BASE}brand-logo.png">
        {GTM_HEAD}<script src="/affiliate-analytics.js" defer></script><style>
        *{{box-sizing:border-box}}body{{margin:0;color:#16392e;background:#f4f8f5;font:16px/1.45 system-ui}}main{{max-width:1100px;margin:auto;padding:20px}}aside{{padding:18px;background:white;border-radius:16px;margin-top:18px}}aside li{{margin:12px 0}}nav,.links,.np-record{{display:flex;gap:12px;flex-wrap:wrap;align-items:center}}nav{{justify-content:space-between}}a{{color:#08614c;text-underline-offset:3px;font-weight:650}}h1{{font-size:clamp(26px,4vw,39px);line-height:1.14;margin-bottom:8px}}p{{max-width:78ch}}section{{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(min(100%,285px),1fr))}}article{{display:flex;flex-direction:column;gap:12px;background:white;border:1px solid #d6e5dd;border-radius:16px;padding:16px}}img{{object-fit:contain;display:block;margin:auto}}h2{{font-size:18px;margin:10px 0 0}}.np-record{{gap:7px}}strong{{font-size:22px}}small{{width:100%;color:#47594f}}b{{color:#a23c17}}.links{{margin-top:auto;font-size:14px}}.buy{{text-align:center;text-decoration:none;color:white;background:#075b47;border-radius:10px;padding:12px}}@media(max-width:540px){{img{{float:left;width:90px;height:80px;margin-right:12px}}}}
        [hidden]{{display:none!important}}.deal-controls{{display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:12px 0 18px}}.deal-controls select,.copy-pick{{font:inherit;border:1px solid #b7cfc4;border-radius:8px;background:white;color:#075b47;padding:10px;min-height:44px}}.copy-pick{{cursor:pointer}}.deal-recent{{font-size:12px;font-weight:700;color:#075b47}}.deal-source{{font-size:13px}}.deal-share{{display:flex;gap:8px;flex-wrap:wrap}}.deal-share a{{font-size:13px;padding:8px;min-height:40px;border:1px solid #bdd3c8;border-radius:8px;text-decoration:none;display:inline-flex;align-items:center}}article:target{{outline:3px solid #075b47;scroll-margin-top:12px}}.deal-method{{border-left:3px solid #075b47;padding-left:12px}} a.buy:focus-visible,button:focus-visible,select:focus-visible{{outline:3px solid #176e56;outline-offset:2px}}
        </style><script src="/deal-board.js" defer></script></head><body>{GTM_BODY}<main id="np-deal-board"><nav><a href="/{home}">← NewestPicks</a><a href="/{t('br/comparar-precos/','amazon-deal-calculator/')}">{t('Calcular preço final','Calculate total cost')}</a></nav>
        <h1>{title}</h1><p>{desc}</p><p>{t('Ordenamos os registros do mais recente ao mais antigo. Confira preço, frete e estoque na loja. Podemos receber comissão pelos links.','Newest records appear first. Check price, shipping and stock at the store. As an Amazon Associate I earn from qualifying purchases.')}</p>
        <p class="deal-method"><strong>{recent_text}</strong> · {t('Último registro','Latest record')}: {latest}. {t('Seleção por data e disponibilidade dos registros, não por vendas ou votos. Não há garantia de promoção ativa.','Selected by record date and availability, not sales or votes. These are not guaranteed live offers.')}</p>
        <p><a href="{feed_url}">{t("Acompanhar achadinhos por RSS","Follow recent finds via RSS")}</a>{demand_note}</p>
        {controls}<section id="np-deal-list">{''.join(cards)}</section>{references}</main></body></html>""")
        if teasers:
            homepage=root/home/'index.html'
            content=homepage.read_text(encoding='utf-8')
            label=t('Achadinhos recentes','Latest finds')
            see=t('Ver todos os registros','See all price records')
            # Keep the original hero and full catalog. A crawlable shortcut
            # connects visitors directly to the selected record.
            teaser=f'<aside class="np-deal-teasers" aria-label="{label}"><div class="np-deal-teaser-head"><h2>{label}</h2><a href="/{path}">{see} →</a></div><div class="np-deal-teaser-row">{"".join(teasers)}</div></aside>'
            style='<style>.np-deal-teasers{margin:12px auto 20px;padding:10px 0}.np-deal-teaser-head{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap}.np-deal-teaser-head h2{font-size:18px;margin:0}.np-deal-teaser-head a{font-weight:700;color:inherit}.np-deal-teaser-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:8px;margin-top:9px}.np-deal-teaser{display:flex;align-items:center;gap:10px;background:#fff;border:1px solid #d6e5dd;border-radius:10px;padding:8px;color:#16392e;text-decoration:none;min-height:72px}.np-deal-teaser img{object-fit:contain;flex:none}.np-deal-teaser small{display:block;font-size:12px;color:#47594f;margin-top:5px}.np-deal-teaser:focus-visible{outline:3px solid #075b47}</style>'
            anchor='<section class="wrap featured-strip"'
            assert anchor in content
            start=content.index('id="brand-hero"')
            end=content.index(anchor,start)
            hero_end=content.rindex('</section>',start,end)
            content=(content[:hero_end]+teaser+content[hero_end:]).replace('</head>',style+'</head>',1)
            homepage.write_text(content,encoding='utf-8')
        assert '<loc>'+url+'</loc>' not in xml
        xml=xml.replace('</urlset>',f'<url><loc>{url}</loc></url></urlset>')
    sitemap.write_text(xml)
