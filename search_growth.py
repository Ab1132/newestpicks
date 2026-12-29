"""Improve real, existing search landings and make useful calculations shareable."""
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import json,re,shutil
ROOT=Path(__file__).resolve().parent
DATE='2026-12-29'
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'
AUDIO='comparisons/airpods-pro-3-vs-beats-solo-4/'
BOTTLE='comparisons/owala-freesip-vs-hydrojug-traveler/'
COFFEE='blog/single-serve-coffee-maker-cost-guide/'
CSS='''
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
def publish(root):
    root=Path(root)
    shutil.copyfile(ROOT/'calculator-share.js',root/'calculator-share.js')
    (root/'search-growth.css').write_text(CSS)
    tree=ET.parse(root/'sitemap.xml')
    ET.register_namespace('',NS[1:-1])
    entries={urlsplit(node.findtext(NS+'loc')).path.strip('/')+'/':node for node in tree.getroot().findall(NS+'url')}
    def touch(route):
        entry=entries[route];stamp=entry.find(NS+'lastmod')
        if stamp is None:stamp=ET.SubElement(entry,NS+'lastmod')
        stamp.text=DATE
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
    coffee=brief('How much should a coffee maker cost?','Work backward from your first-year budget instead of the sticker price. Example: a $250 budget, 365 cups at $0.50 each, and $20 for upkeep leave <strong>$47.50 for the brewer</strong>.',
       '<p>For a single-serve option, the Keurig K-Express lists 8, 10 and 12 oz servings and a removable 42 oz tank. A compatible reusable coffee filter is sold separately. Enter your own pod cost in the calculator below before comparing the machine price.</p>',
       'Example amounts are not retailer offers. Source: <a href="https://www.keurig.com/kexpress">Keurig product details</a>.')
    landing={
      AUDIO:('Beats Solo 4 vs AirPods Pro 3: ANC, Fit & Battery','Compare Beats Solo 4 and AirPods Pro 3 by noise cancellation, single-charge battery, cables and fit. See which suits your commute or desk.','Beats Solo 4 vs AirPods Pro 3: which should you buy?',audio),
      BOTTLE:('Owala vs HydroJug: 24 oz vs 40 oz, Fit & Refills','Compare Owala FreeSip 24 oz and HydroJug Traveler 40 oz by dimensions, lid, cleaning and refills. Find the size that fits your routine.','Owala FreeSip vs HydroJug Traveler: 24 oz or 40 oz?',bottles),
      COFFEE:('How Much Should You Spend on a Coffee Maker?','Enter your budget and pod costs to calculate how much you can spend on a coffee maker. Compare first-year costs before checking prices.','How much should you spend on a coffee maker?',coffee),
      'br/escolhas/':('Comparativos de produtos: qual vale a pena comprar?','Compare modelos de air fryer, SSD, mouse, cafeteira e fones. Veja diferenças práticas antes de pesquisar os preços nas lojas.','Comparativos de produtos: qual vale a pena comprar?',None),
      'br/ofertas/informatica/':('Ofertas de Informática: SSD, Mouse e Teclado | Brasil','Encontre produtos de informática da Amazon Brasil e Mercado Livre. Compare SSDs, mouses, teclados e preços registrados por modelo.','Ofertas de informática: SSD, mouse e teclado',None),
    }
    shares={COFFEE,'coffee-cost-calculator/','amazon-deal-calculator/','br/custo-do-cafe/','br/comparar-precos/','dog-food-deals/'}
    for route in set(landing)|shares:
        path=root/route/'index.html'
        assert path.is_file() and route in entries,route
        doc=path.read_text()
        if route in landing:
            title,desc,h1,block=landing[route]
            doc=metadata(doc,title,desc,h1)
            if block:
                # Replace the repeated top-of-page example, not the product card.
                doc,n=re.subn(r'<aside data-example="decision".*?</aside>',lambda _:block,doc,count=1,flags=re.S)
                assert n==1,route
        if route in shares:
            # Remove shared values before the analytics tag runs. Keep only a bounded fragment in memory.
            strip='<script>(function(){var h=location.hash;if(h.indexOf("#npcalc=")===0){if(h.length<=1200)window.npCalcShared=h;history.replaceState(history.state,"",location.pathname+location.search);}})();</script>'
            doc=doc.replace('<head>','<head>'+strip,1)
            doc=doc.replace('</head>','<script defer src="/calculator-share.js"></script></head>',1)
        doc=doc.replace('</head>','<link rel="stylesheet" href="/search-growth.css"></head>',1)
        path.write_text(doc)
        touch(route)
    tree.write(root/'sitemap.xml',encoding='utf-8',xml_declaration=True)
    print('Search growth:',len(landing),'existing landing pages improved;',len(shares),'shareable calculator pages; existing catalog and affiliate CTAs unchanged')
