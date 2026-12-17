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
PINTEREST_JS = "(function(){\n'use strict';\nconst TAG='2612824709918', KEY='np_pinterest_consent_v1';\nconst br=document.documentElement.lang.toLowerCase().startsWith('pt');\nconst tr=(pt,en)=>br?pt:en;\nlet enabled=false, lastRoute='', lastSearch='', searchTimer;\nfunction choice(){try{return localStorage.getItem(KEY)}catch(e){return null}}\nfunction store(v){try{localStorage.setItem(KEY,v)}catch(e){}}\nfunction track(name,data={}){if(enabled&&choice()==='yes'&&!navigator.globalPrivacyControl&&typeof window.pintrk==='function')window.pintrk('track',name,data);}\nfunction route(){\n if(!enabled)return;\n const h=location.hash.slice(1), path=h.split('?')[0], id=(path.match(/^\\/(?:deal|produto)\\/([A-Z0-9]+)$/)||[])[1];\n const key=location.pathname+(path.startsWith('/')?path:'');\n if(key!==lastRoute){lastRoute=key;track('pagevisit',id?{line_items:[{product_id:id}]}:{});if(id)track('viewcontent',{line_items:[{product_id:id}]});if(path.startsWith('/category/'))track('viewcategory');}\n const q=new URLSearchParams(h.split('?')[1]||'').get('q')||'';\n if(q&&q!==lastSearch){lastSearch=q;track('search');}else if(!q)lastSearch='';\n}\nfunction start(){\n if(enabled||navigator.globalPrivacyControl||choice()!=='yes')return;\n enabled=true;\n if(!window.pintrk){\n   window.pintrk=function(){window.pintrk.queue.push(Array.prototype.slice.call(arguments))};\n   window.pintrk.queue=[];window.pintrk.version='3.0';\n   const script=document.createElement('script');script.async=true;script.src='https://s.pinimg.com/ct/core.js';document.head.appendChild(script);\n   window.pintrk('load',TAG);\n }\n window.pintrk('page');route();\n}\nconst panel=document.createElement('section');\npanel.setAttribute('aria-label',tr('Preferências do Pinterest','Pinterest preferences'));\npanel.style.cssText='position:fixed;bottom:16px;right:16px;left:auto;width:min(360px,calc(100vw - 32px));z-index:10000;background:#fff;color:#172d23;border:1px solid #c5d6cc;border-radius:12px;box-shadow:0 4px 24px #0002;padding:14px;font:14px/1.45 system-ui,sans-serif;box-sizing:border-box';\nconst message=document.createElement('p');message.style.margin='0 0 10px';message.textContent=tr('Podemos usar a tag do Pinterest para medir visitas e cliques e melhorar anúncios? A escolha é opcional.','May we use the Pinterest tag to measure visits and clicks and improve ads? This is optional.');panel.appendChild(message);\nconst privacy=document.createElement('a');privacy.href='/privacy/#pinterest-web-tracking';privacy.textContent=tr('Privacidade','Privacy');privacy.style.cssText='color:#075740;display:inline-flex;align-items:center;min-height:44px;margin-bottom:4px';panel.appendChild(privacy);\nconst actions=document.createElement('div');actions.style.cssText='display:flex;gap:8px;flex-wrap:wrap';panel.appendChild(actions);\nfunction button(label,yes){const b=document.createElement('button');b.type='button';b.textContent=label;b.style.cssText='flex:1;min-height:44px;padding:8px 12px;border:1px solid #075740;border-radius:8px;font:inherit;cursor:pointer;'+(yes?'background:#075740;color:white;':'background:white;color:#075740;');b.addEventListener('click',()=>{store(yes?'yes':'no');panel.hidden=true;if(yes)start();else if(enabled){enabled=false;location.reload();}});actions.appendChild(b);}\nbutton(tr('Recusar','Decline'),false);button(tr('Aceitar','Accept'),true);\npanel.hidden=!!choice()||!!navigator.globalPrivacyControl;document.body.appendChild(panel);\nconst prefs=document.createElement('button');prefs.type='button';prefs.textContent=tr('Preferências do Pinterest','Pinterest preferences');prefs.style.cssText='border:0;background:transparent;color:inherit;text-decoration:underline;cursor:pointer;font:inherit;min-height:44px;padding:6px 0';\nprefs.addEventListener('click',()=>{if(!navigator.globalPrivacyControl)panel.hidden=false;});(document.querySelector('footer')||document.body).appendChild(prefs);\nwindow.addEventListener('hashchange',route);\ndocument.addEventListener('click',function(ev){\n const a=ev.target.closest('a[href]');if(a){try{const u=new URL(a.href);const host=u.hostname.toLowerCase();const amazon=(host==='amazon.com'||host==='www.amazon.com'||host==='amazon.com.br'||host==='www.amazon.com.br')&&['newestpicks20-20','newestpicks-20','npusseo-20','npusfb-20','npusig-20','npusyt-20','npuspin-20','npusthreads-20','npbrseo-20','npbrfb-20','npbrig-20','npbryt-20','npbrpinv-20','npbrthreads-20'].includes(u.searchParams.get('tag'));const ml=host==='meli.la'&&a.rel.split(/\\s+/).includes('sponsored');if(amazon||ml){const asin=(u.pathname.match(/\\/dp\\/([A-Z0-9]{10})/)||[])[1];track('affiliate_click',asin?{line_items:[{product_id:asin}]}:{});}}catch(e){}}\n const b=ev.target.closest('[data-save]');if(b&&b.getAttribute('aria-pressed')!=='true'&&b.dataset.save)track('addtowishlist',{line_items:[{product_id:b.dataset.save}]});\n},true);\ndocument.addEventListener('input',function(ev){if(!br||ev.target.id!=='q')return;clearTimeout(searchTimer);searchTimer=setTimeout(()=>{const q=ev.target.value.trim();if(q&&q!==lastSearch){lastSearch=q;track('search');}else if(!q)lastSearch='';},800);});\nstart();\n})();"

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
   if(live||d.historicalPromo)add('offer:reported');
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
 const alt={...f,offer:'all',priced:false,countOnly:true};
 const count=filterCatalog(items,alt).length;
 if(!strict)return '';
 const next=new URLSearchParams(p);
 if(f.cat)next.set('cat',f.cat);
 next.delete('offer');next.delete('priced');next.delete('page');
 const href='#'+(path==='/saved'?'/saved':'/all')+(next.size?'?'+next:'');
 return '<div class="panel"><p><strong>No matching currently verified offers.</strong> Historical prices and discounts are not current offers. You can keep your category, budget and discount filters and include previously recorded prices.</p><p><a class="chip" data-filter-nav href="'+E(href)+'">Include historical prices ('+count+' products)</a></p></div>';
}
function filterControls(f,path,p){""",1)
    old="No products match these combined filters. <a data-filter-nav href="
    assert old in source
    source=source.replace(":'<p class=\"empty\">No products match these combined filters.",":historicalRecovery(filters,path,p,isSaved?products.filter(d=>saved.has(d.asin)):products)+'<p class=\"empty\">No products match these combined filters.",1)
    # Avoid false zero counts before the complete snapshot arrives.
    source=source.replace("catalogFailed?'Full catalog unavailable — retrying':'Loading full catalog…'","catalogFailed?'Full catalog unavailable — retrying':'Loading full catalog…'",1)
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
    old="let ds=rows.filter(d=>(!q||norm(d.t+' '+d.cat).includes(q))&&(!s||d.store===s)&&(!c||d.cat===c)&&(!p||(d.price&&d.price<=p*100))&&(!min||discountOf(d)>=min)&&(!priced||!!d.price)&&(!onlySaved||saved.has(d.id)));"
    assert old in brsource
    brsource=brsource.replace(old,"let ds=matchBR(rows,{q,s,c,p,min,priced});refreshFacets({q,s,c,p,min,priced});",1)
    anchor="function filter(){"
    assert anchor in brsource
    brsource=brsource.replace(anchor,"""let fullBR=false,failedBR=false;
function matchBR(items,f){
 const words=norm(f.q||'').trim().split(/\\s+/).filter(Boolean);
 return items.filter(d=>words.every(w=>norm(d.t+' '+d.cat+' '+d.id).includes(w))&&(!f.s||d.store===f.s)&&(!f.c||d.cat===f.c)&&(!f.p||(Number.isInteger(d.price)&&d.price>0&&d.price<=f.p*100))&&(!f.min||discountOf(d)>=f.min)&&(!f.priced||(Number.isInteger(d.price)&&d.price>0))&&(!onlySaved||saved.has(d.id)));
}
function refreshFacets(f){
 if(fullBR){
  const select=$('cat'),chosen=select.value;
  const categories=[...new Set(rows.map(d=>d.cat).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'pt-BR'));
  for(const cat of categories)if(![...select.options].some(o=>o.value===cat)){const o=new Option(cat,cat);select.add(o);}
  select.value=chosen;
 }
 for(const [id,k] of [['store','s'],['cat','c'],['budget','p'],['min','min']]){
  const select=$(id);
  for(const o of select.options){
   if(!o.dataset.label)o.dataset.label=o.textContent;
   const v=(k==='p'||k==='min')?Number(o.value):o.value;
   o.textContent=o.dataset.label+' ('+(fullBR?matchBR(rows,{...f,[k]:v}).length:'…')+')';
  }
 }
}
"""+anchor,1)
    old="$('count').textContent=Math.min(limit,ds.length)+' de '+ds.length+' produtos';$('load-more').hidden=ds.length<=limit;$('empty').hidden=!!ds.length;"
    assert old in brsource
    brsource=brsource.replace(old,"$('count').textContent=fullBR?Math.min(limit,ds.length)+' de '+ds.length+' produtos':failedBR?'Catálogo completo indisponível; tentando novamente…':'Carregando todos os produtos…';$('load-more').hidden=ds.length<=limit;$('empty').hidden=!!ds.length||!fullBR;if(fullBR&&!ds.length)$('empty').textContent='Nenhum produto corresponde a estes filtros. Altere a loja, categoria, orçamento ou desconto, ou use Limpar filtros.';",1)
    old="fetch('/br/catalogo.json').then(r=>{if(!r.ok)throw Error('catalog');return r.json()}).then(ds=>{if(Array.isArray(ds)){rows=ds;renderFeatured();route();}}).catch(()=>{});"
    assert old in brsource
    brsource=brsource.replace(old,"function loadBR(){fetch('/br/catalogo.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error('catalog');return r.json()}).then(ds=>{if(!Array.isArray(ds)||!ds.length)throw Error('catalog');rows=ds;fullBR=true;failedBR=false;renderFeatured();route();}).catch(()=>{failedBR=true;filter();setTimeout(loadBR,15000);});}loadBR();",1)
    # Bind native select change events explicitly; keep live search input.
    old="for(const id of ['q','store','cat','budget','sort','min','priced'])$(id).addEventListener('input',"
    assert old in brsource
    brsource=brsource.replace(old,"for(const id of ['q','store','cat','budget','sort','min','priced'])$(id).addEventListener(id==='q'?'input':'change',",1)
    market.write_text(brsource,encoding="utf-8")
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
    js = "(function(){\n'use strict';\nconst mobile=window.matchMedia('(max-width: 760px)');\nconst isBR=/^\\/br\\/?$/.test(location.pathname);\nlet frame=0, currentKey='', shownKey='', viewedKey='', original=null, bar=null, link=null;\nfunction detail(){\n const staticId=(location.pathname.match(/^\\/product\\/([a-z0-9]{10})\\/?$/i)||[])[1];\n const usId=(location.hash.match(/^#\\/product\\/([a-z0-9]{10})(?:[/?]|$)/i)||[])[1];\n const brId=(location.hash.match(/^#\\/produto\\/([A-Za-z0-9_-]{1,80})(?:[/?]|$)/)||[])[1];\n if(isBR&&brId){const root=document.getElementById('br-detail');if(root&&!root.hidden)return {root,id:brId,market:'BR'};}\n if(staticId)return {root:document.querySelector('main')||document.body,id:staticId.toUpperCase(),market:'US'};\n if(usId){const root=document.querySelector('.detailgrid');if(root)return {root,id:usId.toUpperCase(),market:'US'};}\n // Storefront detail routes vary; scope strictly to a single product panel.\n if(!isBR&&location.hash.startsWith('#/')){const root=document.querySelector('.detailgrid');if(root){const a=root.querySelector('a[href*=\"amazon.com/dp/\"]');const id=a&&(new URL(a.href).pathname.match(/^\\/dp\\/([A-Z0-9]{10})/i)||[])[1];if(id)return {root,id:id.toUpperCase(),market:'US'};}}\n return null;\n}\nfunction merchant(a, d){\n try{const u=new URL(a.href);if(u.protocol!=='https:')return null;\n const h=u.hostname.toLowerCase();const asin=(u.pathname.match(/^\\/dp\\/([A-Z0-9]{10})(?:\\/|$)/i)||[])[1];\n if(d.market==='US'&&['www.amazon.com','amazon.com'].includes(h)&&asin&&asin.toUpperCase()===d.id.toUpperCase()&&u.searchParams.has('tag')&&a.relList.contains('sponsored'))return 'Amazon';\n if(d.market==='BR'&&['www.amazon.com.br','amazon.com.br'].includes(h)&&asin&&asin.toUpperCase()===d.id.toUpperCase()&&u.searchParams.has('tag')&&a.relList.contains('sponsored'))return 'Amazon';\n if(d.market==='BR'&&a.dataset.store==='ml'&&(h==='meli.la'||h==='mercadolivre.com.br'||h.endsWith('.mercadolivre.com.br')))return 'Mercado Livre';\n }catch(_){}return null;\n}\nfunction send(name,d,extra){try{if(typeof window.gtag==='function')window.gtag('event',name,{send_to:'G-T8EWC5BSV9',market:d.market,product_id:d.id,page_path:location.pathname,transport_type:'beacon',...extra});}catch(_){}}\nfunction hide(){if(bar)bar.hidden=true;document.body.classList.remove('np-mobile-buy-visible');}\nfunction ensure(){if(bar)return;\n bar=document.createElement('aside');bar.id='np-mobile-buy';bar.hidden=true;bar.setAttribute('aria-label',isBR?'Compra na loja':'Shop at retailer');\n const note=document.createElement('span');note.className='np-buy-note';\n link=document.createElement('a');link.className='np-buy-link';\n bar.append(note,link);document.body.appendChild(bar);\n link.addEventListener('click',e=>{if(e.isTrusted===true&&currentKey){const d=detail();if(d)send('np_sticky_cta_click',d,{cta_position:'mobile_sticky'});}});\n}\nfunction update(){\n frame=0;\n const d=detail();if(!d){currentKey='';original=null;hide();return;}\n const candidates=[...d.root.querySelectorAll('a[href]')].filter(a=>!a.closest('#np-mobile-buy')&&merchant(a,d)&&a.getClientRects().length);\n const a=candidates.find(a=>a.classList.contains('buy')||a.classList.contains('merchant'))||candidates[0];\n if(!a){hide();return;}\n original=a;const store=merchant(a,d);currentKey=d.market+':'+d.id;\n if(viewedKey!==currentKey){viewedKey=currentKey;send('np_product_detail_view',d,{retailer:store});}\n const r=a.getBoundingClientRect();const inView=r.bottom>0&&r.top<window.innerHeight-12;\n const focused=document.activeElement;\n if(!mobile.matches||inView||!store||(focused&&focused.matches('input,textarea,select,[contenteditable=\"true\"]'))){hide();return;}\n ensure();\n // Use the existing destination, not a newly generated affiliate URL.\n if(link.href!==a.href)link.href=a.href;\n for(const attr of ['rel','target','data-store','data-affiliate']){if(a.hasAttribute(attr))link.setAttribute(attr,a.getAttribute(attr));else link.removeAttribute(attr);}\n const label=isBR?'Conferir na '+store:'Check price on '+store;\n const text=bar.querySelector('.np-buy-note');\n const disclosure=isBR?(a.relList.contains('sponsored')?'Link de afiliado · confira o valor na loja':'Confira o valor na loja'):'Paid link · verify current price';\n if(text.textContent!==disclosure)text.textContent=disclosure;\n if(link.textContent!==label)link.textContent=label;\n bar.hidden=false;document.body.classList.add('np-mobile-buy-visible');\n if(shownKey!==currentKey){shownKey=currentKey;send('np_sticky_cta_view',d,{retailer:store});}\n}\nfunction schedule(){if(!frame)frame=requestAnimationFrame(update);}\nwindow.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule,{passive:true});\nwindow.addEventListener('hashchange',schedule);document.addEventListener('focusin',schedule);document.addEventListener('focusout',schedule);\nnew MutationObserver(records=>{if(records.some(r=>!bar||!bar.contains(r.target)))schedule();}).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden']});\nschedule();\n})();"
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

if __name__ == "__main__":
    entries = json.loads((ROOT / "youtube-videos.json").read_text(encoding="utf-8"))
    print("YouTube video sections:", apply(Path(sys.argv[1]), entries))

    print("Pinterest web tracking pages:", apply_pinterest(Path(sys.argv[1])))
    optimize_public_assets(Path(sys.argv[1]))
    add_mobile_purchase_path(Path(sys.argv[1]))
