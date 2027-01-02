"""Verify that the generated deployment contains its public SEO files."""
from pathlib import Path
import sys
import json
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit, urljoin, unquote, parse_qs

from public_boundary import verify_admin_exclusion, verify_internal_links

root = Path(sys.argv[1])
verify_admin_exclusion(root)
verify_internal_links(root)
for name in ("index.html", "sitemap.xml", "robots.txt", "BingSiteAuth.xml", "catalogo.json", "favicon.png", "coupons.js", "coupons.css", "blog/index.html", "comparisons/index.html", "reviews/index.html"):
    assert (root / name).is_file(), f"Missing deployment file: {name}"
home = (root / "index.html").read_text(encoding="utf-8")
# Resolve only the first-party, content-hashed storefront bundle for the
# existing behavioral tests; validate the actual HTML separately.
import re, hashlib
bundle_ref=re.search(r'<script src="(/assets/np/storefront-[a-f0-9]{16}\.js)"></script>',home)
home_bundle=""
if bundle_ref:
    bundle_file=root/bundle_ref.group(1).lstrip("/")
    home_bundle=bundle_file.read_text(encoding="utf-8")
    assert hashlib.sha256(home_bundle.encode("utf-8")).hexdigest()[:16] in bundle_file.name
    assert "function filterCatalog(" in home_bundle
    assert "const products=" not in home
    assert len(home.encode("utf-8"))<50000, "Storefront HTML is too large after extraction"
home_source=home+"\n"+home_bundle
assert '<meta name="robots" content="index,follow">' in home
assert 'msvalidate.01' in home
assert 'GTM-5J2QMVVQ' in home, 'Missing current Google Tag Manager container ID'
assert 'Shop product picks' in home and 'href="/featured-picks/"' in home, 'Homepage CTA must lead to buying picks'
assert (root/"conversion-ux.css").is_file() and '/conversion-ux.css' in home, "Mobile conversion stylesheet is absent"
assert 'GTM-PLTTF4WB' not in home, 'Obsolete Google Tag Manager container ID remains'
search_articles=("blog/how-to-use-amazon-coupons/","comparisons/airpods-pro-3-vs-beats-solo-4/","reviews/owala-freesip-review/","comparisons/owala-freesip-vs-hydrojug-traveler/")
sitemap_root=ET.parse(root/"sitemap.xml").getroot()
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
sitemap_dates={u.findtext("s:loc",namespaces=ns):u.findtext("s:lastmod",namespaces=ns) for u in sitemap_root.findall("s:url",ns)}
search_hub=(root/"deals"/"index.html").read_text(encoding="utf-8")
for changed_article in search_articles:
    changed="2026-12-29" if changed_article.startswith("comparisons/") else "2026-12-18" if changed_article.startswith("reviews/") else "2026-12-20"
    article=(root/changed_article/"index.html").read_text(encoding="utf-8")
    assert re.search(r'"dateModified":\s*"'+changed+'"',article), f"Missing updated article date for {changed_article}"
    assert 'class="panel search-answer"' in article, f"Missing visible answer for {changed_article}"
    assert sitemap_dates.get("https://www.newestpicks.com/"+changed_article)==changed, f"Incorrect sitemap lastmod for {changed_article}"
    assert 'href="https://www.newestpicks.com/'+changed_article+'"' in search_hub, f"Missing shopping hub link to {changed_article}"
# The same stable, high-resolution brand icon must be declared on the homepage
# and on search landing pages (including Beauty and Electronics).
favicon_tag='<link rel="icon" type="image/png" sizes="96x96" href="/favicon.png">'
assert favicon_tag in home, "Missing standard homepage favicon"
# The Organization rich result expects a 112px+ square logo, not just a 96px favicon.
logo=(root/"brand-logo.png").read_bytes()
assert logo[:8]==b"\x89PNG\r\n\x1a\n" and int.from_bytes(logo[16:20],"big")==192 and int.from_bytes(logo[20:24],"big")==192, "Invalid 192px brand logo"
assert "https://www.newestpicks.com/brand-logo.png" in home and '"logo"' in home, "Organization logo JSON-LD missing"
for target in ("beauty-deals/","blog/electronics-deals-buying-guide/"):
    page=(root/target/"index.html").read_text(encoding="utf-8")
    assert favicon_tag in page.split("</head>",1)[0], f"Inconsistent Google favicon on {target}"

urls = ET.parse(root / "sitemap.xml").findall("{*}url/{*}loc")
assert urls, "Empty sitemap"
for loc in urls:
    u = urlsplit(loc.text)
    assert u.scheme == "https" and u.netloc == "www.newestpicks.com", loc.text
    page = root / u.path.strip("/") / "index.html"
    assert page.is_file(), f"Missing sitemap page: {loc.text}"
    assert '<meta name="robots" content="index,follow">' in page.read_text(encoding="utf-8"), loc.text
class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.canon=[]; self.titles=0; self.h1=0; self.links=[]; self.ids=set(); self.description=0
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="link" and a.get("rel")=="canonical": self.canon.append(a.get("href"))
        if a.get("id"): self.ids.add(a["id"])
        if tag=="a" and a.get("href"): self.links.append(a["href"])
        if tag=="meta" and a.get("name")=="description" and a.get("content"): self.description+=1
        if tag=="title": self.titles+=1
        if tag=="h1": self.h1+=1
        if tag=="a" and a.get("href","").startswith("https://meli.la/"):
            assert a.get("data-store")=="ml" and a.get("data-affiliate")=="true" and "sponsored" in a.get("rel","").split()
        if tag=="a" and re.match(r"https://www[.]amazon[.]com(?:[.]br)?/dp/",a.get("href","")):
            assert "tag=" in a["href"], "Amazon product link missing attribution"
        if tag=="a" and "tag=" in a.get("href","") and "amazon.com" in a.get("href",""):
            assert "sponsored" in a.get("rel","").split(), "Unlabeled affiliate link"
            host=urlsplit(a["href"]).hostname
            expected="newestpicks-20" if host in ("amazon.com.br","www.amazon.com.br") else "newestpicks20-20"
            assert parse_qs(urlsplit(a["href"]).query).get("tag")==[expected], "Incorrect affiliate tracking ID"
seen=set()
for loc in urls:
    assert loc.text not in seen, "Duplicate sitemap URL"
    seen.add(loc.text)
    page=root / urlsplit(loc.text).path.strip("/") / "index.html"
    p=Page(); p.feed(page.read_text(encoding="utf-8"))
    assert p.canon==[loc.text], f"Incorrect canonical: {loc.text}"
    assert p.titles==1 and p.h1==1, f"Invalid heading or title: {loc.text}"
    assert p.description==1, f"Missing or duplicate description: {loc.text}"
    if urlsplit(loc.text).path in ("/electronics-deals/","/home-deals/","/deals-under-25/"):
        commercial_html=page.read_text(encoding="utf-8")
        assert 'BreadcrumbList' in commercial_html.split("</head>",1)[0], f"Missing SEO breadcrumb schema: {loc.text}"
        assert 'Helpful buying guides and comparisons' in commercial_html, f"Missing helpful related links: {loc.text}"
    for href in p.links:
        if href.startswith("#/"): continue
        target=urlsplit(urljoin(loc.text,href))
        if target.netloc!="www.newestpicks.com" or target.scheme!="https": continue
        if href.startswith("#"):
            assert unquote(target.fragment) in p.ids, f"Broken anchor {href} on {loc.text}"
            continue
        rel=unquote(target.path).strip("/")
        candidate=root/rel
        assert candidate.is_file() or (candidate/"index.html").is_file(), f"Broken internal link {href} on {loc.text}"
marker="const products="
seed,_=json.JSONDecoder().raw_decode(home_source[home_source.index(marker)+len(marker):])
assert all(d.get("enabled") is True and (d.get("imageAuthorized") is True or (d.get("linkOnly") is True and not d.get("img") and not d.get("promo"))) for d in seed), "Unapproved image or promotion published"
snapshot=json.loads((root/"catalogo.json").read_text(encoding="utf-8"))
assert all(d.get("imageAuthorized") is True and d.get("enabled") is True for d in snapshot["items"]), "Unapproved capture published"
assert len({d["asin"] for d in seed})==len(seed), "Duplicate embedded ASIN"
# Support a small initial catalog and a complete external JSON snapshot.
if snapshot.get("fullCatalog") is True:
    all_items=snapshot["items"]
    assert len(all_items)==snapshot["totalCount"]==len({d["asin"] for d in all_items}), "External catalog count mismatch"
    assert {d["asin"] for d in seed}.issubset({d["asin"] for d in all_items}), "Initial catalog not in snapshot"
    assert all(d.get("img") for d in all_items), "Missing product photo"
    home_bytes=len(home.encode("utf-8"))
    print(f"Homepage HTML: {home_bytes:,} bytes; {len(all_items)} products in JSON; {len(seed)} initial products")
    assert home_bytes<80000, "Homepage HTML exceeds 80 KB budget"
else:
    assert len(seed)==snapshot["totalCount"], "Embedded catalog count mismatch"
assert "Sitemap: https://www.newestpicks.com/sitemap.xml" in (root/"robots.txt").read_text()
for directory in ("blog/","comparisons/","reviews/"):
    directory_html=(root/directory/"index.html").read_text(encoding="utf-8")
    assert "How to use" in directory_html or "What research-based reviews cover" in directory_html, f"Directory content missing: {directory}"
    assert directory_html.count('href="https://www.newestpicks.com/')>=1, f"No crawlable related links in directory {directory}"
# High-intent research guides must have original content, a crawlable internal route and a truthful modified date.
for guide in ("usb-c-charger-watts-cable-guide","cordless-drill-12v-vs-18v-buying-guide","air-fryer-size-capacity-buying-guide","electric-toothbrush-head-compatibility-guide"):
    path="blog/"+guide+"/"
    url="https://www.newestpicks.com/"+path
    assert url in seen, f"New buyer guide omitted from sitemap: {path}"
    html=(root/path/"index.html").read_text(encoding="utf-8")
    assert 'dateModified' in html and '2026-12-14' in html, f"Missing honest update date on {path}"
    assert 'Sources and specifications' in html and html.count('id="topic-')>=7, f"Research guide lacks sources or original content: {path}"
    assert ('href="/'+path+'"') in home, f"Homepage lacks guide link: {path}"
    assert '<meta name="robots" content="index,follow">' in html, f"Guide is not indexable: {path}"
privacy=(root/"privacy"/"index.html").read_text(encoding="utf-8")
assert "Pinterest business publishing" in privacy and "not currently authorized to publish Pins" not in privacy, "Privacy policy has obsolete Pinterest publishing status"
# This deployment is a static, API-free shopping catalog.
source_dir=Path(__file__).resolve().parent
assert not (source_dir/"api").exists(), "Serverless API directory must be absent"
assert not (source_dir/"import_amazon_catalog.py").exists(), "Amazon API importer remains"
assert not (source_dir/".github"/"workflows"/"import-amazon-catalog.yml").exists(), "Scheduled API importer remains"
for file in ("market-selector.js", "br/market.js"):
    js=(root/file).read_text(encoding="utf-8")
    assert "/api/" not in js and "br-prices" not in js, f"API call remains: {file}"
br_markup=(root/"br"/"index.html").read_text(encoding="utf-8")
assert "data-refresh-id" not in br_markup and "Consultas ao vivo dependem" not in br_markup
assert '/conversion-ux.css' in br_markup, "Brazil storefront must use mobile conversion styling"
assert "destination_url:a.href" not in (root/"br"/"market.js").read_text(encoding="utf-8"), "Brazil still duplicates affiliate clicks"
assert (root/"market-region.json").is_file() and (root/"br"/"market-region.json").is_file()
print("API-free storefront: static region, historical pricing, no dead refresh buttons verified")

print(f"Validated {len(urls)} indexable URLs and public verification files")

# Ensure all generated public index pages use the current GTM container.
for file in root.rglob("index.html"):
    raw=file.read_text(encoding="utf-8")
    assert "GTM-5J2QMVVQ" in raw, f"Missing current GTM container: {file.relative_to(root)}"
    assert "GTM-PLTTF4WB" not in raw, f"Obsolete GTM container remains: {file.relative_to(root)}"
br_home=root/"br"/"index.html"
if br_home.is_file():
    br_html=br_home.read_text(encoding="utf-8")
    assert "googletagmanager.com/ns.html?id=GTM-5J2QMVVQ" in br_html, "Brazil storefront is missing GTM noscript fallback"

# Verify metadata for every generated content and admin page, excluding verification tokens.
import re
from html import unescape
metadata_count=0
for file in root.rglob("*.html"):
    if file.parent==root and re.fullmatch(r"google[^/]+\.html",file.name):
        continue
    raw=file.read_text(encoding="utf-8")
    head=raw.split("</head>",1)[0]
    title=re.findall(r"<title>(.*?)</title>",head,re.I|re.S)
    assert len(title)==1 and 0<len(unescape(title[0]).strip())<=60, f"Missing or long title: {file.relative_to(root)}"
    parsed=Page()
    parsed.feed(head)
    assert parsed.description==1, f"Missing or duplicate meta description: {file.relative_to(root)}"
    metadata_count+=1
print(f"Metadata validated: {metadata_count} HTML pages, titles up to 60 characters")

# Regression checks for commercial landing pages and client-side scripts.
from build_seo import SHOP_PAGES
# SEO hub pages describe their actual URL, never impersonate the root WebSite.
for directory in ("deals/", "blog/", "comparisons/", "reviews/"):
    raw=(root/directory/"index.html").read_text(encoding="utf-8")
    fragments=re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw.split("</head>",1)[0],flags=re.S)
    schemas=[json.loads(fragment) for fragment in fragments]
    matches=[schema for schema in schemas if schema.get("@type")=="CollectionPage"]
    assert len(matches)==1, f"Missing or ambiguous CollectionPage schema: {directory}"
    schema=matches[0]
    assert schema.get("url")=="https://www.newestpicks.com/"+directory, f"Wrong page URL in schema: {directory}"
    assert schema.get("isPartOf",{}).get("@id")=="https://www.newestpicks.com/#website", f"Broken WebSite relationship: {directory}"
    assert schema.get("name") and schema.get("description"), f"Incomplete collection metadata: {directory}"
import shutil, subprocess, tempfile
for path in SHOP_PAGES:
    assert "https://www.newestpicks.com/"+path in seen, f"Missing commercial URL: {path}"
    assert ('href="/'+path+'"') in home, f"Missing homepage category link: {path}"
    commercial=(root/path/"index.html").read_text(encoding="utf-8")
    if path=="amazon-deals/":
        assert "Browse current deals on Amazon" in commercial and 'https://www.amazon.com/deals?tag=newestpicks20-20' in commercial, "Missing honest live retailer alternative"
    if path=="amazon-coupons/":
        assert "Reported coupons" in commercial and "Some codes may no longer work" in commercial, "Coupon landing page must preserve reported offers and disclose uncertainty"
    else:
        assert "Price and promotion accuracy" in commercial, f"Missing price transparency on {path}"
        assert any(marker in commercial for marker in ("shop-product-grid","No recent Amazon price checks confirm products under","No recently collected products in this category","No active promotions recently confirmed")), f"Missing product grid or honest empty state: {path}"
        if path in ("electronics-deals/","kitchen-deals/","beauty-deals/","home-deals/","tools-deals/","amazon-deals/"):
            assert '<div class="shop-product-grid">' in commercial, f"Missing product cards: {path}"
            assert commercial.index('<div class="shop-product-grid">') < commercial.index('Price and promotion accuracy'), f"Products are buried below advice: {path}"
from model_pages import notes
selected_us=notes(False)
for br in (False,True):
    prefix='/br/produto/' if br else '/product/'
    hub='/br/modelos/' if br else '/models/'
    assert 'https://www.newestpicks.com'+hub in seen
    directory=(root/hub.strip('/')/'index.html').read_text()
    for asin in notes(br):
        path=prefix+asin.lower()+'/'
        assert 'href="'+path+'"' in directory and 'https://www.newestpicks.com'+path in seen
        page=(root/path.strip('/')/'index.html').read_text()
        assert ('data-check-price="' in page or (not br and asin in ("B0D4215HCX","B0FH6YL3XC","B0FMBTB5Y7"))) and 'src="/shopper.js"' in page, path
        assert ('https://www.amazon.com'+('.br' if br else '')+'/dp/'+asin) in page and ('newestpicks-20' if br else 'newestpicks20-20') in page, path
for page in (root/"product").glob("*/index.html"):
    html=page.read_text(encoding="utf-8")
    if page.parent.name.upper() in selected_us:
        assert 'class="np-notes"' in html and "https://www.newestpicks.com/product/"+page.parent.name+"/" in seen
    else:
        assert '<meta name="robots" content="noindex,follow">' in html, f"Thin product page must remain noindex: {page}"
    assert '<img class="photo"' in html and '<a rel="sponsored nofollow noopener" href="https://www.amazon.com/dp/' not in html, f"Product detail photo must not be an Amazon link: {page}"
assert 'priceFallback()' in home_source and 'See the latest price using the button below.' in home_source
assert 'src="/affiliate-analytics.js"' in home, "Shared affiliate analytics script missing"
assert "np_affiliate_outbound" in (Path(__file__).resolve().parent/"affiliate-analytics.js").read_text(encoding="utf-8"), "Central affiliate event missing"

# The storefront showcases four choices, while an indexable guide covers all ten.
config=json.loads((Path(__file__).resolve().parent/"featured-picks.json").read_text(encoding="utf-8"))
featured=config["items"]
assert len(featured)==10 and len({c["asin"] for c in featured})==10, "Featured picks must be unique"
assert home.count('<article class="np-spot-card">')==4, "Homepage must show four selected products"
assert 'href="/featured-picks/"' in home and 'Research-based suggestions, not confirmed current deals.' in home, "Featured link or offer disclaimer missing"
featured_url="https://www.newestpicks.com/featured-picks/"
assert featured_url in seen, "Ten-product guide missing from sitemap"
featured_html=(root/"featured-picks"/"index.html").read_text(encoding="utf-8")
assert '<meta name="robots" content="index,follow">' in featured_html
assert featured_html.count('<article class="curated-card">')==10, "Ten-product guide must display all selected product cards"
assert 'not ranked by verified sales, discounts, reviews or hands-on testing' in featured_html, "Selection honesty disclosure missing"
for i,choice in enumerate(featured):
    asin=choice["asin"]
    detail='/product/'+asin.lower()+'/'
    amazon='https://www.amazon.com/dp/'+asin+'?tag=newestpicks20-20'
    assert detail in featured_html and amazon in featured_html, f"Featured product links missing: {asin}"
    assert (root/detail.lstrip("/")/"index.html").is_file(), f"Broken onsite product detail: {asin}"
    if i<4:assert detail in home and amazon in home, f"Homepage spotlight link missing: {asin}"
assert 'curated_product_click' in (root/"affiliate-analytics.js").read_text(encoding="utf-8")
for event in ("coupon_reveal","coupon_copy_attempt","save_pick_toggle","catalog_filter","catalog_search"):
    assert event in home_source, f"Missing interaction event: {event}"
for d in snapshot["items"]:
    p=d.get("reportedPrice")
    if not p:continue
    assert type(p["amountCents"]) is int and p["amountCents"]>0 and p["currency"]=="USD"
    if "referenceCents" in p:
        assert type(p["referenceCents"]) is int and p["referenceCents"]>p["amountCents"]
node=shutil.which("node")
assert node, "Node.js required for the storefront syntax check"

# GA4 measurement bridge covers storefront, indexed SEO and Brazilian coupons.
bridge=root/"affiliate-analytics.js"
assert bridge.is_file(), "Missing GA4 affiliate click measurement script"
bridge_code=bridge.read_text(encoding="utf-8")
assert "G-T8EWC5BSV9" in bridge_code and "send_page_view:false" in bridge_code, "GA4 stream missing or duplicating page views"
for path in ("index.html","amazon-deals/index.html","blog/usb-c-charger-watts-cable-guide/index.html","br/index.html","br/cupons/index.html"):
    raw=(root/path).read_text(encoding="utf-8")
    assert '<script src="/affiliate-analytics.js" defer></script>' in raw.split("</head>",1)[0], f"Affiliate measurement missing: {path}"
subprocess.run([node,"--check",str(bridge)],check=True)
bridge_fixture=r"""
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const handlers={},scripts=[],window={dataLayer:[]};
const document={
  head:{appendChild:script=>scripts.push(script.src)},
  createElement:()=>({}),
  addEventListener:(type,fn)=>{handlers[type]=fn;}
};
const location={href:'https://www.newestpicks.com/',pathname:'/'};
vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),
  {window,document,location,URL,Date,encodeURIComponent});
assert.equal(scripts.length,1);
assert.match(scripts[0],/gtag\/js\?id=G-T8EWC5BSV9/);
const cfg=window.dataLayer.find(x=>x[0]==='config');
assert.equal(cfg[1],'G-T8EWC5BSV9');
assert.equal(cfg[2].send_page_view,false);
function click(href,dataset={}){
  handlers.click({target:{closest:()=>({href,dataset})}});
}
click('https://www.amazon.com/dp/B0FQFB8FMG?tag=newestpicks20-20');
click('https://www.amazon.com/dp/B0FQFB8FMG?tag=someoneelse-20');
click('https://www.amazon.com.br/dp/B0FQFB8FMG?tag=newestpicks-20');
click('https://produto.mercadolivre.com.br/MLB-1',{affiliate:'true',store:'ml'});
click('https://www.newestpicks.com/amazon-deals/');
const hits=window.dataLayer.filter(x=>x[0]==='event'&&x[1]==='affiliate_click');
assert.deepEqual(Array.from(window.dataLayer.filter(x=>x[0]==='event'&&x[1].startsWith('np_exit_')),x=>x[1]),['np_exit_amazon_us','np_exit_amazon_br','np_exit_ml_br']);
assert.equal(hits.length,3,'Must record only valid affiliate departures');
const diagnostics=window.dataLayer.filter(x=>x&&x.event==='np_affiliate_outbound');
assert.equal(diagnostics.length,3,'GTM diagnostics must cover exactly the valid affiliate departures');
assert.deepEqual(Array.from(diagnostics.map(x=>x.market)),['US','BR','BR']);
assert.deepEqual(Array.from(hits.map(x=>x[2].market)),['US','BR','BR']);
assert.equal(hits[0][2].product_asin,'B0FQFB8FMG');
assert.equal(hits[2][2].affiliate_network,'mercadolivre');
assert.equal(hits[0][2].send_to,'G-T8EWC5BSV9');
assert.equal(hits[0][2].click_placement,'other');
assert.equal(hits[0][2].product_id,'B0FQFB8FMG');
assert.equal(hits[0][2].campaign_channel,'unknown');
assert.equal(diagnostics[0].click_placement,'other');
assert.ok(!JSON.stringify(hits).includes('coupon_code'));
click('https://www.newestpicks.com/product/b0fqfb8fmg/',{curatedAsin:'B0FQFB8FMG',curatedAction:'details'});
click('https://www.amazon.com/dp/B0FQFB8FMG?tag=newestpicks20-20',{curatedAsin:'B0FQFB8FMG',curatedAction:'amazon'});
const curatedHits=window.dataLayer.filter(x=>x[0]==='event'&&x[1]==='curated_product_click');
assert.equal(curatedHits.length,2,'Both onsite and Amazon curated clicks must be tracked');
assert.deepEqual(Array.from(curatedHits.map(x=>x[2].click_target)),['details','amazon']);
assert.equal(window.dataLayer.filter(x=>x[0]==='event'&&x[1]==='affiliate_click').length,4);
assert.equal(window.dataLayer.filter(x=>x&&x.event==='np_affiliate_outbound').length,4);
console.log('GA4 outbound events: US, Amazon BR and Mercado Livre passed; no unrelated clicks or extra page views');
const revealEvent={type:"click",isTrusted:true,target:{closest:()=>null}};
const example="https://www.amazon.com.br/coupons?tag=newestpicks-20";
const exitCount=()=>window.dataLayer.filter(x=>x[1]==='affiliate_click').length;
window.open=()=>null;
window.npOpenCoupon({...revealEvent},example);
let opened=[];
window.open=()=>({location:{replace:href=>opened.push(href)}});
window.npOpenCoupon({...revealEvent,isTrusted:false},example);
window.npOpenCoupon({...revealEvent},"https://amazon.com.invalid/?tag=newestpicks20-20");
handlers.click({...revealEvent,target:{closest:sel=>sel.startsWith('button')?{dataset:{brOpen:example}}:null}});
assert.equal(exitCount(),4);
assert.equal(opened.length,0);
window.npOpenCoupon(revealEvent,example);
window.npOpenCoupon(revealEvent,example);
assert.equal(opened.length,1);
assert.equal(exitCount(),5);
assert.equal(window.dataLayer.filter(x=>x[1]==='affiliate_click').at(-1)[2].click_placement,'br_coupon');
function campaignTest(href,ref,expectedUS,expectedBR,stored='',expectedChannel,container='',expectedPlacement){
  const handlers={}, window={dataLayer:[],sessionStorage:{getItem:()=>stored,setItem:(k,v)=>{stored=v;},removeItem:()=>{stored='';}}};
  const document={referrer:ref,head:{appendChild:()=>{}},createElement:()=>({}),addEventListener:(type,fn)=>{handlers[type]=fn;}};
  vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),{window,document,location:{href,pathname:new URL(href).pathname},URL,Date,encodeURIComponent});
  const click=(href,dataset={})=>{const a={href,dataset,closest:selector=>selector===container?{}:null};handlers.click({target:{closest:()=>a}});return new URL(a.href);};
  assert.equal(click('https://www.amazon.com/dp/B0FQFB8FMG?tag=newestpicks20-20&th=1').searchParams.get('tag'),expectedUS);
  assert.equal(click('https://www.amazon.com.br/dp/B0FQFB8FMG?tag=newestpicks-20').searchParams.get('tag'),expectedBR);
  assert.equal(click('https://www.amazon.com/dp/B0FQFB8FMG?tag=other-20').searchParams.get('tag'),'other-20');
  assert.equal(click('https://amazon.com.evil.example/dp/B0FQFB8FMG?tag=newestpicks20-20').searchParams.get('tag'),'newestpicks20-20');
  assert.equal(click('https://www.amazon.com/dp/B0FQFB8FMG?tag=newestpicks20-20&th=1').searchParams.get('th'),'1');
  const hits=window.dataLayer.filter(x=>x[0]==='event'&&x[1]==='affiliate_click');
  assert.equal(hits.length,3);
  assert.equal(hits[0][2].affiliate_tracking_id,expectedUS);
  assert.equal(hits[1][2].affiliate_tracking_id,expectedBR);
  if(expectedChannel!==undefined){
    assert.equal(hits[0][2].campaign_channel,expectedChannel);
    assert.equal(hits[1][2].campaign_channel,expectedChannel);
  }
  if(expectedPlacement!==undefined)assert.equal(hits[0][2].click_placement,expectedPlacement);
  const opened=[];
  window.open=()=>({location:{replace:href=>opened.push(new URL(href).searchParams.get('tag'))}});
  window.npOpenCoupon({...revealEvent},'https://www.amazon.com/dp/B0FQFB8FMG?tag=newestpicks20-20');
  window.npOpenCoupon({...revealEvent},example);
  assert.deepEqual(opened,[expectedUS,expectedBR]);
  assert.deepEqual(window.dataLayer.filter(x=>x[1]==='affiliate_click').slice(3).map(x=>x[2].click_placement),['us_coupon','br_coupon']);
}
for(const [source,us,br] of [['google','newestpicks20-20','newestpicks-20'],['facebook','newestpicks20-20','newestpicks-20'],['instagram','newestpicks20-20','newestpicks-20'],['youtube','newestpicks20-20','newestpicks-20'],['pinterest','newestpicks20-20','newestpicks-20'],['threads','newestpicks20-20','newestpicks-20']]){
  campaignTest('https://www.newestpicks.com/?utm_source='+source,'',us,br);
}
campaignTest('https://www.newestpicks.com/','https://www.google.com.br/','newestpicks20-20','newestpicks-20');
campaignTest('https://www.newestpicks.com/','https://l.instagram.com/','newestpicks20-20','newestpicks-20');
campaignTest('https://www.newestpicks.com/product/test/','https://www.newestpicks.com/','newestpicks20-20','newestpicks-20','pinterest');
campaignTest('https://www.newestpicks.com/?utm_source=unknown','','newestpicks20-20','newestpicks-20','pinterest');
campaignTest('https://www.newestpicks.com/','','newestpicks20-20','newestpicks-20');
campaignTest('https://www.newestpicks.com/','','newestpicks20-20','newestpicks-20','',undefined,'.nc-dialog','product_comparison');
for(const channel of ['whatsapp','telegram','rss','copy_link']){
  campaignTest('https://www.newestpicks.com/price-checks/?utm_source='+channel+'&utm_medium=social_share','#','newestpicks20-20','newestpicks-20','',channel);
  campaignTest('https://www.newestpicks.com/product/test/','https://www.newestpicks.com/price-checks/','newestpicks20-20','newestpicks-20',channel,channel);
}
campaignTest('https://www.newestpicks.com/','https://wa.me/','newestpicks20-20','newestpicks-20','','whatsapp');
campaignTest('https://www.newestpicks.com/','https://t.me/','newestpicks20-20','newestpicks-20','','telegram');
campaignTest('https://www.newestpicks.com/?utm_source=not-approved','','newestpicks20-20','newestpicks-20','rss','unknown');
campaignTest('https://www.newestpicks.com/price-checks/?utm_source=whatsapp','','newestpicks20-20','newestpicks-20','','whatsapp','#np-deal-board','daily_finds');
campaignTest('https://www.newestpicks.com/br/cupons/','','newestpicks20-20','newestpicks-20','','unknown','.purchase-path','coupon_hub');
console.log('Campaign tracking: two configured IDs, referrers, share channels, tab navigation, fallback and foreign tags passed');

"""
with tempfile.TemporaryDirectory() as tmp:
    fixture=Path(tmp)/"affiliate-bridge-test.js"
    fixture.write_text(bridge_fixture,encoding="utf-8")
    subprocess.run([node,str(fixture),str(bridge)],check=True)

subprocess.run([node,"--check",str(root/"coupons.js")],check=True)
coupon_js=(root/"coupons.js").read_text(encoding="utf-8")
for feature in ("function showCoupons","Reported coupons","Reveal code","Redeem on Amazon","Activate on Amazon","couponEndDate","Show more coupons"):
    assert feature in coupon_js, f"Missing coupon page feature: {feature}"
coupon_page=(root/"amazon-coupons"/"index.html").read_text(encoding="utf-8")
coupon_guide=(root/"blog/how-to-use-amazon-coupons/index.html").read_text(encoding="utf-8")
coupon_nav=coupon_guide.split('aria-label="Next shopping steps"',1)[1].split('</nav>',1)[0]
assert 'href="/amazon-coupons/"' in coupon_nav and 'href="/featured-picks/"' not in coupon_nav
for route,marker,tag,calc in [
    ("amazon-coupons/", 'aria-label="Coupon shopping options"', 'https://www.amazon.com/deals?tag=newestpicks20-20', '/amazon-deal-calculator/'),
    ("br/cupons/", 'aria-label="Opções de cupons"', 'https://www.amazon.com.br/coupons?tag=newestpicks-20', '/br/comparar-precos/')]:
    html=(root/route/"index.html").read_text(encoding="utf-8")
    nav=html.split(marker,1)[1].split('</nav>',1)[0]
    assert 'href="'+tag+'"' in nav and 'rel="sponsored nofollow noopener"' in nav
    assert 'href="'+calc+'"' in nav
for feature in ("Reported coupons","data-deadlines","Some codes may no longer work"):
    assert feature in coupon_page, f"Missing SEO coupon page feature: {feature}"
assert "Expired coupons" not in coupon_page and 'class="coupon-expired"' not in coupon_page, "SEO coupons must have no expired labels"
assert "Expired coupons" not in coupon_js and '<span class="coupon-expired">' not in coupon_js, "Storefront coupons must have no expired labels"
def reported_coupon(d):
    promo=d.get("promo") or {}
    return bool(promo.get("code")) or str(d.get("couponType") or promo.get("couponType") or "").lower() in ("clip","activate","clip_coupon")
expected_coupons=[d for d in snapshot["items"] if reported_coupon(d)]
# Deadlines are aligned with both the text index and the lazily loaded pages.
from datetime import datetime as CouponClock
coupon_deadlines=[int(n) for n in re.search(r'data-deadlines="([0-9,]*)"',coupon_page)[1].split(",") if n]
coupon_feed=json.loads((root/"coupon-pages"/"index.json").read_text(encoding="utf-8"))
assert len(coupon_deadlines)==len(expected_coupons)==len(coupon_feed)
cutoff=CouponClock.fromisoformat(snapshot["generatedAt"].replace("Z","+00:00")).timestamp()
past_flags=[bool(n and n<=cutoff) for n in coupon_deadlines]
assert past_flags==sorted(past_flags), "Past codes must follow the default coupon selection"
assert coupon_page.count('<article class="coupon-card">')==min(48,past_flags.count(False))
if past_flags.count(False):
    assert "data-coupon-code" in coupon_page or "Activate on Amazon" in coupon_page
for offset in range(0,len(coupon_feed),48):
    batch=json.loads((root/"coupon-pages"/f"{offset//48}.json").read_text(encoding="utf-8"))
    assert len(batch)==min(48,len(coupon_feed)-offset)
    for i,card in enumerate(batch,offset):
        asin=re.search(r"/dp/([A-Z0-9]{10})",card)[1]
        assert asin in coupon_feed[i].split() and "tag=newestpicks20-20" in card
        assert ('Reveal code' in card and 'Redeem on Amazon' in card) or 'Activate on Amazon' in card
        if i<48:
            assert (asin in coupon_page.split('class="coupon-list">',1)[1].split("</section>",1)[0])!=past_flags[i]
print(f"US coupon archive: {past_flags.count(False)} reports, {sum(past_flags)} past dates, every card and tag verified")
class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(); self.capture=False; self.parts=[]; self.scripts=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="script" and not a.get("src") and a.get("type","") in ("","text/javascript","application/javascript"):
            self.capture=True;self.parts=[]
    def handle_data(self,data):
        if self.capture:self.parts.append(data)
    def handle_endtag(self,tag):
        if tag=="script" and self.capture:
            self.scripts.append("".join(self.parts));self.capture=False
p=Scripts();p.feed(home)
if home_bundle:p.scripts.append(home_bundle)
with tempfile.TemporaryDirectory() as tmp:
    for i,source in enumerate(p.scripts):
        js=Path(tmp)/f"storefront-{i}.js"
        js.write_text(source,encoding="utf-8")
        subprocess.run([node,"--check",str(js)],check=True)
print(f"Validated {len(SHOP_PAGES)} commercial routes, price fields, analytics events and {len(p.scripts)} JavaScript blocks")

# Exercise the real generated filter function, not a duplicate implementation.
main_script=next(s for s in p.scripts if "function filterCatalog(" in s)
start=main_script.index("const filterPrice=")
end=main_script.index("const opts=",start)
active_start=main_script.index("const active=")
active_end=main_script.index("\n",active_start)
fixture=r"""
const assert=require('node:assert/strict');
const now=Date.parse('2026-12-09T12:00:00Z');
const iso=ms=>new Date(ms).toISOString();
function item(asin,cat,title,amount,ref,percent,code='',expired=false){
 return {asin,cat,t:title,promo:percent?{percent,code,observedAt:iso(now-3600000),hideAfter:iso(now+3600000)}:null,reportedPrice:amount===null?null:{amountCents:amount,referenceCents:ref,code,hideAfter:iso(now+(expired?-1000:3600000))}};
}
const rows=[item('A','kitchen','Kitchen blender',2000,5000,60,'SAVE'),item('B','kitchen','Kitchen knife',1000,2000,50),item('C','electronics','Headphones',3000,8000,62,'CODE'),item('D','kitchen','Kitchen spoon',null,null,70,'X'),item('E','kitchen','Kitchen scale',500,1500,65,'X',true),item('F','kitchen','Kitchen bowl',3500,10000,65,'Y')];
const f=(args)=>filterCatalog(rows,{offer:'all',sort:'new',...args},now).map(d=>d.asin);
assert.deepEqual(f({cat:'kitchen',offer:'coupons',budget:25,min:50}),['A']);
assert.deepEqual(f({cat:'kitchen',budget:25,sort:'price-low'}),['B','A']);
assert.deepEqual(f({cat:'kitchen',priced:true,sort:'price-high'}),['F','A','B']);
assert.deepEqual(f({sort:'savings'}).slice(0,4),['F','C','A','B']);
assert.deepEqual(f({q:'kitchen blender'}),['A']);
assert.equal(f({offer:'coupons'}).length,5);
assert.equal(f({offer:'all'}).length,6);
assert.equal(filterPrice(rows[4],now),null);
console.log('Catalog filter behavior: combined category/coupon/budget/discount, price order, savings, search and expiration passed');
"""
with tempfile.TemporaryDirectory() as tmp:
    test=Path(tmp)/"filter-check.js"
    test.write_text(main_script[active_start:active_end]+"\n"+main_script[start:end]+"\n"+fixture,encoding="utf-8")
    subprocess.run([node,str(test)],check=True)
assert '<nav class="wrap shopnav" aria-label="Shopping categories"><strong>Shop by category</strong>' not in home
assert '<details class="shopping-guides">' in home

from urllib.parse import parse_qs
social=json.loads((root/"social-campaigns.json").read_text(encoding="utf-8"))
assert social.get("version")==1 and len(social.get("products",[]))==50, "Missing authorized social campaigns"
assert sum(p["market"]=="US" for p in social["products"])==25
assert sum(p["market"]=="BR" for p in social["products"])==25
for item in social["products"]:
    assert item.get("image") and item.get("currentPriceVerified") is False
    assert set(item["links"])=={"facebook","instagram","threads","pinterest","youtube"}
    for channel,url in item["links"].items():
        u=urlsplit(url); q=parse_qs(u.query)
        assert u.scheme=="https" and u.hostname=="www.newestpicks.com"
        assert q.get("utm_source")==[channel] and q.get("utm_medium")==["social"]
        if item["market"]=="BR":
            if item["productId"] in notes(True):
                assert u.path=="/br/produto/"+item["productId"].lower()+"/" and not u.fragment
            else:
                assert u.path=="/br/" and u.fragment=="/produto/"+item["productId"]
        else:
            assert (root/u.path.lstrip("/")/"index.html").is_file()
print("Social links verified: 25 US + 25 BR products, five channels per product")

# Search and social previews must not claim prices or use nonexistent images.
preview=(root/"product"/"b0764hs4sl"/"index.html").read_text(encoding="utf-8")
assert '<meta property="og:image" content="https://' in preview, "Product social preview needs a real product image"
assert '<meta name="twitter:card" content="summary_large_image">' in preview
for route in ("electronics-deals/","shopping/usb-c-chargers/","reviews/keurig-k-express-review/"):
    page=(root/route/"index.html").read_text(encoding="utf-8")
    assert '<meta property="og:image" content="https://' in page, f"Missing sharing thumbnail: {route}"
# A genuinely useful, indexable calculator with no remote price requests or invented reviews.
calc_path=root/"amazon-deal-calculator"/"index.html"
assert calc_path.is_file() and "https://www.newestpicks.com/amazon-deal-calculator/" in seen, "Deal calculator missing from sitemap"
calc_html=calc_path.read_text(encoding="utf-8")
for required in ("Discount and final-price estimator","Compare price per unit","calc-list","calc-unit","/seo-tools/calculator.js","/seo-tools/calculator.css"):
    assert required in calc_html, f"Deal calculator page missing {required}"
assert 'href="/amazon-deal-calculator/"' in home, "Home does not link to calculator"
calc_script=root/"seo-tools"/"calculator.js"
assert calc_script.is_file()
calc_js=calc_script.read_text(encoding="utf-8")
assert "calculator_use" in calc_js and "window.dataLayer" in calc_js, "Calculator telemetry missing"
assert "fetch(" not in calc_js and "XMLHttpRequest" not in calc_js, "Calculator must work without remote requests"
subprocess.run([node,"--check",str(calc_script)],check=True)
# Exercise both calculations using the exact generated JavaScript in a small mocked DOM.
calc_fixture=r"""
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const events={};
const values={
 'calc-mode':'flat','calc-model':'','calc-currency':'USD','calc-list':'80','calc-price':'60','calc-coupon':'5',
 'calc-shipping':'0','calc-a-price':'12','calc-a-size':'24','calc-b-price':'16',
 'calc-b-size':'40','calc-unit':'item'
};
const nodes={};
for(const [id,value] of Object.entries(values))nodes[id]={value,addEventListener:(name,cb)=>events[id+':'+name]=cb};
for(const id of ['discount-result','unit-result'])nodes[id]={textContent:''};
nodes['discount-form']={addEventListener:(name,cb)=>events['discount:'+name]=cb};
nodes['unit-form']={addEventListener:(name,cb)=>events['unit:'+name]=cb};
const window={dataLayer:[]};
vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),{
 document:{getElementById:id=>nodes[id]},window,
 Intl,Number,Math,isNaN,location:{pathname:'/amazon-deal-calculator/'}
});
events['discount:submit']({preventDefault(){}});
assert.match(nodes['discount-result'].textContent,/31\.3% lower/);
events['unit:submit']({preventDefault(){}});
assert.match(nodes['unit-result'].textContent,/B has the lower listed unit price/);
assert.equal(window.dataLayer.length,2);
nodes['calc-coupon'].value='100';
events['discount:submit']({preventDefault(){}});
assert.match(nodes['discount-result'].textContent,/coupon amount cannot be larger/);
assert.equal(window.dataLayer.length,2);
nodes['calc-mode'].value='percent';
nodes['calc-coupon'].value='15';nodes['calc-price'].value='49.95';nodes['calc-shipping'].value='2.50';
events['discount:submit']({preventDefault(){}});
assert.ok(nodes['discount-result'].textContent.includes('$44.96'));
nodes['calc-coupon'].value='101';
events['discount:submit']({preventDefault(){}});
assert.match(nodes['discount-result'].textContent,/between 0 and 100/);
assert.equal(window.dataLayer.length,3);
nodes['calc-list'].value='';nodes['calc-price'].value='50';nodes['calc-shipping'].value='5';nodes['calc-coupon'].value='20';
events['discount:submit']({preventDefault(){}});
assert.match(nodes['discount-result'].textContent,/[$]45[.]00/);
assert.equal(window.dataLayer.length,4);
console.log('Calculator estimates, unit comparison, invalid coupon and privacy-safe analytics passed');
"""
with tempfile.TemporaryDirectory() as tmp:
    fixture=Path(tmp)/"calculator-check.js"
    fixture.write_text(calc_fixture,encoding="utf-8")
    subprocess.run([node,str(fixture),str(calc_script)],check=True)
public_keys=[p for p in root.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt",p.name) and p.read_text(encoding="utf-8").strip()==p.stem]
# Previously published verification keys remain valid and should not be deleted.
assert len(public_keys)>=1, "IndexNow verification key file missing from the build output"
print("SEO shopping calculator and IndexNow public key validated")


# Do not publish canonical or sitemap targets that redirect to another host.
for loc in urls:
    raw=(root/urlsplit(loc.text).path.strip('/')/'index.html').read_text(encoding='utf-8')
    assert 'https://newestpicks.com/' not in raw.split('</head>',1)[0], f'Redirecting URL in metadata: {loc.text}'

# Verify actual production surfaces, independently of the archival catalog.
from picks import US,BR
assert 'class="np-record"' in home and 'Past price' in home
lite=json.loads((root/'catalog-lite.json').read_text())['items']
assert len(lite)==len(snapshot['items'])
by_asin={d['asin']:d for d in snapshot['items']}
for d in lite:
    for key in ('historicalPrice','historicalPromo','historicalDiscount'):
        assert d.get(key)==by_asin[d['asin']].get(key), (key,d['asin'])
    if d.get('historicalPrice'):
        amount=d['historicalPrice']['amountCents']
        page=(root/'product'/d['asin'].lower()/'index.html').read_text()
        if not d.get('reportedPrice'):
            assert '<strong>$'+format(amount/100,',.2f')+'</strong>' in page, d['asin']
br_lite=json.loads((root/'br/catalog-lite.json').read_text())
for store in ('amazon','ml'):
    assert any(d.get('discount') and d.get('price') for d in br_lite if d['store']==store)
for d in br_lite:
    if d.get('price') and d.get('priceBasis')!='amazon_api':
        assert 'Preço registrado' in d['priceHtml'] and 'R$' in d['priceHtml']
        if d.get('discount'):
            assert d.get('reference')>d['price'] and '−'+str(d['discount'])+'%' in d['priceHtml']
assert {d['asin'] for d in lite if d.get('choice')}==set(US)
assert {d['id'] for d in br_lite if d.get('choice')}==set(BR)
for a in json.loads((source_dir/'editorial.json').read_text()):
    if not a.get('products'):continue
    html=(root/a['section']/a['slug']/'index.html').read_text()
    ids=re.findall(r'https://www.amazon.com/dp/([A-Z0-9]{10})',html.split('id="product-picks"',1)[1].split('</section>',1)[0])
    assert ids==[asin for _,asin in a['products']],(a['slug'],ids)
for prefix in ('choose','br/escolhas'):
    assert len(list((root/prefix).glob('*/index.html')))==15
for product in social["products"]:
    page=(root/urlsplit(product['guideUrl']).path.strip('/')/'index.html').read_text()
    assert product['productId'] in page
    assert set(product['guideLinks'])==set(product['links'])
print("Verified exact models, decision guide links, dated prices on both markets and both shortlists")

assert 'SSD' in next(r['t'] for r in lite if r['asin']=='B0DHLFWBQ1')
assert all(r.get('keywords') for r in lite if r.get('choice'))

for lang,count in [('',8),('br/',7)]:
    page=(root/lang/'videos'/'index.html').read_text()
    assert page.count('class="np-topic-buy"')==count
    assert page.count('class="np-record"')>=count-1
    assert 'href="/'+lang+'videos/"' in (root/lang/'index.html').read_text()
    assert 'https://www.newestpicks.com/'+lang+'videos/' in seen
    assert 'src="/shopper.js"' in page
for path in ('air-fryer-4-ou-6-litros','duas-air-fryers-220v','air-fryer-dois-cestos-ou-visor'):
    page=(root/'br/escolhas'/path/'index.html').read_text()
    for volts,count in [('110',2),('220',3)]:
        group=page.split('<template data-volt-list="'+volts+'">')[1].split('</template>')[0]
        assert group.count('data-product-id=')==count and group.count('tag=newestpicks-20')==count
        assert ('220 V' if volts=='110' else '110 V') not in group
assert 'B0CPT8W3RV' not in (root/'product/b07qcqnkg7/index.html').read_text()
assert 'data-cents=' in calc_html and 'calc-mode' in calc_html
subprocess.run([node,'--check',str(root/'shopper.js')],check=True)
print("Video shopping topics, matched products, voltage options and calculator inputs verified")

for route, phrase in [('amazon-deal-calculator/', 'below $4.50'), ('blog/how-to-use-amazon-coupons/', '$22 eligible'), ('comparisons/airpods-pro-3-vs-beats-solo-4/', 'Seatback screen'), ('comparisons/owala-freesip-vs-hydrojug-traveler/', '24 + 24 + 16')]:
    for ext in ('html','md'):
        assert phrase in (root/route/('index.'+ext)).read_text(encoding='utf-8'), (route,ext)
    assert sitemap_dates['https://www.newestpicks.com/'+route]==('2026-12-29' if route.startswith("comparisons/") or route=='amazon-deal-calculator/' else '2026-12-20')

from decision_tools import DATE as CHECKOUT_DATE, UPDATED
for route in UPDATED:
    html=(root/route/'index.html').read_text()
    assert html.count('id="checkout-example"')==1 and 'src="/checkout.js"' in html
    assert sitemap_dates['https://www.newestpicks.com/'+route]==CHECKOUT_DATE
for market in ('','br/'):
    landing=(root/market/'index.html').read_text()
    assert 'id="nc-shop"' in landing and '/compare.js' in landing
    assert len(list((root/market/'compare-data').glob('*.json')))==96
    assert 'src="/compare.js"' in (root/market/('escolhas' if market else 'choose')/'index.html').read_text()
print('Verified both storefront filters, comparison assets and four checkout scenarios')
coffee_route='blog/single-serve-coffee-maker-cost-guide/'
assert sitemap_dates['https://www.newestpicks.com/'+coffee_route]==CHECKOUT_DATE
assert '$67.50' in (root/coffee_route/'index.html').read_text()
assert 'id="np-stops"' in (root/'comparisons/owala-freesip-vs-hydrojug-traveler/index.html').read_text()
# Ensure home recommendations are available to crawlers before JS loads.
from shop_front import US_PICKS, BR_PICKS
for market, picks in [('', US_PICKS), ('br/', BR_PICKS)]:
    html=(root/market/'index.html').read_text(encoding='utf-8')
    assert html.index('<h1>') < html.index('id="featured-strip"') < html.index('class="np-spot-card"')
    assert len(re.findall('<a ',html.split('class="wrap np-scroll">')[1].split('</div>')[0]))==4
    ids=re.findall(r'data-save="([A-Za-z0-9_-]+)"',html)
    assert ids and len(ids)==len(set(ids)) and not set(ids).intersection(picks)
    for key in picks:
        detail=('/br/produto/' if market else '/product/')+key.lower()+'/'
        assert 'href="'+detail+'"' in html and 'https://www.newestpicks.com'+detail in seen
        assert html.count('data-product-id="'+key+'" data-affiliate="true"')==1
print('Both storefronts: leading heading, four navigation links, unique recommendations and exact model links verified')

# Editorial deal boards: every filter value matches the dated watch snapshot.
for market, route in (("", "price-checks/"), ("br/", "precos-registrados/")):
    page=root/market/route/"index.html"
    watch=json.loads((root/market/"watch.json").read_text(encoding="utf-8"))["items"]
    html=page.read_text(encoding="utf-8")
    cards=re.findall(r'<article id="pick-([^"]+)" data-deal-amount="(\d+)" data-deal-recent="([01])" data-deal-demand="\d+">',html)
    assert cards and len({key for key,_,_ in cards})==len(cards)
    assert all(int(amount)==watch[key][1] for key,amount,_ in cards)
    assert '<script src="/deal-board.js" defer></script>' in html
    homepage=(root/market/"index.html").read_text(encoding="utf-8")
    teaser=re.findall(r'href="/'+re.escape(market+route)+r'#pick-([^"]+)"',homepage)
    eligible={key for key,_,recent in cards if recent=="1"}
    assert not teaser, 'Duplicate price teaser products must not repeat on homepage'
    assert 'href="/'+market+route+'"' in homepage
    assert all(f'id="pick-{key}"' in html for key in teaser)
    feed_path=root/market/("achadinhos.xml" if market else "daily-finds.xml")
    feed=ET.parse(feed_path)
    entries=feed.findall("./channel/item")
    assert len(entries)==len(eligible)
    from urllib.parse import urlsplit, parse_qs
    for item in entries:
        destination=urlsplit(item.findtext("link"))
        assert destination.hostname=='www.newestpicks.com' and destination.path=='/'+market+route
        assert destination.fragment.removeprefix('pick-') in eligible
        assert parse_qs(destination.query).get('utm_source')==['rss']
    assert html.count('https://wa.me/?')==len(cards) and html.count('https://t.me/share/url?')==len(cards)
    from html import unescape
    for raw_share in re.findall(r'href="(https://(?:wa\.me/\?|t\.me/share/url\?)[^"]+)"',html):
        shared=urlsplit(unescape(raw_share))
        values=parse_qs(shared.query)
        if shared.hostname=='wa.me':
            destination=urlsplit(values['text'][0].rsplit(' ',1)[-1])
            expected_source='whatsapp'
        else:
            destination=urlsplit(values['url'][0])
            expected_source='telegram'
        assert destination.hostname=='www.newestpicks.com' and destination.path=='/'+market+route
        assert destination.fragment.removeprefix('pick-') in {key for key,_,_ in cards}
        assert parse_qs(destination.query).get('utm_source')==[expected_source]
subprocess.run([node,str(Path(__file__).resolve().parent/"tests"/"deal-board.cjs")],check=True)
print("Deal boards: prices, unique picks, recent home links, RSS, sharing and filter behavior verified")

# Validate all new discovery routes against the original catalog records.
from commercial_finds import select as select_finds, amount as find_amount, family_key, diverse_budget
from datetime import datetime, timezone
assert family_key('Webcam Logitech Brio 500 - Branco',True)==family_key('Webcam Full HD Logitech Brio 500 - Grafite',True)
assert family_key('Robô Aspirador Kabum! Smart K800 Pro Branco',True)==family_key('Robô Aspirador KABUM! smart K800 Pro Mapeamento Laser Preto',True)
assert family_key('Samsung Galaxy S26 FE 128GB Grafite',True)==family_key('Samsung Galaxy S26 FE 128GB Verde Pistache',True)
assert family_key('Bosch GWS 700 127V',True)!=family_key('Bosch GWS 700 220V',True)
assert family_key('Samsung Galaxy S26 FE 128GB',True)!=family_key('Samsung Galaxy S26 FE 256GB',True)
for br in (False, True):
    scope='br/achadinhos/' if br else 'finds/'
    catalog=json.loads((root/('br/catalogo.json' if br else 'catalogo.json')).read_text(encoding='utf-8'))
    now=datetime.now(timezone.utc).date()
    records=select_finds(catalog if br else catalog['items'],br,now)
    eligible={r['id' if br else 'asin']:(d,r) for d,r in records}
    observed=[]
    pages=[root/scope/'index.html']+sorted((root/scope/('pagina' if br else 'page')).glob('*/index.html'))
    for page in pages:
        doc=page.read_text(encoding='utf-8')
        path=page.parent.relative_to(root).as_posix()+'/'
        assert 'https://www.newestpicks.com/'+path in seen
        assert '<link rel="canonical" href="https://www.newestpicks.com/'+path+'">' in doc
        found=re.findall(r'data-find-id="([^"]+)" data-record-date="([^"]+)"',doc)
        assert 0<len(found)<=36
        for key,stamp in found:
            d,r=eligible[key]
            assert d.isoformat()==stamp
            assert unescape(r['url']) in unescape(doc)
            observed.append(key)
    assert len(observed)==len(set(observed))
    assert len({family_key(eligible[k][1]['t'],br) for k in observed})==len(observed)
    assert observed==[r['id' if br else 'asin'] for _,r in records[:108]]
    if br:
        for cap in (50,100,200):
            page=root/scope/f'ate-{cap}'/'index.html'
            doc=page.read_text(encoding='utf-8')
            keys=re.findall(r'data-find-id="([^"]+)"',doc)
            assert keys and len(keys)==len(set(keys))
            assert len({family_key(eligible[k][1]["t"],True) for k in keys})==len(keys)
            assert keys==[r["id"] for _,r in diverse_budget(records,cap)]
            assert all(eligible[k][1]['store']=='ml' and find_amount(eligible[k][1],True)<=cap*100 for k in keys)
    print(('BR' if br else 'US')+' commercial finds: chronological order, unique IDs, valid source dates and pagination verified')

# Search-intent improvements: verify exact affiliate destinations, original
# entered-price calculations, current metadata and crawlable entry links.
from search_intent import DOG,DOG_KEYS,DATE as INTENT_DATE
assert 'https://www.newestpicks.com/'+DOG in seen
assert sitemap_dates['https://www.newestpicks.com/'+DOG]==INTENT_DATE
dog=(root/DOG/'index.html').read_text(encoding='utf-8')
keys=re.findall(r'data-dog-asin="([^"]+)"',dog)
assert len(keys)>=3 and len(keys)==len(set(keys))
assert set(keys)<=set(row[0] for row in DOG_KEYS)
assert 'no confirmed live discount' in dog
for key in keys:
    assert 'https://www.amazon.com/dp/'+key+'?tag=newestpicks20-20' in dog
assert 'data-np-intent="weight"' in dog
assert '<img ' not in dog, 'Comparison table must not republish unverified merchant imagery'
for route in ('shopping/pet-accessories/','deals/','finds/','amazon-coupons/'):
    assert ('href="/'+DOG+'"') in (root/route/'index.html').read_text(encoding='utf-8')
for route,kind in [('blog/single-serve-coffee-maker-cost-guide/','coffee'),('br/comparar-precos/','installment')]:
    doc=(root/route/'index.html').read_text(encoding='utf-8')
    assert f'data-np-intent="{kind}"' in doc and '/search-intent.js' in doc
    assert sitemap_dates['https://www.newestpicks.com/'+route]==(CHECKOUT_DATE if route in UPDATED else INTENT_DATE)
assert 'dog_food_comparison' in (root/'affiliate-analytics.js').read_text(encoding='utf-8')
calc_test=r"""
const assert=require('node:assert/strict'),{calculate}=require(process.argv[1]);
let w=calculate('weight',[12,5,26,13]);
assert.equal(w.a,2.4);assert.equal(w.b,2);assert.equal(w.winner,'B');assert.equal(w.threshold,31.2);
let c=calculate('coffee',[250,7,12,24,20]);assert.equal(c.consumables,182.5);assert.equal(c.remaining,47.5);
assert.equal(calculate('coffee',[100,7,12,24,20]).over,102.5);
let i=calculate('installment',[180,15,6,35,0]);assert.equal(i.a,195);assert.equal(i.b,210);assert.equal(i.difference,15);
assert.throws(()=>calculate('weight',[10,0,20,5]));assert.throws(()=>calculate('coffee',[100,4,10,0,0]));
assert.throws(()=>calculate('installment',[100,0,2.5,50,0]));assert.throws(()=>calculate('weight',[-1,5,20,10]));
console.log('Search intent: unit price, coffee budget and installment math verified');
"""
subprocess.run([node,'-e',calc_test,str((root/'search-intent.js').resolve())],check=True)

# Cross-page retention uses the existing saved products, exact canonical links,
# and known watch records; no merchant click is generated by a share/save action.
from retention import saved_route, share_url
for br in (False,True):
    folder=root/('br' if br else '')
    collection=folder/('achadinhos' if br else 'finds')
    watches=json.loads((folder/'watch.json').read_text())['items']
    raw=json.loads((folder/'catalogo.json').read_text())
    records={r['id' if br else 'asin']:r for r in (raw if br else raw['items'])}
    all_cards=0
    for p in collection.rglob('index.html'):
        doc=p.read_text()
        assert 'href="'+unescape(saved_route(br)).replace('&','&amp;')+'"' in doc
        assert '/find-actions.js' in doc
        for card in re.findall(r'<article class="find-card".*?</article>',doc,re.S):
            key=re.search(r'data-find-id="([^"]+)"',card)[1]
            assert card.count('data-np-find-product="'+key+'"')==1
            assert ('track='+key in card)==(key in watches)
            route=unescape(re.search(r'class="find-photo" href="([^"]+)"',card)[1])
            copied=unescape(re.search(r'data-np-find-copy="([^"]+)"',card)[1])
            assert copied==share_url(route,'copy_link',br)
            wa=unescape(re.search(r'href="(https://wa.me/\?[^"]+)"',card)[1])
            assert parse_qs(urlsplit(wa).query)['text'][0].endswith(' '+share_url(route,'whatsapp',br))
            all_cards+=1
    detail_count=0
    for p in (folder/('produto' if br else 'product')).glob('*/index.html'):
        product=p.parent.name.upper()
        doc=p.read_text()
        if 'data-np-find-product=' not in doc:continue
        assert product in records
        assert doc.count('data-np-find-product="'+product+'"')==1
        assert 'href="'+saved_route(br).replace('&','&amp;')+'"' in doc
        assert '/find-actions.js' in doc
        detail_count+=1
    assert all_cards and detail_count>0
    print(('BR' if br else 'US')+f': share/favorite links verified on {all_cards} collection cards and {detail_count} product pages')
subprocess.run([node,str(Path(__file__).resolve().parent/'tests'/'find-actions.cjs')],check=True)

# Search Growth: preserve exact destinations, publish genuine updated dates,
# and load a bounded share fragment before any analytics scripts.
from search_growth import AUDIO,BOTTLE,COFFEE,DATE as GROWTH_DATE
for path,keys in [(AUDIO,('B0FQFB8FMG','B0CZPLV566')),(BOTTLE,('B085DTZQNZ','B0CQVWW5QK')),(COFFEE,('B09715G57M',))]:
    doc=(root/path/'index.html').read_text()
    assert doc.count('class="np-decision-brief"')==1
    assert 'data-example="decision"' not in doc
    section=doc.split('id="product-picks"',1)[1].split('</section>',1)[0]
    assert all(section.count('/dp/'+k+'?tag=newestpicks20-20')==1 for k in keys)
    assert sitemap_dates['https://www.newestpicks.com/'+path]==(CHECKOUT_DATE if path in UPDATED else GROWTH_DATE)
for path in (COFFEE,'coffee-cost-calculator/','amazon-deal-calculator/','br/custo-do-cafe/','br/comparar-precos/','dog-food-deals/'):
    doc=(root/path/'index.html').read_text()
    assert doc.count('src="/calculator-share.js"')==1
    assert doc.index('window.npCalcShared')<doc.index('GTM-5J2QMVVQ')
    assert '<link rel="canonical" href="https://www.newestpicks.com/'+path+'"' in doc
    assert sitemap_dates['https://www.newestpicks.com/'+path]==(CHECKOUT_DATE if path in UPDATED else GROWTH_DATE)
share_test=r"""
const assert=require('node:assert/strict'),{valid,decode,encode}=require(process.argv[1]);
const schema=[{options:['USD','BRL']},{optional:true},{},{}],values=['USD','','49.95','5'];
const hash=encode('discount',schema,values);
assert.deepEqual(decode(hash,'discount',schema),values);
assert.equal(decode(hash,'unit',schema),null);
assert.equal(decode('#npcalc='+encodeURIComponent(JSON.stringify([1,'discount',['USD','','<script>','5']])),'discount',schema),null);
assert.equal(decode('#npcalc='+'x'.repeat(1200),'discount',schema),null);
assert.equal(encode('discount',schema,['EUR','','49.95','5']),'');
assert(valid('1.234,56'));assert(valid('1,234.56'));assert(!valid('5e6'));assert(!valid('NaN'));assert(!valid('https://example.com'));
console.log('Calculator share encoding, field allowlist and exact landing links verified');
"""
subprocess.run([node,'--check',str(root/'calculator-share.js')],check=True)
subprocess.run([node,'-e',share_test,str((root/'calculator-share.js').resolve())],check=True)

# Confirm the generated buying paths, including pages served without JavaScript.
from br_taxonomy import category as br_category
for name,cat in (('Monitor LG 24', 'Informática'),('Creatina em pó','Suplementos'),
                 ('boneco tipo Pop - Racing','Brinquedos'),('Geladeira Frost Free','Casa e cozinha'),
                 ('Ensaio sobre a cegueira - Companhia das Letras','Livros')):
    assert br_category(name,'Outros')==cat
br_index={v['id']:v for v in json.loads((root/'br/catalogo.json').read_text())}
for page in (root/'br/ofertas').glob('*/index.html'):
    html=page.read_text()
    assert 'class="np-browse"' in html
    assert html.index('class="np-category-grid"')<min([html.index(c) for c in ('class="np-related-guides"','data-example="decision"') if c in html] or [len(html)])
    keys=re.findall(r'<article class="product" data-id="([^"]+)"',html)
    assert keys and len(keys)==len(set(keys))
    rows=[br_index[k] for k in keys]
    for values in ([family_key(i['t'],True) for i in rows],[i['img'] for i in rows],[i['url'] for i in rows]):
        assert len(set(values))==len(keys),page
    for k in keys:
        if (root/'br/produto'/k.lower()/'index.html').exists():
            assert f'href="/br/produto/{k.lower()}/"' in html,page
for slug in ('br/escolhas/','choose/'):
    html=(root/slug/'index.html').read_text()
    keys=re.findall(r'<a class="shop"[^>]*?data-product-id="([^"]+)"',html)
    assert len(set(keys))==len(keys)==25 and html.index('class="shop"')<html.index('id="calculators"')
for route in (AUDIO,BOTTLE,COFFEE):
    doc=(root/route/'index.html').read_text()
    assert doc.index('class="panel search-answer"')<doc.index('id="product-picks"')<doc.index('id="compare-specs"')
    assert 'class="panel scroll ed-table"' not in doc and 'data-np-guide-share' in doc
assert 'id="v-perdrink"' in (root/'br/custo-do-cafe/index.html').read_text()
assert 'id="v-perdrink"' in (root/'coffee-cost-calculator/index.html').read_text()
for route in ('br/comparar-precos','amazon-deal-calculator'):
    doc=(root/route/'index.html').read_text()
    assert 'id="np-embed"' in doc and '/unit-widget.js' in doc
for script in ('guide-share.js','unit-widget.js'):
    subprocess.run([node,'--check',str(root/script)],check=True)
widget_test=r"""
const assert=require('node:assert/strict'),{compare}=require(process.argv[1]);
const {encode,decode}=require(process.argv[2]);
assert.deepEqual(compare('24,00','12','18.00','10'),{a:2,b:1.8,better:'B'});
assert.equal(compare(16,8,20,10).better,'');
assert.equal(compare(14,8,20,10).better,'A');
for(const bad of [0,-1,Infinity,'','1e9','abc','<img>'])assert.equal(compare(1,bad,1,1),null);
const v=['2','24,00','10','30,00','500','10'],old=v.map(()=>({})),fields=old.concat({options:['1','2']});
assert.deepEqual(decode(encode('coffee',old,v),'coffee',fields),v.concat('1'));
assert.deepEqual(decode(encode('coffee',fields,v.concat('2')),'coffee',fields),v.concat('2'));
assert.equal(encode('coffee',fields,v.concat('4')),'');
"""
subprocess.run([node,'-e',widget_test,str((root/'unit-widget.js').resolve()),str((root/'calculator-share.js').resolve())],check=True)
print('Verified storefront categories, unique deals, comparison links, unit prices, and old/new coffee calculator shares')

# Test the actual browser snapshots and localized controls.
subprocess.run([node,str(source_dir/"tests"/"shopping-search.cjs"),str(root)],check=True)
