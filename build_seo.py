import json, os, re
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, SubElement, ElementTree, register_namespace

ROOT=Path(__file__).resolve().parent
SECTIONS={"blog":("Blog","Amazon shopping tips, buying guides and coupon advice"),"comparisons":("Product Comparisons","Side-by-side comparisons based on published product information"),"reviews":("Research-based Reviews","Product strengths, limitations and buying considerations; no hands-on testing claims")}
def e(s):return escape(str(s or ""),quote=True)
def base_url():
    s=(os.getenv("SITE_BASE_URL") or "https://newestpicks.com").strip().rstrip("/")
    u=urlsplit(s)
    if u.scheme!="https" or not u.hostname or u.query or u.fragment or u.username or u.password:raise ValueError("Invalid SITE_BASE_URL")
    return s
CSS="""
*{box-sizing:border-box}body{margin:0;font:16px/1.65 system-ui,sans-serif;background:#f3f7f5;color:#142d26}a{color:#095541}.wrap{width:min(1040px,calc(100% - 32px));margin:auto}nav{background:#095541;color:#fff;padding:15px 0}nav .wrap{display:flex;align-items:center;gap:20px;flex-wrap:wrap}nav a{color:white;text-decoration:none}nav .logo{font-size:23px;font-weight:850}nav .logo span{color:#75e4ba}main{padding:26px 0 45px}.hero,.panel,.tile{background:#fff;border:1px solid #dce7e1;border-radius:14px;padding:22px;margin:0 0 16px}.hero{padding:clamp(22px,4vw,38px);background:linear-gradient(120deg,#e7f9ef,#fff 72%)}h1{font-size:clamp(30px,5vw,45px);line-height:1.14;letter-spacing:-1px;margin:0 0 12px}h2{font-size:22px;line-height:1.3}h3{font-size:18px;line-height:1.35;margin:0 0 8px}.lead{font-size:18px;color:#52665e}.kicker{font-size:12px;text-transform:uppercase;letter-spacing:1px;font-weight:bold;color:#095541}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:14px}.tile{display:block;text-decoration:none;color:inherit;margin:0}.tile:hover{border-color:#095541}.tile p,.note{color:#52665e;font-size:14px}.button{display:inline-block;background:#ffd51a;color:#202000;border-radius:24px;padding:10px 18px;text-decoration:none;font-weight:bold}table{width:100%;border-collapse:collapse}th,td{padding:11px;text-align:left;vertical-align:top;border-bottom:1px solid #dce7e1}.scroll{overflow-x:auto}.photo{max-width:100%;width:260px;height:240px;object-fit:contain}.crumb{font-size:13px;color:#52665e}footer{padding:20px 0;border-top:1px solid #dce7e1;font-size:13px;color:#52665e}.paid{font-size:12px;color:#52665e}
"""
GTM_HEAD = "<!-- Google Tag Manager --><script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','GTM-PLTTF4WB');</script><!-- End Google Tag Manager -->"
GTM_BODY = "<!-- Google Tag Manager (noscript) --><noscript><iframe src=\"https://www.googletagmanager.com/ns.html?id=GTM-PLTTF4WB\" height=\"0\" width=\"0\" style=\"display:none;visibility:hidden\" title=\"Google Tag Manager\"></iframe></noscript><!-- End Google Tag Manager (noscript) -->"
TRACK = """<script>document.addEventListener('click',function(e){const a=e.target.closest('a[href]');if(!a)return;try{const u=new URL(a.href);if(['amazon.com','www.amazon.com'].includes(u.hostname)&&u.searchParams.get('tag')==='newestpicks20-20'){window.dataLayer=window.dataLayer||[];window.dataLayer.push({event:'affiliate_click',affiliate_network:'amazon',product_asin:(u.pathname.match(/\\/dp\\/([A-Z0-9]{10})/)||[])[1]||'',page_path:location.pathname});}}catch(_){}});</script>"""
CSS += """
a:focus-visible,button:focus-visible{outline:3px solid #168866;outline-offset:4px}.skip{position:absolute;left:12px;top:-100px;background:white;padding:12px;z-index:10}.skip:focus{top:12px}.tile{transition:border-color .15s}.panel p{max-width:78ch}.button{min-height:44px}.product-choice{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 0;border-top:1px solid #dce7e1}.toc{background:#fff;color:#142d26}.toc a{display:inline-block;padding:5px 0}.toc li{margin:2px 0}@media(max-width:600px){nav .wrap{gap:12px}nav a{padding:5px 0}.hero,.panel,.tile{padding:17px}.product-choice .button{width:100%;text-align:center}.lead{font-size:16px}}@media(prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
"""
CSS += "body{background:#fafaf8;color:#222923}a{color:#245449}nav[aria-label=\"Main navigation\"]{background:#fff;border-bottom:1px solid #e3e5df;box-shadow:none}nav[aria-label=\"Main navigation\"] a{color:#222923}nav .logo span{color:#38674f}.hero{color:#222923;background:#f0f2ec;border:1px solid #e0e4db;border-radius:8px;box-shadow:none}.hero .kicker{color:#38674f;letter-spacing:.08em}.hero .lead{color:#626a63}.panel,.tile{border:1px solid #e3e5df;border-radius:7px;box-shadow:none}.tile:hover{border-color:#9ea99e}.button{background:#efc65c;color:#222923;border-radius:5px}.button:hover{background:#e7b94d}.toc a{color:#245449!important}.note,.tile p,.paid,.crumb,footer{color:#626a63}a:focus-visible,button:focus-visible{outline-color:#245449}"
def document(base,path,title,desc,body,index=True,schema=None):
    nav=''.join(f'<a href="{e(base)}/{key}/">{e(v[0])}</a>' for key,v in SECTIONS.items())
    canonical=base+"/"+path
    tag=''
    if schema:tag='<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")+'</script>'
    return f'''<!doctype html><html lang="en-US"><head><meta charset="utf-8">{GTM_HEAD}<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | NewestPicks</title><meta name="description" content="{e(desc)}"><meta name="robots" content="{"index,follow" if index else "noindex,follow"}"><link rel="canonical" href="{e(canonical)}"><link rel="icon" href="{e(base)}/favicon.png" type="image/png"><meta property="og:site_name" content="NewestPicks"><meta property="og:type" content="{"article" if schema and schema.get("@type")=="Article" else "website"}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(canonical)}"><meta name="twitter:card" content="summary">{tag}<style>{CSS}</style></head><body>{GTM_BODY}<a class="skip" href="#content">Skip to content</a><nav aria-label="Main navigation"><div class="wrap"><a class="logo" href="{e(base)}/">Newest<span>Picks</span></a>{nav}<a href="{e(base)}/">Product picks</a><a href="{e(base)}/more-picks/">More picks</a></div></nav><main class="wrap" id="content">{body}</main><footer><div class="wrap"><p><strong>As an Amazon Associate I earn from qualifying purchases.</strong></p><p>Independent editorial research. No claim of hands-on testing or guaranteed current prices.</p><a href="{e(base)}/deals/">Shopping hub</a> · <a href="{e(base)}/about/">About & editorial standards</a> · <a href="{e(base)}/privacy/">Privacy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a></div></footer>{TRACK}</body></html>'''
def hero(t,d):return f'<header class="hero"><div class="kicker">NewestPicks • Shop smarter</div><h1>{e(t)}</h1><p class="lead">{e(d)}</p></header>'
def section(t,p):return f'<section class="panel"><h2>{e(t)}</h2><p>{e(p)}</p></section>'
def link(base,path,t,d):return f'<a class="tile" href="{e(base)}/{e(path)}"><h3>{e(t)}</h3><p>{e(d)}</p></a>'
def grid(content):return '<div class="grid">'+content+'</div>'
def buy(asin):return f'<a class="button" rel="sponsored nofollow noopener" target="_blank" href="https://www.amazon.com/dp/{e(asin)}?tag=newestpicks20-20">Check price on Amazon</a> <span class="paid">Paid link</span>'
def generate(dest,items,now,active):
    base=base_url();dest=Path(dest)
    articles=json.loads((ROOT/"editorial.json").read_text(encoding="utf-8"))
    paths=['']
    def add(path,title,desc,body,index=True,schema=None):
        target=dest/path/"index.html";target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(document(base,path,title,desc,body,index,schema),encoding="utf-8")
        if index:paths.append(path)
    def tile(a):return link(base,a["section"]+"/"+a["slug"]+"/",a["title"],a["desc"])
    section_tiles=grid(''.join(link(base,k+"/",v[0],v[1]) for k,v in SECTIONS.items()))
    approved=[d for d in items if d.get("enabled") is True and d.get("imageAuthorized") is True and re.fullmatch("[A-Z0-9]{10}",str(d.get("asin",""))) and d.get("t") and d.get("img")]
    approved.sort(key=lambda d:(active(d,now),str(d.get("observedAt") or d.get("observedOn") or "")),reverse=True)
    # Research entries are not indexed until they have appropriate rights and substantial unique content.
    def offer(d):
        if not active(d,now):return "No current promotion confirmed."
        return str(d["promo"]["percent"])+"% reported savings; verify at checkout."
    picks=grid(''.join(link(base,"product/"+d["asin"].lower()+"/",d["t"],offer(d)) for d in approved[:24]))
    add("deals/","Amazon deals, coupon codes & shopping guides","Explore Amazon US shopping guides, product comparisons, research-based reviews and reported promotions.",hero("Amazon deals, coupon codes & shopping guides","Shop smarter with original buying advice and clearly labeled research.")+section_tiles+"<h2>Latest editorial articles</h2>"+grid(''.join(tile(a) for a in articles))+"<h2>Recently collected product research</h2>"+picks+f'<p><a href="{e(base)}/">Open the complete research catalog</a></p>',schema={"@context":"https://schema.org","@type":"WebSite","name":"NewestPicks","url":base+"/deals/","inLanguage":"en-US"})
    for key,(title,desc) in SECTIONS.items():
        add(key+"/",title,desc,hero(title,desc)+grid(''.join(tile(a) for a in articles if a["section"]==key)))
    for a in articles:
        path=a["section"]+"/"+a["slug"]+"/"
        body=f'<p class="crumb"><a href="{e(base)}/{e(a["section"])}/">{e(SECTIONS[a["section"]][0])}</a> / Article</p>'+hero(a["title"],a["desc"])
        if a["section"]!="blog":body+='<p class="note"><strong>Methodology:</strong> editorial assessment from manufacturer information, not hands-on testing or customer-review aggregation.</p>'
        if a.get("products"):
            body+='<section class="panel"><h2>Products discussed in this guide</h2><p class="note">As an Amazon Associate I earn from qualifying purchases. Check the exact listing for current price and availability.</p>'+''.join('<div class="product-choice"><strong>'+e(name)+'</strong><div>'+buy(asin)+'</div></div>' for name,asin in a["products"])+'</section>'
        if a.get("rows"):
            columns=[p[0] for p in a["products"]]
            body+='<section class="panel scroll"><h2>At a glance</h2><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in ["Factor"]+columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in a["rows"])+'</tbody></table></section>'
        body+='<nav class="panel toc" aria-label="Article contents"><h2>In this guide</h2><ol>'+''.join(f'<li><a style="color:#095541" href="#topic-{i}">{e(t)}</a></li>' for i,(t,p) in enumerate(a["parts"],1))+'</ol></nav>'
        body+=''.join(f'<section class="panel" id="topic-{i}"><h2>{e(t)}</h2><p>{e(p)}</p></section>' for i,(t,p) in enumerate(a["parts"],1))
        if a.get("products"):
            body+='<section class="panel"><h2>Compare current listings</h2>'+''.join('<p><strong>'+e(name)+'</strong><br>'+buy(asin)+'</p>' for name,asin in a["products"])+'<p class="note">Prices and availability may change.</p></section>'
        if a.get("sources"):
            body+='<section class="panel"><h2>Sources and specifications</h2><ul>'+''.join(f'<li><a href="{e(url)}" rel="noopener">{e(name)}</a></li>' for name,url in a["sources"])+'</ul><p class="note">Consult the original manufacturer information for current specifications.</p></section>'
        asins={p[1] for p in a.get("products",[])}
        related=[x for x in articles if x["slug"]!=a["slug"]]
        related.sort(key=lambda x:(len(asins.intersection(p[1] for p in x.get("products",[]))),x["section"]==a["section"]),reverse=True)
        body+='<h2>Related reading</h2>'+grid(''.join(tile(x) for x in related[:6]))+section_tiles
        schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["desc"],"inLanguage":"en-US","datePublished":a.get("published","2026-12-08"),"mainEntityOfPage":base+"/"+path,"author":{"@type":"Organization","name":"NewestPicks","url":base+"/about/"},"publisher":{"@type":"Organization","name":"NewestPicks"}}
        add(path,a["title"],a["desc"],body,schema=schema)
    add("about/","About NewestPicks & editorial standards","Learn how NewestPicks researches Amazon deals and compares products.",hero("About NewestPicks","Independent shopping research for the US market.")+section("Editorial approach","Our guides and comparisons use published product information and practical purchase criteria. We distinguish research-based analysis from hands-on testing, and do not fabricate ratings or reviews.")+section("Reported deals","Promotions can change or end early. We keep research entries separate from indexed editorial content and expire reported offers after their freshness window. Verify eligibility and the final total before checkout.")+section("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases. Paid links are labeled. Amazon is responsible for the purchase, delivery and returns.")+section_tiles)
    add("privacy/","Privacy information","Learn about browsing, saved picks, analytics and external links on NewestPicks.",hero("Privacy information","How information may be handled when you use NewestPicks.")+section("Local storage","Saved product identifiers may be stored in your browser. You can clear them using your browser settings.")+section("Analytics and hosting","We use Google Tag Manager and Vercel hosting. These services may process technical information, such as browser and network information. Analytics tags, if configured, may measure visits and affiliate-link clicks. You can manage cookies and storage in your browser.")+section("External websites","Amazon and other external sites apply their own privacy policies. Purchases are completed on Amazon, not on NewestPicks.")+section("Privacy choices","Review your browser privacy settings and the privacy notices of Google, Vercel and Amazon. This notice does not replace any rights provided by applicable law."))
    add("affiliate-disclosure/","Affiliate disclosure","Understand how NewestPicks may earn commissions from Amazon links.",hero("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases.")+section("Paid links","Some links take you to Amazon using our affiliate tracking ID. We may receive a commission on qualifying purchases. We do not process orders or payments.")+section("Editorial independence","Our published guides distinguish research from hands-on testing. A commission does not establish product quality. Confirm the exact product, price and terms on Amazon before buying."))
    # Link-only shopping directory: no unlicensed product photographs or unverified discounts.
    link_picks=json.loads("[[\"B06X9NQ8GX\",\"Amazon Basics digital kitchen scale\",\"Kitchen\",\"Check the maximum capacity and measurement increments.\"],[\"B0BHJF2VRN\",\"Samsung 990 PRO 1 TB SSD\",\"Electronics\",\"Confirm M.2 NVMe compatibility and available cooling.\"],[\"B0BHJJ9Y77\",\"Samsung 990 PRO 2 TB SSD\",\"Electronics\",\"Compare capacity and motherboard compatibility.\"],[\"B0CHGT1KFJ\",\"Samsung 990 PRO 4 TB SSD\",\"Electronics\",\"Check whether the extra storage is useful for your workload.\"],[\"B0BHJDY57J\",\"Samsung 990 PRO 2 TB with heatsink\",\"Electronics\",\"Check physical clearance and compatibility.\"],[\"B0DWT6JGQH\",\"Samsung 9100 PRO 2 TB with heatsink\",\"Electronics\",\"Check PCIe generation and cooling requirements.\"],[\"B00006JSUA\",\"Lodge 10.25-inch cast iron skillet\",\"Kitchen\",\"Consider weight, seasoning and stovetop compatibility.\"],[\"B00005N5UR\",\"Lodge 10.25-inch deep cast iron skillet\",\"Kitchen\",\"Compare depth and weight with a regular skillet.\"],[\"B00WTSCXIS\",\"Lodge skillet with handle holder\",\"Kitchen\",\"Check handle dimensions and safe handling instructions.\"],[\"B01JCNEIC6\",\"Rubbermaid Brilliance food storage containers\",\"Kitchen\",\"Check container sizes and lid-cleaning instructions.\"],[\"B00TTD9BRC\",\"CeraVe moisturizing cream 19 oz\",\"Beauty\",\"Check ingredients and suitability for your skin.\"],[\"B004YAVF8I\",\"Logitech M185 wireless mouse\",\"Electronics\",\"Check USB receiver compatibility.\"],[\"B00GMXFK3G\",\"DEWALT FlexTorq 40-piece bit set\",\"Tools\",\"Check included bit types against your fasteners.\"],[\"B07CT6NCZM\",\"DEWALT DWA2NGFT40IR bit set\",\"Tools\",\"Compare the included bits and driver compatibility.\"],[\"B006JH8T3S\",\"Logitech C920 webcam\",\"Electronics\",\"Check mounting, operating system and video-call compatibility.\"],[\"B0BFJ4CRKD\",\"Logitech MX Brio webcam\",\"Electronics\",\"Check USB requirements and video software support.\"],[\"B0C6XK77HJ\",\"Anker Nano power bank\",\"Electronics\",\"Check connector type and device charging requirements.\"],[\"B098WQRGNQ\",\"Anker slim 65 W charger\",\"Electronics\",\"Check port layout and power delivery requirements.\"],[\"B0FQFB8FMG\",\"Apple AirPods Pro 3\",\"Electronics\",\"Compare fit and device compatibility.\"],[\"B0CZPLV566\",\"Beats Solo 4\",\"Electronics\",\"Consider on-ear fit and listening preferences.\"],[\"B085DTZQNZ\",\"Owala FreeSip 24 oz\",\"Kitchen\",\"Compare lid design and refill access.\"],[\"B0CQVWW5QK\",\"HydroJug Traveler 40 oz\",\"Kitchen\",\"Check full carrying weight and cup-holder dimensions.\"],[\"B09715G57M\",\"Keurig K-Express\",\"Kitchen\",\"Consider pod costs and countertop clearance.\"]]")
    existing={d["asin"] for d in approved}
    # Reuse the existing research index only as plain-text product references.
    # Do not republish source images, coupon codes or historical discounts.
    raw_html=(ROOT/"index.html").read_text(encoding="utf-8")
    marker="const products="
    research,_=json.JSONDecoder().raw_decode(raw_html[raw_html.index(marker)+len(marker):])
    labels={"home":"Home & Garden","beauty":"Beauty","toys":"Toys & Games","tools":"Tools","electronics":"Electronics","kitchen":"Kitchen","fashion":"Fashion","other":"Other","pets":"Pets","sports":"Sports & Outdoors","auto":"Automotive"}
    seen=existing | {p[0] for p in link_picks}
    for item in research:
        asin=item.get("asin","")
        title=item.get("t","")
        if item.get("enabled") is not True or not re.fullmatch(r"[A-Z0-9]{10}",asin) or not isinstance(title,str) or not title.strip() or asin in seen: continue
        if re.search(r"\b(?:dupe|replica|counterfeit)\b",title,re.I): continue
        link_picks.append([asin,title[:200],labels.get(item.get("cat"),"Other"),"Check the exact listing, seller and current price on Amazon."])
        seen.add(asin)
    link_picks=[p for p in link_picks if p[0] not in existing]
    directory=hero("More products to explore","Additional Amazon US product listings, without claims of current discounts.")+'<p class="note">As an Amazon Associate I earn from qualifying purchases. Availability and prices must be checked on Amazon.</p>'
    directory+='<p class="note">'+str(len(link_picks))+' additional product references. These listings have not been individually checked for current availability.</p>'
    for category in sorted({p[2] for p in link_picks}):
        directory+='<section class="panel"><h2>'+e(category)+'</h2>'+''.join('<div class="product-choice"><div><strong>'+e(name)+'</strong><p>'+e(tip)+'</p></div><div>'+buy(asin)+'</div></div>' for asin,name,cat,tip in link_picks if cat==category)+'</section>'
    add("more-picks/","More Amazon product picks","Explore additional product listings and practical buying considerations without unverified prices or discounts.",directory,index=False)
    for d in approved:
        a=d["asin"];title=d["t"];desc="Product research entry. Check the current listing and offer conditions on Amazon."
        body=hero(title,desc)+f'<section class="panel"><a rel="sponsored nofollow noopener" href="https://www.amazon.com/dp/{a}?tag=newestpicks20-20"><img class="photo" src="{e(d["img"])}" alt="{e(title)}" referrerpolicy="no-referrer"></a><p>{e(offer(d))}</p><p>ASIN: {e(a)}</p>{buy(a)}</section>'+section_tiles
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
