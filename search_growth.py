"""Improve real, existing search landings and make useful calculations shareable."""
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit, quote
from xml.etree import ElementTree as ET
import json,re,shutil
ROOT=Path(__file__).resolve().parent
DATE='2026-12-29'
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'
AUDIO='comparisons/airpods-pro-3-vs-beats-solo-4/'
BOTTLE='comparisons/owala-freesip-vs-hydrojug-traveler/'
COFFEE='blog/single-serve-coffee-maker-cost-guide/'
CSS='''
[data-np-guide-share]{display:flex;align-items:center;flex-wrap:wrap;gap:9px;margin:18px 0;padding:12px 0;border-block:1px solid #d8e7dc;font:600 14px/1.4 system-ui;color:#234936}
[data-np-guide-share] a,[data-np-guide-share] button,#np-embed button{box-sizing:border-box;background:#e8f6ec;color:#07563f;border:1px solid #c0dfcf;border-radius:9px;font:700 14px/1.4 system-ui;min-height:44px;padding:11px 14px;margin:0;cursor:pointer;text-decoration:none}
[data-np-guide-share] a:hover,[data-np-guide-share] button:hover,#np-embed button:hover{background:#cdebd6}
[data-np-guide-share] [hidden]{display:none}
[data-np-guide-share] input{max-width:100%;width:18em}
#np-embed{border-radius:14px;padding:16px;background:white;margin:20px 0;color:#194032;font:15px/1.5 system-ui;border:1px solid #d1e3d9}
#np-embed summary{font-weight:750;cursor:pointer}
#np-embed input[type=checkbox]{width:18px;height:18px;vertical-align:middle}
#np-embed textarea{padding:10px;display:block;width:100%;box-sizing:border-box;margin:12px 0;color:#1b362d;background:#f6faf8;border:1px solid #adcabe;border-radius:8px}

main header .panel.search-answer{background:transparent;box-shadow:none;border:0;padding:0;margin:6px 0 12px}
main header .panel.search-answer p{color:#254438;line-height:1.5;font-size:16px;margin:0;max-width:76ch}
main header .panel.search-answer a,.np-skip a{color:#075943;font-weight:700;text-underline-offset:3px}
#compare-specs,#np-water,#topic-products,#np-intent-coffee{scroll-margin-top:100px}
.np-skip{font:600 15px/1.8 system-ui;display:flex;align-items:center;gap:10px;flex-wrap:wrap}

.np-decision-brief{margin:12px 0 18px;padding:clamp(12px,2.5vw,20px);border:1px solid #bcd6c6;border-radius:12px;background:#f2f8f4;color:#173c31}
.np-decision-brief h2{font-size:clamp(18px,2.5vw,23px);margin:0 0 8px}
.np-decision-brief p{font-size:15px;margin:8px 0;line-height:1.5}
.np-decision-brief table{width:100%;border-collapse:collapse;table-layout:fixed;margin:10px 0;font-size:14px;overflow-wrap:anywhere}
.np-decision-brief th,.np-decision-brief td{padding:8px 6px;border-bottom:1px solid #c8dbd0;text-align:left;vertical-align:top}
.np-decision-brief th:first-child{width:28%}.np-decision-brief a{color:#075943;text-decoration:underline;text-underline-offset:2px}
.np-decision-brief small{display:block;margin:8px 0;font-size:12px;line-height:1.4}
.np-calc-share{display:flex;flex-wrap:wrap;align-items:center;gap:8px;border:1px solid #c6dace;border-radius:10px;background:#fff;padding:12px;margin:12px 0;color:#164638;font:14px/1.4 system-ui}
.np-calc-share strong,.np-calc-share small,.np-calc-share-status{flex:1 0 100%}.np-calc-share button{min-height:44px!important;padding:8px 12px!important;margin:0!important;color:#fff!important;background:#096148!important;border:0;border-radius:7px;font:700 14px system-ui;cursor:pointer}
.np-calc-share input{width:100%;max-width:100%;box-sizing:border-box}.np-calc-share small{color:#4e685a}
@media(max-width:540px){.np-decision-brief table{font-size:12px}.np-decision-brief th,.np-decision-brief td{padding:7px 4px}.np-calc-share button{flex:1 1 125px}}
'''
def table(labels,rows):
    return '<table><thead><tr>'+''.join('<th scope="col">'+e(v)+'</th>' for v in labels)+'</tr></thead><tbody>'+''.join('<tr><th scope="row">'+e(row[0])+'</th>'+''.join('<td>'+e(v)+'</td>' for v in row[1:])+'</tr>' for row in rows)+'</tbody></table>'
def brief(heading,lead,content,source):
    return '<section class="np-decision-brief" aria-label="'+e(heading)+'"><h2>'+e(heading)+'</h2><p>'+lead+'</p>'+content+'<small>'+source+'</small></section>'
def metadata(doc,title,desc,heading=None):
    assert len(title)<=60 and len(desc)<=160,(title,len(title),len(desc))
    doc=re.sub(r'<title>.*?</title>',lambda _: '<title>'+e(title)+'</title>',doc,count=1,flags=re.S)
    for key,value in [('description',desc),('og:description',desc),('twitter:description',desc),('og:title',title),('twitter:title',title)]:
        doc=re.sub(r'(<meta (?:name|property)="'+key+r'" content=")[^"]*"',lambda m:m[1]+e(value,quote=True)+'"',doc)
    if heading:doc=re.sub(r'(<h1\b[^>]*>).*?</h1>',lambda m:m[1]+e(heading)+'</h1>',doc,count=1,flags=re.S)
    def schema(m):
        try:data=json.loads(m[1])
        except json.JSONDecodeError:return m[0]
        nodes=data.get('@graph',[data]) if isinstance(data,dict) else data
        for obj in nodes:
            if not isinstance(obj,dict):continue
            kinds=obj.get('@type',[])
            if isinstance(kinds,str):kinds=[kinds]
            if set(kinds)&{'WebPage','CollectionPage','Article','BlogPosting'}:
                if 'name' in obj:obj['name']=heading or title
                if 'headline' in obj:obj['headline']=heading or title
                if 'description' in obj:obj['description']=desc
                if 'dateModified' in obj:obj['dateModified']=DATE
        return '<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>',schema,doc,flags=re.S)
def prioritize_models(doc,route,block):
    """One verdict above the exact offers. Put the detailed evidence below them."""
    intro=re.search(r'<p>(.*?)</p>',block,re.S).group(1)
    block=block.replace('<p>'+intro+'</p>','',1)
    assert 'data-example="decision"' in doc
    if route==COFFEE:
        intro+=' <a href="#np-intent-coffee">Calculate my budget</a>'
        block=block.replace('How much should a coffee maker cost?', 'What does the K-Express include?')
    else:
        # Supersede the old specifications table and keep the real-world examples.
        for cls in ('panel scroll ed-table','panel search-answer'):
            doc,n=re.subn(r'<section class="'+cls+r'">.*?</section>', '',doc,count=1,flags=re.S)
            assert n==1,(route,cls)
        block=block.replace('The short answer','Noise control, battery and connections')
        intro+=' <a href="#compare-specs">Compare specs</a>'
        if route==BOTTLE:
            intro+=' · <a href="#np-water">Calculate refills</a>'
            tip='A full 40 oz bottle carries about a pound more water than a 24 oz bottle. For a middle size, consider the <a href="/product/b085dvnhhk/">32 oz FreeSip</a>.'
        else:
            tip='If you wear glasses, check where the on-ear pads press against the frames. If you prefer in-ear tips, try more than one size to check the seal.'
        doc,n=re.subn(r'<section class="np-notes">.*?</section>','',doc,count=1,flags=re.S)
        assert n==1
        block=block.replace('</section>','<p>'+tip+' <a href="/amazon-deal-calculator/">Compare delivered prices</a></p></section>',1)
    block=block.replace('<section ', '<section id="compare-specs" ',1)
    pos=doc.index('</h1>')+len('</h1>')
    doc=doc[:pos]+'<section class="panel search-answer"><p>'+intro+'</p></section>'+doc[doc.index('</header>',pos):]
    stop=doc.index('</section>',doc.index('id="product-picks"'))+len('</section>')
    return doc[:stop]+block+doc[stop:]

def charger_guide(doc):
    # Make the interactive check usable before the lengthy shopping examples.
    start=doc.index('</header>',doc.index('<main'))+len('</header>')
    form=doc.index('<section lang="en-US" id="np-watts"',start)
    products=doc.index('<section class="shop-products',form)
    end=doc.index('</section>',products)+len('</section>')
    jump='<p class="np-skip"><a href="#topic-products">Browse USB-C chargers</a> · <a href="/blog/usb-c-charger-watts-cable-guide/">Choose a compatible cable</a></p>'
    return doc[:start]+jump+doc[form:end]+doc[start:form]+doc[end:]

def category_guides(doc):
    """Move only the auxiliary links inserted by previous guide publishers."""
    start=doc.index('</h1>')+len('</h1>')
    end=doc.index('<section><h2>Produtos para comparar',start)
    moved=[]
    def defer(m):
        moved.append(m[0])
        return ''
    text=re.sub(r'<aside data-example="decision".*?</aside>|<p><a data-np-shortcut=.*?</p>|<div role="navigation" class="np-shortcuts".*?</div>|<p class="np-calc-link">.*?</p>',defer,doc[start:end],flags=re.S)
    stop=doc.index('</section>',end)+len('</section>')
    return doc[:start]+text+doc[end:stop]+''.join(moved)+doc[stop:]

def guide_share(route):
    br=route.startswith('br/')
    base='https://www.newestpicks.com/'+route+'?utm_medium=social_share&utm_campaign=buying_guide&utm_source='
    url=e(base+'copy_link')
    wa='https://wa.me/?text='+quote(base+'whatsapp',safe='')
    return (f'<aside data-np-guide-share><strong>{"Compartilhar" if br else "Share this guide"}</strong>'
            f'<a href="{wa}" target="_blank" rel="noopener noreferrer">WhatsApp</a>'
            f'<button type="button" hidden data-url="{url}">{"Copiar link" if br else "Copy link"}</button><span role="status"></span></aside>')

def widget(br):
    def t(pt,en):return pt if br else en
    return ('<details id="np-embed"><summary>'+t('Use o comparador no seu blog','Add a price comparison to your blog')+'</summary>'
            '<p>'+t('Cole o código em um bloco HTML que aceite iframe com scripts. A conta roda no próprio navegador, sem cookies ou envio de preços.',
                    'Paste the code in an HTML block that allows scripted iframes. It calculates locally without cookies or sending prices.')+'</p>'
            '<div class="np-widget-preview"></div><label><input type="checkbox" checked> '+t('Incluir link para o comparador completo','Include link to the full calculator')+'</label>'
            '<textarea rows="3" aria-label="HTML" readonly></textarea><button type="button">'+t('Copiar código HTML','Copy HTML')+'</button> <span role="status"></span></details>')

def publish(root):
    root=Path(root)
    for name in ('calculator-share.js','guide-share.js','unit-widget.js'):
        shutil.copyfile(ROOT/name,root/name)
    import guide_tools
    guide_tools.publish_assets(root)
    (root/'search-growth.css').write_text(CSS+guide_tools.CSS)
    tree=ET.parse(root/'sitemap.xml')
    ET.register_namespace('',NS[1:-1])
    entries={urlsplit(node.findtext(NS+'loc')).path.strip('/')+'/':node for node in tree.getroot().findall(NS+'url')}
    def touch(route):
        entry=entries[route];stamp=entry.find(NS+'lastmod')
        if stamp is None:stamp=ET.SubElement(entry,NS+'lastmod')
        stamp.text=DATE
    from search_routes import add_routes
    for br in (True,False):
        home=root/('br/index.html' if br else 'index.html')
        raw=home.read_text()
        marker='<script id="np-guide-list" type="application/json">'
        start=raw.index(marker)+len(marker)
        end=raw.index('</script>',start)
        routes=add_routes(root,br,json.loads(raw[start:end]))
        assert len({r['path'] for r in routes})==len(routes)
        lookup=json.dumps(routes,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
        raw=raw[:start]+lookup+raw[end:]
        # Give guides a real anchor as well as a typeahead entry. Don't repeat
        # destinations that already have an editorial link on this homepage.
        missing=[r for r in routes if not r['ids'] and
                 not any('href="'+prefix+r['path']+'"' in raw for prefix in ('','https://www.newestpicks.com'))]
        if missing:
            pos=raw.index('</details>',raw.index('class="wrap pick-extra"'))
            label="Guias e comparativos" if br else "Guides and comparisons"
            links=''.join(f'<a href="{e(r["path"])}">{e(r["title"])}</a>' for r in missing)
            raw=raw[:pos]+f'<strong>{label}</strong><div>{links}</div>'+raw[pos:]
        home.write_text(raw)
    audio=brief('The short answer','<strong>AirPods Pro 3:</strong> for active noise control and a compact earbud fit. <strong>Beats Solo 4:</strong> if wired listening, an on-ear design or long single-charge playback matter more.',
       table(['Feature','AirPods Pro 3','Beats Solo 4'],[
          ('Noise control','ANC and transparency','Passive isolation; no ANC'),
          ('Battery (maker figures)','Up to 8 h with ANC; 24 h including case','Up to 50 h on one charge'),
          ('Audio connection','Bluetooth','Bluetooth, USB-C audio, 3.5 mm'),
          ('Fit','Silicone ear tips','On-ear pads'),
          ('Included cables','USB-C charge cable sold separately','USB-C and analog audio cables included')]),
       'Manufacturer specifications: <a href="https://support.apple.com/en-us/125135">Apple</a> · <a href="https://www.beatsbydre.com/support/headphones/solo4">Beats support</a> · <a href="https://www.beatsbydre.com/headphones/solo4-wireless">Beats specifications</a>. Battery tests use different conditions; this is not our own lab test.')
    bottles=brief('Which size is better for you?','<strong>Owala FreeSip 24 oz:</strong> for a smaller load and both sipping and tilting. <strong>HydroJug Traveler 40 oz:</strong> for more capacity, a handle and a flip straw.',
       table(['Feature','Owala 24 oz','HydroJug 40 oz'],[
          ('Size','24 fl oz / about 710 mL','40 fl oz / about 1,183 mL'),
          ('Height','10.68 in','9.84 in (Cascade model)'),
          ('Fit','3.12 in body diameter','3.04 in base; allow room for handle'),
          ('Lid','Locking carry loop; two drinking styles','Flip straw; maker says sealed when down'),
          ('Cleaning','Lid dishwasher-safe; hand-wash cup recommended','Top rack only per manufacturer')]),
       'Manufacturer details: <a href="https://owalalife.com/products/freesip">Owala</a> · <a href="https://www.thehydrojug.com/products/cascade-40oz-traveler">HydroJug</a>. Measure your own cup holder; we did not test leak resistance or insulation.')
    coffee=brief('How much should a coffee maker cost?','With a $250 first-year budget, 365 cups at $0.50 each and $20 for upkeep, you have <strong>$47.50 for the brewer</strong>.',
       '<p>For a single-serve option, the Keurig K-Express lists 8, 10 and 12 oz servings and a removable 42 oz tank. A compatible reusable coffee filter is sold separately. Check whether you need to include it in your budget.</p>',
       'Example amounts are not retailer offers. Source: <a href="https://www.keurig.com/kexpress">Keurig product details</a>.')
    landing={
      AUDIO:('Beats Solo 4 vs AirPods Pro 3: ANC, Fit & Battery','AirPods Pro 3 offer noise cancellation and up to 8 hours with ANC. Beats Solo 4 offer wired audio and up to 50 hours. Compare fit for flights and commuting.','Beats Solo 4 vs AirPods Pro 3: which should you buy?',audio),
      BOTTLE:('Owala vs HydroJug: 24 oz vs 40 oz, Fit & Refills','For 64 oz a day, a 24 oz FreeSip needs two refills and a 40 oz Traveler needs one. Calculate your own refills and compare cup holder fit, lids and cleaning.','Owala FreeSip vs HydroJug Traveler: 24 oz or 40 oz?',bottles),
      COFFEE:('How Much Should You Spend on a Coffee Maker?','Enter your budget and pod costs to calculate how much you can spend on a coffee maker. Compare first-year costs before checking prices.','How much should you spend on a coffee maker?',coffee),
      'br/escolhas/':('Comparativos de produtos: qual vale a pena comprar?','Compare modelos de air fryer, SSD, mouse, cafeteira e fones. Veja diferenças práticas antes de pesquisar os preços nas lojas.','Comparativos de produtos: qual vale a pena comprar?',None),
      'br/ofertas/informatica/':('Ofertas de Informática: SSD, Mouse e Teclado | Brasil','Encontre produtos de informática da Amazon Brasil e Mercado Livre. Compare SSDs, mouses, teclados e preços registrados por modelo.','Ofertas de informática: SSD, mouse e teclado',None),
    }
    shares={COFFEE,'coffee-cost-calculator/','amazon-deal-calculator/','br/custo-do-cafe/','br/comparar-precos/','dog-food-deals/'}
    categories={key for key in entries if key.startswith('br/ofertas/')}
    guides={key for key in entries if key.startswith(('br/escolhas/','choose/'))}|categories|{AUDIO,BOTTLE,COFFEE,'shopping/usb-c-chargers/'}
    related={
        'choose/nv3-or-990-evo-plus/':('samsung-990-evo-plus-vs-kingston-nv3-1tb/','Compare total cost for both 1 TB drives'),
        'choose/car-charger-or-desk-stand/':('shopping/usb-c-chargers/','Check the power available with two USB-C ports in use'),
        'br/escolhas/ssd-2230-ou-2280/':('br/kingston-nv2-vs-nv3-1tb/','Compare o preço final do NV2 e do NV3 de 1 TB'),
        'br/escolhas/ssd-interno-ou-externo/':('br/kingston-nv2-vs-nv3-1tb/','Calcular o preço de dois SSDs internos de 1 TB'),
    }
    for route in sorted(guides|set(landing)|shares):
        path=root/route/'index.html'
        assert path.is_file() and route in entries,route
        doc=path.read_text()
        if route in landing:
            title,desc,h1,block=landing[route]
            doc=metadata(doc,title,desc,h1)
            if block:
                doc=prioritize_models(doc,route,block)
        if route=='shopping/usb-c-chargers/':
            doc=charger_guide(doc)
        if route.startswith('br/ofertas/'):
            doc=category_guides(doc)
        if route in related:
            target,label=related[route]
            assert target in entries and '<div class="reading">' in doc
            if 'href="/'+target+'"' not in doc:
                doc=doc.replace('<div class="reading">',f'<p><a class="calc" href="/{target}">{label} →</a></p><div class="reading">',1)
        doc=guide_tools.enhance(doc,route,AUDIO,BOTTLE)
        if route in guides:
            # Do not change article dates just for adding share controls.
            anchor=next(k for k in ('<div class="reading">','<section class="panel np-example">','<section class="np-category-copy">','<h2 id="calculators">','</main>') if k in doc)
            doc=doc.replace(anchor,guide_share(route)+anchor,1)
            doc=doc.replace('</head>','<script defer src="/guide-share.js"></script></head>',1)
        if route in ('amazon-deal-calculator/','br/comparar-precos/'):
            doc=doc.replace('</main>',widget(route.startswith('br/'))+'</main>',1)
            doc=doc.replace('</head>','<script defer src="/unit-widget.js"></script></head>',1)
        if route in shares:
            # Remove shared values before the analytics tag runs. Keep only a bounded fragment in memory.
            strip='<script>(function(){var h=location.hash;if(h.indexOf("#npcalc=")===0){if(h.length<=1200)window.npCalcShared=h;history.replaceState(history.state,"",location.pathname+location.search);}})();</script>'
            doc=doc.replace('<head>','<head>'+strip,1)
            doc=doc.replace('</head>','<script defer src="/calculator-share.js"></script></head>',1)
        doc=doc.replace('</head>','<link rel="stylesheet" href="/search-growth.css"></head>',1)
        path.write_text(doc)
        if route in landing or route in shares or route=='shopping/usb-c-chargers/':touch(route)
    count=0
    for route in entries:
        if not route.startswith('br/') or route=='br/' or route.startswith('br/produto/'):
            continue
        path=root/route/'index.html'
        def model_link(match):
            nonlocal count
            product='br/produto/'+match[1].lower()+'/'
            if product not in entries:
                return match[0]
            count+=1
            return 'href="/'+product+'"'
        raw=path.read_text()
        linked=re.sub(r'href="/br/#/produto/([A-Z0-9]+)"',model_link,raw)
        if linked!=raw:path.write_text(linked)
    print('BR exact model links upgraded to public pages:',count)
    tree.write(root/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    print('Search growth:',len(landing),'existing landing pages improved;',len(shares),'shareable calculator pages; existing catalog and affiliate CTAs unchanged')
