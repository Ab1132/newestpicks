import json, os, re
from datetime import datetime, timezone, timedelta
import editorial_layout as ed
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, SubElement, ElementTree, register_namespace

ROOT=Path(__file__).resolve().parent
SECTIONS={"blog":("Blog","Browse independent Amazon buying guides for coupons, electronics, kitchen tools, home essentials and shopping budgets. Learn what to verify before checkout."),"comparisons":("Product Comparisons","Compare the design, features and trade-offs of popular products using published manufacturer specifications, practical buying criteria and clear limitations."),"reviews":("Research-based Reviews","Explore research-based product reviews that explain manufacturer-listed features, suitability and limitations without claiming hands-on product testing.")}
SHOP_PAGES={
 "amazon-deals/":("Amazon Deals & Shopping Picks","Check offers on Amazon or compare products and their past prices here.","","Compare the total, not the badge","Check the exact size, color and seller before comparing prices. Include delivery costs, and distinguish an automatically applied discount from a code or a subscription offer.","When to skip a deal","A lower price is not useful if a product is the wrong size, needs costly accessories or has unsuitable return conditions."),
 "amazon-coupons/":("Amazon Coupon Codes & Shopping Tips","Search reported coupon codes by product, brand or category. Check eligibility and final savings on Amazon before buying.","coupon","Check code eligibility","Confirm that the code applies to the exact listing and variant. Some codes apply only once per account or only to selected sellers. Enter the code at checkout and check the order summary.","Avoid unexpected charges","Review subscription selections, quantity limits and shipping costs. An advertised coupon may expire or fail to apply; never assume it has been accepted."),
 "electronics-deals/":("Amazon Electronics Deals & Picks","Browse electronics picks and compare compatibility, connectivity and warranty coverage.","electronics","Check compatibility first","Confirm connector types, operating system support, power requirements and whether cables or adapters are included. Compare exact model numbers rather than similar names.","Compare total ownership cost","Check warranty coverage, replacement accessories and any required subscriptions. For displays, consider resolution, refresh rate and the ports your device supports."),
 "kitchen-deals/":("Amazon Kitchen Deals & Picks","Compare Amazon kitchen tools and appliances by usable capacity, cleaning, size and total cost. Learn how to verify the final price before you buy.","kitchen","Choose the tool for the job","Check capacity, dimensions, cleaning requirements and whether parts are dishwasher safe. For countertop appliances, measure available space and confirm electrical requirements.","Consider cost per use","A small tool can be more useful than a larger appliance. Compare replacement filters, blades or other consumables, and look at the return policy before ordering."),
 "home-deals/":("Amazon Home & Garden Deals","Browse home picks with advice on dimensions, materials and maintenance.","home","Measure before buying","Measure the intended space, including clearance for doors and drawers. Confirm the actual product dimensions rather than judging scale from a photograph.","Consider maintenance","Check fabric care, assembly requirements, load ratings and whether outdoor products are intended for the expected weather conditions."),
 "beauty-deals/":("Amazon Beauty & Personal Care Deals","Browse beauty and personal care picks with practical shopping considerations.","beauty","Compare the exact formulation","Check the ingredient list, quantity and intended use. For personal care products, compare price per ounce or per unit and avoid buying a large pack before knowing whether it suits you.","Check product suitability","Follow manufacturer instructions and warnings. A discount does not establish effectiveness; check compatibility with your routine and confirm return conditions."),
 "tools-deals/":("Amazon Tools & Home Improvement Deals","Explore tools and home improvement picks with compatibility and safety considerations.","tools","Check the equipment ecosystem","For cordless tools, confirm battery voltage, compatible batteries and whether a charger is included. For hardware, check material, dimensions and installation requirements.","Plan the entire job","Account for required accessories and protective equipment. A kit may cost more upfront but avoid separate purchases; confirm the exact included parts."),
 "deals-under-25/":("Amazon Shopping on a $25 Budget","Ideas for shopping with a $25 budget, plus practical ways to check the live total.","budget25","Start with everyday essentials","Consider small kitchen tools, organizers and household accessories. Compare unit quantities and shipping costs. The examples are browsing ideas, not a claim that their current prices are below $25.","Keep the total within budget","Set $25 as the maximum checkout total, including shipping and applicable tax. Check the current listing before adding an item to your cart."),
 "deals-under-50/":("Amazon Shopping on a $50 Budget","Explore useful purchases and compare the checkout total against a $50 budget.","budget50","Prioritize useful purchases","Consider compact appliances, accessories and home organization products. Check whether necessary accessories are included. The examples are browsing ideas, not guaranteed under-$50 offers.","Compare the final total","Allow for delivery and applicable tax, and verify any coupon before purchase. Choose the version that fits your actual requirements.")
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
TRACK = ''  # affiliate-analytics.js tracks outbound clicks once.

CSS += """
a:focus-visible,button:focus-visible{outline:3px solid #168866;outline-offset:4px}.skip{position:absolute;left:12px;top:-100px;background:white;padding:12px;z-index:10}.skip:focus{top:12px}.tile{transition:border-color .15s}.panel p{max-width:78ch}.button{min-height:44px}.product-choice{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 0;border-top:1px solid #dce7e1}.toc{background:#fff;color:#142d26}.toc a{display:inline-block;padding:5px 0}.toc li{margin:2px 0}@media(max-width:600px){nav .wrap{gap:12px}nav a{padding:5px 0}.hero,.panel,.tile{padding:17px}.product-choice .button{width:100%;text-align:center}.lead{font-size:16px}}@media(prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
"""
CSS += "body{background:#fafaf8;color:#222923}a{color:#245449}nav[aria-label=\"Main navigation\"]{background:#fff;border-bottom:1px solid #e3e5df;box-shadow:none}nav[aria-label=\"Main navigation\"] a{color:#222923}nav .logo span{color:#38674f}.hero{color:#222923;background:#f0f2ec;border:1px solid #e0e4db;border-radius:8px;box-shadow:none}.hero .kicker{color:#38674f;letter-spacing:.08em}.hero .lead{color:#626a63}.panel,.tile{border:1px solid #e3e5df;border-radius:7px;box-shadow:none}.tile:hover{border-color:#9ea99e}.button{background:#efc65c;color:#222923;border-radius:5px}.button:hover{background:#e7b94d}.toc a{color:#245449!important}.note,.tile p,.paid,.crumb,footer{color:#626a63}a:focus-visible,button:focus-visible{outline-color:#245449}"
CSS += """
.coupon-list{display:grid;gap:12px;margin:16px 0 28px}.coupon-card{display:grid;grid-template-columns:132px minmax(0,1fr) 180px;gap:18px;align-items:center;background:#fff;border:1px solid #e3e5df;border-radius:8px;padding:13px}.coupon-photo{display:block;aspect-ratio:1/1;border:1px solid #edf0eb;border-radius:6px;overflow:hidden;background:#fff}.coupon-photo img{width:100%;height:100%;object-fit:contain;padding:8px}.coupon-kind{display:inline-block;background:#e8efe9;color:#245449;border-radius:4px;padding:4px 7px;font-size:10px;font-weight:800;letter-spacing:.6px}.coupon-discount{font-size:25px;font-weight:900;color:#a52d35;line-height:1.15;margin:7px 0}.coupon-card h3{font-size:16px;margin:0 0 7px}.coupon-card h3 a{text-decoration:none;color:#222923}.coupon-card h3 a:hover{text-decoration:underline}.coupon-price{display:flex;align-items:baseline;gap:9px;flex-wrap:wrap;margin:7px 0}.coupon-price strong{font-size:20px;color:#245449}.coupon-price s,.coupon-price small,.coupon-meta,.coupon-terms,.coupon-source{font-size:11px;color:#626a63}.coupon-price small{font-weight:700;color:#245449}.coupon-meta,.coupon-terms{margin:5px 0;line-height:1.4}.coupon-actions{display:flex;flex-direction:column;gap:9px}.coupon-reveal{min-height:42px;background:#e8f4eb;color:#245449;border:1px dashed #7da48b;border-radius:5px;padding:9px;font-weight:800}.coupon-actions .button{display:grid;place-items:center;text-align:center;min-height:42px}.coupon-expired{display:block;background:#eff1ee;color:#626a63;padding:12px;text-align:center;border-radius:5px;font-weight:800}.coupon-code{display:block;padding:8px;border:1px dashed #dce7e1;background:#f7faf8;border-radius:5px;text-align:center;font-weight:800;letter-spacing:1px}.coupon-note{font-size:12px;color:#626a63;background:#f6f3eb;border-left:3px solid #b6a570;padding:10px 12px}.coupon-empty{padding:16px;border:1px dashed #dce7e1;border-radius:7px;color:#626a63;background:#fff}@media(max-width:680px){.coupon-card{grid-template-columns:96px minmax(0,1fr);gap:11px;padding:10px}.coupon-actions{grid-column:1/-1;display:grid;grid-template-columns:1fr 1fr;align-items:center}.coupon-actions .button,.coupon-actions .coupon-reveal{min-height:44px}.coupon-card h3{font-size:14px}.coupon-discount{font-size:21px}}@media(max-width:420px){.coupon-card{grid-template-columns:82px minmax(0,1fr);gap:8px}.coupon-photo img{padding:4px}.coupon-actions{grid-template-columns:1fr}.coupon-card h3{font-size:13px}}
"""
SEO_TITLES={"deals/":"Amazon Deals, Coupons & Buying Guides","blog/":"Amazon Shopping Tips & Guides","comparisons/":"Amazon Product Comparisons","reviews/":"Amazon Product Research & Reviews","about/":"About & Editorial Standards","privacy/":"Privacy, Analytics & Cookie Choices","affiliate-disclosure/":"Affiliate Disclosure","blog/how-to-use-amazon-coupons/":"How Amazon Coupons Work & How to Use Them","blog/how-to-compare-amazon-deals/":"How to Compare Amazon Deals","blog/electronics-deals-buying-guide/":"Electronics Deals Buying Guide","blog/kitchen-deals-buying-guide/":"Kitchen Deals Buying Guide","blog/home-deals-buying-guide/":"Home & Garden Deals Buying Guide","blog/beauty-deals-buying-guide/":"Beauty & Personal Care Deals","comparisons/airpods-pro-3-vs-beats-solo-4/":"AirPods Pro 3 vs Beats Solo 4: Which to Buy?","comparisons/owala-freesip-vs-hydrojug-traveler/":"Owala vs HydroJug: FreeSip 24 oz vs 40 oz","reviews/keurig-k-express-review/":"Keurig K-Express: Research & Buying Guide","reviews/beats-solo-4-review/":"Beats Solo 4: Research & Buying Guide","reviews/owala-freesip-review/":"Owala FreeSip Water Bottle Review (24 oz)","blog/headphones-for-commuting-and-travel/":"Headphones for Commuting & Travel","blog/water-bottle-size-for-work-and-gym/":"24 oz vs 40 oz Water Bottles","blog/single-serve-coffee-maker-cost-guide/":"Single-Serve Coffee Maker Costs","blog/amazon-deals-budget-checklist/":"Amazon Deal Checklist Before Buying","blog/amazon-home-office-buying-checklist/":"Home Office Shopping Checklist","blog/vegetable-chopper-vs-knife/":"Vegetable Chopper vs Knife","blog/practical-kitchen-gifts/":"Practical Kitchen Gift Ideas","blog/headphone-gift-buying-guide/":"Headphone Gift Buying Guide","blog/usb-c-charger-watts-cable-guide/":"USB-C Charger Guide: Watts & Cables","blog/cordless-drill-12v-vs-18v-buying-guide/":"Cordless Drill: 12V vs 18V & Kits","blog/air-fryer-size-capacity-buying-guide/":"Air Fryer Size & Capacity Guide","blog/electric-toothbrush-head-compatibility-guide/":"Electric Toothbrush Head Compatibility","amazon-deal-calculator/":"Amazon Coupon & Unit Price Calculator","featured-picks/":"10 Amazon Products Worth Comparing","more-picks/":"Amazon Product Picks"}
def seo_title(path,title):
    # Keep descriptive search titles short without changing visible headings or URLs.
    label=SEO_TITLES.get(path,' '.join(str(title).split()))
    suffix=' | NewestPicks'
    limit=60-len(suffix)
    if len(label)>limit:
        short=label[:limit].rsplit(' ',1)[0] if ' ' in label[:limit] else label[:limit]
        label=short.rstrip(' ,:;-') or label[:limit]
    return label+suffix
def document(base,path,title,desc,body,index=True,schema=None,image_url=None):
    nav=('<a href="/#/all">Shop</a><a href="/amazon-coupons/">Coupons</a>'
         '<details class="guide-menu"><summary>Menu</summary><div>'
         '<a href="/featured-picks/">Product picks</a><a href="/amazon-deals/">Deals</a>'
         '<a href="/blog/">Buying guides</a><a href="/comparisons/">Comparisons</a>'
         '<a href="/reviews/">Reviews</a><a href="/amazon-deal-calculator/">Calculator</a>'
         '<a href="/br/" lang="pt-BR" aria-label="Brasil, português">BR</a></div></details>')
    canonical=base+"/"+path
    editorial=bool(schema and schema.get('@type')=='Article')
    illustrated=editorial or path in ('blog/','reviews/','comparisons/','deals/')
    layout_css='<link rel="stylesheet" href="/editorial-media/layout.css">' if illustrated else ''
    if path=="amazon-deal-calculator/":
        layout_css+='<link rel="stylesheet" href="/seo-tools/calculator.css"><script src="/seo-tools/calculator.js" defer></script>'
    layout_class='wrap editorial-layout' if illustrated else 'wrap'
    cover=image_url or ((base+'/editorial-media/'+ed.theme(path)+'.svg') if editorial else base+'/brand-logo.png')
    cover_meta=f'<meta property="og:image" content="{e(cover)}"><meta name="twitter:image" content="{e(cover)}">'
    tag=''
    if schema:tag='<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")+'</script>'
    # Keep breadcrumb markup and structured data consistent with real, public links.
    if index and path:
        crumbs=[("Home",base+"/")]
        group=path.split("/",1)[0]
        if group in SECTIONS and path!=group+"/":
            crumbs.append((SECTIONS[group][0],base+"/"+group+"/"))
        crumbs.append((title,canonical))
        schema_crumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i,"name":label,"item":url} for i,(label,url) in enumerate(crumbs,1)]}
        tag+='<script type="application/ld+json">'+json.dumps(schema_crumbs,ensure_ascii=False).replace("<","\\u003c")+'</script>'
        if not editorial:
            breadcrumb='<div class="crumb seo-breadcrumb" aria-label="Breadcrumb">'+ ' / '.join(('<a href="'+e(url)+'">'+e(label)+'</a>') if i<len(crumbs)-1 else '<span aria-current="page">'+e(label)+'</span>' for i,(label,url) in enumerate(crumbs))+'</div>'
            body=breadcrumb+body
    return f'''<!doctype html><html lang="en-US"><head><meta charset="utf-8">{GTM_HEAD}<script src="/affiliate-analytics.js" defer></script><link rel="stylesheet" href="/conversion-ux.css"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(seo_title(path,title))}</title><meta name="description" content="{e(desc)}"><meta name="robots" content="{"index,follow" if index else "noindex,follow"}"><link rel="canonical" href="{e(canonical)}"><link rel="icon" type="image/png" sizes="96x96" href="/favicon.png"><meta property="og:site_name" content="NewestPicks"><meta property="og:type" content="{"article" if schema and schema.get("@type")=="Article" else "website"}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(canonical)}"><meta name="twitter:card" content="summary_large_image">{cover_meta}{tag}<style>{CSS}</style>{layout_css}</head><body>{GTM_BODY}<a class="skip" href="#content">Skip to content</a><nav aria-label="Main navigation"><div class="wrap"><a class="logo" href="{e(base)}/">Newest<span>Picks</span></a>{nav}</div></nav><main class="{layout_class}" id="content">{body}</main><footer><div class="wrap"><p><strong>As an Amazon Associate I earn from qualifying purchases.</strong></p><p>Independent editorial research. No claim of hands-on testing or guaranteed current prices.</p><a href="{e(base)}/deals/">Shopping hub</a> · <a href="{e(base)}/about/">About & editorial standards</a> · <a href="{e(base)}/privacy/">Privacy Policy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a> · <a href="{e(base)}/terms/">Terms of Service</a></div></footer>{TRACK}</body></html>'''
def hero(t,d):return f'<header class="hero"><div class="kicker">NewestPicks • Shop smarter</div><h1>{e(t)}</h1><p class="lead">{e(d)}</p></header>'
def section(t,p):return f'<section class="panel"><h2>{e(t)}</h2><p>{e(p)}</p></section>'
def link(base,path,t,d):return f'<a class="tile" href="{e(base)}/{e(path)}"><h3>{e(t)}</h3><p>{e(d)}</p></a>'
def grid(content):return '<div class="grid">'+content+'</div>'
def buy(asin):return f'<a class="button" rel="sponsored nofollow noopener" target="_blank" href="https://www.amazon.com/dp/{e(asin)}?tag=newestpicks20-20">Check price on Amazon</a> <span class="paid">Paid link</span>'
def coupon_report_date(items, now):
    """Latest dated source report actually included in the public coupon index."""
    dates=[]
    for item in items:
        stamp=(item.get("promo") or {}).get("observedAt")
        try:
            observed=datetime.fromisoformat(str(stamp).replace("Z","+00:00"))
            if observed.tzinfo and observed<=now:
                dates.append(observed.astimezone(timezone.utc).date())
        except (ValueError,TypeError):
            continue
    return max(dates).isoformat() if dates else None

def generate(dest,items,now,active):
    global CSS
    base=base_url();dest=Path(dest)
    articles=json.loads((ROOT/"editorial.json").read_text(encoding="utf-8"))
    # Improve the home guide after Search Console reported it crawled but not indexed.
    for article in articles:
        if article["slug"]=="home-deals-buying-guide":
            article["desc"]="Compare furniture, storage, bedding and outdoor products with room measurements, delivered cost and return checklists."
            article["parts"]+= [
                ["Measure storage by usable interior dimensions","For a drawer organizer, record the smallest interior width, depth and height, including any drawer rails. An organizer advertised as 12 inches wide is not a good fit for a drawer with 11.5 inches of usable space. For lidded containers, also leave enough clearance to open or remove the lid."],
                ["Compare delivered cost for bulky items","Suppose a shelf costs $80 with $20 delivery and another costs $95 with free delivery. The second is $5 cheaper before tax if the two models otherwise meet your needs. Check assembly hardware, any mounting requirements and the cost of a return shipment before ordering."],
                ["Choose bedding by mattress dimensions","Measure the mattress length, width and depth with any topper in place. Compare the listed fitted-sheet pocket depth with your measurements; a size label alone does not establish fit. Consider washing instructions and whether the set includes the pillowcases and sheets you need."],
                ["Choose outdoor products by the actual installation","For lighting, measure the distance to a suitable power source and check the manufacturer's stated outdoor-use rating. For furniture, consider exposure to rain and sunlight, the care instructions and storage space. Do not infer weather resistance from a product photograph."],
                ["Before buying: a practical shortlist","Write down the problem you want to solve, the available dimensions, the materials you prefer, any accessories required and the total delivered cost. Eliminate incompatible models before sorting by price. If a previous offer is displayed, check the current price and exact variant on Amazon."]
            ]
            article["updated"]="2026-12-17"

    import seo_calculator as calc
    calc_assets=dest/"seo-tools";calc_assets.mkdir(parents=True,exist_ok=True)
    (calc_assets/"calculator.css").write_text(calc.STYLE,encoding="utf-8")
    (calc_assets/"calculator.js").write_text(calc.SCRIPT,encoding="utf-8")
    (dest/"conversion-ux.css").write_text("/* Lightweight conversion UX; no remote dependencies. */\n.purchase-path{border:1px solid #cfe0d0;background:#eef5ed;border-radius:12px;padding:16px 18px;margin:16px 0 20px}\n.purchase-path strong{display:block;font-size:16px;color:#173c2d}\n.purchase-path p{font-size:13px;line-height:1.55;color:#3f5448;margin:5px 0 11px}\n.purchase-path>div{display:flex;align-items:center;flex-wrap:wrap;gap:12px}\n.purchase-path .button{display:inline-flex;align-items:center;justify-content:center;text-decoration:none;text-align:center;font-weight:800;min-height:48px}\n.purchase-path-secondary{font-size:13px;font-weight:750}\n.shop-product-action .button,.curated-actions .button,.coupon-actions .button,.np-spot-buy,.cardbody .buy,.br-coupon-open{min-height:46px;display:inline-flex;align-items:center;justify-content:center;text-align:center}\n.shop-products,.curated-grid{scroll-margin-top:85px}\na:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #1a895b;outline-offset:3px}\n@media(max-width:650px){\n.purchase-path{padding:14px;margin:12px 0 16px}.purchase-path>div{display:grid;grid-template-columns:1fr;gap:7px}.purchase-path .button{width:100%}\n.shop-products-heading{align-items:flex-start;flex-direction:column;gap:4px}.shop-products-heading h2{font-size:clamp(21px,5vw,26px)}\n.shop-product-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.shop-product{min-width:0}.shop-product-copy{padding:10px;gap:6px}\n.shop-product-copy h3{font-size:13px;min-height:0;overflow-wrap:anywhere}.shop-product-media{min-height:125px;padding:7px}.shop-product-media img{height:123px}\n.shop-price strong{font-size:17px}.shop-product-action{width:100%}.shop-product-action .button{width:100%;padding:9px 6px;font-size:12px}\n.quick-buy{padding:11px}.quick-buy-row{align-items:stretch;flex-direction:column}.quick-buy-row .button{width:100%;min-height:44px}\n}\n@media(max-width:370px){.shop-product-grid{grid-template-columns:1fr}}\n@media(prefers-reduced-motion:reduce){.product:hover,.shop-product:hover{transform:none!important;transition:none!important}}",encoding="utf-8")
    ed.write_assets(dest)
    paths=['']
    def add(path,title,desc,body,index=True,schema=None,image_url=None):
        target=dest/path/"index.html";target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(document(base,path,title,desc,body,index,schema,image_url=image_url),encoding="utf-8")
        if index:paths.append(path)
    def tile(a):return ed.tile(base,a)
    def article_grid(a):return '<div class="ed-tile-grid">'+''.join(tile(x) for x in a)+'</div>'
    section_tiles=grid(''.join(link(base,k+"/",v[0],v[1]) for k,v in SECTIONS.items()))
    add("amazon-deal-calculator/","Amazon Coupon & Unit Price Calculator",
        "Calculate a final price with a percentage or flat coupon and shipping. Compare unit prices or check your total against a dated Amazon price.",
        calc.BODY,
        schema={"@context":"https://schema.org","@type":"WebPage","name":"Amazon Coupon & Unit Price Calculator","description":"Calculate estimated savings and unit prices without sending prices to a server.","url":base+"/amazon-deal-calculator/","inLanguage":"en-US","isPartOf":{"@type":"WebSite","name":"NewestPicks","url":base+"/"}})
    approved=[d for d in items if d.get("enabled") is True and d.get("imageAuthorized") is True and re.fullmatch("[A-Z0-9]{10}",str(d.get("asin",""))) and d.get("t") and d.get("img")]
    approved.sort(key=lambda d:(active(d,now),str(d.get("observedAt") or d.get("observedOn") or "")),reverse=True)
    featured_data=json.loads((ROOT/"featured-picks.json").read_text(encoding="utf-8"))
    featured_map={d["asin"]:d for d in approved}
    if featured_data.get("version")!=1 or featured_data.get("market")!="US":
        raise ValueError("Invalid featured pick configuration")
    featured=[]
    for choice in featured_data["items"]:
        asin=choice["asin"]
        d=featured_map.get(asin)
        if not d or not d.get("img") or not d.get("url","").startswith("https://www.amazon.com/dp/"+asin):
            raise ValueError("Featured pick missing authorized image or correct Amazon link: "+asin)
        guide=choice["guide"].strip("/")
        if not (guide.startswith(("blog/","reviews/","comparisons/")) and any(a["section"]+"/"+a["slug"]==guide for a in articles)):
            raise ValueError("Invalid featured pick guide: "+guide)
        featured.append((choice,d))
    if len(featured)!=10 or len({d["asin"] for _,d in featured})!=10:
        raise ValueError("Featured picks must contain ten unique approved products")
    # Research entries are not indexed until they have appropriate rights and substantial unique content.
    def offer(d):
        if not active(d,now):return "No current promotion confirmed."
        return str(d["promo"]["percent"])+"% reported savings; verify at checkout."
    picks=grid(''.join(link(base,"product/"+d["asin"].lower()+"/",d["t"],offer(d)) for d in approved[:24]))
    add("deals/","Amazon deals, coupon codes & shopping guides","Explore Amazon US shopping guides, product comparisons, research-based reviews and reported promotions.",hero("Amazon deals, coupon codes & shopping guides","Shop smarter with original buying advice and clearly labeled research.")+section_tiles+grid(''.join(link(base,p,cfg[0],cfg[1]) for p,cfg in SHOP_PAGES.items()))+"<h2>Latest editorial articles</h2>"+article_grid(articles)+"<h2>Recently collected product research</h2>"+picks+f'<p><a href="{e(base)}/">Open the complete research catalog</a></p>',schema={"@context":"https://schema.org","@type":"CollectionPage","name":"Amazon deals, coupon codes & shopping guides","description":"Explore Amazon US shopping guides, product comparisons, research-based reviews and reported promotions.","url":base+"/deals/","inLanguage":"en-US","isPartOf":{"@id":base+"/#website"}})
    shop_links=grid(''.join(link(base,path,cfg[0],cfg[1]) for path,cfg in SHOP_PAGES.items()))+grid(link(base,"amazon-deal-calculator/","Free discount & unit-price calculator","Check a claimed discount and compare the true price per item or ounce."))+grid(link(base,"featured-picks/","10 useful product comparisons","Browse researched products with purchase checklists and links to the exact listings."))
    # Contextual, editorially useful links for pages waiting on Google discovery.
    RELATED_GUIDES={
       "electronics-deals/":[("Electronics buying checklist","blog/electronics-deals-buying-guide/","Compare ports, charging standards, accessories and exact model numbers."),
         ("AirPods Pro 3 vs Beats Solo 4","comparisons/airpods-pro-3-vs-beats-solo-4/","Understand in-ear and on-ear trade-offs before comparing prices."),
         ("Headphones for commuting","blog/headphones-for-commuting-and-travel/","Choose a form factor for your actual listening routine."),
          ("USB-C charger wattages and cables","blog/usb-c-charger-watts-cable-guide/","Learn how to compare 20W, 45W and 65W charger compatibility.")],
       "tools-deals/":[("12V vs 18V cordless drill guide","blog/cordless-drill-12v-vs-18v-buying-guide/","Check batteries, tool kits and accessory costs before buying.")],
       "kitchen-deals/":[("Air fryer size and basket guide","blog/air-fryer-size-capacity-buying-guide/","Compare usable basket space, counter clearance and cleaning requirements.")],
       "beauty-deals/":[("Electric toothbrush head compatibility","blog/electric-toothbrush-head-compatibility-guide/","Compare Oral-B iO, standard heads and Sonicare refill systems.")],
       "home-deals/":[("Home deals buying guide","blog/home-deals-buying-guide/","Plan measurements, materials, upkeep and delivery before buying."),
         ("Home-office shopping checklist","blog/amazon-home-office-buying-checklist/","Prioritize ergonomics, compatibility and what the kit includes."),
         ("Avoid misleading deal badges","blog/how-to-compare-amazon-deals/","Compare the exact item rather than just a discount percentage.")],
       "deals-under-25/":[("Shopping on a budget","blog/amazon-deals-budget-checklist/","Plan a total spending cap, including tax and delivery."),
         ("How Amazon coupon codes work","blog/how-to-use-amazon-coupons/","Check whether a clip coupon or promo code applies at checkout."),
         ("Kitchen shopping guide","blog/kitchen-deals-buying-guide/","Understand capacity and cleaning requirements for small tools.")],
       "deals-under-50/":[("Shopping on a budget","blog/amazon-deals-budget-checklist/","Compare total price and required accessories."),
         ("Kitchen shopping guide","blog/kitchen-deals-buying-guide/","Compare sizes and replacements before ordering.")],
       "amazon-coupons/":[("How to use Amazon coupon codes","blog/how-to-use-amazon-coupons/","A step-by-step checkout and eligibility guide."),
         ("How to compare Amazon deals","blog/how-to-compare-amazon-deals/","Decide whether a promotion improves the actual price.")],
    }

    def coupon_end(d):
        # Anchor a missing year to the original observation, never the rebuild.
        promo=d.get("promo") or {}
        label=str(promo.get("reportedEnd") or "").strip()
        try:
            if re.search(r"\d{4}$",label):
                return datetime.strptime(label.replace(",",""),"%b %d %Y").date()
            observed=datetime.fromisoformat(promo["observedAt"].replace("Z","+00:00")).date()
            end=datetime.strptime(f"{label} {observed.year}","%b %d %Y").date()
            if end < observed-timedelta(days=180):
                end=end.replace(year=observed.year+1)
            return end
        except (KeyError,TypeError,ValueError,AttributeError):
            return None
    from price_history import historical_block
    def coupon_price(d):
        price=d.get("reportedPrice") or {}
        checked=price.get("checkedAt");expiry=price.get("hideAfter")
        amount=price.get("amountCents");reference=price.get("referenceCents")
        if price.get("sourceType")!="amazon_creators_api" or type(amount) is not int or amount<=0:return historical_block(d) or '<p class="coupon-meta">Check the current price on Amazon.</p>'
        try:
            if not expiry or datetime.fromisoformat(str(expiry).replace("Z","+00:00"))<=now:return historical_block(d) or '<p class="coupon-meta">Check the current price on Amazon.</p>'
        except (TypeError,ValueError):return historical_block(d) or '<p class="coupon-meta">Check the current price on Amazon.</p>'
        money=lambda n:"$"+format(n/100,",.2f")
        has_reference=type(reference) is int and reference>amount
        return '<div class="coupon-price"><strong>'+money(amount)+'</strong>'+(('<s>'+money(reference)+'</s>') if has_reference else '')+(('<small>Save '+money(reference-amount)+'</small>') if has_reference else '')+'</div>'
    def is_coupon(d):
        promo=d.get("promo") or {}
        kind=str(d.get("couponType") or promo.get("couponType") or "").lower()
        return bool(promo.get("code")) or kind in ("clip","activate","clip_coupon")
    def coupon_card(d):
        promo=d.get("promo") or {}
        code=str(promo.get("code") or "")
        asin=d["asin"];title=d["t"];image=d["img"]
        end=coupon_end(d)
        target=e(base)+"/#/deal/"+e(asin)
        url=e(d.get("url") or ("https://www.amazon.com/dp/"+asin+"?tag=newestpicks20-20"))
        if code:
            action='<button class="coupon-reveal" type="button" data-coupon-code="'+e(code)+'" aria-expanded="false">Reveal code &amp; copy</button><span class="coupon-code" hidden></span><a class="button" rel="sponsored nofollow noopener" target="_blank" href="'+url+'" title="Ctrl+click to open in a background tab">Redeem on Amazon</a>'
        else:
            action='<a class="button" rel="sponsored nofollow noopener" target="_blank" href="'+url+'">Activate on Amazon</a>'
        source=str(promo.get("source") or d.get("researchSource") or "")
        kind_label="AMAZON PROMO CODE" if code else "AMAZON CLIP COUPON"
        discount=("Reported "+str(promo.get("percent"))+"% total savings") if promo.get("percent") else "Coupon offer"
        timing="Reported end date "+end.strftime("%b %d, %Y") if end else "No end date reported"
        terms=promo.get("terms") or "Check seller and eligibility at checkout."
        if terms.startswith("Reported total discount with code; may include other savings."):
            terms="May include other savings. Do not add this percentage to the past discount."
        history=coupon_price(d)
        if 'class="np-record"' in history:
            history='<details class="np-coupon-history"><summary>Past price and discount</summary>'+history+'</details>'
        return (f'<article class="coupon-card"><a class="coupon-photo" href="{target}"><img src="{e(image)}" alt="{e(title)}" loading="lazy"></a>'
                f'<div><span class="coupon-kind">{kind_label}</span><div class="coupon-discount">{discount}</div>'
                f'<h3><a href="{target}">{e(title)}</a></h3><p class="coupon-meta">{e(timing)}</p>'
                f'<p class="coupon-terms">{e(terms)}</p>{history}</div><div class="coupon-actions">{action}<small class="paid">Paid link</small>'
                +(f'<a class="coupon-source" href="{e(source)}" target="_blank" rel="nofollow noopener">Offer source</a>' if source else "")+'</div></article>')
    coupon_script='<script>document.addEventListener("click",async function(event){const button=event.target.closest("[data-coupon-code]");if(!button)return;const code=button.dataset.couponCode,slot=button.nextElementSibling;if(slot.hidden){const link=slot.nextElementSibling;if(!link||link.protocol!=="https:"||!["amazon.com","www.amazon.com"].includes(link.hostname))return;slot.hidden=false;slot.textContent=code;button.textContent="Copy code";navigator.clipboard?.writeText(code).then(()=>{button.textContent="Copied!"}).catch(()=>{});button.setAttribute("aria-expanded","true");return;}try{await navigator.clipboard.writeText(code);button.textContent="Copied!";}catch(error){const range=document.createRange();range.selectNodeContents(slot);const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);button.textContent="Select and copy code";}});</script>'
    SHOP_DETAILS={
      "amazon-deals/":[("Compare the exact listing","Match the model number, size, colour, pack quantity and seller. Similar photos can represent different versions or included accessories."),("Verify the checkout total","Check delivery, tax, coupon eligibility and the selected variant. A reported discount is not a guarantee that the offer will apply to your account.")],
      "amazon-coupons/":[("Know which type of coupon you are using","A listing coupon may need to be clipped, a promotional code may need to be entered at checkout, and some discounts apply automatically. Do not assume offers can be combined."),("Recheck the exact variant","A code may apply only to a selected size, colour, seller or account. Confirm that Amazon accepts it in the final order summary.")],
      "electronics-deals/":[("Compare exact model numbers","Check the generation, capacity, supported standards, connectors and included accessories. Similar product names do not guarantee identical specifications."),("Check compatibility before ordering","Confirm ports, wireless standards, operating-system support, power requirements and whether you need extra cables, adapters or a charger.")],
      "kitchen-deals/":[("Choose capacity for your routine","Compare usable capacity, dimensions, counter clearance and storage space. Check whether the advertised capacity refers to the whole appliance or its usable container."),("Check cleaning and replacement parts","Review dishwasher-safe components, filters, blades and other consumables. These costs can matter more than a small initial discount.")],
      "home-deals/":[("Measure the space and delivery route","Compare product dimensions with the intended room, doorways, stairs and turning clearance. For furniture, check assembly dimensions and delivery conditions."),("Review materials and maintenance","Check care instructions, load limits, weather suitability and assembly requirements. Confirm return costs for bulky products.")],
      "beauty-deals/":[("Compare the exact formula and size","Check ingredients, shade, concentration, pack size and intended use. Compare cost per ounce or unit rather than relying on a percentage badge."),("Check compatible refills and care","For electric grooming devices, verify replacement heads, blades and chargers. Follow the manufacturer's instructions; a discount does not establish suitability or effectiveness.")],
      "tools-deals/":[("Confirm battery and accessory compatibility","For cordless tools, check voltage, battery platform, charger inclusion and compatibility with equipment you own. For hand tools, compare dimensions, materials and kit contents."),("Plan for the whole job","Include bits, blades, attachments and protective equipment in the budget. Read the manufacturer's instructions and confirm that the tool is suitable for the task.")],
      "deals-under-25/":[("Compare the complete product","Check whether a low-priced listing is a refill, accessory or smaller pack rather than the complete product. Compare unit cost and shipping."),("Verify the final budget","Shipping, taxes and required accessories can push a product above $25. We only label an item under this budget when a recent Amazon price check supports it.")],
      "deals-under-50/":[("Check what is included","For appliances and electronics, verify whether batteries, chargers, cables, mounting parts and other required accessories are included in the selected version."),("Compare total ownership cost","Consider consumables, replacement parts, warranty and return terms as well as the initial price. Confirm the final checkout total before purchase.")]
    }
    def current_price(d):
        p=d.get("reportedPrice")
        if not isinstance(p,dict) or p.get("sourceType")!="amazon_creators_api" or p.get("currency")!="USD" or type(p.get("amountCents")) is not int or p["amountCents"]<=0:return None
        try:
            checked=datetime.fromisoformat(str(p["checkedAt"]).replace("Z","+00:00"))
            expiry=datetime.fromisoformat(str(p["hideAfter"]).replace("Z","+00:00"))
            if checked.tzinfo is None:checked=checked.replace(tzinfo=timezone.utc)
            if expiry.tzinfo is None:expiry=expiry.replace(tzinfo=timezone.utc)
        except (KeyError,TypeError,ValueError):return None
        return p if checked<=now and expiry>now else None
    def price_display(d):
        money=lambda n:"$"+format(n/100,",.2f")
        p=current_price(d)
        if p:
            amount=p["amountCents"];reference=p.get("referenceCents")
            ref=type(reference) is int and reference>amount
            return '<div class="shop-price"><strong>'+money(amount)+'</strong>'+(('<s>'+money(reference)+'</s>') if ref else '')+(('<small>Save '+money(reference-amount)+' vs. reference</small>') if ref else '')+'<span>Previously recorded Amazon price · check current price at checkout.</span></div>'
        return historical_block(d)
    CSS += """.quick-buy{border:1px solid #dce7e1;border-radius:10px;background:#fff;padding:12px 15px;margin:6px 0 14px}.quick-buy h2{font-size:18px;margin:0 0 6px}.quick-buy .note{font-size:12px;margin:0 0 6px}.quick-buy-row{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:7px 0;border-top:1px solid #e5ece6}.quick-buy-name{font-size:14px;font-weight:700;color:#173f32;text-decoration:none}.quick-buy-row .button{white-space:nowrap;font-size:13px;min-height:44px;display:inline-flex;align-items:center;justify-content:center;background:#ffd51a;color:#202000}.quick-buy-row .paid{display:none}.quick-buy-footer{font-size:12px;margin:7px 0 0}.quick-buy-footer a{font-weight:700}@media(max-width:600px){.editorial-layout .ed-product-grid{grid-template-columns:1fr;gap:9px}.editorial-layout .ed-product{display:grid;grid-template-columns:90px minmax(0,1fr)}.editorial-layout .ed-product-photo{min-height:100px;padding:6px}.editorial-layout .ed-product-photo img{height:94px}.editorial-layout .ed-product-copy{padding:9px;gap:5px}.editorial-layout .ed-product-copy h3{font-size:14px;margin:0}.editorial-layout .ed-product-copy .button{min-height:44px;font-size:13px}.quick-buy-row{gap:7px}.quick-buy-name{font-size:13px;line-height:1.25}.quick-buy-row .button{font-size:12px;padding:8px 9px}}"""
    def quick_buy(products,more_href):
        rows=[];seen_asins=set()
        for d in products:
            asin=d['asin']
            if asin in seen_asins or not d.get('img'):continue
            seen_asins.add(asin)
            title=e(d['t'][:100]);detail='/product/'+asin.lower()+'/'
            rows.append('<div class="quick-buy-row"><a class="quick-buy-name" href="'+e(detail)+'">'+title+'</a><div>'+buy(asin)+'</div></div>')
            if len(rows)==3:break
        if not rows:return ''
        return '<section class="quick-buy" aria-label="Quick product links"><h2>Check these products on Amazon</h2><p class="note">Affiliate links: we may earn a commission. Check the exact listing for current price and availability.</p>'+''.join(rows)+'<p class="quick-buy-footer"><a href="'+e(more_href)+'">See more product options ↓</a></p></section>'
    def shop_product_cards(selected,section_id='category-product-picks',heading='Product picks for this category',alternatives=()):
        cards=[]
        for d in selected:
            asin=d["asin"];title=d["t"][:150];detail="/product/"+asin.lower()+"/"
            promo=d.get("promo") or {};historic=d.get("historicalPromo") or {}
            offer_badge=""
            if active(d,now) and type(promo.get("percent")) is int and 0<promo["percent"]<100:
                label="Amazon-reported" if promo.get("discountBasis")=="amazon_api" else "Reported"
                offer_badge='<span class="shop-promo">'+str(promo["percent"])+'% '+label+' discount</span>'
            alt_label='<span class="review-alternative">Alternative product</span>' if asin in alternatives else ''
            cards.append('<article class="shop-product"><a class="shop-product-media" href="'+e(detail)+'" aria-label="View '+e(title)+'"><img src="'+e(d["img"])+'" alt="'+e(title)+'" width="320" height="240" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a><div class="shop-product-copy">'+alt_label+offer_badge+'<h3><a href="'+e(detail)+'">'+e(title)+'</a></h3>'+price_display(d)+'<div class="shop-product-action">'+buy(asin)+'</div></div></article>')
        return '<section class="shop-products review-storefront" id="'+e(section_id)+'"><div class="shop-products-heading"><div><p class="kicker">Compare before you buy</p><h2>'+e(heading)+'</h2></div><p class="note">Check the current price and variant on Amazon. Paid links.</p></div><div class="shop-product-grid">'+''.join(cards)+'</div></section>'
    CSS += """
    .shop-products{margin:26px 0 30px}.shop-products-heading{display:flex;justify-content:space-between;align-items:end;gap:18px;margin-bottom:14px}.shop-products-heading h2{font-size:27px;letter-spacing:-.035em;margin:0}.shop-products-heading .kicker{margin:0 0 5px}.shop-products-heading .note{max-width:330px;margin:0}.shop-product-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:14px}.shop-product{display:flex;flex-direction:column;min-width:0;overflow:hidden;background:#fff;border:1px solid #e3e5df;border-radius:9px}.shop-product-media{display:grid;place-items:center;min-height:190px;padding:12px;background:#f6f8f5;text-decoration:none}.shop-product-media img{display:block;width:100%;height:190px;object-fit:contain}.shop-product-copy{display:flex;flex-direction:column;align-items:flex-start;gap:9px;padding:14px;flex:1}.shop-product-copy h3{font-size:16px;line-height:1.35;margin:0;min-height:2.7em}.shop-product-copy h3 a{color:#222923;text-decoration:none}.shop-price{display:flex;align-items:baseline;flex-wrap:wrap;gap:7px}.shop-price strong{font-size:21px;color:#245449}.shop-price s{font-size:12px;color:#626a63}.shop-price span{width:100%;font-size:10px;color:#626a63;line-height:1.35}.shop-price small{font-size:11px;color:#245449;font-weight:700}.shop-price.historical strong{color:#626a63}.shop-price-missing{font-size:12px;color:#626a63;background:#f7f8f5;padding:7px 9px;border-radius:5px}.shop-promo{font-size:11px;font-weight:750;color:#8b252b;background:#f8e9e8;padding:4px 7px;border-radius:4px}.shop-promo.past{background:#eff1ee;color:#626a63}.shop-product-action{width:100%;margin-top:auto}.shop-product-action .button{width:100%;text-align:center;border-radius:5px}.shop-product-action .paid{display:block;text-align:center;margin-top:4px}@media(max-width:600px){.shop-products-heading{display:block}.shop-products-heading .note{margin-top:5px}.shop-product-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.shop-product-media{min-height:145px}.shop-product-media img{height:145px}.shop-product-copy{padding:10px}.shop-product-copy h3{font-size:13px;min-height:3.9em}.shop-price strong{font-size:17px}.shop-price-missing{font-size:10px}.shop-product-action .button{font-size:12px;padding:9px 7px}}
    """

    # A substantive, indexable merchandising guide. These are editorial choices,
    # not verified bestseller rankings, current discounts or tested products.
    CSS+="""
    .curated-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,295px),1fr));gap:16px;margin:16px 0 30px}
    .curated-card{display:flex;flex-direction:column;background:white;border:1px solid #e3e5df;border-radius:10px;overflow:hidden}
    .curated-media{display:flex;min-height:215px;align-items:center;justify-content:center;padding:20px;background:#f7f8f6}
    .curated-media img{display:block;width:100%;height:190px;object-fit:contain}
    .curated-content{display:flex;flex:1;flex-direction:column;gap:9px;padding:19px}
    .curated-kicker{font-size:11px;text-transform:uppercase;letter-spacing:.06em;font-weight:850;color:#38674f}
    .curated-content h3{margin:0;font-size:18px;line-height:1.35}
    .curated-content h3 a{color:#202923;text-decoration:none}.curated-content h3 a:hover{text-decoration:underline}
    .curated-content p{font-size:14px;color:#515f55;line-height:1.55;margin:0}
    .curated-content .curated-check{padding:10px;background:#f4f6f0;border-radius:5px;color:#31463a}
    .curated-content .curated-guide{font-size:13px;font-weight:700}
    .curated-actions{display:flex;flex-wrap:wrap;align-items:center;gap:9px;margin-top:auto;padding-top:10px}
    .curated-actions .button{font-size:13px;border-radius:5px;text-align:center}
    .curated-actions .curated-detail{font-size:13px;font-weight:750}
    @media(max-width:650px){.curated-grid{grid-template-columns:1fr}.curated-media img{height:168px}.curated-media{min-height:180px}}
    """
    def curated_card(choice,d):
        asin=d["asin"];title=d["t"][:150];detail="/product/"+asin.lower()+"/"
        merchant="https://www.amazon.com/dp/"+asin+"?tag=newestpicks20-20"
        return ('<article class="curated-card"><a class="curated-media" href="'+e(detail)+'" data-curated-asin="'+e(asin)+'" data-curated-action="details"><img src="'+e(d["img"])+'" width="320" height="240" alt="'+e(title)+'" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a>'
          +'<div class="curated-content"><span class="curated-kicker">'+e(choice["heading"])+'</span><h3><a href="'+e(detail)+'" data-curated-asin="'+e(asin)+'" data-curated-action="details">'+e(title)+'</a></h3>'
          +'<p>'+e(choice["reason"])+'</p><p class="curated-check"><strong>Before buying:</strong> '+e(choice["check"])+'</p>'
          +'<a class="curated-guide" href="/'+e(choice["guide"].strip("/"))+'/">Read the related buying guide</a>'
          +price_display(d)+'<div class="curated-actions"><a class="curated-detail" href="'+e(detail)+'" data-curated-asin="'+e(asin)+'" data-curated-action="details">View product details</a>'
          +'<a class="button" href="'+e(merchant)+'" target="_blank" rel="sponsored nofollow noopener" data-curated-asin="'+e(asin)+'" data-curated-action="amazon">Check on Amazon</a><span class="paid">Paid link · final price at Amazon</span></div></div></article>')
    curated_title="10 Amazon Products Worth Comparing"
    curated_desc="Compare 10 researched Amazon products with photos, buying checklists and related guides. Verify prices, availability and discounts on Amazon."
    curated_body=(hero(curated_title,"Ten existing catalog products that connect to our shopping guides. Compare suitability before checking the retailer's current price.")
        +'<section aria-label="Ten products to compare"><h2>Compare the exact products</h2><p class="note">Product images and titles open NewestPicks detail pages. Only the clearly marked Amazon buttons lead to an external affiliate listing.</p><div class="curated-grid">'
        +''.join(curated_card(choice,d) for choice,d in featured)+'</div></section>'
        +section("How these picks were selected","These editorial picks connect recognizable consumer shopping categories to buying guides visitors have explored on NewestPicks. They are not ranked by verified sales, discounts, reviews or hands-on testing. We cannot confirm today's prices or stock; use each retailer listing for current offers.")
        +section("What makes a useful buying decision","Compare exact model numbers, size or capacity, compatible accessories, refill costs, shipping and return policies. A large percentage-off label is not evidence of a current saving. Choose the option that fits your needs, then verify the final price on Amazon.")
        +'<section class="panel"><h2>More ways to compare</h2><p>Use our <a href="/amazon-deal-calculator/">discount and unit-price calculator</a> for values from the retailer, or browse <a href="/amazon-deals/">Amazon buying guides and category pages</a>. The comparison calculator does not check live Amazon prices.</p></section>')
    add("featured-picks/",curated_title,curated_desc,curated_body,
        schema={"@context":"https://schema.org","@type":"CollectionPage","name":curated_title,"description":curated_desc,"url":base+"/featured-picks/","inLanguage":"en-US","isPartOf":{"@type":"WebSite","name":"NewestPicks","url":base+"/"}})

    coupon_lastmod=None
    for path,(title,desc,kind,h1,p1,h2,p2) in SHOP_PAGES.items():
        if kind=="coupon":
            selected=[d for d in approved if is_coupon(d)]
            selected.sort(key=lambda d:((d.get("promo") or {}).get("observedAt") or ""),reverse=True)
            # The feed retains every report. Put past deadlines after the initial results.
            selected.sort(key=lambda d: bool(coupon_end(d) and coupon_end(d)<now.date()))
            ends=[coupon_end(d) for d in selected]
            deadlines=[int(datetime.combine(end+timedelta(days=1),datetime.min.time(),tzinfo=timezone.utc).timestamp()) if end else 0 for end in ends]
            # Keep the complete searchable list available without mounting 1,000+ images on page load.
            catalog="#np-coupons"
            coupon_count=len(selected)
            coupon_lastmod=coupon_report_date(selected,now)
            coupon_categories=[d.get("cat") or "other" for d in selected]
            coupon_index=[d["t"]+" "+d["asin"]+" "+(d.get("promo") or {}).get("code","") for d in selected]
            feed=dest/"coupon-pages"
            feed.mkdir(exist_ok=True)
            (feed/"index.json").write_text(json.dumps(coupon_index,ensure_ascii=False),encoding="utf-8")
            for offset in range(0,coupon_count,48):
                cards=[coupon_card(d) for d in selected[offset:offset+48]]
                (feed/f"{offset//48}.json").write_text(json.dumps(cards,ensure_ascii=False),encoding="utf-8")
        elif kind in ("budget25","budget50"):
            cap = 25 if kind=="budget25" else 50
            selected=[d for d in approved if 0 < (current_price(d) or d.get("historicalPrice") or {}).get("amountCents",0) < cap*100]
            catalog="/#/all?budget="+str(cap)
        elif kind:
            selected=[d for d in approved if d.get("cat")==kind]
            catalog="/#/category/"+kind
        else:
            selected=[d for d in approved if active(d,now)]
            # When none is verified, show ordinary picks instead of a dead end.
            if selected:
                catalog="/#/all?offer=deals"
            else:
                selected=[d for d in approved if d.get("img")][:12]
                catalog="/#/all"
        selected=selected[:48 if kind=="coupon" else 12]
        rows=''.join('<div class="product-choice"><strong>'+e(d["t"][:150])+ '</strong><div>'+buy(d["asin"])+'</div></div>' for d in selected)
        catalog_label="Browse the full catalog"
        body=hero(title,desc)
        if path=="amazon-deals/":
            # The retailer owns its current price/deal information; avoid
            # passing historical research off as a live verified offer.
            body+='<section class="panel"><h2>Looking for a deal today?</h2><p>See Amazon’s current promotions or <a href="/amazon-coupons/">search reported coupon codes</a>. Check the price and eligibility at checkout.</p><p><a class="button" href="https://www.amazon.com/deals?tag=newestpicks20-20" rel="sponsored nofollow noopener" target="_blank">Browse current deals on Amazon</a> <span class="paid">Paid link · prices are set by Amazon</span></p></section>'
        if path=="amazon-deals/" and selected and not any(active(d,now) for d in selected):
            body+='<p class="note"><strong>No current deal confirmed.</strong> Use the past prices below for comparison.</p>'
        if selected and kind!='coupon':
            # Put real products and direct merchant links before long guidance.
            body+=shop_product_cards(selected)
        if kind=="coupon":
            # Keep a useful next step when reported offers have expired.
            body+='<nav class="purchase-path" aria-label="Coupon shopping options"><strong>Looking for an offer you can use today?</strong><p>Reported codes below are not guaranteed. For current promotions, check Amazon itself; use our calculator to compare the final cost.</p><div><a class="button" href="https://www.amazon.com/deals?tag=newestpicks20-20" rel="sponsored nofollow noopener" target="_blank">See current deals on Amazon (paid link)</a><a class="purchase-path-secondary" href="/amazon-deal-calculator/">Calculate your savings</a></div></nav>'
            if coupon_lastmod:
                body+=f'<p class="note">Latest source report: <time datetime="{coupon_lastmod}">{coupon_lastmod}</time> (UTC). This is not an Amazon checkout verification.</p>'
            preview="".join(coupon_card(d) for d,end in zip(selected,ends) if not end or end>=now.date())
            body+=(f'<section id="np-coupons" data-count="{coupon_count}" data-categories="{e(",".join(coupon_categories))}" data-deadlines="{",".join(map(str,deadlines))}"><h2>Reported coupons</h2>'
                   '<p class="note">Some codes may no longer work. Check your total at checkout. Reported end dates are grouped by UTC day.</p>'
                   f'<div class="coupon-list">{preview}</div></section>')+coupon_script
        else:
            body+=f'<p><a class="button" href="{e(catalog)}">{catalog_label}</a></p>'
        body+=section(h1,p1)+section(h2,p2)
        for extra_title,extra_text in SHOP_DETAILS[path]:
            body+=section(extra_title,extra_text)
        if path=="deals-under-25/":
            body+=section("How to keep a genuine under-$25 budget","Start with the complete listing, not a promotional headline. Compare smaller pack quantities, replacement filters, shipping charges and applicable tax. If a current price is unavailable, use the store's live checkout total to determine whether the item actually fits the budget. We do not publish unverified products as confirmed under-$25 deals.")
        if path in RELATED_GUIDES:
            body+='<section aria-label="Relevant buying guides"><h2>Helpful buying guides and comparisons</h2>'+grid(''.join(link(base,url,heading,description) for heading,url,description in RELATED_GUIDES[path]))+'</section>'
        if path=="amazon-coupons/":
            body+='<p class="note">Shopping in Brazil? <a href="/br/cupons/" lang="pt-BR">Veja os cupons informados da Amazon Brasil</a>. US and Brazilian promo codes have separate eligibility rules.</p>'

        body+=section("Price and promotion accuracy","Check the exact model and current price on Amazon. Promotions may have expired and third-party discount reports are not Amazon-confirmed. Verify the exact variant, seller, current price and final checkout total at the retailer.")
        if path in ("amazon-deals/","amazon-coupons/","deals-under-25/","deals-under-50/","kitchen-deals/"):
            body+='<p>Need to check an advertised saving or compare package sizes? <a href="/amazon-deal-calculator/">Try the free discount and unit-price calculator</a>. Values must be entered from the retailer and are not verified by NewestPicks.</p>'
        if selected or kind=="coupon":
            pass  # Results are already shown before the guidance.
        elif kind.startswith("budget"):
            budget="$25" if kind=="budget25" else "$50"
            body+='<section class="panel"><h2>No recent Amazon price checks confirm products under '+budget+'</h2><p>We will not label a product as within this budget without a recent Amazon price check. Browse the full catalog and confirm the live price and final checkout total.</p></section>'
        elif kind:
            body+='<section class="panel"><h2>No recently collected products in this category</h2><p>Browse the full catalog for more product picks. Products are shown here only when an authorized product photo is available.</p></section>'
        else:
            body+='<section class="panel"><h2>No active promotions recently confirmed</h2><p>We keep expired or unverified offers separate from active promotions. Browse the catalog for other product picks.</p></section>'
        body+='<h2>Explore more shopping categories</h2>'+shop_links
        body+='<h2>Buying guides</h2>'+section_tiles
        schema={"@context":"https://schema.org","@type":"CollectionPage","name":title,"description":desc,"url":base+"/"+path,"inLanguage":"en-US","isPartOf":{"@type":"WebSite","name":"NewestPicks","url":base+"/"}}
        add(path,title,desc,body,schema=schema,image_url=selected[0]["img"] if selected else None)
    DIRECTORY_ADVICE={
        "blog":[
            ("How to use these buying guides","Start with the product category or problem you want to solve, then compare exact models, pack sizes and shipping terms. Our guides explain how to evaluate reported offers, not how to make a purchase based solely on a discount badge."),
            ("What we verify and what we cannot","We use published product information and clearly label reported promotions. Prices, coupon conditions and inventory can change; always confirm the exact item, seller and final total on the retailer's checkout page.")],
        "comparisons":[
            ("How to use a product comparison","Decide which features matter for your use case before choosing a brand. For audio equipment, compare fit, wired or wireless connectivity and charging needs; for drinkware, compare capacity, cleaning and carry dimensions. Similar names do not mean identical features."),
            ("What the comparison tables mean","We summarize differences described in public manufacturer information, not laboratory measurements. A feature that matters to one buyer may not matter to another. Recheck the exact generation and variant on the listing because manufacturers can update them."),
            ("How to decide which is the better deal","After comparing suitability, check the current price for the exact size, color, included accessories and seller. An old reference price or promotional percentage is not enough to establish that the item is cheaper today."),
            ("Compare ownership costs","A lower purchase price can be offset by replacement filters, consumables, accessories, subscriptions or service requirements. Check what is included with each variant and whether replacement parts are sold for the exact model."),
            ("Match the model to your routine","Decide which two or three features you will actually use. Review the size, charging or power requirements, cleaning and maintenance, and return conditions before treating a feature list as a recommendation.")],
        "reviews":[
            ("What research-based reviews cover","Each review identifies manufacturer-listed features, likely use cases, limitations and questions you should ask before buying. We distinguish product research from personal testing and never invent star ratings or hands-on results."),
            ("What to check before buying","Verify the exact product model, warranty, included parts, compatibility and cleaning requirements. Confirm the current product page, seller and final checkout total rather than relying on outdated price comparisons."),
            ("What our reviews cannot establish","We do not claim personal use, laboratory testing, measured battery life or independently verified durability unless that work is explicitly documented. Published specifications help narrow choices, but real-world experience may vary with usage, settings and maintenance."),
            ("From research to checkout","Follow the exact model link in a review, then verify the seller, model number, package contents and return conditions on the retailer site. A reported historical price is context, not a current quotation or proof of a live promotion."),
            ("Questions worth answering first","Is this the exact generation you want, and will it work with accessories you already own? Compare replacement-part costs, storage space, compatibility, cleaning and customer support. Check retailer return policies for the item and seller rather than assuming every similar-looking listing has identical terms.")]}
    for key,(title,desc) in SECTIONS.items():
        intro=hero(title,desc)
        # Show the directory entries before the supporting editorial notes.
        intro+=article_grid([a for a in articles if a["section"]==key])
        intro+='<details class="ed-source"><summary>'+e({"blog":"How to use these guides","reviews":"How we research reviews","comparisons":"What we compare"}[key])+'</summary>'+''.join(section(heading,description) for heading,description in DIRECTORY_ADVICE[key])+'</details>'
        add(key+"/",title,desc,intro,schema={"@context":"https://schema.org","@type":"CollectionPage","name":title,"description":desc,"url":base+"/"+key+"/","inLanguage":"en-US","isPartOf":{"@id":base+"/#website"}})

    approved_by_asin={d["asin"]:d for d in approved}
    CSS += """.review-storefront{margin:8px 0 24px}.review-storefront .shop-product-grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr));gap:12px;max-width:920px}.review-storefront .shop-product{position:relative;border-radius:12px;border-color:#dce7e1}.review-storefront .shop-product-media{background:#fff;min-height:150px;padding:8px;border-bottom:1px solid #dce7e1}.review-storefront .shop-product-media img{height:150px}.review-storefront .shop-product-copy{padding:10px;gap:7px}.review-storefront .shop-product-copy h3{font-size:14px;min-height:2.6em}.review-storefront .shop-product-action .button{background:#ffd51a;color:#201d00;border-radius:30px;font-size:13px;font-weight:800}.review-storefront .shop-price strong{color:#b53405}.review-storefront .shop-price.historical strong{color:#626a63}.review-storefront .shop-promo{background:#c60b3d;color:#fff}.review-storefront .shop-promo.past{background:#f5e9e9;color:#9b2839}.review-alternative{font-size:10px;font-weight:800;color:#095541;text-transform:uppercase}.exact-models{margin:0 0 12px;padding:10px 12px;background:#fff;border:1px solid #dce7e1;border-radius:9px}.exact-models h2{font-size:16px;margin:0 0 5px}.exact-models p{font-size:12px;margin:0 0 8px}.exact-models .quick-buy-row{padding:5px 0}@media(max-width:600px){.review-storefront .shop-product-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.review-storefront .shop-product-media{min-height:112px}.review-storefront .shop-product-media img{height:112px}.review-storefront .shop-product-copy h3{font-size:12px}.review-storefront .shop-product-action .button{font-size:12px;padding:8px 5px}}"""
    decision_notes={
        'B0FQFB8FMG': 'Choose for a noisy commute if you like sealed in-ear tips and want active noise cancellation.',
        'B0CZPLV566': 'Choose for on-ear listening and a wired connection to a laptop or seatback screen.',
        'B085DTZQNZ': 'Easier to carry on a short commute. For 64 oz a day, plan two refills.',
        'B0CQVWW5QK': 'For long stretches away from a tap. One refill covers a 64 oz day.',
        'B09715G57M': 'For one cup at a time. Multiply your daily pod cost by 365 before choosing a brewer.',
        'B0764HS4SL': 'For batch prep. If you usually cut just one onion, a knife leaves fewer parts to wash.',
    }
    def review_products(a):
        # Give every model in the headline equal prominence. Never use another
        # size's photo or link when a listing lacks approved photography.
        wanted=dict((asin,name) for name,asin in a["products"] if re.fullmatch("[A-Z0-9]{10}",asin))
        if all(i in approved_by_asin for i in wanted) and not (len(wanted)>1 and all(i in decision_notes for i in wanted)):
            return shop_product_cards([approved_by_asin[i] for i in wanted],section_id="product-picks",heading="Shop the products")
        rows=[]
        for asin,name in wanted.items():
            tip=decision_notes.get(asin)
            reason='<p>'+e(tip)+'</p>' if tip else ''
            action=buy(asin).replace('<a class="button"',f'<a class="button" aria-label="Check price on Amazon for {e(name)}"')
            rows.append(f'<div class="quick-buy-row" data-model="{asin}"><div class="quick-choice"><strong class="quick-buy-name">{e(name)}</strong>{reason}</div>'+historical_block(approved_by_asin.get(asin,{}))+'<div class="quick-action">'+action+'</div></div>')
        return '<section class="quick-buy exact-models" id="product-picks"><p class="note">As an Amazon Associate I earn from qualifying purchases. Check the current price and variant on Amazon.</p>'+"".join(rows)+'</section>'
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
        "usb-c-charger-watts-cable-guide":(("electronics",),("charger","charging","usb-c","cable")),
        "cordless-drill-12v-vs-18v-buying-guide":(("tools",),("cordless drill","drill kit","drill driver")),
        "air-fryer-size-capacity-buying-guide":(("kitchen",),("air fryer","airfryer")),
        "electric-toothbrush-head-compatibility-guide":(("beauty",),("toothbrush","brush head","sonicare","oral-b")),
        "headphones-for-commuting-and-travel":(("electronics",),("headphones","earbuds","airpods","beats")),
        "headphone-gift-buying-guide":(("electronics",),("headphones","earbuds","airpods","beats")),
        "water-bottle-size-for-work-and-gym":(("kitchen",),("water bottle","tumbler","freesip","hydrojug")),
        "single-serve-coffee-maker-cost-guide":(("kitchen",),("coffee maker","keurig","espresso","single serve")),
        "vegetable-chopper-vs-knife":(("kitchen",),("vegetable chopper","knife","knives")),
        "practical-kitchen-gifts":(("kitchen",),("kitchen","coffee","blender","air fryer","toaster")),
    }
    # Prioritize search terms already showing impressions in Search Console.
    # These are visible editorial summaries, not hidden text or fabricated tests.
    search_answers={
        "how-to-use-amazon-coupons":(
            "How do coupons work on Amazon?",
            "Select the exact eligible product and variant, activate the coupon if the listing offers one, or enter the promo code at checkout. Confirm that the order summary actually reflects the discount before paying. Availability, eligible sellers and account restrictions can change.",
            [("Where to find reported Amazon coupons","amazon-coupons/"),("Calculate the final discount","amazon-deal-calculator/"),("Compare Amazon deals","blog/how-to-compare-amazon-deals/")],
        ),
        "airpods-pro-3-vs-beats-solo-4":(
            "AirPods Pro 3 or Beats Solo 4: which should you buy?",
            "Choose AirPods Pro 3 if a compact in-ear design and active noise cancellation are priorities. Consider Beats Solo 4 if you prefer an on-ear headband, a wired listening option and the manufacturer's stated battery life of up to 50 hours. Check fit and device compatibility; this is a specifications-based comparison, not a hands-on listening test.",
            [("Browse headphone buying advice","blog/headphones-for-commuting-and-travel/"),("Compare electronics picks","electronics-deals/")],
        ),
        "owala-freesip-vs-hydrojug-traveler":(
            "Owala vs HydroJug: which bottle fits your day?",
            "The 24 oz FreeSip is the smaller-capacity choice with two drinking styles. The 40 oz HydroJug Traveler holds 16 oz more water, which means fewer refills but roughly one additional pound of water when full. Check dimensions, cleaning instructions and lid design before buying.",
            [("Read our Owala FreeSip review","reviews/owala-freesip-review/"),("Compare 24 oz and 40 oz bottle sizes","blog/water-bottle-size-for-work-and-gym/")],
        ),
        "owala-freesip-review":(
            "Is the Owala FreeSip 24 oz worth considering?",
            "It is worth considering if you want a compact bottle with a choice of sipping through a built-in straw or drinking through a wider opening. The main trade-off is fewer ounces between refills than a 40 oz bottle. Check the exact variant, lid-cleaning instructions and replacement-part availability. We have not conducted hands-on durability or insulation tests.",
            [("Owala vs HydroJug Traveler","comparisons/owala-freesip-vs-hydrojug-traveler/"),("Choose the right water bottle capacity","blog/water-bottle-size-for-work-and-gym/")],
        ),
    }
    for a in articles:
        a=dict(a)
        path=a["section"]+"/"+a["slug"]+"/"
        if a["slug"] in search_answers or a.get("products"):
            a["updated"]="2026-12-18"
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
            product_block=review_products(a)
        else:
            body+=ed.hero(a,SECTIONS[a["section"]][0])
            if a["slug"] in guide_targets and a["slug"]!="how-to-use-amazon-coupons":
                cats,_=guide_targets[a["slug"]]
                href="/#/category/"+cats[0] if len(cats)==1 else "/#/all"
                body+=f'<p><a class="button" href="{e(href)}">Shop product picks with photos</a></p>'
        if a.get("products"):body+=product_block
        if a["slug"] in search_answers:
            question,answer,related_links=search_answers[a["slug"]]
            body+='<section class="panel search-answer"><h2>'+e(question)+'</h2><p>'+e(answer)+'</p><p><strong>Useful next steps:</strong> '+ ' · '.join('<a href="/'+e(p)+'">'+e(label)+'</a>' for label,p in related_links)+'</p></section>'
        # Intent-matched next step, backed by existing editorial collections.
        slug=a["slug"]
        if slug=="how-to-use-amazon-coupons":
            shop_path,shop_label="amazon-coupons/","Browse reported Amazon coupons"
        elif any(k in slug for k in ("headphone","beats","airpods","electronic","usb-c","charger")):
            shop_path,shop_label="electronics-deals/","Compare electronics and accessories"
        elif any(k in slug for k in ("coffee","keurig","kitchen","vegetable","water-bottle","owala","hydrojug","air-fryer")):
            shop_path,shop_label="kitchen-deals/","Compare kitchen and everyday products"
        elif any(k in slug for k in ("toothbrush","beauty")):
            shop_path,shop_label="beauty-deals/","Compare personal care products"
        elif any(k in slug for k in ("drill","tools")):
            shop_path,shop_label="tools-deals/","Compare tools and complete kits"
        elif any(k in slug for k in ("home","office")):
            shop_path,shop_label="home-deals/","Compare home and office picks"
        else:
            shop_path,shop_label="featured-picks/","Explore photographed product picks"
        context="Check the conditions on the exact listing and confirm the discount at checkout." if slug=="how-to-use-amazon-coupons" else "Explore related product options or use the product links above. Verify actual price and availability on Amazon."
        body+='<nav class="purchase-path" aria-label="Next shopping steps"><strong>Ready to compare prices?</strong><p>'+e(context)+'</p><div><a class="button" href="/'+e(shop_path)+'">'+e(shop_label)+'</a><a class="purchase-path-secondary" href="/amazon-deal-calculator/">Calculate savings and unit prices</a></div></nav>'
        if a["section"]!="blog":body+='<p class="ed-method">Research-based assessment, not hands-on testing.</p>'
        if a["slug"]=="airpods-pro-3-vs-beats-solo-4":body+='<p class="note">Compare other audio options in our <a href="/electronics-deals/">electronics buying picks</a> and <a href="/blog/headphones-for-commuting-and-travel/">commuting headphones guide</a>.</p>'
        if a["slug"]=="owala-freesip-review":body+='<p class="note">Need more capacity? <a href="/comparisons/owala-freesip-vs-hydrojug-traveler/">Compare the 24 oz FreeSip against the 40 oz HydroJug Traveler</a>.</p>'
        if a["slug"] in ("how-to-compare-amazon-deals","how-to-use-amazon-coupons","single-serve-coffee-maker-cost-guide"):
            body+='<p class="note">To compare two reported prices or pack sizes, use the <a href="/amazon-deal-calculator/">free Amazon discount and unit-price calculator</a>. This calculator cannot verify live prices.</p>'
        if a.get("rows"):
            columns=[p[0] for p in a["products"]]
            body+='<section class="panel scroll ed-table"><h2>At a glance</h2><table><thead><tr>'+''.join('<th>'+e(x)+'</th>' for x in ["Factor"]+columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in a["rows"])+'</tbody></table></section>'
        contents=''.join(f'<li><a href="#topic-{i}">{e(t)}</a></li>' for i,(t,p) in enumerate(a["parts"],1))
        reading=''.join(f'<section id="topic-{i}"><h2><span class="ed-num">{i:02d}</span>{e(t)}</h2><p>{e(p)}</p></section>' for i,(t,p) in enumerate(a["parts"],1))
        body+='<div class="ed-reading"><article class="ed-article">'+reading+'</article><aside class="ed-sidebar" aria-label="Article contents"><h2>In this guide</h2><ol>'+contents+'</ol><a class="ed-primary" href="'+('#product-picks' if a.get('products') else '/featured-picks/')+'">Browse product picks</a></aside></div>'
        if a.get("sources"):
            def source_link(name,url):
                target=re.fullmatch(r'https://www[.]amazon[.]com/dp/([A-Z0-9]{10})',url)
                if target and target[1] in {k for _,k in a.get('products',[])}:
                    return f'<li><a href="{e(url)}?tag=newestpicks20-20" rel="sponsored nofollow noopener" target="_blank">{e(name)} (paid link)</a></li>'
                return f'<li><a href="{e(url)}" rel="noopener">{e(name)}</a></li>'
            body+='<details class="ed-source"><summary>Sources and specifications</summary><ul>'+''.join(source_link(name,url) for name,url in a['sources'])+'</ul></details>' 
        asins={p[1] for p in a.get("products",[])}
        related=[x for x in articles if x["slug"]!=a["slug"]]
        related.sort(key=lambda x:(len(asins.intersection(p[1] for p in x.get("products",[]))),ed.theme(x["slug"])==ed.theme(a["slug"]),x["section"]==a["section"]),reverse=True)
        body+='<section class="ed-related"><h2>Keep exploring</h2>'+article_grid(related[:3])+'</section>'
        schema={"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["desc"],"inLanguage":"en-US","datePublished":a.get("published","2026-12-08"),"dateModified":a.get("updated",a.get("published","2026-12-08")),"mainEntityOfPage":base+"/"+path,"image":base+"/editorial-media/"+ed.theme(a["slug"])+".svg","author":{"@type":"Organization","name":"NewestPicks","url":base+"/about/"},"publisher":{"@type":"Organization","name":"NewestPicks"}}
        cover_photo=next((approved_by_asin[asin]["img"] for _,asin in a.get("products",[]) if asin in approved_by_asin),None)
        add(path,a["title"],a["desc"],body,schema=schema,image_url=cover_photo)
    add("about/","About NewestPicks & editorial standards","Learn how NewestPicks researches Amazon deals, checks published specifications, labels unverified prices and maintains editorial independence.",hero("About NewestPicks","Independent shopping research for the US market.")+section("Editorial approach","Our guides and comparisons use published product information and practical purchase criteria. We distinguish research-based analysis from hands-on testing, and do not fabricate ratings or reviews.")+section("Reported deals","Promotions can change or end early. We keep research entries separate from indexed editorial content and expire reported offers after their freshness window. Verify eligibility and the final total before checkout.")+section("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases. Paid links are labeled. Amazon is responsible for the purchase, delivery and returns.")+section("How to evaluate our recommendations","Our pages are intended to help you compare exact models, features, sizes and practical ownership costs. We identify the research basis when available and do not assign fictitious hands-on test scores. A suitable product is not automatically a current deal; checkout prices and promotion eligibility are determined by the retailer.")+section("Corrections and updates","Products and offers can change after publication. Before relying on a comparison, check the exact model on the retailer site and the date of any reported price. We distinguish historical observations from current prices and correct factual information when supported by new evidence.")+section_tiles)
    add("privacy/","Privacy Policy","Read the NewestPicks Privacy Policy, including website analytics, affiliate links and our Pinterest business publishing integration.",hero("Privacy Policy","NewestPicks | Last updated: December 16, 2026.")+section("Who we are","NewestPicks is an independent shopping research and affiliate website operated under the NewestPicks name. This Privacy Policy covers newestpicks.com, www.newestpicks.com and the NewestPicks social publishing integration. We do not operate Amazon or Pinterest, and visitors do not need an account with either service to browse our website.")+section("Information we collect","Our hosting provider may process IP addresses, browser and device details, requested pages, timestamps and technical logs to deliver and protect the website. We use Google Tag Manager and Google Analytics to measure visits, navigation and outbound affiliate clicks. Analytics may use cookies or similar identifiers. Saved product identifiers are stored locally in your browser. If you contact us, we receive the information you choose to provide. We do not collect payment card details or process purchases.")+section("How we use information","We use this information to operate and secure the site, understand its performance, improve shopping content, measure referrals, respond to requests and comply with applicable legal obligations. Where required by law, processing is based on consent, legitimate interests or another applicable legal basis.")+section("Pinterest business publishing","The NewestPicks business account uses an authorized Pinterest publishing integration to share shopping guides and original or appropriately licensed Pins linking to NewestPicks. This feature is operated for the business account administrator, not website visitors. No Pinterest sign-in is required to browse the website. The integration uses permissions granted by the account owner and may process account and board identifiers needed to publish Pins. We do not ask visitors for Pinterest passwords or use the integration to access private visitor accounts.")+section("Pinterest credentials and data","Pinterest access credentials will be held in restricted server-side secret storage, not embedded in public pages or logs. Account and board information will be requested only when needed to operate the integration. We will not retain Pinterest API response data except where explicitly permitted by Pinterest. The administrator can revoke the app's authorization in Pinterest settings; we will remove associated credentials when access is disconnected. Publishing is restricted to the authorized NewestPicks business account and configured boards.")+section("Service providers and affiliate links","Vercel provides website hosting; Google provides tag management and analytics; GitHub hosts our code and restricted automation. These services process information according to their applicable terms and privacy notices. Amazon handles purchases and affiliate attribution under its own privacy policy. Pinterest handles its own platform data under its privacy policy. We may disclose information to service providers for these purposes or when legally required. We do not sell Pinterest API information.")+section("Retention and security","Browser-saved picks remain on your device until cleared. Hosting and analytics records are retained according to the relevant service configuration and provider policies. We retain communications only as needed to respond or meet legal obligations. We restrict access to credentials and use HTTPS; no method of transmission or storage is completely secure.")+section("Your privacy choices and rights","You can clear browser storage and cookies, use browser privacy controls, and disable Google Analytics with Google's opt-out add-on. Depending on applicable law, you may have rights to access, correct, delete or restrict processing of personal information, withdraw consent, object to processing or complain to a competent authority. If information is processed outside your country, applicable safeguards and provider terms may apply.")+section("Children","NewestPicks is a general-audience shopping website and is not directed to children under 13. Our Pinterest publishing integration is for authorized adult account administrators.")+section("Contact and updates","For privacy questions, data access or deletion requests, contact the NewestPicks operator at newestpicks81@gmail.com or through the official NewestPicks Facebook page linked below. We will publish changes to this Privacy Policy on this page with a revised date.")+'''<section class="panel"><h2>Contact and provider privacy resources</h2><p>Email: <a href="mailto:newestpicks81@gmail.com">newestpicks81@gmail.com</a></p><p><a href="https://www.facebook.com/1451697621368544" rel="noopener">Contact NewestPicks on Facebook</a></p><p><a href="https://policies.google.com/privacy">Google Privacy Policy</a> · <a href="https://tools.google.com/dlpage/gaoptout">Google Analytics opt-out</a> · <a href="https://vercel.com/legal/privacy-policy">Vercel Privacy Policy</a> · <a href="https://policy.pinterest.com/en/privacy-policy">Pinterest Privacy Policy</a></p></section>''')
    add("affiliate-disclosure/","Affiliate disclosure","Learn how NewestPicks earns Amazon affiliate commissions, identifies sponsored links and keeps editorial research separate from retail transactions.",hero("Affiliate disclosure","As an Amazon Associate I earn from qualifying purchases.")+section("Paid links","Some links take you to Amazon using our affiliate tracking ID. We may receive a commission on qualifying purchases. We do not process orders or payments.")+section("Editorial independence","Our published guides distinguish research from hands-on testing. A commission does not establish product quality. Confirm the exact product, price and terms on Amazon before buying.")+section("What an affiliate link does","A sponsored link may include our Amazon Associates tracking identifier. Clicking it opens a retailer page; we do not receive your payment details or fulfil your order. Eligibility, final price, delivery and returns are controlled by the merchant.")+section("How we label discounts","We distinguish current retailer-confirmed prices from historical reports and third-party promotion claims. An unverified coupon or a previous reference price should not be treated as a guaranteed current saving.")+section("How affiliate attribution works","When a paid link is clearly labeled as sponsored or an affiliate link, opening it may identify NewestPicks as a referrer under the retailer program. Commission eligibility is determined by the retailer. You do not pay NewestPicks directly, and we cannot see your checkout details or guarantee that an order will be attributed to us.")+section("What to verify before leaving NewestPicks","Check that the link leads to the intended product and variant. On the retailer page, review the seller, current price, shipping cost, applicable coupons, availability, warranty and returns. If a product is unavailable or a coupon is rejected, the merchant listing and checkout take precedence over any older research on this site."))
    add("terms/","Terms of Service","Terms governing use of NewestPicks, its shopping research and affiliate links.",hero("Terms of Service","Last updated: December 11, 2026.")+section("Use of NewestPicks","NewestPicks provides independent shopping research, reported offers, product comparisons and buying guides for informational purposes. By using the site, you agree to these terms to the extent permitted by applicable law.")+section("Affiliate links and purchases","As an Amazon Associate I earn from qualifying purchases. NewestPicks does not sell products, process payments or fulfill orders. Purchases, delivery, warranties and returns are governed by the applicable merchant terms. Review the final price and conditions on Amazon before purchasing.")+section("Accuracy and availability","Prices, discounts, coupon eligibility and availability may change at any time. Reported offers are not a guarantee of savings or eligibility. Research-based content is not necessarily based on hands-on testing. We may correct or remove information as needed.")+section("Acceptable use","Do not use the site unlawfully, interfere with its operation, distribute malicious content or attempt unauthorized access. Respect intellectual property rights. Third-party product names, images and trademarks belong to their respective owners.")+section("External services and social platforms","Links to Amazon and other services are subject to those services' terms and privacy policies. NewestPicks may use its own authorized social media accounts to distribute original shopping content. Visitors are not required to authorize a social account to browse the site.")+section("Limitations","The website is provided as available. To the extent permitted by applicable law, NewestPicks makes no guarantee of uninterrupted access or the accuracy of third-party information. Nothing in these terms excludes rights or remedies that cannot lawfully be excluded.")+section("Updates","We may update these terms by publishing a revised version on this page. Review our privacy information and affiliate disclosure for additional details.")+f'<section class="panel"><a href="{e(base)}/privacy/">Privacy Policy</a> · <a href="{e(base)}/affiliate-disclosure/">Affiliate disclosure</a> · <a href="{e(base)}/about/">About NewestPicks</a></section>')
    # Keep the old directory URL working without publishing photo-less listings.
    directory=hero("Explore Amazon product picks","Browse our catalog of products with photos.")+'<p><a href="'+e(base)+'/#/all">Browse all products</a></p>'
    add("more-picks/","More Amazon product picks","Browse the NewestPicks product catalog with photos.",directory,index=False)
    # Prefer a shared model or product type to arbitrary picks from broad categories.
    from collections import defaultdict, Counter
    # An image description or a color alone should never drive recommendations.
    noise=set("show showing shown view visible front back side angled background dark light three logo display model white black gray grey silver pink blue red green clear brown gold orange yellow purple new sale pack piece pro plus size gift gifts women men kids large small mini extra portable compact with without compatible includes include design home office outdoor indoor multi adjustable electric accessories best christmas day use and for the from all made free high quality easy pcs count set two one type black digital replacement power kit case rechargeable wireless fast travel waterproof battery style steel square round water led usb smart inch heavy duty".split())
    def keywords(d):
        words=re.findall(r"[a-z]{3,}",d['t'].lower())
        def singular(word):
            if word.endswith("sses"):return word[:-2]
            return word[:-1] if len(word)>4 and word.endswith("s") and not word.endswith("ss") else word
        return {singular(w) for w in words if w not in noise}
    families=[
        "B07QCQNKG7 B0C6KK8Q9V B0CX2LWHLL B0BHXPB9XG",
        "B0C14M5HR9 B0C4TNQZYY B0931YN8L1 B0H6FVPRK7 B0FPCV3PP9",
        "B0CXPXZKB7 B0H97PDDXH B0H97YBLZZ",
        "B0DRDPZNPK B0F4YXNRPF B0764HS4SL",
        "B0DLHGL25T B089F7N4XF",
        "B0CPT8W3RV B014E2D6BY B09NXS395V B0H2941NG1",
        "B0CCT4LY39 B0B5TTDV6J",
        "B0CF88RN17 B07HF3X6Y4 B0FYF2X322",
        "B0HBQLMX88 B0H4TKY7WG B0FKMHPCCB",
        "B0DBR3DZWG B0DHLFWBQ1",
        "B085DVNHHK B0CQVWW5QK",
        "B0DVD67F76 B0CXTJPCMD B0HJR4D8PM"]
    family={key:[x for x in group.split() if x!=key and x in featured_map] for group in families for key in group.split()}
    by_term=defaultdict(set)
    terms={}
    for d in approved:
        terms[d["asin"]]=keywords(d)
        for word in terms[d["asin"]]:
            by_term[(d["cat"],word)].add(d["asin"])
    curated={c["asin"]:c for c in featured_data["items"]}
    for d in approved:
        a=d["asin"];title=d["t"];desc="Check the model, compare similar products and see the current Amazon listing for "+title[:85].rstrip()+"."
        group=d["cat"]
        scores=Counter()
        for term in sorted(terms[a]):
            matches=by_term[(group,term)]
            for other in sorted(matches-{a}):
                scores[other]+=1/len(matches)
        candidates=[k for k,_ in scores.most_common() if len(terms[k]&terms[a])>=2 or
                     (terms[k]&terms[a]&{"sunglass","sneaker","monitor","airfryer","projector","vacuum","headphone","earbud","dehumidifier","toothpaste","sandal","microphone","griddle","microwave","blender","mixer","steamer","humidifier","pajama","mattress","sweater","hoodie"})]
        others=[featured_map[k] for k in family.get(a,candidates)[:3]]
        tips=curated.get(a)
        guide=('<p>'+e(tips["check"])+'</p><a href="/'+e(tips["guide"].strip("/"))+'/">Buying guide →</a>' if tips
               else '<p>Before ordering, confirm the model, package size, seller and delivery total on Amazon.</p>')
        category='<a href="/#/category/'+e(group)+'">Browse '+e(group.replace("-"," ").title())+'</a>'
        body=('<p class="np-path"><a href="/#/all">All products</a> / '+category+'</p>'
              '<section class="panel np-product-detail"><img class="photo" src="'+e(d["img"])+'" width="420" height="350" fetchpriority="high" alt="'+e(title)+'" referrerpolicy="no-referrer">'
              '<div><h1>'+e(title)+'</h1>'+price_display(d)+'<div class="np-product-action">'+buy(a)+'</div>'
              '<small>ASIN '+e(a)+'</small>'+guide+'</div></section>')
        if others:
            heading="More hands-on building kits" if a=='B07QCQNKG7' else "More options to explore"
            body+=shop_product_cards(others,heading=heading)
        body+=section_tiles
        add("product/"+a.lower()+"/",title,desc,body,index=False,image_url=d["img"])
    # Specific shopping intents, backed by authorized catalog entries rather than
    # mass-generated individual pages or claims of unverified live discounts.
    TOPIC_COLLECTIONS = [
      ("air-fryers","Air Fryers","kitchen-deals/",r"\bair[\s-]?fryer[s]?\b","Air fryer capacity, basket design and cleaning","Measure counter clearance and usable basket size; a large advertised volume does not necessarily fit a single layer of food.","Compare removable baskets, dishwasher-safe parts and controls. Check whether a dual-basket model meets your cooking routine.","blog/air-fryer-size-capacity-buying-guide/"),
      ("coffee-makers","Coffee Makers","kitchen-deals/",r"\b(?:coffee maker|coffee machine|espresso machine|keurig|coffee brewer)[s]?\b","Coffee maker formats, refills and ongoing cost","Decide between pods, ground coffee and espresso before comparing machines. Check cup clearance, reservoir size and the type of coffee the model accepts.","Compare the cost per cup, reusable filter compatibility and descaling requirements; a lower machine price may not mean lower running costs.","blog/single-serve-coffee-maker-cost-guide/"),
      ("cookware","Cookware","kitchen-deals/",r"\b(?:cookware|skillet|frying pan|saucepan|dutch oven|stockpot)[s]?\b","Cookware materials and stove compatibility","Check pan diameter, base material and compatibility with your stovetop, especially induction. Compare the actual number of vessels in a set, not the advertised piece count.","Check oven-safe temperatures, handle material and cleaning instructions. Lids and utensils may count as pieces.","blog/kitchen-deals-buying-guide/"),
      ("food-prep-tools","Food Prep Tools","kitchen-deals/",r"\b(?:vegetable chopper|food chopper|mandoline|food processor|vegetable slicer)[s]?\b","Food preparation tools for chopping and slicing","Choose the cut type and amount of preparation you need. A manual chopper works differently from a motorized processor; verify the included blades.","Check disassembly, cleaning and storage of sharp components. Consider the time spent washing the tool as well as chopping.","blog/vegetable-chopper-vs-knife/"),
      ("water-bottles","Water Bottles","kitchen-deals/",r"\b(?:water bottle|tumbler|freesip|hydrojug)[s]?\b","Water bottle sizes, lids and portability","Compare capacity with the space in your bag or car cup holder. A filled larger bottle is heavier; check empty weight and handle design.","Verify the lid type, leak-resistance claims, dishwasher compatibility and availability of replacement seals.","blog/water-bottle-size-for-work-and-gym/"),
      ("headphones-earbuds","Headphones & Earbuds","electronics-deals/",r"\b(?:headphone|earbud|airpods|headset)[s]?\b","Headphones and earbuds for everyday listening","Choose in-ear, on-ear or over-ear fit before comparing wireless features. Consider comfort with glasses, portability and listening duration.","Check device compatibility, microphone needs, charging connector and whether noise cancellation is actually listed for the exact model.","blog/headphones-for-commuting-and-travel/"),
      ("usb-c-chargers","USB-C Chargers","electronics-deals/",r"\b(?:usb[\s-]?c|type[\s-]?c)\b.{0,45}\b(?:charger|charging|adapter)\b|\bcharger\b.{0,45}\b(?:usb[\s-]?c|type[\s-]?c)\b","USB-C charger wattage and power sharing","Check the device's supported charging protocol and maximum input wattage. A charger with several ports may divide its rated power when used simultaneously.","Verify cable power ratings and whether the cable is included. A matching connector alone does not establish fast charging.","blog/usb-c-charger-watts-cable-guide/"),
      ("computer-monitors","Computer Monitors","electronics-deals/",r"\b(?:gaming monitor|computer monitor|desktop monitor|portable monitor|[0-9]{2}[\s-]inch monitor)\b","Monitor resolution, refresh rate and connectivity","Compare screen size and resolution at your typical viewing distance. Verify the monitor's supported refresh rate at that resolution and your computer's output.","Check input ports, stand adjustments, mounting compatibility and whether the required cable is included.","blog/amazon-home-office-buying-checklist/"),
      ("keyboards-mice","Keyboards & Mice","electronics-deals/",r"\b(?:keyboard|mouse|trackball)[s]?\b","Keyboard layouts and mouse compatibility","Confirm the keyboard layout, connection type and operating-system support. For a mouse, compare grip, size and button placement.","Check battery or charging needs, included wireless receiver and device switching. Separate accessories may be needed for some ports.","blog/amazon-home-office-buying-checklist/"),
      ("phone-accessories","Phone Accessories","electronics-deals/",r"\b(?:phone case|screen protector|phone mount|magsafe|phone stand)[s]?\b","Phone accessories for the exact model","Match the phone generation and size, including camera cutouts and button layout. Check whether your case supports the intended mounting or charging system.","For mounts, check the mounting surface, dimensions and intended orientation; for screen protectors, confirm installation materials.","blog/electronics-deals-buying-guide/"),
      ("power-banks","Portable Power Banks","electronics-deals/",r"\b(?:power bank|portable charger|battery pack)[s]?\b","Portable battery capacity and charging ports","Compare rated capacity, output wattage and supported charging protocols. Actual energy delivered to a device is lower than the battery's nominal capacity.","Check charging time, cable needs, weight and the manufacturer's travel and safety instructions.","blog/usb-c-charger-watts-cable-guide/"),
      ("gaming-accessories","Gaming Accessories","electronics-deals/",r"\b(?:gaming mouse|gaming keyboard|gaming headset|game controller|gaming controller|gaming mousepad)[s]?\b","Gaming accessory platform compatibility","Confirm compatibility with your console or PC and the type of connection supported. Features available on one platform may not work on another.","Compare button layout, comfort and whether additional software or a receiver is required before choosing.","blog/electronics-deals-buying-guide/"),
      ("robot-vacuums","Robot Vacuums","home-deals/",r"\b(?:robot vacuum|robotic vacuum|roomba)[s]?\b","Robot vacuum navigation and maintenance","Consider your floor type, thresholds, furniture clearance and pet hair. Compare mapping and obstacle avoidance claims for the exact model.","Check filter and brush replacement costs, dock dimensions and whether a self-emptying station is actually included.","blog/home-deals-buying-guide/"),
      ("vacuum-cleaners","Vacuum Cleaners","home-deals/",r"\b(?:stick vacuum|handheld vacuum|upright vacuum|cordless vacuum|canister vacuum)[s]?\b","Vacuum cleaners by floor type and storage space","Check whether the included floor head is suitable for carpets or hard floors, and compare weight in the configuration you will use.","For cordless models, check runtime in the intended power mode and battery replacement availability. Compare filter maintenance and bin capacity.","blog/home-deals-buying-guide/"),
      ("home-storage","Home Storage & Organizers","home-deals/",r"\b(?:storage bin|storage box|storage basket|closet organizer|drawer organizer|storage shelf|shelving unit)[s]?\b","Storage organizers by dimensions and materials","Measure the usable shelf or drawer space, not just the outside of the cabinet. Check dimensions including handles and lid clearance.","Compare load limits, stacking instructions and materials. For sets, verify the actual dimensions of every included container.","blog/home-deals-buying-guide/"),
      ("desk-accessories","Desk Accessories","home-deals/",r"\b(?:monitor stand|desk lamp|desk organizer|laptop stand|desk mat|footrest)[s]?\b","Desk accessories for a practical workspace","Measure desk depth and clearance. Match stand dimensions and load limits to your equipment, and check whether adjustments fit your posture.","For lamps, compare power source and controls; for organizers, check cable access and available storage space.","blog/amazon-home-office-buying-checklist/"),
      ("cordless-drills","Cordless Drills","tools-deals/",r"\b(?:cordless drill|drill driver|drill kit|hammer drill)[s]?\b","Cordless drill voltage, batteries and kit contents","Compare the battery platform and chuck capacity for your intended tasks. A bare tool may require a separate battery and charger.","Check the included bits, handle design and manufacturer's instructions; voltage alone does not establish suitability for every material.","blog/cordless-drill-12v-vs-18v-buying-guide/"),
      ("hand-tools","Hand Tools","tools-deals/",r"\b(?:screwdriver set|wrench set|socket set|pliers|ratchet set|hex key)[s]?\b","Hand tools by size, drive type and kit contents","Match fastener sizes and drive types to the work. Compare metric and SAE units instead of assuming they are interchangeable.","Check which pieces are included, handle design and storage. Use tools only for their specified applications.","tools-deals/"),
      ("electric-toothbrushes","Electric Toothbrushes","beauty-deals/",r"\b(?:electric toothbrush|sonicare|oral[\s-]?b|toothbrush head)[s]?\b","Electric toothbrush handles and replacement heads","Verify the exact handle series and compatible replacement heads; different ranges from one brand may use different attachments.","Compare refill cost, charging method and included accessories. Follow manufacturer instructions rather than treating a discount as evidence of effectiveness.","blog/electric-toothbrush-head-compatibility-guide/"),
      ("shavers-trimmers","Shavers & Trimmers","beauty-deals/",r"\b(?:electric shaver|beard trimmer|hair clipper|body groomer)[s]?\b","Grooming tools by attachment and cleaning needs","Check the intended use, guard sizes and whether the product is approved for wet or dry use. Compare actual kit contents.","Verify replacement blade compatibility, charging method and cleaning instructions; do not assume all attachments fit every series.","blog/beauty-deals-buying-guide/"),
      ("board-games","Board Games","deals/",r"\b(?:board game|card game|family game)[s]?\b","Board games by player count and age","Check the recommended age, number of players, language and typical playing time. A two-player game may not work for a larger group.","Compare setup time, complexity and whether an expansion requires a separately purchased base game.","blog/amazon-deals-budget-checklist/"),
      ("building-sets","Building Toys & Sets","deals/",r"\b(?:building block|building set|building kit|lego set|lego star wars|lego technic|lego city)[s]?\b","Building toy sets by difficulty and age","Check the intended age group, piece count and assembly instructions. A display model can have different play features from a set intended for younger children.","Look at the completed dimensions, included figures, and whether additional pieces or batteries are required. Follow small-parts warnings.","blog/amazon-deals-budget-checklist/"),
      ("sneakers","Casual Sneakers","deals/",r"\b(?:casual sneaker|casual shoe|lifestyle sneaker|fashion sneaker|walking shoe|low[\s-]top sneaker|platform sneaker)[s]?\b","Casual sneaker fit, materials and returns","Use the brand's sizing chart and check whether the listing uses men's, women's or unisex sizing. Compare width and material as well as length.","Check sole construction, closure type and return conditions. A discount on the wrong size is not a saving.","blog/amazon-deals-budget-checklist/"),
      ("handbags","Handbags & Crossbody Bags","deals/",r"\b(?:handbag|crossbody bag|shoulder bag|satchel|tote bag)[s]?\b","Handbags by dimensions, closure and carry style","Compare the usable interior dimensions with the items you normally carry. Check the closure, strap adjustment and external pockets.","Confirm the exact material, color and care instructions. Pictures alone may not show how much a bag actually holds.","blog/amazon-deals-budget-checklist/"),
      ("hoodies-jackets","Hoodies & Jackets","deals/",r"\b(?:hoodie|puffer jacket|fleece jacket|winter jacket|zip[\s-]up sweatshirt)[s]?\b","Hoodies and jackets by fit and layers","Compare the brand's garment measurements with a layer you already own. Check whether a listing describes a lightweight sweatshirt, fleece-lined hoodie or insulated outer layer.","Review closure, pocket placement and washing instructions. Do not assume water resistance or temperature performance unless the manufacturer states it.","blog/amazon-deals-budget-checklist/"),
      ("pet-accessories","Pet Accessories","deals/",r"\b(?:dog leash|dog harness|dog collar|cat litter box|pet bed|dog bed|cat bed|pet carrier|dog crate|cat tree)[s]?\b","Pet accessories by fit and maintenance","Measure your pet and the intended space before choosing a harness, carrier, crate or bed. Check the manufacturer's sizing and weight guidance.","Compare cleaning instructions, fasteners and materials. Supervise initial use and inspect for damage; a lower price is not a substitute for suitability.","blog/amazon-deals-budget-checklist/"),
      ("office-supplies","Office Supplies","deals/",r"\b(?:notebook|binder|ballpoint pen|gel pen|label printer|label maker|desk calendar|file folder|stapler)[s]?\b","Office supplies by format and unit cost","Compare paper size, pack quantity and compatibility with existing printers or binders. For writing tools, check tip size and refill availability.","For label printers, confirm supported label widths, connectivity and ongoing label costs. A small starter pack may have a higher cost per unit.","blog/amazon-home-office-buying-checklist/"),
      ("car-accessories","Car Accessories","deals/",r"\b(?:car phone mount|car charger|car seat organizer|trunk organizer|car vacuum|windshield sun shade|dash cam)[s]?\b","Car accessories by installation and compatibility","Check the vehicle's available mounting area, socket type and interior dimensions. Accessories should not interfere with visibility, airbags or vehicle controls.","For powered devices, check input voltage and connection type. For cameras, verify storage requirements and mounting instructions.","blog/electronics-deals-buying-guide/"),
      ("computer-storage","Computer Storage","electronics-deals/",r"\b(?:nvme|solid state drive|external ssd|internal ssd|external hard drive|usb flash drive|micro[\s-]?sd card)\b","Computer storage formats, speed and compatibility","Confirm the storage interface and physical format supported by your device. An M.2 form factor does not by itself establish NVMe compatibility.","Compare capacity, sustained performance claims, warranty and included cables or adapters. Keep separate backups of important files.","blog/electronics-deals-buying-guide/"),
      ("projectors","Projectors","electronics-deals/",r"\b(?:portable projector|mini projector|home theater projector|smart projector|video projector)\b","Projectors by native resolution and room setup","Check native resolution rather than just supported input resolution. Consider throw distance, screen size and ambient light for the room where you will use it.","Verify source compatibility, audio connections and mounting requirements. Compare brightness only when the listings use comparable measurement standards.","blog/electronics-deals-buying-guide/"),
      ("kitchen-knives","Kitchen Knives","kitchen-deals/",r"\b(?:kitchen knife|chef knife|chef's knife|knife block set|santoku knife|paring knife|kitchen knives)[s]?\b","Kitchen knives by blade type and maintenance","Choose a blade intended for the cooking tasks you actually do. Compare blade length, handle shape and storage requirements rather than piece count alone.","Check the manufacturer's care and sharpening instructions. Sets may contain accessories that are not needed for your routine.","blog/kitchen-deals-buying-guide/"),
      ("hair-care","Shampoo & Conditioner","beauty-deals/",r"\b(?:shampoo|conditioner)\b","Shampoo and conditioner by formulation and pack size","Check the ingredient list, intended hair type and package volume. Compare like-for-like formulations rather than assuming all products in a brand range are equivalent.","Calculate cost per ounce, check directions and avoid buying large multipacks before knowing whether a formulation suits your routine.","blog/beauty-deals-buying-guide/"),
      ("outdoor-lighting","Outdoor Lighting","home-deals/",r"\b(?:outdoor string light|outdoor light|solar garden light|solar pathway light|outdoor led light|landscape light)[s]?\b","Outdoor lighting by installation and weather exposure","Measure the installation area and check the manufacturer's outdoor-use and weather-resistance ratings. Confirm whether the lights need mains power, batteries or sunlight.","Compare total cable length, mounting hardware and control options. Follow electrical installation instructions and do not assume indoor-rated components can be used outdoors.","blog/home-deals-buying-guide/"),
    ]
    topic_parent_labels={**SHOP_PAGES,"deals/":("More shopping categories","Browse additional products and compare the exact listing.")}
    topic_pages=[]
    topic_members={}
    for slug,label,parent,pattern,desc,criterion,tradeoff,guide in TOPIC_COLLECTIONS:
        candidates=[d for d in approved if re.search(pattern,d["t"],re.I)]
        if slug=="usb-c-chargers":
            # A USB-C charging cable or an earbud case is not a wall charger.
            # Require positive product-type evidence and reject clearly different types.
            def wall_charger(d):
                t=d["t"].lower()
                if re.search(r"\b(?:earbuds?|headphones?|excavator|toy|power bank|portable battery|charging case|car charger|wireless charging stand)\b",t):return False
                return bool(re.search(r"\b(?:wall charger|wall adapter|charging block|charger block|power adapter|gan charger|usb[ -]?c (?:super )?(?:fast )?charger|\d+\s*w (?:usb[ -]?c )?(?:fast )?charger)\b",t))
            candidates=[d for d in candidates if wall_charger(d)]
            # Keep this existing indexed route if the catalog has only a few exact matches.
            # The buyer checklist below remains useful independent of catalog size.

        # Avoid empty/thin destinations; all cards retain the existing price
        # expiry, sponsorship and exact-ASIN handling.
        if len(candidates)<(1 if slug=="usb-c-chargers" else 4):continue
        path="shopping/"+slug+"/"
        selected=candidates[:24]
        title=label+" Shopping Guide"
        description=desc+". Compare real catalog products, exact models, features and retailer prices before buying."
        related=link(base,guide,"Read the related buying guide","Practical criteria for choosing the right product.")
        body=hero(title,description)+shop_product_cards(selected,"topic-products","Compare "+label.lower())
        body+=section("What to check before buying",criterion)+section("Compare the trade-offs",tradeoff)
        if slug=="usb-c-chargers":
            title="USB-C Wall Chargers: Compare Watts and Ports"
            description="Compare USB-C wall chargers by rated power, port count, cable requirements and device compatibility before checking current Amazon prices."
            body=hero(title,description)+section("Choose the charger for your actual device","Read the device manufacturer's charging specifications before shopping. A phone and a notebook may use the same USB-C connector but have different power and protocol requirements. A higher advertised wattage does not guarantee a faster charge.")+shop_product_cards(selected,"topic-products","Compare USB-C wall chargers")
            body+=section("Single-port versus multi-port examples","If you need 65 W for a notebook and 20 W for a phone at the same time, check the manufacturer's simultaneous output table. A charger with a 65 W total rating may deliver less than 65 W to the notebook when the second port is in use. Compare individual port output and combined output rather than relying only on the number on the box.")
            body+=section("The cable is part of the purchase","A cable that fits the port may not support the desired charging power or data speed. Check the cable's power rating, whether it is included, and the manufacturer's compatible charging protocols. Compare the cost of a charger and a suitable cable as a complete purchase.")
            body+=section("Before choosing a listing","Check the exact model, US plug type, seller, warranty, compatible power profiles and applicable safety markings. We have not independently measured charging speeds or electrical performance; specifications and prices must be confirmed on the retailer listing.")
            body+=section("What to check before buying",criterion)+section("Compare the trade-offs",tradeoff)
            body+='<p>For a more detailed explanation of cable and port compatibility, see our <a href="/blog/usb-c-charger-watts-cable-guide/">USB-C charging guide</a>.</p>'

        body+=section("Price and availability","These are catalog research picks, not a ranking of bestsellers or tested products. Check the exact model, seller, delivery and return terms. Dated prices and past discounts are not current offers.")
        body+='<section><h2>Continue your research</h2>'+grid(related+link(base,parent,topic_parent_labels[parent][0],topic_parent_labels[parent][1])+link(base,"amazon-deal-calculator/","Compare prices and unit costs","Calculate a retailer-reported discount or total cost."))+'</section>'
        body+='<p><a href="/shopping/">Explore all shopping topics</a> · <a href="/">Browse the full catalog</a></p>'
        schema={"@context":"https://schema.org","@type":"CollectionPage","name":title,"description":description,"url":base+"/"+path,"inLanguage":"en-US","mainEntity":{"@type":"ItemList","numberOfItems":len(selected),"itemListElement":[{"@type":"ListItem","position":i,"name":d["t"][:150],"url":base+"/product/"+d["asin"].lower()+"/"} for i,d in enumerate(selected,1)]}}
        add(path,title,description,body,schema=schema,image_url=selected[0]["img"])
        topic_pages.append((path,label,parent,desc,guide))
        for d in selected:topic_members.setdefault(d["asin"],[]).append((path,label))
    if topic_pages:
        hub=hero("Shop by product type","Explore researched product collections organized by the decision you need to make.")
        hub+=section("How to use these collections","Start with a specific product type, check compatibility and compare exact models. Each collection contains products from our existing catalog with authorized images. Verify current price and availability at the retailer.")
        hub+=section("Start with compatibility, then compare the price","For electronics, confirm ports, operating-system support, dimensions and power needs. For kitchen and household goods, check space, materials and the cost of consumables. For clothing, compare garment measurements and return conditions. For games, check the age range and number of players. A lower price on the wrong variant is not a useful discount.")
        hub+=section("How price information is labelled","The catalog uses dated research observations rather than live API prices. Past prices are marked and missing prices are not invented. Check coupons, shipping, tax and the final total directly on the retailer. We may earn a commission on qualifying purchases.")
        for parent in dict.fromkeys(x[2] for x in topic_pages):
            entries=[x for x in topic_pages if x[2]==parent]
            hub+='<section><h2>'+e(topic_parent_labels[parent][0])+'</h2>'+grid(''.join(link(base,p,l,d) for p,l,_,d,_ in entries))+'</section>'
        add("shopping/","Shop by Product Type","Browse Amazon product collections by shopping intent, with comparison advice and links to actual catalog products.",hub,schema={"@context":"https://schema.org","@type":"CollectionPage","name":"Shop by Product Type","url":base+"/shopping/","inLanguage":"en-US"})
        def append_links(target,html):
            if not target.is_file():return
            original=target.read_text(encoding="utf-8")
            left,sep,right=original.rpartition("</main>")
            if not sep:raise ValueError("Missing main: "+str(target))
            target.write_text(left+html+sep+right,encoding="utf-8")
        # Link from existing high-level pages as well as from specific guides.
        for parent in dict.fromkeys(x[2] for x in topic_pages):
            entries=[x for x in topic_pages if x[2]==parent]
            append_links(dest/parent/"index.html",'<section><h2>Shop by product type</h2>'+grid(''.join(link(base,p,l,d) for p,l,_,d,_ in entries))+'</section>')
        for guide in dict.fromkeys(x[4] for x in topic_pages):
            entries=[x for x in topic_pages if x[4]==guide]
            if guide not in SHOP_PAGES:
                append_links(dest/guide/"index.html",'<section><h2>Compare more products</h2>'+grid(''.join(link(base,p,l,d) for p,l,_,d,_ in entries))+'</section>')
        for target in ("deals/","amazon-deals/","featured-picks/"):
            append_links(dest/target/"index.html",'<section class="panel"><h2>Shop by product type</h2><p><a href="/shopping/">Explore specific product collections</a> with product photos, buying criteria and links to Amazon.</p></section>')
        for asin,topics in topic_members.items():
            append_links(dest/"product"/asin.lower()/"index.html",'<section class="panel"><h2>Compare related products</h2><ul>'+''.join('<li><a href="/'+e(p)+'">'+e(l)+'</a></li>' for p,l in topics)+'</ul></section>')
        assert len({x[0] for x in topic_pages})==len(topic_pages)
        print("US SEO: "+str(len(topic_pages))+" specific shopping collections and a linked directory; "+str(len(topic_members))+" product detail pages linked back to relevant collections")
    # Give already-discovered commercial articles crawlable links from the
    # shopping hub, rather than relying only on sitemap discovery.
    search_hub=dest/"deals"/"index.html"
    if search_hub.is_file():
        original=search_hub.read_text(encoding="utf-8")
        selected=[a for a in articles if a["slug"] in search_answers]
        block='<section class="panel"><h2>Popular shopping questions and comparisons</h2><p>Find practical coupon instructions and compare exact product models before buying.</p>'+grid(''.join(link(base,a["section"]+"/"+a["slug"]+"/",search_answers[a["slug"]][0],a["desc"]) for a in selected))+'</section>'
        assert "</main>" in original
        search_hub.write_text(original.replace("</main>",block+"</main>",1),encoding="utf-8")
    register_namespace("","http://www.sitemaps.org/schemas/sitemap/0.9")
    root=Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
    # Keep lastmod truthful: explicit editorial changes or dated published coupon reports, not each deployment.
    lastmod={a["section"]+"/"+a["slug"]+"/":a["updated"] for a in articles if re.fullmatch(r"20\d{2}-\d{2}-\d{2}",str(a.get("updated","")))}
    # These four pages received substantial visible answer blocks today.
    lastmod.update({a["section"]+"/"+a["slug"]+"/":"2026-12-18" for a in articles if a["slug"] in search_answers or a.get("products")})
    if "shopping/usb-c-chargers/" in paths:lastmod["shopping/usb-c-chargers/"]="2026-12-17"
    if coupon_lastmod:lastmod["amazon-coupons/"]=coupon_lastmod
    for p in sorted(set(paths)):
        u=SubElement(root,"{http://www.sitemaps.org/schemas/sitemap/0.9}url")
        SubElement(u,"{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text=base+"/"+p
        if p in lastmod:SubElement(u,"{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod").text=lastmod[p]
    ElementTree(root).write(dest/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (dest/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"/sitemap.xml\n",encoding="utf-8")
    # Preserve webmaster verification files if the owner adds them to the repository.
    for p in list(ROOT.glob("google*.html"))+[ROOT/"BingSiteAuth.xml"]:
        if p.is_file() and p.name!="index.html": (dest/p.name).write_bytes(p.read_bytes())
    print("SEO:",len(paths),"indexable editorial URLs;",len(approved),"noindex product research pages")
