"""Embed approved NewestPicks YouTube videos into generated HTML pages."""
from pathlib import Path
from html import escape
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
PAGE = re.compile(r"/(?:[A-Za-z0-9_-]+/)*\Z")

def apply(dest, entries):
    grouped = {}
    for item in entries:
        video_id, title = item["id"], item["title"]
        if not VIDEO_ID.fullmatch(video_id) or not isinstance(title, str) or not title.strip():
            raise ValueError("Invalid YouTube video ID or title")
        for page in item["pages"]:
            if not PAGE.fullmatch(page):
                raise ValueError("Invalid video page: " + page)
            grouped.setdefault(page, {})[video_id] = title.strip()
    for page, videos in grouped.items():
        target = dest / page.strip("/") / "index.html"
        if not target.is_file():
            raise ValueError("Unknown video page: " + page)
        html = target.read_text(encoding="utf-8")
        if 'id="np-youtube-videos"' in html:
            raise ValueError("Duplicate video section: " + page)
        pt = page.startswith("/br/")
        heading = "Vídeos do NewestPicks" if pt else "NewestPicks videos"
        watch = "Assistir no YouTube" if pt else "Watch on YouTube"
        cards = []
        for video_id, title in videos.items():
            label = escape(title, quote=True)
            cards.append(f'<article style="min-width:0;max-width:520px"><h3 style="font-size:1rem;margin:0 0 10px">{label}</h3><iframe title="{label}" src="https://www.youtube-nocookie.com/embed/{video_id}" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen style="display:block;width:100%;aspect-ratio:16/9;border:0;border-radius:12px;background:#161616"></iframe><p><a href="https://www.youtube.com/watch?v={video_id}" target="_blank" rel="noopener noreferrer">{watch}</a></p></article>')
        block = f'<section id="np-youtube-videos" aria-labelledby="np-videos-title" style="max-width:1200px;margin:32px auto;padding:24px 16px"><h2 id="np-videos-title">{heading}</h2><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:24px">{"".join(cards)}</div></section>'
        # Last real closing body, not markup fragments inside storefront JavaScript.
        before, marker, after = html.rpartition("</body>")
        if not marker:
            raise ValueError("Missing closing body: " + page)
        target.write_text(before + block + marker + after, encoding="utf-8")
    return len(grouped)



# Public Pinterest web tracking; no checkout or app-install events.
PINTEREST_JS = (ROOT / "pinterest-web.js").read_text(encoding="utf-8")

def apply_pinterest(dest):
    import subprocess
    script = dest / "pinterest-web.js"
    script.write_text(PINTEREST_JS, encoding="utf-8")
    subprocess.run(["node", "--check", str(script)], check=True)
    pages = 0
    for target in dest.rglob("index.html"):
        rel = target.relative_to(dest)
        if any(part in {"admin", "capturar", "preview"} for part in rel.parts):
            continue
        html = target.read_text(encoding="utf-8")
        if "/affiliate-analytics.js" not in html and "</head>" in html:
            html = html.replace("</head>", '<script src="/affiliate-analytics.js" defer></script></head>', 1)
            target.write_text(html, encoding="utf-8")
        if "/pinterest-web.js" in html:
            continue
        before, marker, after = html.rpartition("</body>")
        if not marker:
            continue
        if rel.as_posix() == "privacy/index.html":
            before += '<section id="pinterest-web-tracking" class="wrap panel"><h2>Pinterest website tracking</h2><p>With your permission, the Pinterest tag measures website visits, product views, searches, wishlist additions and clicks on affiliate links for advertising measurement. Pinterest may receive browser and cookie identifiers and page information. We do not send email addresses, raw search terms or completed purchase events through this integration. You can change your choice using Pinterest preferences in the footer. See the <a href="https://policy.pinterest.com/en/privacy-policy">Pinterest Privacy Policy</a>.</p></section>'
        html = before + '<script src="/pinterest-web.js" defer></script>' + marker + after
        if rel.as_posix() == "br/index.html" and 'name="p:domain_verify"' not in html:
            html = html.replace("</head>", '<meta name="p:domain_verify" content="d564fafcf87201e43022f08a77686c3d"/></head>', 1)
        target.write_text(html, encoding="utf-8")
        pages += 1
    assert pages >= 2 and '2612824709918' in script.read_text(encoding="utf-8")
    return pages

def optimize_public_assets(dest):
    """Extract large, unchanged CSS/JS to content-addressed first-party assets."""
    import hashlib
    import subprocess
    folder=dest/"assets"/"np"
    folder.mkdir(parents=True,exist_ok=True)
    def write_asset(prefix,ext,source):
        digest=hashlib.sha256(source.encode("utf-8")).hexdigest()[:16]
        name=prefix+"-"+digest+"."+ext
        asset=folder/name
        if not asset.exists():asset.write_text(source,encoding="utf-8")
        assert asset.read_text(encoding="utf-8")==source
        return "/assets/np/"+name
    home=dest/"index.html"
    before=home.read_text(encoding="utf-8")
    scripts=list(re.finditer(r'<script>([\s\S]*?)</script>',before))
    candidates=[m for m in scripts if "function filterCatalog(" in m.group(1) and "const products=" in m.group(1)]
    assert len(candidates)==1, "Expected exactly one storefront script"
    m=candidates[0]
    # Preserve synchronous order and global declarations for existing scripts.
    source=m.group(1)
    # Preserve the existing affiliate image URLs and all product cards.
    # Only fetch far-offscreen carousel images when they approach its viewport.
    old="track.innerHTML=ds.map(card).join('');const first=track.querySelector('img');if(first){first.loading='eager';first.fetchPriority='high';}"
    assert old in source
    source=source.replace(old,"track.innerHTML=ds.map(card).join('');prioritizeStripImages(track);",1)
    pos=source.index("function refreshStrip(path,p)")
    source=source[:pos]+"""let stripImageObserver;
function prioritizeStripImages(track){
  if(stripImageObserver)stripImageObserver.disconnect();
  const imgs=[...track.querySelectorAll('img')];
  if(imgs[0]){imgs[0].loading='eager';imgs[0].fetchPriority='high';}
  if(!('IntersectionObserver' in window)){for(const img of imgs){if(img.dataset.npSrc){img.src=img.dataset.npSrc;delete img.dataset.npSrc;}}return;}
  stripImageObserver=new IntersectionObserver(entries=>{for(const entry of entries){if(!entry.isIntersecting)continue;const img=entry.target;if(img.dataset.npSrc){img.src=img.dataset.npSrc;delete img.dataset.npSrc;}stripImageObserver.unobserve(img);}}, {root:track,rootMargin:'0px 100px',threshold:0});
  for(const img of imgs){if(img.dataset.npSrc)stripImageObserver.observe(img);}
}
"""+source[pos:]
    # Use lazy source attributes at markup construction time, before images enter DOM.
    source=source.replace("track.innerHTML=ds.map(card).join('');prioritizeStripImages(track);","track.innerHTML=ds.map((d,i)=>{const html=card(d);return i>=5&&'IntersectionObserver' in window?html.replace('<img src=','<img data-np-src='):html;}).join('');prioritizeStripImages(track);",1)
    # Observe static cards even when their server-rendered key already matches.
    source=source.replace("prioritizeStripImages(track);}document.getElementById('strip-title')","}prioritizeStripImages(track);document.getElementById('strip-title')",1)
    # Precompute simple facet counts in a single scan on the unfiltered landing page.
    old=" const count=(changes)=>filterCatalog(pool,{...f,...changes,countOnly:true}).length;"
    assert old in source
    source=source.replace(old,""" const plain=!f.cat&&!f.q&&!f.budget&&!f.min&&!f.priced&&f.offer==='all';
 const counts={};
 if(plain&&catalogReady){
  const now=Date.now();
  const add=(key)=>counts[key]=(counts[key]||0)+1;
  for(const d of pool){
   const live=active(d,now),price=browsePrice(d,now),discount=browseDiscount(d,now);
   add('cat:');add('cat:'+d.cat);add('offer:all');
   if(price!==null)add('offer:priced');
   if(live||d.historicalPromo||d.historicalDiscount)add('offer:reported');
   if(live)add('offer:deals');
   if(live&&d.promo.code)add('offer:coupons');
   if(d.historicalPromo)add('offer:history');
   add('budget:0');add('min:0');
   if(price!==null)for(const n of [10,25,50,100,200])if(price<=n*100)add('budget:'+n);
   for(const n of [10,20,30,50,60,70,80])if(discount>=n)add('min:'+n);
  }
 }
 const count=(changes)=>{const [k,v]=Object.entries(changes)[0];return plain&&catalogReady?(counts[k+':'+v]||0):filterCatalog(pool,{...f,...changes,countOnly:true}).length;};""",1)
    # Coupon navigation now uses its dedicated crawlable page. Preserve legacy hash links.
    assert "if(path==='/coupons'){showCoupons(p);return}" in source
    source=source.replace("if(path==='/coupons'){showCoupons(p);return}","if(path==='/coupons'){location.replace('/amazon-coupons/');return}",1)
    # Reuse expensive locale formatters across cards instead of allocating them per price/date.
    old="const usd=c=>(c/100).toLocaleString('en-US',{style:'currency',currency:'USD'});"
    assert old in source
    source=source.replace(old,"const npMoneyFormat=new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'});const npHistoryFormat=new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',year:'numeric'});const usd=c=>npMoneyFormat.format(c/100);",1)
    source=source.replace("new Date(t).toLocaleDateString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',year:'numeric'})","npHistoryFormat.format(t)",1)
    # Cache sort inputs within each render, preserving all existing comparisons.
    old=" const cmp=(a,b)=>{const strict=f.priced||f.offer==='deals'||f.offer==='coupons',priceFor=strict?filterPrice:browsePrice,savingFor=strict?savingsOf:browseSavings,pa=priceFor(a,now),pb=priceFor(b,now),sa=savingFor(a,now),sb=savingFor(b,now);"
    assert old in source
    source=source.replace(old,""" const strict=f.priced||f.offer==='deals'||f.offer==='coupons',priceFor=strict?filterPrice:browsePrice,savingFor=strict?savingsOf:browseSavings;
 const sortCache=new Map();
 function sortValues(d){let v=sortCache.get(d);if(!v){v={price:priceFor(d,now),saving:savingFor(d,now),live:active(d,now),confirmed:filterPrice(d,now)!==null,discount:discountOf(d,now),browse:browseDiscount(d,now),stamp:Date.parse(d.promo?.observedAt||d.observedAt||d.observedOn)||0,expiry:active(d,now)?Date.parse(d.promo.hideAfter):Infinity};sortCache.set(d,v);}return v;}
 const cmp=(a,b)=>{const av=sortValues(a),bv=sortValues(b),pa=av.price,pb=bv.price,sa=av.saving,sb=bv.saving;""",1)
    source=source.replace("(strict?discountOf(b,now)-discountOf(a,now):browseDiscount(b,now)-browseDiscount(a,now))","(strict?bv.discount-av.discount:bv.browse-av.browse)",1)
    source=source.replace("(active(a,now)?Date.parse(a.promo.hideAfter):Infinity)-(active(b,now)?Date.parse(b.promo.hideAfter):Infinity)","av.expiry-bv.expiry",1)
    old="Number(active(b,now))-Number(active(a,now))||Number(filterPrice(b,now)!==null)-Number(filterPrice(a,now)!==null)||Number(!!b.historicalPrice)-Number(!!a.historicalPrice)||Number(!!b.historicalPromo)-Number(!!a.historicalPromo)||((Date.parse(b.promo?.observedAt||b.observedAt||b.observedOn)||0)-(Date.parse(a.promo?.observedAt||a.observedAt||a.observedOn)||0))||discountOf(b,now)-discountOf(a,now)"
    assert old in source
    source=source.replace(old,"Number(bv.live)-Number(av.live)||Number(bv.confirmed)-Number(av.confirmed)||Number(!!b.historicalPrice)-Number(!!a.historicalPrice)||Number(!!b.historicalPromo)-Number(!!a.historicalPromo)||bv.stamp-av.stamp||bv.discount-av.discount",1)
    # Batch layout reads ahead of button updates and coalesce scroll/resize callbacks.
    old="function updateStripButtons(){const t=document.getElementById('strip-track');document.getElementById('strip-prev').disabled=t.scrollLeft<=2;document.getElementById('strip-next').disabled=t.scrollLeft+t.clientWidth>=t.scrollWidth-2;}"
    assert old in source
    source=source.replace(old,"""let npStripFrame=0;
function updateStripButtons(){if(npStripFrame)return;npStripFrame=requestAnimationFrame(()=>{npStripFrame=0;const t=document.getElementById('strip-track'),left=t.scrollLeft,width=t.clientWidth,full=t.scrollWidth;const prev=document.getElementById('strip-prev'),next=document.getElementById('strip-next'),atStart=left<=2,atEnd=left+width>=full-2;if(prev.disabled!==atStart)prev.disabled=atStart;if(next.disabled!==atEnd)next.disabled=atEnd;});}""",1)
    old="const imageExpiryObserver=new MutationObserver(expireImages);"
    assert old in source
    source=source.replace(old,"let expiryFrame=0;const imageExpiryObserver=new MutationObserver(records=>{if(expiryFrame||!records.some(r=>[...r.addedNodes].some(n=>n.nodeType===1&&(n.matches?.('img[data-image-expiry]')||n.querySelector?.('img[data-image-expiry]')))))return;expiryFrame=requestAnimationFrame(()=>{expiryFrame=0;expireImages();});});",1)
    # Keep a strict active-offer view truthful, but offer a one-click recovery
    # to dated prices with the user's other filters intact.
    old=" const named=(rows,field)=>rows.map(([v,t])=>[v,t+' ('+(catalogReady?count({[field]:v}):'…')+')']);"
    assert old in source
    source=source.replace(old,""" const named=(rows,field)=>rows.map(([v,t])=>{
  const n=catalogReady?count({[field]:v}):null;
  const unavailable=catalogReady&&field==='offer'&&['deals','coupons'].includes(v)&&!filterCatalog(pool,{offer:v,countOnly:true}).length;
  return [v,t+' ('+(n===null?'…':n)+')'+(unavailable?' — none available':''),unavailable&&v!==f.offer];
 });""",1)
    old="const opts=(values,chosen)=>values.map(([v,t])=>'<option value=\"'+E(v)+'\"'+(String(v)===String(chosen)?' selected':'')+'>'+E(t)+'</option>').join('');"
    assert old in source
    source=source.replace(old,"const opts=(values,chosen)=>values.map(([v,t,disabled])=>'<option value=\"'+E(v)+'\"'+(String(v)===String(chosen)?' selected':'')+(disabled?' disabled':'')+'>'+E(t)+'</option>').join('');",1)
    source=source.replace("['reported','Reported deals (incl. past)']","['reported','Reported deals (includes historical prices)']",1)
    old="function filterControls(f,path,p){"
    assert old in source
    source=source.replace(old,"""function historicalRecovery(f,path,p,items){
 const strict=f.priced||f.offer==='deals'||f.offer==='coupons';
 if(!strict)return '';
 const count=filterCatalog(items,{...f,offer:'all',priced:false,countOnly:true}).length;
 const next=new URLSearchParams(p);
 if(f.cat)next.set('cat',f.cat);
 next.delete('offer');next.delete('priced');next.delete('page');
 const href='#'+(path==='/saved'?'/saved':'/all')+(next.size?'?'+next:'');
 const alternate=count?'<a class="chip" data-filter-nav href="'+E(href)+'">Include past prices ('+count+')</a>':'<a class="chip" data-filter-nav href="#/all">Browse all products</a>';
 const coupons='/amazon-coupons/'+(f.q?'#q='+encodeURIComponent(f.q.slice(0,120)):'');
 return '<section class="panel np-recover"><h3>No verified matches for these filters</h3><p>Check the final price and coupon eligibility on Amazon.</p><a class="chip" href="'+E(coupons)+'">Search reported coupons</a> <a class="chip" href="/amazon-deals/">Check Amazon deals</a> '+alternate+'</section>';
}
function filterControls(f,path,p){""",1)
    old="No products match these combined filters. <a data-filter-nav href="
    assert old in source
    source=source.replace(":'<p class=\"empty\">No products match these combined filters.",":historicalRecovery(filters,path,p,isSaved?products.filter(d=>saved.has(d.asin)):products)||'<p class=\"empty\">No products match these combined filters.",1)
    # Avoid false zero counts before the complete snapshot arrives.
    source=source.replace("catalogFailed?'Full catalog unavailable — retrying':'Loading full catalog…'","catalogFailed?'Full catalog unavailable — retrying':'Loading full catalog…'",1)
    from storefront_build import optimize_us
    source=optimize_us(dest,source)
    src=write_asset("storefront","js",source)
    subprocess.run(["node","--check",str(dest/src.lstrip("/"))],check=True)
    html=before[:m.start()]+f'<script src="{src}"></script>'+before[m.end():]
    # Build the initial carousel with the actual production card renderer, not a second template.
    # Only pure declarations before refreshStrip are evaluated; no DOM/network activity.
    prefix=source[:source.index("let stripImageObserver;")]
    fixture=folder/"render-seed-temp.js"
    fixture.write_text("const setInterval=()=>0; const localStorage={getItem:()=>null};\n"+prefix+"""
const ds=featuredProducts(products);
const key=JSON.stringify(ds.map(d=>[d.asin,d.img,active(d),browseDiscount(d),browsePrice(d),saved.has(d.asin)]));
console.log(JSON.stringify({key,html:ds.map((d,i)=>{let h=card(d);if(i===0)h=h.replace('loading="lazy"','loading="eager" fetchpriority="high"');else if(i>=5)h=h.replace('<img src=','<img data-np-src=');return h;}).join(''),count:ds.length}));
""",encoding="utf-8")
    try:
        data=json.loads(subprocess.check_output(["node",str(fixture)],text=True))
    finally:
        fixture.unlink()
    assert data["count"]>0
    old='<div class="strip-track" id="strip-track" tabindex="0" aria-label="Featured product carousel"></div>'
    assert old in html
    html=html.replace(old,'<div class="strip-track" id="strip-track" tabindex="0" aria-label="Featured product carousel" data-key="'+escape(data["key"],quote=True)+'">'+data["html"]+'</div>',1)
    html=html.replace('id="featured-strip" aria-labelledby="strip-title" hidden','id="featured-strip" aria-labelledby="strip-title"',1)
    html=html.replace('<h2 id="strip-title">Featured picks</h2>','<h2 id="strip-title">Featured price &amp; discount picks</h2>',1)
    html=html.replace('<p id="strip-caption">Recently researched products</p>','<p id="strip-caption">No coupon required · dated prices and discounts · verify on Amazon</p>',1)
    html=html.replace('<script src="/coupons.js"></script>','',1)
    # Stabilize top-of-page counters and hit targets without altering brand layout.
    critical="""<style>.brand-hero,.featured-strip{animation:none!important}.strip-track .photo,.grid .product .photo{aspect-ratio:1/1}.strip-track .photo img,.grid .product .photo img{width:100%;height:100%;object-fit:contain}.strip-track .product{min-width:0}.status .wrap{min-height:30px}.status .pill{min-height:20px}.status .right{min-height:18px}@media(max-width:760px){.status .wrap{min-height:55px}.nav .search button,.product .save{min-width:44px;min-height:44px}.subtlelink,.foot a{display:inline-flex;align-items:center;min-height:44px;padding-inline:4px}.hero-actions>a,.np-spot-head>a,.np-spot-info h3>a{display:inline-flex;align-items:center;min-height:44px;padding-block:5px}.foot button,.shopping-guides summary{min-height:44px}.strip-controls button{width:48px;height:48px}.np-float-brand{display:inline-flex;align-items:center;min-height:44px}}</style>"""
    html=html.replace("</head>",critical+"</head>",1)
    # Externalize only large style blocks with no relative URL dependencies.
    # All existing rules and stylesheet order are preserved.
    def styles(html):
        def swap(m):
            css=m.group(1)
            if len(css)<4000 or re.search(r'url\s*\(|@import',css,re.I):return m.group(0)
            href=write_asset("style","css",css)
            return f'<link rel="stylesheet" href="{href}">'
        return re.sub(r'<style>([\s\S]*?)</style>',swap,html)
    html=styles(html)
    # Consolidate the four synchronous same-origin stylesheets; preserve order.
    head,sep,tail=html.partition("</head>")
    refs=list(re.finditer(r'<link rel="stylesheet" href="(/[^"]+\.css)">',head))
    if len(refs)==4:
        parts=[(dest/ref.group(1).lstrip("/")).read_text(encoding="utf-8") for ref in refs]
        # Never relocate stylesheets with URL-relative assets or imports.
        if not any(re.search(r'url\s*\(|@import',css,re.I) for css in parts):
            components=" ".join(ref.group(1) for ref in refs)
            merged=write_asset("home","css","\n".join(parts))
            for ref in reversed(refs):
                replacement=f'<link rel="stylesheet" href="{merged}" data-np-components="{escape(components,quote=True)}">' if ref==refs[0] else ""
                head=head[:ref.start()]+replacement+head[ref.end():]
            html=head+sep+tail
            print("Homepage stylesheets: 4 requests consolidated into 1 versioned asset")
    assert len(html.encode("utf-8"))<50000
    assert html.count("<h1>")==1
    home.write_text(html,encoding="utf-8")
    # Brazil: use one matching function for product results and per-option counts.
    market=dest/"br"/"market.js"
    brsource=market.read_text(encoding="utf-8")
    subprocess.run(["node","--check",str(market)],check=True)
    # Exercise exact generated filter functions against every actual catalog row.
    usdata=json.loads((dest/"catalogo.json").read_text(encoding="utf-8"))["items"]
    brdata=json.loads((dest/"br"/"catalogo.json").read_text(encoding="utf-8"))
    fixture=folder/"filter-catalog-test.js"
    start=source.index("const filterPrice=")
    end=source.index("const opts=",start)
    active_start=source.index("const active=")
    active_end=source.index("\n",active_start)
    bs=brsource.index("function matchBR(")
    be=brsource.index("function refreshFacets(",bs)
    fixture.write_text(source[active_start:active_end]+"\n"+source[start:end]+"\n"+r"""
const assert=require('node:assert/strict'),fs=require('node:fs');
const us=JSON.parse(fs.readFileSync(process.argv[2])).items,br=JSON.parse(fs.readFileSync(process.argv[3]));
const f=(x)=>filterCatalog(us,{offer:'all',sort:'new',...x});
assert.equal(f({}).length,us.length);
assert.equal(f({offer:'priced'}).length,us.filter(d=>browsePrice(d)!==null).length);
assert.ok(f({budget:25}).length>0);
assert.ok(f({budget:25}).every(d=>browsePrice(d)<=2500));
assert.ok(f({min:30}).length>0);
assert.ok(f({cat:'electronics'}).every(d=>d.cat==='electronics'));
assert.ok(f({cat:'electronics',budget:50,min:10}).length>0);
assert.ok(f({offer:'deals'}).every(d=>active(d)));
const onlySaved=false,saved=new Set(),norm=s=>String(s).normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
const discountOfBR=d=>d.discountExpiry&&Date.now()>=Date.parse(d.discountExpiry)?0:(d.discount||0);
"""+brsource[bs:be].replace("discountOf(d)","discountOfBR(d)")+r"""
assert.equal(matchBR(br,{}).length,br.length);
assert.ok(matchBR(br,{p:50}).length>0);
assert.ok(matchBR(br,{p:50}).every(d=>d.price<=5000));
assert.ok(matchBR(br,{s:'amazon'}).length>0);
assert.ok(matchBR(br,{s:'ml',c:'Casa e cozinha',p:100,min:10}).length>0);
assert.ok(matchBR(br,{min:25}).length>0);
console.log(JSON.stringify({US:us.length,US_under_25:f({budget:25}).length,US_discount_30:f({min:30}).length,US_active:f({offer:'deals'}).length,BR:br.length,BR_under_50:matchBR(br,{p:50}).length,BR_discount_25:matchBR(br,{min:25}).length,BR_amazon:matchBR(br,{s:'amazon'}).length}));
""",encoding="utf-8")
    try:
        print("Full catalog filter tests:",subprocess.check_output(["node",str(fixture),str(dest/"catalogo.json"),str(dest/"br"/"catalogo.json")],text=True).strip())
    finally:
        fixture.unlink()
    count=1
    for target in dest.rglob("index.html"):
        if target==home:continue
        raw=target.read_text(encoding="utf-8")
        updated=styles(raw)
        if updated!=raw:
            target.write_text(updated,encoding="utf-8")
            count+=1
    print(f"Performance assets: {len(before.encode('utf-8')):,} -> {len(html.encode('utf-8')):,} homepage HTML bytes; {count} pages reuse hashed assets; {len(list(folder.iterdir()))} unique assets")



def add_mobile_purchase_path(dest):
    """Add an optional, non-blocking mobile CTA without replacing any listing or link."""
    import subprocess
    js = "(function(){\n'use strict';\nconst mobile=window.matchMedia('(max-width: 760px)');\nconst isBR=location.pathname.startsWith('/br/produto/')||/^\\/br\\/?$/.test(location.pathname);\nlet frame=0, currentKey='', shownKey='', viewedKey='', original=null, bar=null, link=null;\nfunction detail(){\n const localBR=location.pathname.match(/^[/]br[/]produto[/]([a-z0-9]{10})[/]$/i);if(localBR)return {root:document.querySelector('main'),id:localBR[1].toUpperCase(),market:'BR'}; const staticId=(location.pathname.match(/^\\/product\\/([a-z0-9]{10})\\/?$/i)||[])[1];\n const usId=(location.hash.match(/^#\\/product\\/([a-z0-9]{10})(?:[/?]|$)/i)||[])[1];\n const brId=(location.hash.match(/^#\\/produto\\/([A-Za-z0-9_-]{1,80})(?:[/?]|$)/)||[])[1];\n if(isBR&&brId){const root=document.getElementById('br-detail');if(root&&!root.hidden)return {root,id:brId,market:'BR'};}\n if(staticId)return {root:document.querySelector('main')||document.body,id:staticId.toUpperCase(),market:'US'};\n if(usId){const root=document.querySelector('.detailgrid');if(root)return {root,id:usId.toUpperCase(),market:'US'};}\n // Storefront detail routes vary; scope strictly to a single product panel.\n if(!isBR&&location.hash.startsWith('#/')){const root=document.querySelector('.detailgrid');if(root){const a=root.querySelector('a[href*=\"amazon.com/dp/\"]');const id=a&&(new URL(a.href).pathname.match(/^\\/dp\\/([A-Z0-9]{10})/i)||[])[1];if(id)return {root,id:id.toUpperCase(),market:'US'};}}\n return null;\n}\nfunction merchant(a, d){\n try{const u=new URL(a.href);if(u.protocol!=='https:')return null;\n const h=u.hostname.toLowerCase();const asin=(u.pathname.match(/^\\/dp\\/([A-Z0-9]{10})(?:\\/|$)/i)||[])[1];\n if(d.market==='US'&&['www.amazon.com','amazon.com'].includes(h)&&asin&&asin.toUpperCase()===d.id.toUpperCase()&&u.searchParams.has('tag')&&a.relList.contains('sponsored'))return 'Amazon';\n if(d.market==='BR'&&['www.amazon.com.br','amazon.com.br'].includes(h)&&asin&&asin.toUpperCase()===d.id.toUpperCase()&&u.searchParams.has('tag')&&a.relList.contains('sponsored'))return 'Amazon';\n if(d.market==='BR'&&a.dataset.store==='ml'&&(h==='meli.la'||h==='mercadolivre.com.br'||h.endsWith('.mercadolivre.com.br')))return 'Mercado Livre';\n }catch(_){}return null;\n}\nfunction send(name,d,extra){try{if(typeof window.gtag==='function')window.gtag('event',name,{send_to:'G-T8EWC5BSV9',market:d.market,product_id:d.id,page_path:location.pathname,transport_type:'beacon',...extra});}catch(_){}}\nfunction hide(){if(bar)bar.hidden=true;document.body.classList.remove('np-mobile-buy-visible');}\nfunction ensure(){if(bar)return;\n bar=document.createElement('aside');bar.id='np-mobile-buy';bar.hidden=true;bar.setAttribute('aria-label',isBR?'Compra na loja':'Shop at retailer');\n const note=document.createElement('span');note.className='np-buy-note';\n link=document.createElement('a');link.className='np-buy-link';\n bar.append(note,link);document.body.appendChild(bar);\n link.addEventListener('click',e=>{if(e.isTrusted===true&&currentKey){const d=detail();if(d)send('np_sticky_cta_click',d,{cta_position:'mobile_sticky'});}});\n}\nfunction update(){\n frame=0;\n const d=detail();if(!d){currentKey='';original=null;hide();return;}\n const candidates=[...d.root.querySelectorAll('a[href]')].filter(a=>!a.closest('#np-mobile-buy')&&merchant(a,d)&&a.getClientRects().length);\n const a=candidates.find(a=>a.classList.contains('buy')||a.classList.contains('merchant'))||candidates[0];\n if(!a){hide();return;}\n original=a;const store=merchant(a,d);currentKey=d.market+':'+d.id;\n if(viewedKey!==currentKey){viewedKey=currentKey;send('np_product_detail_view',d,{retailer:store});}\n const r=a.getBoundingClientRect();const inView=r.bottom>0&&r.top<window.innerHeight-12;\n const focused=document.activeElement;\n if(!mobile.matches||inView||!store||document.querySelector('.np-suggestions:not([hidden])')||(focused&&focused.matches('input,textarea,select,[contenteditable=\"true\"]'))){hide();return;}\n ensure();\n // Use the existing destination, not a newly generated affiliate URL.\n if(link.href!==a.href)link.href=a.href;\n for(const attr of ['rel','target','data-store','data-affiliate','data-product-id']){if(a.hasAttribute(attr))link.setAttribute(attr,a.getAttribute(attr));else link.removeAttribute(attr);}\n const label=isBR?(store==='Amazon'?'Ver na Amazon':'Ver no Mercado Livre'):'Check price on '+store;\n const text=bar.querySelector('.np-buy-note');\n const disclosure=isBR?(a.relList.contains('sponsored')?'Link de afiliado · confira o valor na loja':'Confira o valor na loja'):'Paid link · verify current price';\n if(text.textContent!==disclosure)text.textContent=disclosure;\n if(link.textContent!==label)link.textContent=label;\n bar.hidden=false;document.body.classList.add('np-mobile-buy-visible');\n if(shownKey!==currentKey){shownKey=currentKey;send('np_sticky_cta_view',d,{retailer:store});}\n}\nfunction schedule(){if(!frame)frame=requestAnimationFrame(update);}\nwindow.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule,{passive:true});\nwindow.addEventListener('hashchange',schedule);document.addEventListener('focusin',schedule);document.addEventListener('focusout',schedule);\nnew MutationObserver(records=>{if(records.some(r=>!bar||!bar.contains(r.target)))schedule();}).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden']});\nschedule();\n})();"
    css = "#np-mobile-buy[hidden]{display:none!important}#np-mobile-buy{display:none}@media(max-width:760px){body.np-mobile-buy-visible{padding-bottom:calc(82px + env(safe-area-inset-bottom,0px))}#np-mobile-buy:not([hidden]){position:fixed;bottom:0;left:0;right:0;z-index:45;display:flex;align-items:center;gap:10px;padding:10px 14px calc(10px + env(safe-area-inset-bottom,0px));background:#fff;border-top:1px solid #d0ddd3;box-shadow:0 -4px 18px #153d2520;color:#173b28}#np-mobile-buy .np-buy-note{flex:1;min-width:0;font-size:11px;line-height:1.35}#np-mobile-buy .np-buy-link{display:flex;align-items:center;justify-content:center;min-height:46px;max-width:65%;padding:8px 16px;border-radius:9px;background:#ffcf49;color:#17251d;font-weight:750;font-size:14px;line-height:1.2;text-align:center;text-decoration:none}#np-mobile-buy .np-buy-link:focus-visible{outline:3px solid #087550;outline-offset:3px}}"
    script = dest / "np-mobile-buy.js"
    script.write_text(js, encoding="utf-8")
    (dest / "np-mobile-buy.css").write_text(css, encoding="utf-8")
    subprocess.run(["node", "--check", str(script)], check=True)
    targets = [dest / "index.html", dest / "br" / "index.html"] + list((dest / "product").glob("*/index.html"))
    tag = '<link rel="stylesheet" href="/np-mobile-buy.css"><script src="/np-mobile-buy.js" defer></script>'
    for target in targets:
        raw = target.read_text(encoding="utf-8")
        assert "</head>" in raw and tag not in raw, str(target)
        updated = raw.replace("</head>", tag + "</head>", 1)
        assert updated.replace(tag, "", 1) == raw, "Existing HTML must remain intact"
        target.write_text(updated, encoding="utf-8")
    print("Mobile purchase path added:", len(targets), "pages; existing HTML preserved")


def ssd_guides(root):
    """Compare checkout totals without treating past observations as live prices."""
    from build_seo import GTM_HEAD, GTM_BODY
    from price_history import historical_block
    from picks import US, BR
    base='https://www.newestpicks.com/'
    sitemap=root/'sitemap.xml'
    xml=sitemap.read_text(encoding='utf8')
    for br in (False,True):
        def tr(pt,en):return pt if br else en
        route=tr('br/kingston-nv2-vs-nv3-1tb/','samsung-990-evo-plus-vs-kingston-nv3-1tb/')
        url=base+route
        home=tr('br/','')
        title=tr('Kingston NV2 ou NV3 de 1 TB? Compare o preço final','Samsung 990 EVO Plus vs Kingston NV3 1TB | Total Cost')
        desc=tr('Compare dois SSDs Kingston de 1 TB com frete e cupom. Veja preços registrados e confira o formato do NV3 antes de escolher.','Compare the Samsung 990 EVO Plus and Kingston NV3 at 1 TB. Check dated prices, then calculate the difference after shipping, tax and discounts.')
        intro=tr('Para trocar o SSD de um notebook, confirme no manual o comprimento aceito pelo suporte e a interface. O catálogo inclui versões 2230 e 2280 do NV3. O nome NV3 e a capacidade de 1 TB sozinhos não identificam a peça.','For a laptop upgrade, check the supported drive length and interface in the service manual first. The NV3 here is the 2280 model. If your device calls for a shorter 2230 drive, do not pick this one based on capacity alone.')
        example=tr('Um SSD de R$ 399 com R$ 32 de frete custa R$ 431. Outro de R$ 420 com entrega grátis e cupom de R$ 10 sai por R$ 410. O segundo economiza R$ 21.','A $95 drive with $12 shipping costs $107. A $105 drive with free shipping and a $5 coupon costs $100. With equal tax, the second option saves $7.')
        data=json.loads((root/home/'catalogo.json').read_text())
        rows={d['id' if br else 'asin']:d for d in (data if br else data['items'])}
        def render(route,title,desc,intro,example,pair,related):
            nonlocal xml
            url=base+route
            cards=[]
            calculations=[]
            for key in pair:
                d=rows[key]
                name=escape((BR if br else US)[key])
                if br and (d.get('store')!='amazon' or not d.get('affiliate')):raise ValueError(key)
                link='https://www.amazon.'+tr('com.br','com')+'/dp/'+key+'?tag='+tr('newestpicks-20','newestpicks20-20')
                detail=tr('/br/produto/'+key.lower()+'/','/product/'+key.lower()+'/')
                record=historical_block(d,br) if not (br and not d.get('date')) else ''
                fields=''.join(f'<label>{label}<input inputmode="decimal" autocomplete="off" placeholder="{hint}" maxlength="12"></label>' for label,hint in [(tr('Preço na loja','Item price'),tr('Ex. 399,90','e.g. 95.00')),(tr('Frete e taxas','Shipping and tax'),'0'),(tr('Cupom em reais','Discount in dollars'),'0')])
                cards.append(f"""<article><img src="{escape(d['img'])}" alt="{name}" width="120" height="92" referrerpolicy="no-referrer"><h2>{name}</h2>
                {record}<a class="buy" data-store="amazon" data-affiliate="true" data-product-id="{key}" href="{link}" target="_blank" rel="sponsored nofollow noopener">{tr('Ver na Amazon','View on Amazon')} ↗</a>
                <a href="{detail}">{tr('Detalhes do modelo','Model details')}</a>
                </article>""")
                calculations.append(f'<fieldset><legend>{name}</legend>{fields}<output></output></fieldset>')
            lang=tr('pt-BR','en-US')
            html=f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow">
            <title>{title}</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:image" content="{escape(rows[pair[1]]['img'])}">
            {GTM_HEAD}<script src="/affiliate-analytics.js" defer></script><link rel="stylesheet" href="/ssd-cost.css"><script src="/ssd-cost.js" defer></script></head>
            <body>{GTM_BODY}<main><a href="/{home}">NewestPicks</a> / {tr('Comparar modelos','Compare models')}<h1>{title}</h1>
            <p class="terms">{tr('Preços históricos. Confira o valor atual na loja. Podemos receber comissão pelos links de afiliado.','Historical prices. Check current prices at the store. As an Amazon Associate I earn from qualifying purchases.')}</p>
            <div class="pair">{''.join(cards)}</div><p>{intro}</p>
            <h2>{tr('Compare o total com frete e cupom','Compare totals after shipping and discounts')}</h2>
            <div class="pair inputs">{''.join(calculations)}</div><p id="result" role="status">{tr('Digite os dois preços para comparar.','Enter both prices to compare.')}</p>
            <h2>{tr('Faça as contas antes de comprar','Before you buy')}</h2><p>{example}</p>
            <p>{tr('Use o mesmo meio de pagamento nos dois anúncios. Se o preço já inclui o cupom, deixe o desconto em branco. Em caso de empate, compare prazo de entrega, garantia e vendedor.','Use the same payment method for both listings. If the price already includes a coupon, leave the discount blank. For a tie, compare delivery dates, warranty terms and seller.')}</p>
            <a href="/{related}">{tr('Mais opções','Explore more options')}</a> · <a href="/privacy/">{tr('Privacidade','Privacy')}</a></main></body></html>"""
            (root/route).mkdir(exist_ok=True)
            (root/route/'index.html').write_text(html,encoding='utf8')
            assert '<loc>'+url+'</loc>' not in xml
            xml=xml.replace('</urlset>',f'<url><loc>{url}</loc></url></urlset>')
        render(route,title,desc,intro,example,(tr('B0BBWH1R8H','B0DHLFWBQ1'),'B0DBR3DZWG'),tr('br/escolhas/ssd-interno-ou-externo/','electronics-deals/'))
        # Reuse the same checkout calculator with a separate buying decision per pair.
        category=tr('br/ofertas/informatica/','electronics-deals/')
        additional=[
         (True,'br/air-fryer-walita-62-vs-duplo-cesto/','Walita 6,2 L ou duplo cesto de 7,1 L?', 'Compare air fryers Walita de 110 V pelo espaço dos cestos, rotina de preparo e custo com frete.', 'B0D98VK8PP','B0DY2MB9WT','Para preparar uma porção grande, meça o espaço útil da base. Para peixe e batata em porções separadas, compare os dois cestos e confirme os controles disponíveis. Os 7,1 litros são a capacidade total. Confira a tensão de 110 V nas duas ofertas.', 'Se você cozinha duas receitas juntas só uma vez por mês, uma diferença de R$ 120 representa R$ 10 por uso do segundo cesto no primeiro ano.','br/ofertas/casa-e-cozinha/'),
         (True,'br/logitech-m170-vs-mx-master-3s/','Logitech M170 ou MX Master 3S?', 'Escolha um mouse para trabalhar em casa ou levar na mochila. Confira conexão, espaço e preço final dos dois Logitech.', 'B0BPP8DRKL','B0FNV6GP6K','Para trabalhar em dois lugares, confira as portas livres no notebook e qual receptor acompanha cada anúncio. Para planilhas largas, veja se a rolagem horizontal do MX Master 3S faz diferença no aplicativo que você usa. Teste o alcance do polegar antes de escolher pelo número de botões.', 'Some o adaptador se o notebook só tem USB-C e o receptor exige USB-A. Um mouse de R$ 65 com adaptador de R$ 35 custa R$ 100 antes do frete.',category),
         (False,'kitchenaid-artisan-vs-bowl-lift/','KitchenAid Artisan 5 qt vs 5.5 qt bowl-lift','Compare two KitchenAid stand mixers by cabinet clearance, batch size, accessories and delivered cost.','B0000635XA','B0G8HN99MK','Measure the clearance under your cabinets with room to remove the bowl. The Artisan needs space to tilt the head. With the bowl-lift model, check the height and the space needed to lower and remove the bowl. For bread, compare the dough limits in each manual before choosing by volume.', 'An extra half quart adds 10% to the nominal capacity of a 5 qt bowl. That does not establish a 10% increase in dough weight. Count the cost of replacing any incompatible spare bowls.','kitchen-deals/'),
         (False,'owala-32-vs-hydrojug-40-refills/','Owala 32 oz vs HydroJug 40 oz for a full shift','Count refills for an 80 oz shift and compare the delivered cost of the Owala FreeSip and HydroJug Traveler.','B085DVNHHK','B0CQVWW5QK','For an 80 oz day with one refill at lunch, two full 40 oz bottles cover the shift. Two 32 oz fills leave 16 oz to find elsewhere. If you pass a fountain throughout the day, try the smaller bottle in your bag and check lid clearance before paying for more capacity.', 'A $32 bottle that needs an $8 holder costs as much as a $40 bottle that fits your existing holder. Measure the base and the narrowest point of your holder.','shopping/water-bottles/')]
        for region,slug,heading,summary,first,second,advice,math,related in additional:
            if region==br:
                render(slug,heading,summary,advice,math,(first,second),related)
    sitemap.write_text(xml,encoding='utf8')
    (root/'ssd-cost.css').write_text("""
*{box-sizing:border-box}body{margin:0;background:#f4f8f5;color:#143a31;font:16px/1.5 system-ui}main{max-width:940px;margin:auto;padding:22px}h1,h2{line-height:1.16}h1{font-size:clamp(28px,4vw,42px)}h2{font-size:21px}a{color:#075f50;font-weight:650}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}article{background:white;border:1px solid #cbded6;border-radius:18px;padding:18px;display:flex;flex-direction:column;gap:10px}img{object-fit:contain;align-self:center}article h2{margin:0}.buy,#result{padding:12px;border-radius:10px;background:#075f50;color:white;text-align:center;text-decoration:none;font-weight:700}fieldset{margin:auto 0 0;padding:10px 0 0;border:0;min-width:0}legend{font-weight:700;padding-top:14px}label{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;gap:4px}input{width:46%;padding:10px;font:inherit;border:1px solid #91aaa0;border-radius:8px}output{font-weight:bold}.np-record>*{margin-right:8px}small{display:block}main .terms{font-size:13px;color:#485f55;line-height:1.35}
.pair article{min-width:0}
.pair .buy{margin-top:auto;min-height:44px;background:#ffd454;color:#183229;display:grid;place-items:center;line-height:1.2}
.pair article>a:last-child{text-align:center;font-size:14px}
.inputs fieldset{margin:0;background:white;padding:12px;border:1px solid #d6e4da;border-radius:12px}
.inputs legend{padding:4px 10px;background:#e6f3eb;border-radius:6px;max-width:100%}
@media(max-width:680px){
 .inputs{grid-template-columns:1fr}main{padding:14px}
 h1{font-size:25px;margin:10px 0}
 .pair{gap:9px}.pair article{padding:10px;gap:8px;border-radius:12px}
 .pair article h2{font-size:16px;overflow-wrap:anywhere}
 .pair img{width:100%;max-width:112px;height:84px}
 .pair .buy{font-size:14px;padding:8px 4px}
 .pair .np-record{font-size:14px}.pair .np-record small{font-size:12px;line-height:1.3}
 .pair article>a:last-child{font-size:13px;line-height:1.2;min-height:34px;display:grid;place-items:center}
}
""",encoding='utf8')
    (root/'ssd-cost.js').write_text(r"""
(()=>{
 const br=document.documentElement.lang==='pt-BR', tr=(p,e)=>br?p:e;
 const money=new Intl.NumberFormat(document.documentElement.lang,{style:'currency',currency:tr('BRL','USD')});
 const fmt=n=>money.format(n/100), cards=[...document.querySelectorAll('.inputs fieldset')], result=document.querySelector('#result'), prompt=result.textContent;
 function cents(raw){
   if(!/^[0-9]{1,8}([.,][0-9]{1,2})?$/.test(raw))return NaN;
   const [whole,part='']=raw.split(/[.,]/);
   return Number(whole)*100+Number(part.padEnd(2,'0'));
 }
 function total(card){
   const values=[...card.querySelectorAll('input')].map(i=>i.value.trim());
   const [price,fees,discount]=values.map((v,i)=>i&&!v?0:cents(v));
   const sum=price+fees-discount, valid=Number.isFinite(sum)&&price>0&&discount<=price;
   card.querySelector('output').textContent=valid?'Total · '+fmt(sum):values.some(Boolean)?tr('Confira os valores. Use 399,90 sem separador de milhar.','Check amounts. Use 399.90 without thousands separators.'):'';
   return valid?sum:NaN;
 }
 document.addEventListener('input',()=>{
   const [a,b]=cards.map(total);
   result.textContent=!Number.isFinite(a+b)?prompt:a===b?tr('Mesmo custo final','Same total')+' · '+fmt(a):cards[a<b?0:1].querySelector('legend').textContent+tr(' custa ',' costs ')+fmt(Math.abs(a-b))+tr(' a menos.',' less.');
 });
})();
""",encoding='utf8')

if __name__ == "__main__":
    entries = json.loads((ROOT / "youtube-videos.json").read_text(encoding="utf-8"))
    print("YouTube video sections:", apply(Path(sys.argv[1]), entries))

    from price_pages import add_pages
    add_pages(Path(sys.argv[1]))
    print("Pinterest web tracking pages:", apply_pinterest(Path(sys.argv[1])))
    optimize_public_assets(Path(sys.argv[1]))
    add_mobile_purchase_path(Path(sys.argv[1]))
    from storefront_build import finish
    finish(Path(sys.argv[1]))
    from choices import build
    build(Path(sys.argv[1]))
    from model_pages import publish
    publish(Path(sys.argv[1]))

    for directory in ("", "br"):
        guide = Path(directory) / "llms.txt"
        (Path(sys.argv[1]) / guide).write_bytes((ROOT / guide).read_bytes())

    # Check local destinations and expose the most specific directory to readers.
    public = Path(sys.argv[1])
    for guide in (public / "llms.txt", public / "br/llms.txt"):
        for target in re.findall(r'\]\(https://www\.newestpicks\.com/([^)]*)\)', guide.read_text(encoding="utf-8")):
            destination = public / target
            if destination.is_dir():
                destination = destination / "index.html"
            if not destination.is_file():
                raise ValueError(f"Broken link in {guide}: {target}")

    for page in public.rglob("index.html"):
        prefix = "/br" if page.relative_to(public).parts[0] == "br" else ""
        link = f'<link rel="describedby" href="{prefix}/llms.txt" type="text/plain">'
        html = page.read_text(encoding="utf-8")
        if "</head>" in html and link not in html:
            page.write_text(html.replace("</head>", link + "</head>", 1), encoding="utf-8")

    ssd_guides(public)
    from market_tools import publish as publish_market_tools
    publish_market_tools(public)
    from price_boards import publish as publish_boards
    publish_boards(public)
    # Short, market-specific paths to existing shopping decisions.
    bottles = "comparisons/owala-freesip-vs-hydrojug-traveler/"
    audio = "comparisons/airpods-pro-3-vs-beats-solo-4/"
    calc = "amazon-deal-calculator/"
    guide = "blog/how-to-use-amazon-coupons/"
    coffee="blog/single-serve-coffee-maker-cost-guide/"
    meta = {
        coffee: ("How Much Should You Spend on a Coffee Maker?", "Work out your machine budget after pods, discounts and filters. Compare a $50 brewer with an $80 option and see how cup costs change the answer."),
        bottles: ("Owala vs HydroJug: 24 oz FreeSip or 40 oz Traveler?", "For 64 oz between breakfast and dinner, the FreeSip needs two refills and the Traveler needs one. Compare lid design and how much water you carry."),
        audio: ("AirPods Pro 3 vs Beats Solo 4: ANC, Fit and Wired Audio", "AirPods Pro 3 offer active noise cancellation. Beats Solo 4 connect by USB-C or 3.5 mm cable. Compare them for flights, commuting and desk work."),
        calc: ("Amazon Coupon Calculator for Shipping and Unit Prices", "Enter a percentage or dollar discount and shipping to estimate your total before tax. Compare pack sizes and see when shipping cancels the savings."),
        guide: ("How to Use Amazon Coupons and Fix Missing Discounts", "Learn when to clip a coupon or enter a promo code, then check the seller, size and qualifying subtotal if the discount is missing at checkout."),
    }
    examples = {
        coffee: """<h2>Start with a first-year budget</h2>
<p>For a $250 first-year limit and one 50-cent pod per day, reserve $182.50 for pods. That leaves <strong>$67.50 for the machine</strong> before tax, filters and cleaning supplies. A $50 brewer fits with $17.50 left. An $80 brewer needs at least $12.50 off just to meet the limit.</p>
<p>With a 20% coupon on the $80 brewer, you pay $64. Add $6 delivery and the first-year total becomes $252.50. Check whether the coupon applies to that exact color and seller.</p>
<h2>When is a pricier brewer worth it?</h2>
<p>If one brewer costs $30 more but accepts coffee that saves 15 cents per cup, it breaks even at 200 cups. At two cups per day that takes 100 days. If both machines use the same pods, that saving disappears.</p>
<p><a href="/coffee-cost-calculator/">Calculate your cost per cup</a> · <a href="/amazon-deal-calculator/">Check the delivered price</a></p>""",
        bottles: """<h2>HydroJug vs Owala by refill stops</h2>
<p>Choose the 40 oz Traveler if a long stretch between fountains makes the extra capacity useful. For frequent stops, the 24 oz FreeSip reduces the amount you carry when full. If you are considering the 32 oz FreeSip, the difference depends on your goal.</p>
<label for="np-water">Water to carry over the day (fl oz)</label>
<input style="width:7em;padding:10px;font-size:16px" id="np-water" type="number" min="1" max="500" step="1" value="64">
<output style="display:block;margin:12px 0;font-weight:700" id="np-stops" for="np-water">Refills for 64 oz · Owala 24 oz — 2 · Owala 32 oz — 1 · HydroJug 40 oz — 1</output>
<script>(()=>{const q=document.getElementById('np-water'),out=document.getElementById('np-stops');q.addEventListener('input',()=>{const n=q.valueAsNumber;out.textContent=Number.isInteger(n)&&n>0&&n<=500?'Refills for '+n+' oz · '+[24,32,40].map(c=>(c===40?'HydroJug ':'Owala ')+c+' oz — '+(Math.ceil(n/c)-1)).join(' · '):'Enter a whole number from 1 to 500.'})})();</script>
<h2>How many refills for 64 oz?</h2>
<p>Start with a full bottle and count only the times you refill it. For a 64 fl oz day, the 24 oz FreeSip takes two refills (24 + 24 + 16). The 40 oz Traveler takes one (40 + 24). This example assumes no ice.</p>
<p><strong>One stop at lunch?</strong> Two full FreeSips give you 48 oz, so you would need another 16 oz later. If your desk has a nearby fountain, the smaller bottle saves space and lets you sip through a straw or tilt to drink.</p>
<p>Check the lids on the <a href="https://owalalife.com/products/freesip">Owala FreeSip</a> and <a href="https://www.thehydrojug.com/products/courtyard-40oz-traveler">HydroJug Traveler</a> before choosing a size.</p>""",
        audio: """<h2>Which works better on a flight?</h2>
<p><strong>Seatback screen with a standard 3.5 mm jack?</strong> Beats Solo 4 plug straight in with the audio cable. AirPods Pro 3 need a Bluetooth source, such as a compatible transmitter, for that same jack.</p>
<p><strong>Listening on your phone?</strong> If engine noise is your main concern and you like an in-ear seal, choose AirPods Pro 3 for active noise cancellation. For a desk setup with wired USB-C audio and an on-ear fit, choose Solo 4.</p>
<p>Check the <a href="https://support.apple.com/en-us/125135">AirPods Pro 3 specifications</a> and <a href="https://www.beatsbydre.com/headphones/solo4-wireless/">Beats Solo 4 connection options</a>.</p>""",
        calc: """<h2>When does shipping cancel a 20% coupon?</h2>
<p>Try this example with two packs of the same item. A $30 pack of 12 drops to $24 after a 20% coupon. Add $6 shipping and the total returns to $30, or $2.50 each before tax.</p>
<p>A $19 pack of eight with free shipping costs about $2.38 each. The larger pack needs to cost less than $28.50 delivered to win on unit price. That means shipping must be below $4.50 after the coupon.</p>""",
        guide: """<h2>Why did the coupon disappear at checkout?</h2>
<p><strong>After changing the size or color?</strong> Reopen the exact variant in your cart and check the seller and coupon terms. A different listing may have a different offer.</p>
<p><strong>After adding more items?</strong> Count only eligible items toward the minimum. For example, a $5 offer on $25 of qualifying items will not trigger with $22 eligible and $8 unrelated, even though the cart totals $30.</p>
<p><strong>Before placing the order</strong>, check the final discount line. In this example, adding a qualifying $3 item would bring the eligible subtotal to $25 and reduce it to $20 if the offer applies. Check any shipping change too.</p>"""
    }
    routes = {
        coffee:[("Estimate cost per cup","coffee-cost-calculator/"),("Check brewer prices","price-checks/")],
        "coffee-cost-calculator/":[("Set a brewer budget",coffee)],
        "electronics-deals/":[("Samsung vs Kingston SSD","samsung-990-evo-plus-vs-kingston-nv3-1tb/")],
        "": [("Shop coupons","amazon-coupons/"),("Under $25","deals-under-25/"),("Shop by video","videos/")],
        "br/": [("Ver cupons","br/cupons/"),("Comparar preços","br/comparar-precos/"),("Vi no vídeo","br/videos/")],
        calc: [("Find Amazon coupons","amazon-coupons/"),("Check coupon rules",guide)],
        guide: [("Browse coupons","amazon-coupons/"),("Calculate savings",calc)],
        "amazon-coupons/":[("Check unit price",calc),("How to apply a coupon",guide)],
        "br/cupons/":[("Calcular preço final","br/comparar-precos/"),("Como aplicar o cupom","br/guias/como-usar-cupons-amazon/")],
        "br/comparar-precos/":[("Ver cupons","br/cupons/"),("Comparar lojas","br/guias/comparar-amazon-mercado-livre/")],
        bottles:[("Compare the 32 oz Owala instead","choose/owala-32-vs-hydrojug-40/"),("FreeSip review","reviews/owala-freesip-review/")],
        audio:[("Compare more headphones","shopping/headphones-earbuds/"),("Commute guide","blog/headphones-for-commuting-and-travel/")],
        "videos/":[("Compare 1 TB SSDs","samsung-990-evo-plus-vs-kingston-nv3-1tb/"),("Find a model","models/"),("Compare options","choose/")],
        "br/videos/":[("Comparar SSDs","br/kingston-nv2-vs-nv3-1tb/"),("Buscar por modelo","br/modelos/"),("Comparar opções","br/escolhas/")],
        "kitchen-deals/":[("Compare KitchenAid mixers","kitchenaid-artisan-vs-bowl-lift/")],
        "shopping/water-bottles/":[("Plan refills for a shift","owala-32-vs-hydrojug-40-refills/"),("FreeSip vs Traveler",bottles)],
        "shopping/headphones-earbuds/":[("AirPods Pro 3 vs Beats Solo 4",audio)],
        "br/ofertas/casa-e-cozinha/":[("Walita 6,2 ou 7,1 L?","br/air-fryer-walita-62-vs-duplo-cesto/"),("Air fryer de 4 ou 6 L?","br/escolhas/air-fryer-4-ou-6-litros/"),("Custo do café","br/custo-do-cafe/")],
        "br/ofertas/informatica/":[("M170 ou MX Master 3S?","br/logitech-m170-vs-mx-master-3s/"),("NV2 ou NV3?","br/kingston-nv2-vs-nv3-1tb/"),("SSD interno ou externo?","br/escolhas/ssd-interno-ou-externo/"),("ABNT2 ou americano?","br/escolhas/teclado-abnt2-ou-americano/")],
    }
    for route in ("",calc,"amazon-coupons/","electronics-deals/","kitchen-deals/"):
        routes[route].insert(0,("Price checks","price-checks/"))
    for route in ("br/","br/comparar-precos/","br/cupons/"):
        routes[route].insert(0,("Preços registrados","br/precos-registrados/"))
    # Both homepages already have direct links in the masthead and recommendation shelf.
    for key in ('', 'br/'):
        routes.pop(key)
    for route, links in routes.items():
        file = public / route / "index.html"
        html = file.read_text(encoding="utf-8")
        changed="2026-12-21" if route in (coffee,bottles,audio) else "2026-12-20"
        if route in meta:
            title, desc = meta[route]
            section = '<section class="panel np-example">'+examples[route]+'</section>'
            if route == coffee:
                pos=html.index('</h1>')+5
                html=re.sub(r'("dateModified":\s*")[0-9-]+',lambda m:m[1]+changed,html)
                html=re.sub(r'(<h1[^>]*>).*?</h1>',lambda m:m[1]+escape(title)+'</h1>',html,count=1,flags=re.S)
                pos=html.index('</section>',html.index('id="product-picks"'))+len('</section>')
            elif route == calc:
                pos = html.index('<section class="panel calculator-checklist">')
            else:
                pos = html.index('</section>',html.index('class="panel search-answer"'))+len('</section>')
                html = re.sub(r'("dateModified":\s*")[0-9-]+',lambda m:m[1]+changed,html)
            html = html[:pos]+section+html[pos:]
            for field, value in (("title",title),("description",desc)):
                if field=="title":
                    html=re.sub(r'<title>.*?</title>', '<title>'+escape(value)+'</title>',html,count=1)
                html=re.sub(r'(<meta (?:name|property)="(?:og:|twitter:)?'+field+r'" content=")[^"]*"',lambda m:m[1]+escape(value)+'"',html)
        items = "".join(f'<a data-np-shortcut="{dest}" href="/{dest}">{label}</a>' for label,dest in links if (public/dest/"index.html").exists())
        label = "Atalhos de compra" if route.startswith("br/") else "Shopping shortcuts"
        nav = f'<div role="navigation" class="np-shortcuts" aria-label="{label}">{items}</div>'
        style = '<style>.np-shortcuts{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:12px 0;flex-basis:100%;padding:0;background:transparent}.np-shortcuts a[data-np-shortcut]{display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:38px;max-width:100%;padding:7px 13px;background:#fff;color:#155542;border:1px solid #bfd4c9;border-radius:20px;font:600 13px/1.35 system-ui;text-decoration:none;text-align:center;white-space:normal}.np-shortcuts a[data-np-shortcut]:is(:hover,:focus-visible){background:#e2f2e9;border-color:#54826e}.np-shortcuts a:focus-visible{outline:2px solid #155542;outline-offset:2px}body .hero:has(.np-shortcuts){padding:clamp(16px,2.4vw,26px)}.hero .np-shortcuts+p:last-child{margin:12px 0 0}@media(max-width:540px){.np-shortcuts a[data-np-shortcut]{min-height:44px;flex:1 1 135px}}</style>'
        html=html.replace('</head>',style+'</head>',1)
        if route in (audio,bottles,coffee):
            pos=html.index('</section>',html.index('id="product-picks"'))+len('</section>')
        elif route==calc:
            pos=html.index('<section class="np-more">')
        elif route in ('amazon-coupons/','br/cupons/'):
            pos=html.rindex('</main>')
        else:
            pos=html.index('</h1>')+len('</h1>')
        html=html[:pos]+nav+html[pos:]
        file.write_text(html,encoding="utf-8")

    # Keep lastmod aligned with the dated examples.
    sitemap_file = public / 'sitemap.xml'
    xml = sitemap_file.read_text(encoding='utf-8')
    for route in meta:
        loc = '<loc>https://www.newestpicks.com/'+route+'</loc>'
        start = xml.index(loc)+len(loc)
        end = xml.index('</url>',start)
        tail = re.sub(r'<lastmod>.*?</lastmod>', '', xml[start:end])
        xml = xml[:start]+'<lastmod>'+('2026-12-21' if route in (coffee,bottles,audio) else '2026-12-20')+'</lastmod>'+tail+xml[end:]
    sitemap_file.write_text(xml,encoding='utf-8')

    from commercial_finds import publish as publish_commercial_finds
    publish_commercial_finds(public)
