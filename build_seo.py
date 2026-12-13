import json, os, re
from datetime import datetime, timezone
import editorial_layout as ed
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, SubElement, ElementTree, register_namespace

ROOT=Path(__file__).resolve().parent
SECTIONS={"blog":("Blog","Amazon shopping tips, buying guides and coupon advice"),"comparisons":("Product Comparisons","Side-by-side comparisons based on published product information"),"reviews":("Research-based Reviews","Product strengths, limitations and buying considerations; no hands-on testing claims")}
SHOP_PAGES={
 "amazon-deals/":("Amazon Deals & Shopping Picks","Find recent Amazon US product picks and learn how to compare the final checkout price.","","Compare the total, not the badge","Check the exact size, color and seller before comparing prices. Include delivery costs, and distinguish an automatically applied discount from a code or a subscription offer.","When to skip a deal","A lower price is not useful if a product is the wrong size, needs costly accessories or has unsuitable return conditions."),
 "amazon-coupons/":("Amazon Coupon Codes & Shopping Tips","Find reported coupon offers and learn how to check eligibility before buying.","coupon","Check code eligibility","Confirm that the code applies to the exact listing and variant. Some codes apply only once per account or only to selected sellers. Enter the code at checkout and check the order summary.","Avoid unexpected charges","Review subscription selections, quantity limits and shipping costs. An advertised coupon may expire or fail to apply; never assume it has been accepted."),
 "electronics-deals/":("Amazon Electronics Deals & Picks","Browse electronics picks and compare compatibility, connectivity and warranty coverage.","electronics","Check compatibility first","Confirm connector types, operating system support, power requirements and whether cables or adapters are included. Compare exact model numbers rather than similar names.","Compare total ownership cost","Check warranty coverage, replacement accessories and any required subscriptions. For displays, consider resolution, refresh rate and the ports your device supports."),
 "kitchen-deals/":("Amazon Kitchen Deals & Picks","Explore kitchen tools and appliances with practical buying criteria.","kitchen","Choose the tool for the job","Check capacity, dimensions, cleaning requirements and whether parts are dishwasher safe. For countertop appliances, measure available space and confirm electrical requirements.","Consider cost per use","A small tool can be more useful than a larger appliance. Compare replacement filters, blades or other consumables, and look at the return policy before ordering."),
 "home-deals/":("Amazon Home & Garden Deals","Browse home picks with advice on dimensions, materials and maintenance.","home","Measure before buying","Measure the intended space, including clearance for doors and drawers. Confirm the actual product dimensions rather than judging scale from a photograph.","Consider maintenance","Check fabric care, assembly requirements, load ratings and whether outdoor products are intended for the expected weather conditions."),
 "beauty-deals/":("Amazon Beauty & Personal Care Deals","Browse beauty and personal care picks with practical shopping considerations.","beauty","Compare the exact formulation","Check the ingredient list, quantity and intended use. For personal care products, compare price per ounce or per unit and avoid buying a large pack before knowing whether it suits you.","Check product suitability","Follow manufacturer instructions and warnings. A discount does not establish effectiveness; check compatibility with your routine and confirm return conditions."),
 "tools-deals/":("Amazon Tools & Home Improvement Deals","Explore tools and home improvement picks with compatibility and safety considerations.","tools","Check the equipment ecosystem","For cordless tools, confirm battery voltage, compatible batteries and whether a charger is included. For hardware, check material, dimensions and installation requirements.","Plan the entire job","Account for required accessories and protective equipment. A kit may cost more upfront but avoid separate purchases; confirm the exact included parts."),
 "deals-under-25/":("Amazon Products Under $25","Browse Amazon products with a recently checked price below $25. Prices and availability can change.","budget25","Recently checked under-$25 picks","Products shown here have a current price observation from Amazon's product data feed. The price can change before checkout, and shipping and taxes may affect your final total.","Verify the final total","Check the exact model, seller, delivery charge and any coupon at checkout. We do not treat an expired or missing price as an under-$25 deal."),
 "deals-under-50/":("Amazon Products Under $50","Browse Amazon products with a recently checked price below $50. Prices and availability can change.","budget50","Recently checked under-$50 picks","Products shown here have a current price observation from Amazon's product data feed. The price can change before checkout, and shipping and taxes may affect your final total.","Compare the final total","Check the exact model, seller, delivery charge and any coupon at checkout. A price observation is not a guarantee of the checkout total.")
}
def e(s):return escape(str(s or ""),quote=True)
def base_url():
    s=(os.getenv("SITE_BASE_URL") or "https://www.newestpicks.com").strip().rstrip("/")
    if s=="https://newestpicks.com":s="https://www.newestpicks.com"
    u=urlsplit(s)
    if u.scheme!="https" or not u.hostname or u.query or u.fragment or u.username or u.password:raise ValueError("Invalid SITE_BASE_URL")
    return s
CSS="""
*{box-sizing:border-box}body{margin:0;font:16px/1.65 system-ui,sans-serif;background:#f3f7f5;color:#142d26}a{color:#095541}.wrap{width:min(1040px,calc(100% - 32px));margin:auto}nav{background:#095541;color:#fff;padding:15px 0}nav .wrap{display:flex;align-items:center;gap:20px;flex-wrap:wrap}nav a{color:white;text-decoration:none}nav .logo{font-size:23px;font-weight:850}nav .logo span{color:#75e4ba}main{padding:26px 0 45px}.hero,.panel,.tile{background:#fff;border:1px solid #dce7e1;border-radius:14px;padding:22px;margin:0 0 16px}.hero{padding:clamp(22px,4vw,38px);background:linear-gradient(120deg,#e7f9ef,#fff 72%)}h1{font-size:clamp(30px,5vw,45px);line-height:1.14;letter-spacing:-1px;margin:0 0 12px}h2{font-size:22px;line-height:1.3}h3{font-size:18px;line-height:1.35;margin:0 0 8px}.lead{font-size:18px;color:#52665e}.kicker{font-size:12px;text-transform:uppercase;letter-spacing:1px;font-weight:bold;color:#095541}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:14px}.tile{display:block;text-decoration:none;color:inherit;margin:0}.tile:hover{border-color:#095541}.tile p,.note{color:#52665e;font-size:14px}.button{display:inline-block;background:#ffd51a;color:#202000;border-radius:24px;padding:10px 18px;text-decoration:none;font-weight:bold}table{width:100%;border-collapse:collapse}th,td{padding:11px;text-align:left;vertical-align:top;border-bottom:1px solid #dce7e1}.scroll{overflow-x:auto}.photo{max-width:100%;width:260px;height:240px;object-fit:contain}.crumb{font-size:13px;color:#52665e}footer{padding:20px 0;border-top:1px solid #dce7e1;font-size:13px;color:#52665e}.paid{font-size:12px;color:#52665e}
"""
GTM_HEAD = "<!-- Google Tag Manager --><script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','GTM-5J2QMVVQ');</script><!-- End Google Tag Manager -->"
GTM_BODY = "<!-- Google Tag Manager (noscript) --><noscript><iframe src=\"https://www.googletagmanager.com/ns.html?id=GTM-5J2QMVVQ\" height=\"0\" width=\"0\" style=\"display:none;visibility:hidden\" title=\"Google Tag Manager\"></iframe></noscript><!-- End Google Tag Manager (noscript) -->"
TRACK = """<script>(function(){if(window.__npAffiliateTracking)return;window.__npAffiliateTracking=true;document.addEventListener('click',function(e){const a=e.target.closest('a[href]');if(!a)return;try{const u=new URL(a.href,location.href),host=u.hostname.toLowerCase();if((host==='amazon.com'||host.endsWith('.amazon.com'))&&u.searchParams.get('tag')==='newestpicks20-20'){window.dataLayer=window.dataLayer||[];window.dataLayer.push({event:'affiliate_click',affiliate_network:'amazon',product_asin:(u.pathname.match(/\\/dp\\/([A-Z0-9]{10})/i)||[])[1]||'',page_path:location.pathname,page_title:document.title,link_text:(a.textContent||'').trim().slice(0,120),link_url:u.origin+u.pathname});}}catch(_){}});})();</script>"""
CSS += """
a:focus-visible,button:focus-visible{outline:3px solid #168866;outline-offset:4px}.skip{position:absolute;left:12px;top:-100px;background:white;padding:12px;z-index:10}.skip:focus{top:12px}.tile{transition:border-color .15s}.panel p{max-width:78ch}.button{min-height:44px}.product-choice{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 0;border-top:1px solid #dce7e1}.toc{background:#fff;color:#142d26}.toc a{display:inline-block;padding:5px 0}.toc li{margin:2px 0}@media(max-width:600px){nav .wrap{gap:12px}nav a{padding:5px 0}.hero,.panel,.tile{padding:17px}.product-choice .button{width:100%;text-align:center}.lead{font-size:16px}}@media(prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
"""
CSS += "body{background:#fafaf8;color:#222923}a{color:#245449}nav[aria-label=\"Main navigation\"]{background:#fff;border-bottom:1px solid #e3e5df;box-shadow:none}nav[aria-label=\"Main navigation\"] a{color:#222923}nav .logo span{color:#38674f}.hero{color:#222923;background:#f0f2ec;border:1px solid #e0e4db;border-radius:8px;box-shadow:none}.hero .kicker{color:#38674f;letter-spacing:.08em}.hero .lead{color:#626a63}.panel,.tile{border:1px solid #e3e5df;border-radius:7px;box-shadow:none}.tile:hover{border-color:#9ea99e}.button{background:#efc65c;color:#222923;border-radius:5px}.button:hover{background:#e7b94d}.toc a{color:#245449!important}.note,.tile p,.paid,.crumb,footer{color:#626a63}a:focus-visible,button:focus-visible{outline-color:#245449}"
SEO_TITLES={"deals/":"Amazon Deals, Coupons & Buying Guides","blog/":"Amazon Shopping Tips & Guides","comparisons/":"Amazon Product Comparisons","reviews/":"Amazon Product Research & Reviews","about/":"About & Editorial Standards","privacy/":"Privacy Policy","affiliate-disclosure/":"Affiliate Disclosure","blog/how-to-use-amazon-coupons/":"How to Use Amazon Coupon Codes","blog/how-to-compare-amazon-deals/":"How to Compare Amazon Deals","blog/electronics-deals-buying-guide/":"Electronics Deals Buying Guide","blog/kitchen-deals-buying-guide/":"Kitchen Deals Buying Guide","blog/home-deals-buying-guide/":"Home & Garden Deals Buying Guide","blog/beauty-deals-buying-guide/":"Beauty & Personal Care Deals","comparisons/airpods-pro-3-vs-beats-solo-4/":"AirPods Pro 3 vs Beats Solo 4","comparisons/owala-freesip-vs-hydrojug-traveler/":"Owala FreeSip 24 oz vs HydroJug Traveler 40 oz","reviews/keurig-k-express-review/":"Keurig K-Express: Research & Buying Guide","reviews/beats-solo-4-review/":"Beats Solo 4: Research & Buying Guide","reviews/owala-freesip-review/":"Owala FreeSip 24 oz: Research & Buying Guide","blog/headphones-for-commuting-and-travel/":"Headphones for Commuting & Travel","blog/water-bottle-size-for-work-and-gym/":"24 oz vs 40 oz Water Bottles","blog/single-serve-coffee-maker-cost-guide/":"Single-Serve Coffee Maker Costs","blog/amazon-deals-budget-checklist/":"Amazon Deal Checklist Before Buying","blog/amazon-home-office-buying-checklist/":"Home Office Shopping Checklist","blog/vegetable-chopper-vs-knife/":"Vegetable Chopper vs Knife","blog/practical-kitchen-gifts/":"Practical Kitchen Gift Ideas","blog/headphone-gift-buying-guide/":"Headphone Gift Buying Guide","more-picks/":"Amazon Product Picks"}
def seo_title(path,title):
    # Keep descriptive search titles short without changing visible headings or URLs.
    label=SEO_TITLES.get(path,' '.join(str(title).split()))
    suffix=' | NewestPicks'
    limit=60-len(suffix)
    if len(label)>limit:
        short=label[:limit].rsplit(' ',1)[0] if ' ' in label[:limit] else label[:limit]
        label=short.rstrip(' ,:;-') or label[:limit]
    return label+suffix
def document(base,path,title,desc,body,index=True,schema=None):
    nav=''.join(f'<a href="{e(base)}/{key}/">{e(v[0])}</a>' for key,v in SECTIONS.items())
    nav+='<a href="/amazon-deals/">Deals</a><a href="/amazon-coupons/">Coupons</a>'
    canonical=base+"/"+path
    editorial=bool(schema and schema.get('@type')=='Article')
    illustrated=editorial or path in ('blog/','reviews/','comparisons/','deals/') or path in SHOP_PAGES
    layout_css='<link rel="stylesheet" href="/editorial-media/layout.css">' if illustrated else ''
    layout_class='wrap editorial-layout' if illustrated else 'wrap'
    cover=(base+'/editorial-media/'+ed.theme(path)+'.svg') if illustrated else ''
    cover_meta=(f'<meta property="og:image" content="{e(cover)}"><meta property="og:image:alt" content="NewestPicks shopping guide illustration">') if cover else ''
    twitter_meta='<meta name="twitter:card" content="summary_large_image">' if cover else '<meta name="twitter:card" content="summary">'
    tag=''
    if schema:tag='<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")+'</script>'
    if index and path:
        segments=path.strip("/").split("/")
        labels={"deals":"Shopping guides","amazon-deals":"Amazon deals","amazon-coupons":"Amazon coupons","electronics-deals":"Electronics","kitchen-deals":"Kitchen","home-deals":"Home & Garden","beauty-deals":"Beauty & Personal Care","tools-deals":"Tools","deals-under-25":"Under $25","deals-under-50":"Under $50","about":"About","privacy":"Privacy","affiliate-disclosure":"Affiliate disclosure","terms":"Terms"}
        crumbs=[{"@type":"ListItem","position":1,"name":"Home","item":base+"/"}]
        for i,segment in enumerate(segments):
            fallback=segment.replace("-"," ").title()
            name=title if i==len(segments)-1 else SECTIONS.get(segment,(labels.get(segment,fallback),""))[0]
            href=base+"/"+"/".join(segments[:i+1])+"/"
            crumbs.append({"@type":"ListItem","position":i+2,"name":name,"item":href})
        breadcrumb={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":crumbs}
        tag+='<script type="application/ld+json">'+json.dumps(breadcrumb,ensure_ascii=False).replace("<","\\u003c")+'</script>'
    return f'''<!doctype html><html lang="en-US"><head><meta charset="utf-8">{GTM_HEAD}<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(seo_title(path,title))}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="{"index,follow" if index else "noindex,follow"}"><link rel="canonical" href="{e(canonical)}"><link rel="icon" href="{e(base)}/favicon.png" type="image/png"><meta property="og:site_name" content="NewestPicks"><meta property="og:type" content="{"article" if schema and schema.get("@type")=="Article" else "website"}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(canonical)}">{twitter_meta}{cover_meta}{tag}<style>{CSS}</style>{layout_css}</head><body>{GTM_BODY}<a class="skip" href="#content">Skip to content</a><nav aria-label="Main navigation"><div class="wrap"><a class="logo" href="{e(base)}/">Newest<span>Picks</span></a>{nav}<a href="{e(base)}/">Product picks</a><a href="{e(base)}/more-picks/">More picks</a></div></nav><main class="{layout_class}" id="content">{body}</main><footer><div class="wrap"><p><strong>As an Amazon Associate I earn from qualifying purchases.</strong></p><p>Independent editorial research. No claim of hands-on testing or guaranteed current prices.</p><a href="{e(base)}/deals/">Shopping hub</a> · <a href="{e(base)}/about/">About & editorial standards</a> · <a href="{e(base)}/privacy/">Privacy Policy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a> · <a href="{e(base)}/terms/">Terms of Service</a></div></footer>{TRACK}</body></html>'''
def hero(t,d):return f'<header class="hero"><div class="kicker">NewestPicks • Shop smarter</div><h1>{e(t)}</h1><p class="lead">{e(d)}</p></header>'
def section(t,p):return f'<section class="panel"><h2>{e(t)}</h2><p>{e(p)}</p></section>'
def link(base,path,t,d):return f'<a class="tile" href="{e(base)}/{e(path)}"><h3>{e(t)}</h3><p>{e(d)}</p></a>'
def grid(content):return '<div class="grid">'+content+'</div>'
def buy(asin):return f'<a class="button" rel="sponsored nofollow noopener" target="_blank" href="https://www.amazon.com/dp/{e(asin)}?tag=newestpicks20-20">Check price on Amazon</a> <span class="paid">Paid link</span>'
def generate(dest,items,now,active):
    base=base_url();dest=Path(dest)
    articles=json.loads((ROOT/"editorial.json").read_text(encoding="utf-8"))
    ed.write_assets(dest)
    paths=['']
    def add(path,title,desc,body,index=True,schema=None):
        target=dest/path/"index.html";target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(document(base,path,title,desc,body,index,schema),encoding="utf-8")
        if index:paths.append(path)
    def tile(a):return ed.tile(base,a)
    def article_grid(a):return '<div class="ed-tile-grid">'+''.join(tile(x) for x in a)+'</div>'
    section_tiles=grid(''.join(link(base,k+"/",v[0],v[1]) for k,v in SECTIONS.items()))
    approved=[d for d in items if d.get("enabled") is True and d.get("imageAuthorized") is True and re.fullmatch("[A-Z0-9]{10}",str(d.get("asin",""))) and d.get("t") and d.get("img")]
    approved.sort(key=lambda d:(active(d,now),str(d.get("observedAt") or d.get("observedOn") or "")),reverse=True)
    # Research entries are not indexed until they have appropriate rights and substantial unique content.
    def offer(d):
        if not active(d,now):return "No current promotion confirmed."
        return str(d["promo"]["percent"])+"% reported savings; verify at checkout."
    picks=grid(''.join(link(base,"product/"+d["asin"].lower()+"/",d["t"],offer(d)) for d in approved[:24]))
    add("deals/","Amazon deals, coupon codes & shopping guides","Explore Amazon US shopping guides, product comparisons, research-based reviews and reported promotions.",hero("Amazon deals, coupon codes & shopping guides","Shop smarter with original buying advice and clearly labeled research.")+section_tiles+grid(''.join(link(base,p,cfg[0],cfg[1]) for p,cfg in SHOP_PAGES.items()))+"<h2>Latest editorial articles</h2>"+article_grid(articles)+"<h2>Recently collected product research</h2>"+picks+f'<p><a href="{e(base)}/">Open the complete research catalog</a></p>',schema={"@context":"https://schema.org","@type":"WebSite","name":"NewestPicks","url":base+"/deals/","inLanguage":"en-US"})
    shop_links=grid(''.join(link(base,path,cfg[0],cfg[1]) for path,cfg in SHOP_PAGES.items()))
    for path,(title,desc,kind,h1,p1,h2,p2) in SHOP_PAGES.items():
        if kind=="coupon":
            selected=[d for d in approved if active(d,now) and (d.get("promo") or {}).get("code")]
            catalog="/#/coupons"
        elif kind=="budget25":
            selected=[d for d in approved if current_price(d) and current_price(d)["amountCents"]<=2500]
            catalog="/#/all?budget=25&priced=1"
        elif kind=="budget50":
            selected=[d for d in approved if current_price(d) and current_price(d)["amountCents"]<=5000]
            catalog="/#/all?budget=50&priced=1"
        elif kind:
            selected=[d for d in approved if d.get("cat")==kind]
            catalog="/#/category/"+kind
        else:
            selected=[d for d in approved if active(d,now) or current_price(d)]
            catalog="/#/all?offer=deals"
        selected.sort(key=lambda d:(bool(current_price(d)),bool(active(d,now)),str(d.get("observedAt") or "")),reverse=True)
        selected=selected[:12]
        body=hero(title,desc)+f'<p><a class="button" href="{e(catalog)}">Browse the full catalog</a></p>'
        body+=section(h1,p1)+section(h2,p2)
        if selected:
            product_data={"slug":path.rstrip("/"),"products":[[d["t"],d["asin"]] for d in selected]}
            body+=ed.products(product_data,approved_by_asin,buy,base,product_price)
        body+='<h2>Explore more shopping categories</h2>'+shop_links
        body+='<h2>Buying guides</h2>'+section_tiles
        schema={"@context":"https://schema.org","@type":"CollectionPage","name":title,"description":desc,"url":base+"/"+path,"inLanguage":"en-US","isPartOf":{"@type":"WebSite","name":"NewestPicks","url":base+"/"}}
        add(path,title,desc,body,schema=schema)
    for key,(title,desc) in SECTIONS.items():
        add(key+"/",title,desc,hero(title,desc)+article_grid([a for a in articles if a["section"]==key]))
    approved_by_asin={d["asin"]:d for d in approved}
    def current_price(d):
        if not isinstance(d,dict): return None
        p=d.get("reportedPrice")
        if not isinstance(p,dict) or p.get("sourceType")!="amazon_creators_api" or p.get("currency")!="USD": return None
        amount=p.get("amountCents")
        if type(amount) is not int or amount<=0: return None
        try:
            checked=datetime.fromisoformat(str(p.get("checkedAt","")).replace("Z","+00:00"))
            expiry=datetime.fromisoformat(str(p.get("hideAfter","")).replace("Z","+00:00"))
        except (TypeError,ValueError): return None
        if checked.tzinfo is None: checked=checked.replace(tzinfo=timezone.utc)
        if expiry.tzinfo is None: expiry=expiry.replace(tzinfo=timezone.utc)
        if not checked<=now<expiry: return None
        code=p.get("code")
        if code and (not active(d,now) or code!=(d.get("promo") or {}).get("code")): return None
        return p
    def product_price(d):
        p=current_price(d)
        if not p: return '<p class="ed-price-note">Current price not available in our feed. Check Amazon for the latest price.</p>'
        amount=p["amountCents"]/100
        comparison=''
        reference=p.get("referenceCents")
        if type(reference) is int and reference>p["amountCents"]:
            label="List price" if p.get("referenceType")=="amazon_uvp" else "Reference price"
            comparison=f'<span class="ed-price-before">{label}: <s>
    guide_targets={
        "electronics-deals-buying-guide":(("electronics",),("usb","cable","charger","hub","adapter","headphone")),
        "kitchen-deals-buying-guide":(("kitchen",),("pan","cookware","skillet","pot")),
        "home-deals-buying-guide":(("home",),("shelf","cabinet","table","storage","chair")),
        "beauty-deals-buying-guide":(("beauty",),("toothbrush","brush head","trimmer","shaver")),
        "amazon-home-office-buying-checklist":(("home","electronics"),("monitor stand","desk","monitor","keyboard","mouse","lamp")),
        "how-to-compare-amazon-deals":((),()),
        "amazon-deals-budget-checklist":((),()),
        "how-to-use-amazon-coupons":((),()),
    }
    for a in articles:
        a=dict(a)
        path=a["section"]+"/"+a["slug"]+"/"
        if not a.get("products") and a["slug"] in guide_targets:
            cats,terms=guide_targets[a["slug"]]
            candidates=[d for d in approved if (not cats or d.get("cat") in cats) and (not terms or any(t in d["t"].lower() for t in terms))]
            seen=set()
            picks_for_guide=[]
            for d in candidates:
                if d["asin"] in seen:continue
                if a["slug"]=="how-to-use-amazon-coupons" and not (active(d,now) and (d.get("promo") or {}).get("code")):continue
                seen.add(d["asin"])
                picks_for_guide.append([d["t"][:150],d["asin"]])
                if len(picks_for_guide)>=6:break
            a["products"]=picks_for_guide
        body=f'<p class="crumb"><a href="{e(base)}/">Home</a> / <a href="{e(base)}/{e(a["section"])}/">{e(SECTIONS[a["section"]][0])}</a></p>'
        if a.get("products"):
            body+=f'<header style="padding:8px 0 12px"><p class="ed-kicker">Shop the picks</p><h1 style="font-size:clamp(26px,4vw,38px);margin:0 0 8px;line-height:1.14">{e(a["title"])}</h1><p style="margin:0;color:#586960">{e(a["desc"])}</p></header>'
            body+=ed.products(a,approved_by_asin,buy,base,product_price)
        else:
            body+=ed.hero(a,SECTIONS[a["section"]][0])
            if a["slug"] in guide_targets:
                cats,_=guide_targets[a["slug"]]
                href="/#/category/"+cats[0] if len(cats)==1 else "/#/all"
                body+=f'<p><a class="button" href="{e(href)}">Shop product picks with photos</a></p>'
        if a["section"]!="blog":body+='<p class="ed-method">Research-based assessment, not hands-on testing.</p>'
        if a.get("rows"):
            columns=[p[0] for p in a["products"]]
            body+='<section class="panel scroll ed-table"><h2>At a glance</h2><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in ["Factor"]+columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in a["rows"])+'</tbody></table></section>'
        contents=''.join(f'<li><a href="#topic-{i}">{e(t)}</a></li>' for i,(t,p) in enumerate(a["parts"],1))
        reading=''.join(f'<section id="topic-{i}"><h2><span class="ed-num">{i:02d}</span>{e(t)}</h2><p>{e(p)}</p></section>' for i,(t,p) in enumerate(a["parts"],1))
        body+='<div class="ed-reading"><article class="ed-article">'+reading+'</article><aside class="ed-sidebar" aria-label="Article contents"><h2>In this guide</h2><ol>'+contents+'</ol><a class="ed-primary" href="/#/all">Browse product picks</a></aside></div>'
        if a.get("sources"):
            body+='<details class="ed-source"><summary>Sources and specifications</summary><ul>'+''.join(f'<li><a href="{e(url)}" rel="noopener">{e(name)}</a></li>' for name,url in a["sources"])+'</ul></details>'
        asins={p[1] for p in a.get("products",[])}
        related=[x for x in articles if x["slug"]!=a["slug"]]
        related.sort(key=lambda x:(len(asins.intersection(p[1] for p in x.get("products",[]))),ed.theme(x["slug"])==ed.theme(a["slug"]),x["section"]==a["section"]),reverse=True)
        body+='<section class="ed-related"><h2>Keep exploring</h2>'+article_grid(related[:3])+'</section>'
        schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["desc"],"inLanguage":"en-US","mainEntityOfPage":base+"/"+path,"image":base+"/editorial-media/"+ed.theme(a["slug"])+".svg","author":{"@type":"Organization","name":"NewestPicks","url":base+"/about/"},"publisher":{"@type":"Organization","name":"NewestPicks"}}
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}",str(a.get("published",""))):
            schema["datePublished"]=a["published"]
        add(path,a["title"],a["desc"],body,schema=schema)
    add("about/","About NewestPicks & editorial standards","Learn how NewestPicks researches Amazon deals and compares products.",hero("About NewestPicks","Independent shopping research for the US market.")+section("Editorial approach","Our guides and comparisons use published product information and practical purchase criteria. We distinguish research-based analysis from hands-on testing, and do not fabricate ratings or reviews.")+section("Reported deals","Promotions can change or end early. We keep research entries separate from indexed editorial content and expire reported offers after their freshness window. Verify eligibility and the final total before checkout.")+section("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases. Paid links are labeled. Amazon is responsible for the purchase, delivery and returns.")+section_tiles)
    add("privacy/","Privacy Policy","Read the NewestPicks Privacy Policy, including website analytics, affiliate links and our planned Pinterest API integration.",hero("Privacy Policy","NewestPicks | Last updated: December 11, 2026.")+section("Who we are","NewestPicks is an independent shopping research and affiliate website operated under the NewestPicks name. This Privacy Policy covers newestpicks.com, www.newestpicks.com and the planned NewestPicks social publishing integration. We do not operate Amazon or Pinterest, and visitors do not need an account with either service to browse our website.")+section("Information we collect","Our hosting provider may process IP addresses, browser and device details, requested pages, timestamps and technical logs to deliver and protect the website. We use Google Tag Manager and Google Analytics to measure visits, navigation and outbound affiliate clicks. Analytics may use cookies or similar identifiers. Saved product identifiers are stored locally in your browser. If you contact us, we receive the information you choose to provide. We do not collect payment card details or process purchases.")+section("How we use information","We use this information to operate and secure the site, understand its performance, improve shopping content, measure referrals, respond to requests and comply with applicable legal obligations. Where required by law, processing is based on consent, legitimate interests or another applicable legal basis.")+section("Pinterest integration (planned)","Our proposed integration is an internal content publishing tool for the NewestPicks business account. It is not available to website visitors and does not require them to sign in to Pinterest. If API access is approved, the authorized account administrator will use Pinterest OAuth to grant only the permissions needed to identify the account, select a board and create individually reviewed Pins. Pins will use original or appropriately licensed media and link to NewestPicks. We will not access other people's private accounts, collect Pinterest passwords, sell Pinterest API data, combine it with external advertising profiles or use it to train AI models.")+section("Pinterest credentials and data","Pinterest access credentials will be held in restricted server-side secret storage, not embedded in public pages or logs. Account and board information will be requested only when needed to operate the integration. We will not retain Pinterest API response data except where explicitly permitted by Pinterest. The administrator can revoke the app's authorization in Pinterest settings; we will remove associated credentials when access is disconnected. The integration is not currently authorized to publish Pins.")+section("Service providers and affiliate links","Vercel provides website hosting; Google provides tag management and analytics; GitHub hosts our code and restricted automation. These services process information according to their applicable terms and privacy notices. Amazon handles purchases and affiliate attribution under its own privacy policy. Pinterest handles its own platform data under its privacy policy. We may disclose information to service providers for these purposes or when legally required. We do not sell Pinterest API information.")+section("Retention and security","Browser-saved picks remain on your device until cleared. Hosting and analytics records are retained according to the relevant service configuration and provider policies. We retain communications only as needed to respond or meet legal obligations. We restrict access to credentials and use HTTPS; no method of transmission or storage is completely secure.")+section("Your privacy choices and rights","You can clear browser storage and cookies, use browser privacy controls, and disable Google Analytics with Google's opt-out add-on. Depending on applicable law, you may have rights to access, correct, delete or restrict processing of personal information, withdraw consent, object to processing or complain to a competent authority. If information is processed outside your country, applicable safeguards and provider terms may apply.")+section("Children","NewestPicks is a general-audience shopping website and is not directed to children under 13. Our planned Pinterest integration is for authorized adult account administrators.")+section("Contact and updates","For privacy questions, data access or deletion requests, contact the NewestPicks operator at newestpicks81@gmail.com or through the official NewestPicks Facebook page linked below. We will publish changes to this Privacy Policy on this page with a revised date.")+'''<section class="panel"><h2>Contact and provider privacy resources</h2><p>Email: <a href="mailto:newestpicks81@gmail.com">newestpicks81@gmail.com</a></p><p><a href="https://www.facebook.com/1451697621368544" rel="noopener">Contact NewestPicks on Facebook</a></p><p><a href="https://policies.google.com/privacy">Google Privacy Policy</a> · <a href="https://tools.google.com/dlpage/gaoptout">Google Analytics opt-out</a> · <a href="https://vercel.com/legal/privacy-policy">Vercel Privacy Policy</a> · <a href="https://policy.pinterest.com/en/privacy-policy">Pinterest Privacy Policy</a></p></section>''')
    add("affiliate-disclosure/","Affiliate disclosure","Understand how NewestPicks may earn commissions from Amazon links.",hero("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases.")+section("Paid links","Some links take you to Amazon using our affiliate tracking ID. We may receive a commission on qualifying purchases. We do not process orders or payments.")+section("Editorial independence","Our published guides distinguish research from hands-on testing. A commission does not establish product quality. Confirm the exact product, price and terms on Amazon before buying."))
    add("terms/","Terms of Service","Terms governing use of NewestPicks, its shopping research and affiliate links.",hero("Terms of Service","Last updated: December 11, 2026.")+section("Use of NewestPicks","NewestPicks provides independent shopping research, reported offers, product comparisons and buying guides for informational purposes. By using the site, you agree to these terms to the extent permitted by applicable law.")+section("Affiliate links and purchases","As an Amazon Associate I earn from qualifying purchases. NewestPicks does not sell products, process payments or fulfill orders. Purchases, delivery, warranties and returns are governed by the applicable merchant terms. Review the final price and conditions on Amazon before purchasing.")+section("Accuracy and availability","Prices, discounts, coupon eligibility and availability may change at any time. Reported offers are not a guarantee of savings or eligibility. Research-based content is not necessarily based on hands-on testing. We may correct or remove information as needed.")+section("Acceptable use","Do not use the site unlawfully, interfere with its operation, distribute malicious content or attempt unauthorized access. Respect intellectual property rights. Third-party product names, images and trademarks belong to their respective owners.")+section("External services and social platforms","Links to Amazon and other services are subject to those services' terms and privacy policies. NewestPicks may use its own authorized social media accounts to distribute original shopping content. Visitors are not required to authorize a social account to browse the site.")+section("Limitations","The website is provided as available. To the extent permitted by applicable law, NewestPicks makes no guarantee of uninterrupted access or the accuracy of third-party information. Nothing in these terms excludes rights or remedies that cannot lawfully be excluded.")+section("Updates","We may update these terms by publishing a revised version on this page. Review our privacy information and affiliate disclosure for additional details.")+f'<section class="panel"><a href="{e(base)}/privacy/">Privacy Policy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a> · <a href="{e(base)}/about/">About NewestPicks</a></section>')
    # Keep the old directory URL working without publishing photo-less listings.
    directory=hero("Explore Amazon product picks","Browse our catalog of products with photos.")+'<p><a href="'+e(base)+'/#/all">Browse all products</a></p>'
    add("more-picks/","More Amazon product picks","Browse the NewestPicks product catalog with photos.",directory,index=False)
    for d in approved:
        a=d["asin"];title=d["t"];desc="Product research entry. Check the current listing and offer conditions on Amazon."
        body=hero(title,desc)+f'<section class="panel"><img class="photo" src="{e(d["img"])}" alt="{e(title)}" referrerpolicy="no-referrer"><p>{e(offer(d))}</p>{product_price(d)}<p>ASIN: {e(a)}</p>{buy(a)}</section>'+section_tiles
        add("product/"+a.lower()+"/",title,desc,body,index=False)
    register_namespace("","http://www.sitemaps.org/schemas/sitemap/0.9")
    root=Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
    for p in sorted(set(paths)):
        u=SubElement(root,"{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        SubElement(u,"{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text=base+"/"+p
    ElementTree(root).write(dest/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (dest/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
    # Preserve webmaster verification files if the owner adds them to the repository.
    for p in list(ROOT.glob("google*.html"))+[ROOT/"BingSiteAuth.xml"]:
        if p.is_file() and p.name!="index.html": (dest/p.name).write_bytes(p.read_bytes())
    print("SEO:",len(paths),"indexable editorial URLs;",len(approved),"noindex product research pages")
+f'{reference/100:,.2f}</s></span><span class="ed-price-savings">Save 
    guide_targets={
        "electronics-deals-buying-guide":(("electronics",),("usb","cable","charger","hub","adapter","headphone")),
        "kitchen-deals-buying-guide":(("kitchen",),("pan","cookware","skillet","pot")),
        "home-deals-buying-guide":(("home",),("shelf","cabinet","table","storage","chair")),
        "beauty-deals-buying-guide":(("beauty",),("toothbrush","brush head","trimmer","shaver")),
        "amazon-home-office-buying-checklist":(("home","electronics"),("monitor stand","desk","monitor","keyboard","mouse","lamp")),
        "how-to-compare-amazon-deals":((),()),
        "amazon-deals-budget-checklist":((),()),
        "how-to-use-amazon-coupons":((),()),
    }
    for a in articles:
        a=dict(a)
        path=a["section"]+"/"+a["slug"]+"/"
        if not a.get("products") and a["slug"] in guide_targets:
            cats,terms=guide_targets[a["slug"]]
            candidates=[d for d in approved if (not cats or d.get("cat") in cats) and (not terms or any(t in d["t"].lower() for t in terms))]
            seen=set()
            picks_for_guide=[]
            for d in candidates:
                if d["asin"] in seen:continue
                if a["slug"]=="how-to-use-amazon-coupons" and not (active(d,now) and (d.get("promo") or {}).get("code")):continue
                seen.add(d["asin"])
                picks_for_guide.append([d["t"][:150],d["asin"]])
                if len(picks_for_guide)>=6:break
            a["products"]=picks_for_guide
        body=f'<p class="crumb"><a href="{e(base)}/">Home</a> / <a href="{e(base)}/{e(a["section"])}/">{e(SECTIONS[a["section"]][0])}</a></p>'
        if a.get("products"):
            body+=f'<header style="padding:8px 0 12px"><p class="ed-kicker">Shop the picks</p><h1 style="font-size:clamp(26px,4vw,38px);margin:0 0 8px;line-height:1.14">{e(a["title"])}</h1><p style="margin:0;color:#586960">{e(a["desc"])}</p></header>'
            body+=ed.products(a,approved_by_asin,buy,base,product_price)
        else:
            body+=ed.hero(a,SECTIONS[a["section"]][0])
            if a["slug"] in guide_targets:
                cats,_=guide_targets[a["slug"]]
                href="/#/category/"+cats[0] if len(cats)==1 else "/#/all"
                body+=f'<p><a class="button" href="{e(href)}">Shop product picks with photos</a></p>'
        if a["section"]!="blog":body+='<p class="ed-method">Research-based assessment, not hands-on testing.</p>'
        if a.get("rows"):
            columns=[p[0] for p in a["products"]]
            body+='<section class="panel scroll ed-table"><h2>At a glance</h2><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in ["Factor"]+columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in a["rows"])+'</tbody></table></section>'
        contents=''.join(f'<li><a href="#topic-{i}">{e(t)}</a></li>' for i,(t,p) in enumerate(a["parts"],1))
        reading=''.join(f'<section id="topic-{i}"><h2><span class="ed-num">{i:02d}</span>{e(t)}</h2><p>{e(p)}</p></section>' for i,(t,p) in enumerate(a["parts"],1))
        body+='<div class="ed-reading"><article class="ed-article">'+reading+'</article><aside class="ed-sidebar" aria-label="Article contents"><h2>In this guide</h2><ol>'+contents+'</ol><a class="ed-primary" href="/#/all">Browse product picks</a></aside></div>'
        if a.get("sources"):
            body+='<details class="ed-source"><summary>Sources and specifications</summary><ul>'+''.join(f'<li><a href="{e(url)}" rel="noopener">{e(name)}</a></li>' for name,url in a["sources"])+'</ul></details>'
        asins={p[1] for p in a.get("products",[])}
        related=[x for x in articles if x["slug"]!=a["slug"]]
        related.sort(key=lambda x:(len(asins.intersection(p[1] for p in x.get("products",[]))),ed.theme(x["slug"])==ed.theme(a["slug"]),x["section"]==a["section"]),reverse=True)
        body+='<section class="ed-related"><h2>Keep exploring</h2>'+article_grid(related[:3])+'</section>'
        schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["desc"],"inLanguage":"en-US","datePublished":a.get("published","2026-12-08"),"mainEntityOfPage":base+"/"+path,"image":base+"/editorial-media/"+ed.theme(a["slug"])+".svg","author":{"@type":"Organization","name":"NewestPicks","url":base+"/about/"},"publisher":{"@type":"Organization","name":"NewestPicks"}}
        add(path,a["title"],a["desc"],body,schema=schema)
    add("about/","About NewestPicks & editorial standards","Learn how NewestPicks researches Amazon deals and compares products.",hero("About NewestPicks","Independent shopping research for the US market.")+section("Editorial approach","Our guides and comparisons use published product information and practical purchase criteria. We distinguish research-based analysis from hands-on testing, and do not fabricate ratings or reviews.")+section("Reported deals","Promotions can change or end early. We keep research entries separate from indexed editorial content and expire reported offers after their freshness window. Verify eligibility and the final total before checkout.")+section("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases. Paid links are labeled. Amazon is responsible for the purchase, delivery and returns.")+section_tiles)
    add("privacy/","Privacy Policy","Read the NewestPicks Privacy Policy, including website analytics, affiliate links and our planned Pinterest API integration.",hero("Privacy Policy","NewestPicks | Last updated: December 11, 2026.")+section("Who we are","NewestPicks is an independent shopping research and affiliate website operated under the NewestPicks name. This Privacy Policy covers newestpicks.com, www.newestpicks.com and the planned NewestPicks social publishing integration. We do not operate Amazon or Pinterest, and visitors do not need an account with either service to browse our website.")+section("Information we collect","Our hosting provider may process IP addresses, browser and device details, requested pages, timestamps and technical logs to deliver and protect the website. We use Google Tag Manager and Google Analytics to measure visits, navigation and outbound affiliate clicks. Analytics may use cookies or similar identifiers. Saved product identifiers are stored locally in your browser. If you contact us, we receive the information you choose to provide. We do not collect payment card details or process purchases.")+section("How we use information","We use this information to operate and secure the site, understand its performance, improve shopping content, measure referrals, respond to requests and comply with applicable legal obligations. Where required by law, processing is based on consent, legitimate interests or another applicable legal basis.")+section("Pinterest integration (planned)","Our proposed integration is an internal content publishing tool for the NewestPicks business account. It is not available to website visitors and does not require them to sign in to Pinterest. If API access is approved, the authorized account administrator will use Pinterest OAuth to grant only the permissions needed to identify the account, select a board and create individually reviewed Pins. Pins will use original or appropriately licensed media and link to NewestPicks. We will not access other people's private accounts, collect Pinterest passwords, sell Pinterest API data, combine it with external advertising profiles or use it to train AI models.")+section("Pinterest credentials and data","Pinterest access credentials will be held in restricted server-side secret storage, not embedded in public pages or logs. Account and board information will be requested only when needed to operate the integration. We will not retain Pinterest API response data except where explicitly permitted by Pinterest. The administrator can revoke the app's authorization in Pinterest settings; we will remove associated credentials when access is disconnected. The integration is not currently authorized to publish Pins.")+section("Service providers and affiliate links","Vercel provides website hosting; Google provides tag management and analytics; GitHub hosts our code and restricted automation. These services process information according to their applicable terms and privacy notices. Amazon handles purchases and affiliate attribution under its own privacy policy. Pinterest handles its own platform data under its privacy policy. We may disclose information to service providers for these purposes or when legally required. We do not sell Pinterest API information.")+section("Retention and security","Browser-saved picks remain on your device until cleared. Hosting and analytics records are retained according to the relevant service configuration and provider policies. We retain communications only as needed to respond or meet legal obligations. We restrict access to credentials and use HTTPS; no method of transmission or storage is completely secure.")+section("Your privacy choices and rights","You can clear browser storage and cookies, use browser privacy controls, and disable Google Analytics with Google's opt-out add-on. Depending on applicable law, you may have rights to access, correct, delete or restrict processing of personal information, withdraw consent, object to processing or complain to a competent authority. If information is processed outside your country, applicable safeguards and provider terms may apply.")+section("Children","NewestPicks is a general-audience shopping website and is not directed to children under 13. Our planned Pinterest integration is for authorized adult account administrators.")+section("Contact and updates","For privacy questions, data access or deletion requests, contact the NewestPicks operator at newestpicks81@gmail.com or through the official NewestPicks Facebook page linked below. We will publish changes to this Privacy Policy on this page with a revised date.")+'''<section class="panel"><h2>Contact and provider privacy resources</h2><p>Email: <a href="mailto:newestpicks81@gmail.com">newestpicks81@gmail.com</a></p><p><a href="https://www.facebook.com/1451697621368544" rel="noopener">Contact NewestPicks on Facebook</a></p><p><a href="https://policies.google.com/privacy">Google Privacy Policy</a> · <a href="https://tools.google.com/dlpage/gaoptout">Google Analytics opt-out</a> · <a href="https://vercel.com/legal/privacy-policy">Vercel Privacy Policy</a> · <a href="https://policy.pinterest.com/en/privacy-policy">Pinterest Privacy Policy</a></p></section>''')
    add("affiliate-disclosure/","Affiliate disclosure","Understand how NewestPicks may earn commissions from Amazon links.",hero("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases.")+section("Paid links","Some links take you to Amazon using our affiliate tracking ID. We may receive a commission on qualifying purchases. We do not process orders or payments.")+section("Editorial independence","Our published guides distinguish research from hands-on testing. A commission does not establish product quality. Confirm the exact product, price and terms on Amazon before buying."))
    add("terms/","Terms of Service","Terms governing use of NewestPicks, its shopping research and affiliate links.",hero("Terms of Service","Last updated: December 11, 2026.")+section("Use of NewestPicks","NewestPicks provides independent shopping research, reported offers, product comparisons and buying guides for informational purposes. By using the site, you agree to these terms to the extent permitted by applicable law.")+section("Affiliate links and purchases","As an Amazon Associate I earn from qualifying purchases. NewestPicks does not sell products, process payments or fulfill orders. Purchases, delivery, warranties and returns are governed by the applicable merchant terms. Review the final price and conditions on Amazon before purchasing.")+section("Accuracy and availability","Prices, discounts, coupon eligibility and availability may change at any time. Reported offers are not a guarantee of savings or eligibility. Research-based content is not necessarily based on hands-on testing. We may correct or remove information as needed.")+section("Acceptable use","Do not use the site unlawfully, interfere with its operation, distribute malicious content or attempt unauthorized access. Respect intellectual property rights. Third-party product names, images and trademarks belong to their respective owners.")+section("External services and social platforms","Links to Amazon and other services are subject to those services' terms and privacy policies. NewestPicks may use its own authorized social media accounts to distribute original shopping content. Visitors are not required to authorize a social account to browse the site.")+section("Limitations","The website is provided as available. To the extent permitted by applicable law, NewestPicks makes no guarantee of uninterrupted access or the accuracy of third-party information. Nothing in these terms excludes rights or remedies that cannot lawfully be excluded.")+section("Updates","We may update these terms by publishing a revised version on this page. Review our privacy information and affiliate disclosure for additional details.")+f'<section class="panel"><a href="{e(base)}/privacy/">Privacy Policy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a> · <a href="{e(base)}/about/">About NewestPicks</a></section>')
    # Keep the old directory URL working without publishing photo-less listings.
    directory=hero("Explore Amazon product picks","Browse our catalog of products with photos.")+'<p><a href="'+e(base)+'/#/all">Browse all products</a></p>'
    add("more-picks/","More Amazon product picks","Browse the NewestPicks product catalog with photos.",directory,index=False)
    for d in approved:
        a=d["asin"];title=d["t"];desc="Product research entry. Check the current listing and offer conditions on Amazon."
        body=hero(title,desc)+f'<section class="panel"><img class="photo" src="{e(d["img"])}" alt="{e(title)}" referrerpolicy="no-referrer"><p>{e(offer(d))}</p>{product_price(d)}<p>ASIN: {e(a)}</p>{buy(a)}</section>'+section_tiles
        add("product/"+a.lower()+"/",title,desc,body,index=False)
    register_namespace("","http://www.sitemaps.org/schemas/sitemap/0.9")
    root=Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
    for p in sorted(set(paths)):
        u=SubElement(root,"{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        SubElement(u,"{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text=base+"/"+p
    ElementTree(root).write(dest/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (dest/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
    # Preserve webmaster verification files if the owner adds them to the repository.
    for p in list(ROOT.glob("google*.html"))+[ROOT/"BingSiteAuth.xml"]:
        if p.is_file() and p.name!="index.html": (dest/p.name).write_bytes(p.read_bytes())
    print("SEO:",len(paths),"indexable editorial URLs;",len(approved),"noindex product research pages")
+f'{(reference-p["amountCents"])/100:,.2f}</span>'
        checked=str(p.get("checkedAt",""))[:10]
        return f'<div class="ed-price"><strong>
    guide_targets={
        "electronics-deals-buying-guide":(("electronics",),("usb","cable","charger","hub","adapter","headphone")),
        "kitchen-deals-buying-guide":(("kitchen",),("pan","cookware","skillet","pot")),
        "home-deals-buying-guide":(("home",),("shelf","cabinet","table","storage","chair")),
        "beauty-deals-buying-guide":(("beauty",),("toothbrush","brush head","trimmer","shaver")),
        "amazon-home-office-buying-checklist":(("home","electronics"),("monitor stand","desk","monitor","keyboard","mouse","lamp")),
        "how-to-compare-amazon-deals":((),()),
        "amazon-deals-budget-checklist":((),()),
        "how-to-use-amazon-coupons":((),()),
    }
    for a in articles:
        a=dict(a)
        path=a["section"]+"/"+a["slug"]+"/"
        if not a.get("products") and a["slug"] in guide_targets:
            cats,terms=guide_targets[a["slug"]]
            candidates=[d for d in approved if (not cats or d.get("cat") in cats) and (not terms or any(t in d["t"].lower() for t in terms))]
            seen=set()
            picks_for_guide=[]
            for d in candidates:
                if d["asin"] in seen:continue
                if a["slug"]=="how-to-use-amazon-coupons" and not (active(d,now) and (d.get("promo") or {}).get("code")):continue
                seen.add(d["asin"])
                picks_for_guide.append([d["t"][:150],d["asin"]])
                if len(picks_for_guide)>=6:break
            a["products"]=picks_for_guide
        body=f'<p class="crumb"><a href="{e(base)}/">Home</a> / <a href="{e(base)}/{e(a["section"])}/">{e(SECTIONS[a["section"]][0])}</a></p>'
        if a.get("products"):
            body+=f'<header style="padding:8px 0 12px"><p class="ed-kicker">Shop the picks</p><h1 style="font-size:clamp(26px,4vw,38px);margin:0 0 8px;line-height:1.14">{e(a["title"])}</h1><p style="margin:0;color:#586960">{e(a["desc"])}</p></header>'
            body+=ed.products(a,approved_by_asin,buy,base,product_price)
        else:
            body+=ed.hero(a,SECTIONS[a["section"]][0])
            if a["slug"] in guide_targets:
                cats,_=guide_targets[a["slug"]]
                href="/#/category/"+cats[0] if len(cats)==1 else "/#/all"
                body+=f'<p><a class="button" href="{e(href)}">Shop product picks with photos</a></p>'
        if a["section"]!="blog":body+='<p class="ed-method">Research-based assessment, not hands-on testing.</p>'
        if a.get("rows"):
            columns=[p[0] for p in a["products"]]
            body+='<section class="panel scroll ed-table"><h2>At a glance</h2><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in ["Factor"]+columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in a["rows"])+'</tbody></table></section>'
        contents=''.join(f'<li><a href="#topic-{i}">{e(t)}</a></li>' for i,(t,p) in enumerate(a["parts"],1))
        reading=''.join(f'<section id="topic-{i}"><h2><span class="ed-num">{i:02d}</span>{e(t)}</h2><p>{e(p)}</p></section>' for i,(t,p) in enumerate(a["parts"],1))
        body+='<div class="ed-reading"><article class="ed-article">'+reading+'</article><aside class="ed-sidebar" aria-label="Article contents"><h2>In this guide</h2><ol>'+contents+'</ol><a class="ed-primary" href="/#/all">Browse product picks</a></aside></div>'
        if a.get("sources"):
            body+='<details class="ed-source"><summary>Sources and specifications</summary><ul>'+''.join(f'<li><a href="{e(url)}" rel="noopener">{e(name)}</a></li>' for name,url in a["sources"])+'</ul></details>'
        asins={p[1] for p in a.get("products",[])}
        related=[x for x in articles if x["slug"]!=a["slug"]]
        related.sort(key=lambda x:(len(asins.intersection(p[1] for p in x.get("products",[]))),ed.theme(x["slug"])==ed.theme(a["slug"]),x["section"]==a["section"]),reverse=True)
        body+='<section class="ed-related"><h2>Keep exploring</h2>'+article_grid(related[:3])+'</section>'
        schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["desc"],"inLanguage":"en-US","datePublished":a.get("published","2026-12-08"),"mainEntityOfPage":base+"/"+path,"image":base+"/editorial-media/"+ed.theme(a["slug"])+".svg","author":{"@type":"Organization","name":"NewestPicks","url":base+"/about/"},"publisher":{"@type":"Organization","name":"NewestPicks"}}
        add(path,a["title"],a["desc"],body,schema=schema)
    add("about/","About NewestPicks & editorial standards","Learn how NewestPicks researches Amazon deals and compares products.",hero("About NewestPicks","Independent shopping research for the US market.")+section("Editorial approach","Our guides and comparisons use published product information and practical purchase criteria. We distinguish research-based analysis from hands-on testing, and do not fabricate ratings or reviews.")+section("Reported deals","Promotions can change or end early. We keep research entries separate from indexed editorial content and expire reported offers after their freshness window. Verify eligibility and the final total before checkout.")+section("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases. Paid links are labeled. Amazon is responsible for the purchase, delivery and returns.")+section_tiles)
    add("privacy/","Privacy Policy","Read the NewestPicks Privacy Policy, including website analytics, affiliate links and our planned Pinterest API integration.",hero("Privacy Policy","NewestPicks | Last updated: December 11, 2026.")+section("Who we are","NewestPicks is an independent shopping research and affiliate website operated under the NewestPicks name. This Privacy Policy covers newestpicks.com, www.newestpicks.com and the planned NewestPicks social publishing integration. We do not operate Amazon or Pinterest, and visitors do not need an account with either service to browse our website.")+section("Information we collect","Our hosting provider may process IP addresses, browser and device details, requested pages, timestamps and technical logs to deliver and protect the website. We use Google Tag Manager and Google Analytics to measure visits, navigation and outbound affiliate clicks. Analytics may use cookies or similar identifiers. Saved product identifiers are stored locally in your browser. If you contact us, we receive the information you choose to provide. We do not collect payment card details or process purchases.")+section("How we use information","We use this information to operate and secure the site, understand its performance, improve shopping content, measure referrals, respond to requests and comply with applicable legal obligations. Where required by law, processing is based on consent, legitimate interests or another applicable legal basis.")+section("Pinterest integration (planned)","Our proposed integration is an internal content publishing tool for the NewestPicks business account. It is not available to website visitors and does not require them to sign in to Pinterest. If API access is approved, the authorized account administrator will use Pinterest OAuth to grant only the permissions needed to identify the account, select a board and create individually reviewed Pins. Pins will use original or appropriately licensed media and link to NewestPicks. We will not access other people's private accounts, collect Pinterest passwords, sell Pinterest API data, combine it with external advertising profiles or use it to train AI models.")+section("Pinterest credentials and data","Pinterest access credentials will be held in restricted server-side secret storage, not embedded in public pages or logs. Account and board information will be requested only when needed to operate the integration. We will not retain Pinterest API response data except where explicitly permitted by Pinterest. The administrator can revoke the app's authorization in Pinterest settings; we will remove associated credentials when access is disconnected. The integration is not currently authorized to publish Pins.")+section("Service providers and affiliate links","Vercel provides website hosting; Google provides tag management and analytics; GitHub hosts our code and restricted automation. These services process information according to their applicable terms and privacy notices. Amazon handles purchases and affiliate attribution under its own privacy policy. Pinterest handles its own platform data under its privacy policy. We may disclose information to service providers for these purposes or when legally required. We do not sell Pinterest API information.")+section("Retention and security","Browser-saved picks remain on your device until cleared. Hosting and analytics records are retained according to the relevant service configuration and provider policies. We retain communications only as needed to respond or meet legal obligations. We restrict access to credentials and use HTTPS; no method of transmission or storage is completely secure.")+section("Your privacy choices and rights","You can clear browser storage and cookies, use browser privacy controls, and disable Google Analytics with Google's opt-out add-on. Depending on applicable law, you may have rights to access, correct, delete or restrict processing of personal information, withdraw consent, object to processing or complain to a competent authority. If information is processed outside your country, applicable safeguards and provider terms may apply.")+section("Children","NewestPicks is a general-audience shopping website and is not directed to children under 13. Our planned Pinterest integration is for authorized adult account administrators.")+section("Contact and updates","For privacy questions, data access or deletion requests, contact the NewestPicks operator at newestpicks81@gmail.com or through the official NewestPicks Facebook page linked below. We will publish changes to this Privacy Policy on this page with a revised date.")+'''<section class="panel"><h2>Contact and provider privacy resources</h2><p>Email: <a href="mailto:newestpicks81@gmail.com">newestpicks81@gmail.com</a></p><p><a href="https://www.facebook.com/1451697621368544" rel="noopener">Contact NewestPicks on Facebook</a></p><p><a href="https://policies.google.com/privacy">Google Privacy Policy</a> · <a href="https://tools.google.com/dlpage/gaoptout">Google Analytics opt-out</a> · <a href="https://vercel.com/legal/privacy-policy">Vercel Privacy Policy</a> · <a href="https://policy.pinterest.com/en/privacy-policy">Pinterest Privacy Policy</a></p></section>''')
    add("affiliate-disclosure/","Affiliate disclosure","Understand how NewestPicks may earn commissions from Amazon links.",hero("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases.")+section("Paid links","Some links take you to Amazon using our affiliate tracking ID. We may receive a commission on qualifying purchases. We do not process orders or payments.")+section("Editorial independence","Our published guides distinguish research from hands-on testing. A commission does not establish product quality. Confirm the exact product, price and terms on Amazon before buying."))
    add("terms/","Terms of Service","Terms governing use of NewestPicks, its shopping research and affiliate links.",hero("Terms of Service","Last updated: December 11, 2026.")+section("Use of NewestPicks","NewestPicks provides independent shopping research, reported offers, product comparisons and buying guides for informational purposes. By using the site, you agree to these terms to the extent permitted by applicable law.")+section("Affiliate links and purchases","As an Amazon Associate I earn from qualifying purchases. NewestPicks does not sell products, process payments or fulfill orders. Purchases, delivery, warranties and returns are governed by the applicable merchant terms. Review the final price and conditions on Amazon before purchasing.")+section("Accuracy and availability","Prices, discounts, coupon eligibility and availability may change at any time. Reported offers are not a guarantee of savings or eligibility. Research-based content is not necessarily based on hands-on testing. We may correct or remove information as needed.")+section("Acceptable use","Do not use the site unlawfully, interfere with its operation, distribute malicious content or attempt unauthorized access. Respect intellectual property rights. Third-party product names, images and trademarks belong to their respective owners.")+section("External services and social platforms","Links to Amazon and other services are subject to those services' terms and privacy policies. NewestPicks may use its own authorized social media accounts to distribute original shopping content. Visitors are not required to authorize a social account to browse the site.")+section("Limitations","The website is provided as available. To the extent permitted by applicable law, NewestPicks makes no guarantee of uninterrupted access or the accuracy of third-party information. Nothing in these terms excludes rights or remedies that cannot lawfully be excluded.")+section("Updates","We may update these terms by publishing a revised version on this page. Review our privacy information and affiliate disclosure for additional details.")+f'<section class="panel"><a href="{e(base)}/privacy/">Privacy Policy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a> · <a href="{e(base)}/about/">About NewestPicks</a></section>')
    # Keep the old directory URL working without publishing photo-less listings.
    directory=hero("Explore Amazon product picks","Browse our catalog of products with photos.")+'<p><a href="'+e(base)+'/#/all">Browse all products</a></p>'
    add("more-picks/","More Amazon product picks","Browse the NewestPicks product catalog with photos.",directory,index=False)
    for d in approved:
        a=d["asin"];title=d["t"];desc="Product research entry. Check the current listing and offer conditions on Amazon."
        body=hero(title,desc)+f'<section class="panel"><img class="photo" src="{e(d["img"])}" alt="{e(title)}" referrerpolicy="no-referrer"><p>{e(offer(d))}</p>{product_price(d)}<p>ASIN: {e(a)}</p>{buy(a)}</section>'+section_tiles
        add("product/"+a.lower()+"/",title,desc,body,index=False)
    register_namespace("","http://www.sitemaps.org/schemas/sitemap/0.9")
    root=Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
    for p in sorted(set(paths)):
        u=SubElement(root,"{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        SubElement(u,"{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text=base+"/"+p
    ElementTree(root).write(dest/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (dest/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
    # Preserve webmaster verification files if the owner adds them to the repository.
    for p in list(ROOT.glob("google*.html"))+[ROOT/"BingSiteAuth.xml"]:
        if p.is_file() and p.name!="index.html": (dest/p.name).write_bytes(p.read_bytes())
    print("SEO:",len(paths),"indexable editorial URLs;",len(approved),"noindex product research pages")
+f'{amount:,.2f}</strong>{comparison}<small>Amazon price data · checked {e(checked)} · price may change.</small></div>'
    # Shopping-first landings: keep existing social URLs useful and show real
    # catalog products before editorial copy. Only use authorized catalog photos.
    guide_targets={
        "electronics-deals-buying-guide":(("electronics",),("usb","cable","charger","hub","adapter","headphone")),
        "kitchen-deals-buying-guide":(("kitchen",),("pan","cookware","skillet","pot")),
        "home-deals-buying-guide":(("home",),("shelf","cabinet","table","storage","chair")),
        "beauty-deals-buying-guide":(("beauty",),("toothbrush","brush head","trimmer","shaver")),
        "amazon-home-office-buying-checklist":(("home","electronics"),("monitor stand","desk","monitor","keyboard","mouse","lamp")),
        "how-to-compare-amazon-deals":((),()),
        "amazon-deals-budget-checklist":((),()),
        "how-to-use-amazon-coupons":((),()),
    }
    for a in articles:
        a=dict(a)
        path=a["section"]+"/"+a["slug"]+"/"
        if not a.get("products") and a["slug"] in guide_targets:
            cats,terms=guide_targets[a["slug"]]
            candidates=[d for d in approved if (not cats or d.get("cat") in cats) and (not terms or any(t in d["t"].lower() for t in terms))]
            seen=set()
            picks_for_guide=[]
            for d in candidates:
                if d["asin"] in seen:continue
                if a["slug"]=="how-to-use-amazon-coupons" and not (active(d,now) and (d.get("promo") or {}).get("code")):continue
                seen.add(d["asin"])
                picks_for_guide.append([d["t"][:150],d["asin"]])
                if len(picks_for_guide)>=6:break
            a["products"]=picks_for_guide
        body=f'<p class="crumb"><a href="{e(base)}/">Home</a> / <a href="{e(base)}/{e(a["section"])}/">{e(SECTIONS[a["section"]][0])}</a></p>'
        if a.get("products"):
            body+=f'<header style="padding:8px 0 12px"><p class="ed-kicker">Shop the picks</p><h1 style="font-size:clamp(26px,4vw,38px);margin:0 0 8px;line-height:1.14">{e(a["title"])}</h1><p style="margin:0;color:#586960">{e(a["desc"])}</p></header>'
            body+=ed.products(a,approved_by_asin,buy,base,product_price)
        else:
            body+=ed.hero(a,SECTIONS[a["section"]][0])
            if a["slug"] in guide_targets:
                cats,_=guide_targets[a["slug"]]
                href="/#/category/"+cats[0] if len(cats)==1 else "/#/all"
                body+=f'<p><a class="button" href="{e(href)}">Shop product picks with photos</a></p>'
        if a["section"]!="blog":body+='<p class="ed-method">Research-based assessment, not hands-on testing.</p>'
        if a.get("rows"):
            columns=[p[0] for p in a["products"]]
            body+='<section class="panel scroll ed-table"><h2>At a glance</h2><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in ["Factor"]+columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in a["rows"])+'</tbody></table></section>'
        contents=''.join(f'<li><a href="#topic-{i}">{e(t)}</a></li>' for i,(t,p) in enumerate(a["parts"],1))
        reading=''.join(f'<section id="topic-{i}"><h2><span class="ed-num">{i:02d}</span>{e(t)}</h2><p>{e(p)}</p></section>' for i,(t,p) in enumerate(a["parts"],1))
        body+='<div class="ed-reading"><article class="ed-article">'+reading+'</article><aside class="ed-sidebar" aria-label="Article contents"><h2>In this guide</h2><ol>'+contents+'</ol><a class="ed-primary" href="/#/all">Browse product picks</a></aside></div>'
        if a.get("sources"):
            body+='<details class="ed-source"><summary>Sources and specifications</summary><ul>'+''.join(f'<li><a href="{e(url)}" rel="noopener">{e(name)}</a></li>' for name,url in a["sources"])+'</ul></details>'
        asins={p[1] for p in a.get("products",[])}
        related=[x for x in articles if x["slug"]!=a["slug"]]
        related.sort(key=lambda x:(len(asins.intersection(p[1] for p in x.get("products",[]))),ed.theme(x["slug"])==ed.theme(a["slug"]),x["section"]==a["section"]),reverse=True)
        body+='<section class="ed-related"><h2>Keep exploring</h2>'+article_grid(related[:3])+'</section>'
        schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["desc"],"inLanguage":"en-US","datePublished":a.get("published","2026-12-08"),"mainEntityOfPage":base+"/"+path,"image":base+"/editorial-media/"+ed.theme(a["slug"])+".svg","author":{"@type":"Organization","name":"NewestPicks","url":base+"/about/"},"publisher":{"@type":"Organization","name":"NewestPicks"}}
        add(path,a["title"],a["desc"],body,schema=schema)
    add("about/","About NewestPicks & editorial standards","Learn how NewestPicks researches Amazon deals and compares products.",hero("About NewestPicks","Independent shopping research for the US market.")+section("Editorial approach","Our guides and comparisons use published product information and practical purchase criteria. We distinguish research-based analysis from hands-on testing, and do not fabricate ratings or reviews.")+section("Reported deals","Promotions can change or end early. We keep research entries separate from indexed editorial content and expire reported offers after their freshness window. Verify eligibility and the final total before checkout.")+section("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases. Paid links are labeled. Amazon is responsible for the purchase, delivery and returns.")+section_tiles)
    add("privacy/","Privacy Policy","Read the NewestPicks Privacy Policy, including website analytics, affiliate links and our planned Pinterest API integration.",hero("Privacy Policy","NewestPicks | Last updated: December 11, 2026.")+section("Who we are","NewestPicks is an independent shopping research and affiliate website operated under the NewestPicks name. This Privacy Policy covers newestpicks.com, www.newestpicks.com and the planned NewestPicks social publishing integration. We do not operate Amazon or Pinterest, and visitors do not need an account with either service to browse our website.")+section("Information we collect","Our hosting provider may process IP addresses, browser and device details, requested pages, timestamps and technical logs to deliver and protect the website. We use Google Tag Manager and Google Analytics to measure visits, navigation and outbound affiliate clicks. Analytics may use cookies or similar identifiers. Saved product identifiers are stored locally in your browser. If you contact us, we receive the information you choose to provide. We do not collect payment card details or process purchases.")+section("How we use information","We use this information to operate and secure the site, understand its performance, improve shopping content, measure referrals, respond to requests and comply with applicable legal obligations. Where required by law, processing is based on consent, legitimate interests or another applicable legal basis.")+section("Pinterest integration (planned)","Our proposed integration is an internal content publishing tool for the NewestPicks business account. It is not available to website visitors and does not require them to sign in to Pinterest. If API access is approved, the authorized account administrator will use Pinterest OAuth to grant only the permissions needed to identify the account, select a board and create individually reviewed Pins. Pins will use original or appropriately licensed media and link to NewestPicks. We will not access other people's private accounts, collect Pinterest passwords, sell Pinterest API data, combine it with external advertising profiles or use it to train AI models.")+section("Pinterest credentials and data","Pinterest access credentials will be held in restricted server-side secret storage, not embedded in public pages or logs. Account and board information will be requested only when needed to operate the integration. We will not retain Pinterest API response data except where explicitly permitted by Pinterest. The administrator can revoke the app's authorization in Pinterest settings; we will remove associated credentials when access is disconnected. The integration is not currently authorized to publish Pins.")+section("Service providers and affiliate links","Vercel provides website hosting; Google provides tag management and analytics; GitHub hosts our code and restricted automation. These services process information according to their applicable terms and privacy notices. Amazon handles purchases and affiliate attribution under its own privacy policy. Pinterest handles its own platform data under its privacy policy. We may disclose information to service providers for these purposes or when legally required. We do not sell Pinterest API information.")+section("Retention and security","Browser-saved picks remain on your device until cleared. Hosting and analytics records are retained according to the relevant service configuration and provider policies. We retain communications only as needed to respond or meet legal obligations. We restrict access to credentials and use HTTPS; no method of transmission or storage is completely secure.")+section("Your privacy choices and rights","You can clear browser storage and cookies, use browser privacy controls, and disable Google Analytics with Google's opt-out add-on. Depending on applicable law, you may have rights to access, correct, delete or restrict processing of personal information, withdraw consent, object to processing or complain to a competent authority. If information is processed outside your country, applicable safeguards and provider terms may apply.")+section("Children","NewestPicks is a general-audience shopping website and is not directed to children under 13. Our planned Pinterest integration is for authorized adult account administrators.")+section("Contact and updates","For privacy questions, data access or deletion requests, contact the NewestPicks operator at newestpicks81@gmail.com or through the official NewestPicks Facebook page linked below. We will publish changes to this Privacy Policy on this page with a revised date.")+'''<section class="panel"><h2>Contact and provider privacy resources</h2><p>Email: <a href="mailto:newestpicks81@gmail.com">newestpicks81@gmail.com</a></p><p><a href="https://www.facebook.com/1451697621368544" rel="noopener">Contact NewestPicks on Facebook</a></p><p><a href="https://policies.google.com/privacy">Google Privacy Policy</a> · <a href="https://tools.google.com/dlpage/gaoptout">Google Analytics opt-out</a> · <a href="https://vercel.com/legal/privacy-policy">Vercel Privacy Policy</a> · <a href="https://policy.pinterest.com/en/privacy-policy">Pinterest Privacy Policy</a></p></section>''')
    add("affiliate-disclosure/","Affiliate disclosure","Understand how NewestPicks may earn commissions from Amazon links.",hero("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases.")+section("Paid links","Some links take you to Amazon using our affiliate tracking ID. We may receive a commission on qualifying purchases. We do not process orders or payments.")+section("Editorial independence","Our published guides distinguish research from hands-on testing. A commission does not establish product quality. Confirm the exact product, price and terms on Amazon before buying."))
    add("terms/","Terms of Service","Terms governing use of NewestPicks, its shopping research and affiliate links.",hero("Terms of Service","Last updated: December 11, 2026.")+section("Use of NewestPicks","NewestPicks provides independent shopping research, reported offers, product comparisons and buying guides for informational purposes. By using the site, you agree to these terms to the extent permitted by applicable law.")+section("Affiliate links and purchases","As an Amazon Associate I earn from qualifying purchases. NewestPicks does not sell products, process payments or fulfill orders. Purchases, delivery, warranties and returns are governed by the applicable merchant terms. Review the final price and conditions on Amazon before purchasing.")+section("Accuracy and availability","Prices, discounts, coupon eligibility and availability may change at any time. Reported offers are not a guarantee of savings or eligibility. Research-based content is not necessarily based on hands-on testing. We may correct or remove information as needed.")+section("Acceptable use","Do not use the site unlawfully, interfere with its operation, distribute malicious content or attempt unauthorized access. Respect intellectual property rights. Third-party product names, images and trademarks belong to their respective owners.")+section("External services and social platforms","Links to Amazon and other services are subject to those services' terms and privacy policies. NewestPicks may use its own authorized social media accounts to distribute original shopping content. Visitors are not required to authorize a social account to browse the site.")+section("Limitations","The website is provided as available. To the extent permitted by applicable law, NewestPicks makes no guarantee of uninterrupted access or the accuracy of third-party information. Nothing in these terms excludes rights or remedies that cannot lawfully be excluded.")+section("Updates","We may update these terms by publishing a revised version on this page. Review our privacy information and affiliate disclosure for additional details.")+f'<section class="panel"><a href="{e(base)}/privacy/">Privacy Policy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a> · <a href="{e(base)}/about/">About NewestPicks</a></section>')
    # Keep the old directory URL working without publishing photo-less listings.
    directory=hero("Explore Amazon product picks","Browse our catalog of products with photos.")+'<p><a href="'+e(base)+'/#/all">Browse all products</a></p>'
    add("more-picks/","More Amazon product picks","Browse the NewestPicks product catalog with photos.",directory,index=False)
    for d in approved:
        a=d["asin"];title=d["t"];desc="Product research entry. Check the current listing and offer conditions on Amazon."
        body=hero(title,desc)+f'<section class="panel"><img class="photo" src="{e(d["img"])}" alt="{e(title)}" referrerpolicy="no-referrer"><p>{e(offer(d))}</p>{product_price(d)}<p>ASIN: {e(a)}</p>{buy(a)}</section>'+section_tiles
        add("product/"+a.lower()+"/",title,desc,body,index=False)
    register_namespace("","http://www.sitemaps.org/schemas/sitemap/0.9")
    root=Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
    for p in sorted(set(paths)):
        u=SubElement(root,"{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        SubElement(u,"{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text=base+"/"+p
    ElementTree(root).write(dest/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (dest/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
    # Preserve webmaster verification files if the owner adds them to the repository.
    for p in list(ROOT.glob("google*.html"))+[ROOT/"BingSiteAuth.xml"]:
        if p.is_file() and p.name!="index.html": (dest/p.name).write_bytes(p.read_bytes())
    print("SEO:",len(paths),"indexable editorial URLs;",len(approved),"noindex product research pages")
