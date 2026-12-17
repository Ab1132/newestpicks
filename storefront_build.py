"""Build the conversion surfaces for both stores from approved products only."""
import hashlib
import json
import re
import subprocess
from html import escape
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
              "imageAuthorized", "observedAt", "observedOn", "reportedPrice", "specs", "features")
    items = []
    for row in raw["items"]:
        d = {k: row[k] for k in fields if row.get(k)}
        if row.get("historicalPrice"):
            d["historicalPrice"] = {k: v for k, v in row["historicalPrice"].items()
                                    if k in {"amountCents", "checkedAt", "source", "code",
                                             "referenceCents", "referenceType"}}
        if row.get("historicalPromo") and (row.get("promo") or {}).get("hideAfter","9999") <= raw["generatedAt"]:
            d["historicalPromo"] = {k:row["historicalPromo"][k] for k in ("observedAt", "percent")}
            # Preserve the expiry and code indicator. Keep archived copy in the full export.
            d["promo"] = {k: row["promo"].get(k) for k in ("observedAt", "hideAfter", "code")}
        elif row.get("promo"):
            d["promo"] = row["promo"]
        items.append(d)
    slim = {k: raw[k] for k in ("version", "generatedAt", "capturedCount", "fullCatalog")}
    slim["items"] = items
    (dest / "catalog-lite.json").write_text(json.dumps(slim, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    source = change(source, "fetch('./catalogo.json'", "fetch('./catalog-lite.json'")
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
    source = change(source, "const q=String(f.q||'').toLowerCase().trim()", r"""const normalizeTerm=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/air[\s-]*fryer/g,'airfryer').replace(/usb[\s-]*c\b/g,'usbc');
 const q=normalizeTerm(String(f.q||'')).trim()""")
    source = change(source, "q.every(t=>(d.t+' '+d.asin).toLowerCase().includes(t))",
                    "q.every(t=>(d.searchKey||(d.searchKey=normalizeTerm(d.t+' '+d.asin))).includes(t))")
    source = change(source, "filterCatalog(isSaved?products.filter(d=>saved.has(d.asin)):products,filters);",
                    "filterCatalog(isSaved?products.filter(d=>saved.has(d.asin)):products,filters);document.dispatchEvent(new CustomEvent('np:results',{detail:{total:ds.length,ready:catalogReady}}));")
    source = change(source, "document.querySelector('#search input').value=p.get('q')||'';",
                    "const queryBox=document.querySelector('#search input');if(document.activeElement!==queryBox||catalogRoute!==lastUserRoute)queryBox.value=p.get('q')||'';lastUserRoute=catalogRoute;")
    source = change(source, "let catalogReady=false", "let lastUserRoute=null;let catalogReady=false")
    source = change(source, "else window.scrollTo(0,0)});render();", "else window.scrollTo(0,0)});window.npBrowse=()=>({items:products,ready:catalogReady});render();")
    source = change(source, "Go to Amazon →", "View on Amazon →")
    source = change(source, "Featured price & discount picks", "Price highlights")
    source = change(source, "No coupon required · dated prices and discounts · verify on Amazon",
                    "Past prices and discounts. Check Amazon for today’s price.")
    source = change(source, "Find your next deal", "Filter & sort")
    source = change(source, "← All deals", "← All products")
    source = change(source, "Paid link · prices may change", "Paid link")
    source = change(source, "Explore Amazon picks", "Explore the catalog")
    # Explicit pagination keeps the editorial section and footer reachable.
    start = source.index("if('IntersectionObserver' in window){catalogObserver=new IntersectionObserver")
    end = source.index("catalogObserver.observe(more);}",start)+len("catalogObserver.observe(more);}")
    return source[:start]+source[end:]


def main_nav(br):
    if br:
        links = [("Todos os produtos", "#/catalogo"), ("Casa e cozinha", "/br/ofertas/casa-e-cozinha/"),
                 ("Eletrônicos", "/br/ofertas/eletronicos/"), ("Informática", "/br/ofertas/informatica/"),
                 ("Beleza", "/br/ofertas/beleza/"), ("Ferramentas", "/br/ofertas/ferramentas/"),
                 ("Até R$ 100", "#/catalogo?budget=100"), ("Comparar preços", "/br/comparar-precos/"),
                 ("Guias", "/br/guias/")]
        actions = '<a href="/br/cupons/">Cupons</a><a href="#/salvos">Favoritos</a><a href="/?market=us" lang="en-US" aria-label="United States, English">US</a>'
        label, placeholder = "Buscar produtos", "Buscar na Amazon e no Mercado Livre"
    else:
        links = [("All products", "#/all"), ("Kitchen", "/kitchen-deals/"), ("Electronics", "/electronics-deals/"),
                 ("Home", "/home-deals/"), ("Beauty", "/beauty-deals/"), ("Tools", "/tools-deals/"),
                 ("Under $25", "/deals-under-25/"), ("Buying guides", "/blog/"), ("Comparisons", "/comparisons/"),
                 ("Reviews", "/reviews/"), ("All categories", "/shopping/")]
        actions = '<a href="/amazon-coupons/">Coupons <span id="nav-coupon-count"></span></a><a href="#/saved">Saved</a><a href="/br/" hreflang="pt-BR" lang="pt-BR" aria-label="Brasil, português">BR</a>'
        label, placeholder = "Search products", "Search products, brands or models"
    categories = "".join(f'<a href="{escape(url)}">{escape(text)}</a>' for text, url in links)
    return f'''<nav class="nav np-mast" aria-label="{"Navegação principal" if br else "Main navigation"}">
    <div class="wrap"><a class="logo" href="#/">Newest<span>Picks</span></a>
    <form class="search" id="search" role="search"><input type="search" name="q" id="q" autocomplete="off" enterkeyhint="search" maxlength="150" placeholder="{placeholder}" aria-label="{label}"><button type="submit" aria-label="{label}"><span class="np-glass" aria-hidden="true"></span></button></form>
    <div class="np-actions">{actions}</div></div><div class="np-row"><div class="wrap np-scroll">{categories}</div></div></nav>'''


def hero(data, br):
    if br:
        ident, title = "B0D98VK8PP", "Air fryer Philips Walita"
        eyebrow, note = "Cozinha", "Série 1000 XL · 6,2 L · 110 V"
        detail, action, disclosure = "#/produto/"+ident, "Ver preço na Amazon", "Link de afiliado"
        guide, learn = "/br/guias/como-escolher-air-fryer/", "Qual tamanho escolher?"
        panels = [("MLB17949789","Café coado ou cápsula?","Calcule o custo por xícara","/br/custo-do-cafe/"),
                  ("B0FNV6GP6K","Amazon ou Mercado Livre?","Compare preço, frete e cupom","/br/comparar-precos/")]
    else:
        ident, title = "B0DVD67F76", "Nespresso Vertuo Pop+"
        eyebrow, note = "Coffee makers", "Single-serve coffee and espresso by De’Longhi"
        detail, action, disclosure = "/product/"+ident.lower()+"/", "Check price on Amazon", "Paid link"
        guide, learn = "/coffee-cost-calculator/", "Calculate cost per cup"
        panels = [("B0764HS4SL","Chopper or knife?","Compare prep and cleanup","/blog/vegetable-chopper-vs-knife/"),
                  ("B085DVNHHK","24 oz or 40 oz?","Choose a water bottle size","/blog/water-bottle-size-for-work-and-gym/")]
    d = data.get(ident)
    if not d or not d.get('img') or not d.get('affiliate' if br else 'imageAuthorized'):
        return '<section class="wrap brand-hero" id="brand-hero"><a href="'+guide+'">'+learn+'</a></section>'
    extra = ''.join(f'''<a class="np-sidepick" href="{url}"><img loading="lazy" decoding="async" referrerpolicy="no-referrer" src="{escape(data[key]["img"])}" alt="" width="90" height="90"><span><strong>{heading}</strong><small>{sub} →</small></span></a>'''
                    for key, heading, sub, url in panels if key in data)
    return f'''<section class="wrap brand-hero np-hero" id="brand-hero">
      <div class="np-feature"><div class="np-copy">
      <span class="np-type">{eyebrow}</span>
      <h2><a href="{detail}">{title}</a></h2><p>{note}</p>
      <div class="np-exit"><a class="np-cta" data-store="amazon" data-product-id="{ident}" data-affiliate="true" href="{escape(d["url"])}" target="_blank" rel="sponsored nofollow noopener">{action} ↗</a><small>{disclosure}</small></div>
      <a class="np-advice" href="{guide}">{learn} →</a></div>
      <a class="np-feature-photo" aria-label="{escape(d["t"])}" href="{detail}"><img alt="{escape(d["t"])}" width="375" height="300" fetchpriority="high" loading="eager" referrerpolicy="no-referrer" src="{escape(d["img"])}"></a></div>
      <div class="np-read">{extra}</div></section>'''


def refresh_home(dest, br, shared):
    file = dest / ("br/index.html" if br else "index.html")
    content = file.read_text(encoding="utf-8")
    raw = json.loads((file.parent / "catalogo.json").read_text(encoding="utf-8"))
    items = {r['id' if br else 'asin']:r for r in (raw if br else raw['items'])}
    if not br:
        content = re.sub(r'<a href="/br/" hreflang="pt-BR" lang="pt-BR" style="[^"]*">.*?</a>', '', content, count=1)
        content = change(content, 'See all 10 with buying checklists', 'Shop product picks →')
        content = change(content, 'Featured price &amp; discount picks', 'Price highlights')
        content = change(content, 'No coupon required · dated prices and discounts · verify on Amazon', 'Past prices and discounts. Check Amazon for today’s price.')
        content = change(content, '<div class="status">', '<div class="status" hidden>')
    else:
        content = change(content, '<div class="status">', '<div class="status" hidden>')
        content = change(content, '<nav class="nav">', '<a class="skiplink" href="#main">Pular para produtos</a><nav class="nav">')
        content = change(content, 'Percentuais e preços registrados anteriormente, não ofertas atuais confirmadas. Confira o valor na loja.', 'Preços e descontos históricos. Confira o valor de hoje na loja.')
        content = change(content, '<section class="filterpanel">', '<section class="filterpanel" id="catalog-filters">')
    start = content.index('<nav class="nav">')
    end = content.index('<section class="wrap featured-strip"',start)
    content = content[:start] + main_nav(br) + hero(items, br) + content[end:]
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
