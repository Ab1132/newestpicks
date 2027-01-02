"""Build the conversion surfaces for both stores from approved products only."""
import hashlib
import json
import re
import subprocess
from html import escape
from shop_front import US_PICKS, cover, metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def change(text, old, new):
    if old not in text:
        raise ValueError("Missing storefront hook: " + old[:100])
    return text.replace(old, new, 1)


def optimize_us(dest, source):
    """Leave the full public JSON intact. Only ship data needed for browsing."""
    raw = json.loads((dest / "catalogo.json").read_text(encoding="utf-8"))
    fields = ("asin", "t", "cat", "img", "imgExpiry", "linkOnly", "enabled",
              "imageAuthorized", "observedAt", "observedOn", "reportedPrice", "historicalPrice", "historicalPromo", "historicalDiscount", "specs", "features")
    items = []
    for row in raw["items"]:
        d = {k: row[k] for k in fields if row.get(k)}
        if row.get("promo"):
            # Archived terms and source metadata remain in the full catalog and coupon pages.
            # Browsing only needs the code and time bounds for these inactive offers.
            promo=row["promo"]
            d["promo"]=({k:promo[k] for k in ("code","observedAt","hideAfter","reportedStart","percent") if k in promo}
                        if row.get("historicalPromo") else promo)
        items.append(d)
    from market_tools import stock_alerts
    warnings=stock_alerts("US")
    from picks import US
    by_id={d["asin"]:d for d in items}
    seed=[]
    for rank,(asin,title) in enumerate(US.items(),1):
        d=by_id[asin]
        assert d["imageAuthorized"] and d["enabled"] and d["img"]
        if asin in warnings:d["checkStock"]=True
        d.update(choice=rank,keywords=d["t"],t=title)
        seed.append(dict(d,url="https://www.amazon.com/dp/"+asin+"?tag=newestpicks20-20"))
    # Use the same ordered, authorized models before and after hydration.
    start=source.index("const products=")+len("const products=")
    _,length=json.JSONDecoder().raw_decode(source[start:])
    source=source[:start]+json.dumps(seed,ensure_ascii=False,separators=(",",":"))+source[start+length:]
    slim = {k: raw[k] for k in ("version", "generatedAt", "capturedCount", "fullCatalog")}
    slim["items"] = items
    (dest / "catalog-lite.json").write_text(json.dumps(slim, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Keep the public snapshots intact. The browser only renders the amount,
    # code, date and reference on archived prices. Active offer terms stay intact.
    def browse_row(d):
        row = dict(d)
        for key, unused in (("historicalPrice", {"source", "hideAfter", "currency"}),
                            ("historicalPromo", {"source", "hideAfter"})):
            if row.get(key):
                row[key] = {k:v for k,v in row[key].items() if k not in unused}
        return row
    browser = dict(slim, items=[browse_row(d) for d in items])
    (dest / 'catalog-browse.json').write_text(json.dumps(browser,ensure_ascii=False,separators=(',',':')), encoding='utf-8')
    source = change(source, "fetch('./catalogo.json'", "fetch('./catalog-browse.json'")
    source = change(source, "catalogReady=true;catalogFailed=false;render();",
                    "catalogReady=true;catalogFailed=false;render();document.dispatchEvent(new Event('np:catalog'));")
    source = change(source, "document.getElementById('search').onsubmit=e=>{e.preventDefault();",
                    "document.getElementById('search').onsubmit=e=>{e.preventDefault();e.target.q.blur();")
    source = change(source, "next.delete('page');filterScroll=true;location.hash=(route===",
                    "next.delete('page');filterScroll=true;const dest=(route===")
    source = change(source, "+(next.size?'?'+next:'')};document.querySelector",
                    "+(next.size?'?'+next:'');if(location.hash==='#'+dest){filterScroll=false;document.getElementById('catalog-filters')?.scrollIntoView({block:'start'});}else location.hash=dest;};document.querySelector")
    source = change(source, "detail(d):'<p class=\"empty\">Product not found.</p>'",
                    """detail(d):'<p class="empty" role="status">'+(catalogReady?'Product unavailable. <a href="#/all">Browse all products</a>':catalogFailed?'Unable to load this item. Retrying…':'Loading product…')+'</p>'""")
    # Drop the repeated generic description and the duplicate title under highlights.
    start = source.index('<p>${E(d.description)}</p><h2>Listing highlights')
    end = source.index('<div class="guide">',start)
    source = source[:start]+"""${d.features?.length?'<ul>'+d.features.map(x=>'<li>'+E(x)+'</li>').join('')+'</ul>':''}"""+source[end:]
    search=(ROOT/"shopping-search.js").read_text(encoding="utf-8")
    source=change(source,"function filterCatalog(",search+"\nfunction filterCatalog(")
    start=source.index("const q=String(f.q||'').toLowerCase().trim()")
    end=source.index(";",start)
    source=source[:start]+"const q=shoppingTerms(f.q)"+source[end:]
    source = change(source, "q.every(t=>(d.t+' '+d.asin).toLowerCase().includes(t))",
                    "shoppingMatch(shoppingRow(d),q,d.asin)")
    source = change(source, "filterCatalog(isSaved?products.filter(d=>saved.has(d.asin)):products,filters);",
                    "filterCatalog(isSaved?products.filter(d=>saved.has(d.asin)):products,filters);document.dispatchEvent(new CustomEvent('np:results',{detail:{total:ds.length,ready:catalogReady}}));")
    source = change(source, "document.querySelector('#search input').value=p.get('q')||'';",
                    "const queryBox=document.querySelector('#search input');if(document.activeElement!==queryBox||catalogRoute!==lastUserRoute)queryBox.value=p.get('q')||'';lastUserRoute=catalogRoute;")
    source = change(source, "let catalogReady=false", "let lastUserRoute=null;let catalogReady=false")
    source = change(source, "else window.scrollTo(0,0)});render();", "else window.scrollTo(0,0)});window.npBrowse=()=>({items:products,ready:catalogReady,shoppingKey,shoppingTerms,shoppingMatch,shoppingRow});render();")
    source = change(source, "Go to Amazon →", "View on Amazon →")
    source = change(source, "Featured price & discount picks", "Price highlights")
    source = change(source, "No coupon required · dated prices and discounts · verify on Amazon",
                    "Past prices and discounts. Check Amazon for today’s price.")
    source = change(source, "Find your next deal", "Filter & sort")
    source = change(source, "← All deals", "← All products")
    source = change(source, "Paid link · prices may change", "Paid link")
    source = change(source, "Explore Amazon picks", "Explore the catalog")
    # Keep the bounded observer so scrolling stops at 300 products.
    start=source.index("function featuredOffer(")
    end=source.index("let stripImageObserver;",start)
    source=source[:start]+"const frontPicks=new Set("+json.dumps(list(US_PICKS))+");\n"+"""function featuredProducts(items){
 const stamp=d=>Date.parse(d.reportedPrice?.checkedAt||d.historicalPrice?.checkedAt)||0;
 const tier=d=>active(d)&&d.reportedPrice?3:stamp(d)>=now-3*86400000?2:stamp(d)>=now-7*86400000?1:0;
 const now=Date.now();
 const ranked=items.filter(d=>!frontPicks.has(d.asin)&&d.choice&&!d.checkStock&&d.img&&!d.linkOnly&&!d.promo?.code&&browsePrice(d)!==null).sort((a,b)=>tier(b)-tier(a)||stamp(b)-stamp(a)||browseDiscount(b)-browseDiscount(a)||a.choice-b.choice);
 const group=d=>/mixer|bowl-lift|artisan/i.test(d.t)?'mixer':/ssd|nv3|990 evo/i.test(d.t)?'ssd':
   /espresso|coffee|vertuo/i.test(d.t)?'coffee':/charg/i.test(d.t)?'charger':d.asin;
 const result=[],seen=new Set(),used=new Map();
 while(ranked.length&&result.length<15){
   const recent=new Set(result.slice(-4).map(group));
   const score=d=>Number(recent.has(group(d)))*100+(used.get(d.cat)||0)*4+
     (result.length<3&&browsePrice(d)>2500?2:0)-tier(d);
   let best=0;
   for(let i=1;i<ranked.length;i++)if(score(ranked[i])<score(ranked[best]))best=i;
   const d=ranked.splice(best,1)[0];
   if(seen.has(d.img)||seen.has(d.asin))continue;
   seen.add(d.img);seen.add(d.asin);result.push(d);
   used.set(d.cat,(used.get(d.cat)||0)+1);
 }
 return result;
}
"""+source[end:]
    source=source[:source.index('const promo=d=>')]+"""const promo=d=>active(d)?
 '<div class="history-promo"><strong>'+Number(d.promo.percent)+'% OFF</strong><span>Reported offer</span></div>'+(d.promo.code?coupon(d):''):
 !d.historicalPrice&&d.historicalPromo?historicalPromo(d):'';
"""+source[source.index("const npMoneyFormat="):]
    source=change(source,"return Number(bv.live)", "return Number(bv.price!==null)-Number(av.price!==null)||(a.choice||999)-(b.choice||999)||Number(bv.live)")
    source=source.replace('Price highlights','Editor picks').replace('Past prices and discounts. Check Amazon for today’s price.', 'Compare past prices and discounts. Check today’s price on Amazon.')
    source=source.replace('Past offers and reported prices are not current guarantees. Check Amazon for price and coupon eligibility.', 'As an Amazon Associate I earn from qualifying purchases.')
    source=change(source,"['new','Newest first']","['new','Priced picks first']")
    # The initial strip caption includes a permanent, crawlable guide link.
    start=source.index("document.getElementById('strip-caption').textContent=")
    end=source.index('updateStripButtons();',start)
    source=source[:start]+source[end:]
    # Show different items immediately below the strip. Search and category
    # routes always retain all matching products in normal sort order.
    source=change(source,";document.dispatchEvent(new CustomEvent('np:results'", """
    ;if(path==='/'&&!p.size){
      const shown=new Set(featuredProducts(products).map(d=>d.asin).concat([...frontPicks]));
      ds=ds.filter(d=>!shown.has(d.asin));
    }
    document.dispatchEvent(new CustomEvent('np:results'""")
    # Restore the matching results, including the expanded list, on return.
    source=change(source,"let lastUserRoute=null;", "let lastUserRoute=null,listing=null;")
    source=change(source,"if(catalogRoute!==location.hash){catalogRoute=location.hash;catalogLimit=12;}", r"""
    if(catalogRoute!==location.hash){
      const prev=catalogRoute||'#/';
      const next=location.hash||'#/';
      if(next.startsWith('#/deal/')&&!prev.startsWith('#/deal/')){
        listing=/^#\/(?:all|saved|category\/[a-z0-9_-]+)?(?:\?|$)/i.test(prev)?{url:prev,limit:catalogLimit}:null;
      }
      catalogLimit=listing?.url===next?listing.limit:12;
      catalogRoute=location.hash;
    }""")
    source=change(source,'<a href="#/">← All products</a>', """<a href="${E(listing?.url||'#/')}">← ${listing&&listing.url!=='#/'?'Back to results':'All products'}</a>""")
    source=change(source,"filterFocus='';render();if(stay)", """filterFocus='';
    const from=catalogRoute?.match(/^#\\/deal\\/([A-Z0-9]{10})$/i);
    const returning=from&&listing?.url===(location.hash||'#/');
    render();
    if(returning){
      const item=document.querySelector('article[data-product-route="/deal/'+from[1]+'"]');
      if(item){item.scrollIntoView({block:'center'});item.querySelector('.name')?.focus({preventScroll:true});return;}
    }
    if(stay)""")
    source=change(source,"catalogReady?Math.min(catalogLimit,ds.length)+' of '+ds.length+' products':",
                  "catalogReady?(ds.length===1?'1 product':ds.length?Math.min(catalogLimit,ds.length)+' of '+ds.length+' products':'0 products'):")
    source=change(source,'No products match these combined filters.', 'No matching items in this selection.')
    source=change(source,'const ds=filterCatalog(isSaved?', 'let ds=filterCatalog(isSaved?')
    source=change(source,'function intro(title,text){return', "function intro(title,text){const tag=document.getElementById('brand-hero').hidden?'h1':'h2';return")
    source=change(source,'<h1>${E(title)}</h1>', '<${tag}>${E(title)}</${tag}>')
    source=change(source, """<a href="'+E(p.source)+'" target="_blank" rel="noopener nofollow">'+(p.observationDayUTC?p.observationDayUTC+' UTC':historyDate(p.checkedAt))+'</a>""",
                  """'+(p.observationDayUTC?E(p.observationDayUTC.slice(0,10))+' UTC':historyDate(p.checkedAt))+'""")
    return source


def main_nav(br):
    if br:
        links = [("Todos os produtos", "#/catalogo"), ("Dos vídeos", "/br/videos/"), ("Até R$ 50", "#/catalogo?budget=50"), ("Desconto registrado de 25%+", "#/catalogo?min=25"), ("Amazon Brasil", "/br/modelos/"), ("Mercado Livre", "#/catalogo?store=ml"), ("Casa e cozinha", "/br/ofertas/casa-e-cozinha/"),
                 ("Eletrônicos", "/br/ofertas/eletronicos/"), ("Informática", "/br/ofertas/informatica/"),
                 ("Beleza", "/br/ofertas/beleza/"), ("Ferramentas", "/br/ofertas/ferramentas/"),
                 ("Como escolher", "/br/escolhas/"), ("Comparar preços", "/br/comparar-precos/"),
                 ("Guias", "/br/guias/")]
        actions = '<a href="/br/cupons/">Cupons</a><a href="#/salvos">Favoritos</a><a href="/?market=us" lang="en-US" aria-label="United States, English">US</a>'
        label, placeholder = "Buscar produtos", "Buscar na Amazon e no Mercado Livre"
    else:
        links = [("All products", "#/all"), ("From videos", "/videos/"), ("Under $25", "/deals-under-25/"), ("Model guides", "/models/"), ("Kitchen", "/kitchen-deals/"), ("Electronics", "/electronics-deals/"),
                 ("Home", "/home-deals/"), ("Beauty", "/beauty-deals/"), ("Tools", "/tools-deals/"),
                 ("How to choose", "/choose/"), ("Buying guides", "/blog/"), ("Comparisons", "/comparisons/"),
                 ("Reviews", "/reviews/"), ("All categories", "/shopping/")]
        actions = '<a href="/amazon-coupons/">Coupons <span id="nav-coupon-count"></span></a><a href="#/saved">Saved</a><a href="/br/" hreflang="pt-BR" lang="pt-BR" aria-label="Brasil, português">BR</a>'
        label, placeholder = "Search products", "Search products, brands or models"
    primary = ([('Produtos','#/catalogo'), ('Comparar','/br/escolhas/'), ('Guias','/br/guias/'), ('Vídeos','/br/videos/')] if br else
               [('Products','#/all'), ('Compare','/comparisons/'), ('Guides','/blog/'), ('Videos','/videos/')])
    links.append(('Preços registrados','/br/precos-registrados/') if br else ('Price checks','/price-checks/'))
    extras = "".join(f'<a href="{escape(url)}">{escape(text)}</a>' for text,url in links if url not in dict(primary).values())
    categories = "".join(f'<a href="{escape(url)}">{escape(text)}</a>' for text, url in primary)
    return (f'''<nav class="nav np-mast" aria-label="{"Navegação principal" if br else "Main navigation"}">
    <div class="wrap"><a class="logo" href="#/">Newest<span>Picks</span></a>
    <form class="search" id="search" role="search"><input type="search" name="q" id="q" autocomplete="off" enterkeyhint="search" maxlength="150" placeholder="{placeholder}" aria-label="{label}"><button type="submit" aria-label="{label}"><span class="np-glass" aria-hidden="true"></span></button></form>
    <div class="np-actions">{actions}</div></div><div class="np-row"><div class="wrap np-scroll">{categories}</div></div></nav>''',
            f'''<details class="wrap pick-extra"><summary>{"Categorias e filtros rápidos" if br else "Categories and quick filters"}</summary><div>{extras}</div></details>''')


def refresh_home(dest, br, shared):
    file = dest / ("br/index.html" if br else "index.html")
    content = file.read_text(encoding="utf-8")
    raw = json.loads((file.parent / "catalogo.json").read_text(encoding="utf-8"))
    items = {r['id' if br else 'asin']:r for r in (raw if br else raw['items'])}
    if not br:
        content = re.sub(r'<a href="/br/" hreflang="pt-BR" lang="pt-BR" style="[^"]*">.*?</a>', '', content, count=1)
        content = change(content, 'See all 10 with buying checklists', 'Shop product picks →')
        content = change(content, 'Featured price &amp; discount picks', 'Editor picks')
        content = change(content, 'No coupon required · dated prices and discounts · verify on Amazon', 'Compare past prices and discounts. Check today’s price on Amazon.')
        content = change(content, '<div class="status">', '<div class="status" hidden>')
    else:
        content = change(content, '<div class="status">', '<div class="status" hidden>')
        content = change(content, '<nav class="nav">', '<a class="skiplink" href="#main">Pular para produtos</a><nav class="nav">')
        content = change(content, 'Percentuais e preços registrados anteriormente, não ofertas atuais confirmadas. Confira o valor na loja.', 'Preços e descontos históricos. Confira o valor atual na loja.')
        content = change(content, '<section class="filterpanel">', '<section class="filterpanel" id="catalog-filters">')
    start = content.index('<nav class="nav">')
    end = content.index('<section class="wrap featured-strip"',start)
    nav, extra = main_nav(br)
    content = content[:start] + nav + cover(items, br) + content[end:]
    content = change(content,'<footer', extra+'<footer')
    if br:
        content = change(content, '<h1>Ofertas da Amazon Brasil e do Mercado Livre</h1>', '<h2>Amazon Brasil e Mercado Livre</h2>')
    else:
        content = re.sub(r'<section class="wrap np-spotlight".*?</section>', '', content, count=1, flags=re.S)
        content = re.sub(r'<header class="intro"><h1>.*?</header>', '<header class="intro"><h2>Explore the catalog</h2></header>', content, count=1, flags=re.S)
        content = change(content, 'Compare past prices and discounts. Check today’s price on Amazon.', 'Research-based suggestions, not confirmed current deals.')
    content = metadata(content, br)
    content = change(content, '<body>', '<body class="np-shop">')
    assets = ('<link rel="preconnect" href="https://m.media-amazon.com">'
              + ('<link rel="preconnect" href="https://http2.mlstatic.com">' if br else '')
              + shared)
    lead = items.get("B0D98VK8PP" if br else "B0DVD67F76",{})
    preview = escape(lead.get("img") or "https://www.newestpicks.com/brand-logo.png")
    if not br and 'property="og:title"' not in content:
        title = re.search(r'<title>(.*?)</title>', content).group(1)
        desc = re.search(r'<meta name="description" content="([^"]*)"', content).group(1)
        assets += (f'<meta property="og:type" content="website"><meta property="og:title" content="{title}">'
                   f'<meta property="og:description" content="{desc}"><meta property="og:url" content="https://www.newestpicks.com/">'
                   f'<meta property="og:image" content="{preview}"><meta name="twitter:card" content="summary_large_image">')
    elif br:
        content = content.replace('property="og:image" content="https://www.newestpicks.com/brand-logo.png"',f'property="og:image" content="{preview}"')
    content = change(content, '</head>', assets+'</head>')
    file.write_text(content, encoding='utf-8')
    if not br:
        assert len(content.encode())<50000


def finish(dest):
    def asset(name):
        text = (ROOT / name).read_text(encoding="utf-8")
        if name in ('storefront.css','buying.css'):
            text += '\n' + (ROOT / 'price-history.css').read_text(encoding='utf-8')
        digest = hashlib.sha256(text.encode()).hexdigest()[:16]
        file = dest / "assets" / "np" / (name.split('.')[0]+'-'+digest+Path(name).suffix)
        file.write_text(text, encoding='utf-8')
        if file.suffix == '.js':
            subprocess.run(['node','--check',str(file)],check=True)
        return '/'+file.relative_to(dest).as_posix()
    store_css = asset("storefront.css")
    shared = f'<link rel="stylesheet" href="{store_css}"><script src="{asset("storefront-ui.js")}" defer></script>'
    for br in [False,True]:
        refresh_home(dest,br,shared)
    pages_css = asset("buying.css")
    coupon_script = asset("coupon-search.js")
    calculator_script = asset("price-tools.js")
    for file in dest.rglob("index.html"):
        key = file.relative_to(dest).parent.as_posix()
        html = file.read_text(encoding='utf-8')
        assets = f'<link rel="stylesheet" href="{pages_css}">'
        if key in ('amazon-coupons','br/cupons'):
            assets += f'<script src="{coupon_script}" defer></script>'
        if 'id="np-calculator"' in html:
            assets += f'<script src="{calculator_script}" defer></script>'
        if 'name="viewport"' in html and '/pinterest-web.js' in html:
            html = change(html,'</head>',assets+'</head>')
            file.write_text(html, encoding='utf-8')
