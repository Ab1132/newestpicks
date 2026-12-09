"""Build a static snapshot from approved captures; keep original research catalog."""
import json, re, shutil, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from html import escape
ROOT = Path(__file__).resolve().parent
ASIN = re.compile(r'^[A-Z0-9]{10}$')
IMG = re.compile(r'^(m\.media-amazon\.com|images(?:-na|-eu)?\.ssl-images-amazon\.com|images-amazon\.com)$', re.I)
CATS = set('home kitchen beauty tools electronics toys fashion pets auto sports other'.split())
def parse_date(v):
    try:
        d = datetime.fromisoformat(str(v).replace('Z','+00:00'))
        return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)
    except (ValueError, TypeError): return None
def iso(d): return d.isoformat(timespec='seconds').replace('+00:00','Z')
def clean(v,n=450): return ' '.join(str(v or '').split())[:n]
def safe_url(v, photo=False):
    try:
        u=urlsplit(v)
        allowed=IMG.fullmatch(u.hostname or '') and u.path.startswith('/images/I/') if photo else u.hostname in ('www.amazon.com','amazon.com')
        if u.scheme=='https' and allowed and not u.username and not u.password and u.port in (None,443): return 'https://'+u.hostname+u.path
    except (ValueError, TypeError, AttributeError): pass
    return ''
def stamp(d):
    return parse_date((d.get('promo') or {}).get('observedAt') or d.get('observedAt') or d.get('observedOn')) or datetime.min.replace(tzinfo=timezone.utc)
def normalize(r,now):
    if not isinstance(r,dict) or r.get('enabled') is not True or r.get('imageAuthorized') is not True: return None
    a=r.get('asin'); t=clean(r.get('t'),250); im=safe_url(r.get('img'),True); source=safe_url(r.get('researchSource') or r.get('imageSource'))
    if not isinstance(a,str) or not ASIN.fullmatch(a) or not t or not im or not source: return None
    p=r.get('promo'); p=p if isinstance(p,dict) else None
    observed=parse_date((p or {}).get('observedAt') or r.get('observedAt') or r.get('observedOn'))
    if not observed or observed>now+timedelta(minutes=5): return None
    promo=None
    if p and type(p.get('percent')) is int and 0<p['percent']<100:
        code=clean(p.get('code'),16); code=code if re.fullmatch(r'[A-Z0-9]{5,16}',code) else ''
        end=min(parse_date(p.get('hideAfter')) or observed+timedelta(days=1), observed+timedelta(days=1))
        start=parse_date(p.get('reportedStart')) or observed
        promo=dict(percent=p['percent'],headlinePercent=p['percent'],code=code,reportedStart=iso(start),reportedEnd='',hideAfter=iso(end),observedAt=iso(observed),terms=clean(p.get('terms')),source=source,status='reported_not_checkout_verified',issueDate=observed.date().isoformat(),discountBasis='observed')
    return dict(asin=a,t=t,cat=r.get('cat') if isinstance(r.get('cat'),str) and r.get('cat') in CATS else 'other',img=im,features=[],specs=[],description='Review the product and offer conditions on Amazon. Savings may change or end early.',enabled=True,imageAuthorized=True,imageSource=source,researchSource=source,observedOn=observed.date().isoformat(),observedAt=iso(observed),url=f'https://www.amazon.com/dp/{a}?tag=newestpicks20-20',sourceProductUrl=f'https://www.amazon.com/dp/{a}',promo=promo)
def active(d,now):
    p=d.get('promo') or {}; o=parse_date(p.get('observedAt')); s=parse_date(p.get('reportedStart')); e=parse_date(p.get('hideAfter'))
    return bool(o and e and o<=now<min(e,o+timedelta(days=1)) and (not s or s<=now))
def build(seed,raw,now):
    if not isinstance(raw,list): raise ValueError('capturas.json must be a JSON array')
    base={r['asin']:r for r in seed}; accepted={}; rejected=0
    for r in raw:
        d=normalize(r,now)
        if d is None: rejected+=1; continue
        a=d['asin']; old=accepted.get(a)
        if not old or stamp(d)>=stamp(old): accepted[a]=d
    combined=base.copy(); added=[]
    for a,d in accepted.items():
        if a in base and stamp(base[a])>stamp(d): continue
        combined[a]=d; added.append(d)
    offers=[d for d in combined.values() if active(d,now)]
    return {'version':1,'generatedAt':iso(now),'baseCount':len(base),'capturedCount':len(accepted),'newFromCaptures':len(set(accepted)-set(base)),'totalCount':len(combined),'activeOffers':len(offers),'activeCodes':len({d['promo']['code'] for d in offers if d['promo'].get('code')}),'rejectedCount':rejected,'items':added}
def main():
    html=(ROOT/'index.html').read_text(encoding='utf-8')
    marker='const products='; i=html.index(marker)+len(marker); seed,end= json.JSONDecoder().raw_decode(html[i:])
    # Never publish the private research seed or unapproved product images.
    now=datetime.now(timezone.utc)
    seed=[d for r in seed if (d:=normalize(r,now)) is not None]
    public_html=html[:i]+json.dumps(seed,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+html[i+end:]
    path=ROOT/'capturas.json'; raw=json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else []
    snapshot=build(seed,raw,datetime.now(timezone.utc))
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'_site'; dest.mkdir(parents=True,exist_ok=True)
    for name in ('index.html','capturar.html','capture.js','favorito.txt','favicon.png'):
        shutil.copyfile(ROOT/name,dest/name)
    public_html=public_html.replace('Research preview','US shopping research').replace('Private catalog research preview.','Independent shopping research.').replace('Photo and content rights must be cleared before publishing.','Offers are reported, not guaranteed.').replace('Photos are for private review pending permission.','Check Amazon for current eligibility.').replace('<a href="./capturar.html">Deal collector</a> · ','').replace('<a href="#/about">About our deal checks</a>','<a href="./about/">About our deal checks</a>')
    # Permanent editorial navigation remains visible even when the catalog is empty.
    public_html=public_html.replace('</main><footer', '</main><section class="wrap panel" aria-labelledby="shopping-resources"><h2 id="shopping-resources">Shop smarter on Amazon US</h2><p>Compare products, understand coupon restrictions and choose the right model before buying.</p><p><a href="/deals/">Shopping guides</a> · <a href="/blog/">Buying advice</a> · <a href="/comparisons/">Product comparisons</a> · <a href="/reviews/">Research-based reviews</a></p><p><a class="buy" href="https://www.amazon.com/deals?tag=newestpicks20-20" rel="sponsored nofollow noopener" target="_blank">Browse current Amazon deals (paid link)</a></p><p>As an Amazon Associate I earn from qualifying purchases.</p></section><footer',1)
    public_html=public_html.replace('<a href="#/about">How it works</a>','<a href="/about/">How it works</a>')
    public_html=public_html.replace('No recent offers available','No recently checked offers available')
    public_html=public_html.replace('Explore the catalog while the next source update is pending.','Browse product picks and buying guides, or check current offers directly on Amazon.')
    public_html=public_html.replace('products researched</span>','products in catalog</span>')
    public_html=public_html.replace('Photos are for private review pending permission.','Check Amazon for current eligibility.')
    # Keep the home useful when there are no approved recent offers.
    articles=json.loads((ROOT/'editorial.json').read_text(encoding='utf-8'))
    featured=[a for a in articles if a.get('products')][-6:]
    cards=''.join('<a class="panel" style="display:block;text-decoration:none" href="/'+escape(a['section'],quote=True)+'/'+escape(a['slug'],quote=True)+'/"><strong>'+escape(a['title'])+'</strong><p>'+escape(a['desc'])+'</p></a>' for a in featured)
    public_html=public_html.replace('<section class="wrap panel" aria-labelledby="shopping-resources">','<section class="wrap" aria-labelledby="featured-guides"><h2 id="featured-guides">Featured buying guides</h2><div class="guidegrid">'+cards+'</div></section><section class="wrap panel" aria-labelledby="shopping-resources">',1)
    public_html=public_html.replace('</style>',"/* NewestPicks signature storefront */\n:root{--green:#2448b5;--deep:#111d3b;--ink:#17223b;--muted:#566179;--line:#e0e5ef;--bg:#f3f5fa;--gold:#ffce50;--mint:#e6edff;--red:#bd1846}body{font-family:system-ui,-apple-system,BlinkMacSystemFont,\"Segoe UI\",sans-serif}.status{background:#111d3b}.nav{background:#fff;color:var(--ink);border-bottom:1px solid var(--line);box-shadow:0 3px 15px #152a4910}.nav .logo{font-size:25px;color:#17223b}.logo span{color:#315bd5}.nav .wrap{gap:16px;min-height:70px}.nav a:not(.logo){font-weight:650}.nav .search{background:#f5f7fb;border:1px solid #dce2ed}.nav .search input,.nav .search button{background:transparent;color:#2448b5}.brand-hero{position:relative;isolation:isolate;overflow:hidden;display:grid;grid-template-columns:1.5fr 1fr;gap:26px;margin:24px auto 16px;padding:clamp(24px,4vw,50px);border-radius:24px;color:#fff;background:linear-gradient(120deg,#101d3c 10%,#213e83 72%,#385cd1);box-shadow:0 14px 35px #18356c24}.brand-hero:before{content:\"\";position:absolute;z-index:-1;width:400px;height:400px;border:1px solid #ffffff25;border-radius:50%;right:-100px;top:-160px;box-shadow:0 0 0 55px #ffffff08,0 0 0 105px #ffffff06}.brand-hero h2{font-size:clamp(36px,5vw,64px);line-height:1.02;letter-spacing:-.055em;margin:12px 0 16px;max-width:650px}.brand-hero h2 em{color:#ffce50;font-style:normal}.brand-hero p{font-size:16px;color:#e3eaff;max-width:53ch}.brand-kicker{font-size:11px;letter-spacing:.16em;font-weight:800;text-transform:uppercase;color:#b7c8ff}.hero-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}.hero-actions a{display:inline-flex;align-items:center;justify-content:center;min-height:46px;border-radius:10px;padding:10px 17px;text-decoration:none;font-weight:750}.hero-primary{background:#ffce50;color:#171e33}.hero-secondary{border:1px solid #ffffff60;color:#fff}.hero-tiles{display:grid;gap:10px;align-content:center}.hero-tiles a{display:flex;gap:12px;align-items:center;padding:15px;background:#ffffff12;border:1px solid #ffffff27;border-radius:14px;text-decoration:none;color:#fff}.hero-tiles a:hover{background:#ffffff25}.hero-tiles b{font-size:15px;display:block}.hero-tiles small{display:block;color:#d5e1ff}.hero-tiles .symbol{display:grid;place-items:center;width:38px;height:38px;flex:none;background:#ffce50;color:#15203b;font-size:20px;border-radius:10px}.intro{background:#fff;border-radius:16px;box-shadow:none;padding:22px}.intro h1{font-size:clamp(23px,3vw,34px)}.tagline{color:#2448b5}.stats2 b{color:#2448b5}.chip.active{background:#2448b5;border-color:#2448b5}.chip{min-height:36px}.grid{grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}.product{border-radius:16px;box-shadow:0 3px 12px #152a490a}.product:hover{border-color:#a4b8f5;box-shadow:0 10px 25px #152a4917}.photo{border-bottom:1px solid #eef1f6}.cardbody{padding:14px;gap:9px}.cardbody .name{font-size:14px;line-height:1.4;min-height:2.8em}.buy{border:0;border-radius:10px;background:#ffce50;color:#19233c;min-height:44px;display:flex;align-items:center;justify-content:center;font-size:13px}.buy:hover{background:#f5b928}.save{color:#2448b5}.save[aria-pressed=true]{background:#e6edff;color:#2448b5}.discount{background:#bd1846;font-size:14px!important;border-radius:7px}.promoamount{color:#bd1846;font-size:25px}.cardbody .reported{background:#fff0f5;color:#9b1641}.guidegrid .panel{border-radius:16px;border-top:4px solid #315bd5;box-shadow:0 3px 14px #152a490a}.guidegrid .panel:hover{border-color:#315bd5}.guidegrid .panel strong{font-size:18px}.guidegrid .panel p{color:var(--muted)}.foot{border-top:1px solid var(--line)}.foot a{color:#2448b5}.fallback{border-color:#becbef;background:#f8faff}.codebutton{color:#2448b5;background:#edf2ff;border-color:#5777d6}.nav .wrap a:focus-visible,.nav button:focus-visible{outline:3px solid #2448b5}.stats2 span{border-color:var(--line)}@media(max-width:1050px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}}@media(max-width:760px){.brand-hero{grid-template-columns:1fr;gap:18px;margin-top:14px;padding:25px 20px;border-radius:18px}.brand-hero h2{font-size:40px}.brand-hero p{font-size:14px}.hero-tiles{grid-template-columns:1fr 1fr}.hero-tiles a{padding:10px;gap:7px}.hero-tiles b{font-size:13px}.hero-tiles small{font-size:11px}.hero-tiles .symbol{width:30px;height:30px;font-size:15px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.cardbody{padding:10px;gap:7px}.cardbody .name{font-size:13px}.buy{font-size:12px}.nav .wrap{gap:12px;min-height:0}}@media(max-width:360px){.hero-tiles{grid-template-columns:1fr}.brand-hero h2{font-size:34px}}"+'</style>',1)
    public_html=public_html.replace('<main class="wrap" id="main">',"<section class=\"wrap brand-hero\" id=\"brand-hero\" aria-label=\"Discover NewestPicks\"><div><div class=\"brand-kicker\">Independent shopping research · Amazon US</div><h2>Good finds.<br><em>Smarter buys.</em></h2><p>Discover products worth comparing, explore reported discounts and make more informed shopping decisions.</p><div class=\"hero-actions\"><a class=\"hero-primary\" href=\"#/all\">Explore all picks →</a><a class=\"hero-secondary\" href=\"/deals/\">Explore buying guides</a></div></div><div class=\"hero-tiles\"><a href=\"#/\"><span class=\"symbol\" aria-hidden=\"true\">↗</span><span><b>Recent offers</b><small>Reported savings</small></span></a><a href=\"#/coupons\"><span class=\"symbol\" aria-hidden=\"true\">%</span><span><b>Coupon codes</b><small>Check eligibility</small></span></a><a href=\"/comparisons/\"><span class=\"symbol\" aria-hidden=\"true\">≋</span><span><b>Compare products</b><small>Know the differences</small></span></a><a href=\"#/saved\"><span class=\"symbol\" aria-hidden=\"true\">♡</span><span><b>Saved picks</b><small>Your shortlist</small></span></a></div></section>"+'<main class="wrap" id="main">',1)
    public_html=public_html.replace("const el=document.getElementById('main');","const el=document.getElementById('main');document.getElementById('brand-hero').hidden=path!=='/'||!!p.get('q')||Number(p.get('page')||1)>1;")
    public_html=public_html.replace("fetch('./catalogo.json',{cache:'no-store'})","fetch('./catalogo.json',{cache:'no-cache'})")
    public_html=public_html.replace("loading=\"${detail?'eager':'lazy'}\"","decoding=\"async\" loading=\"${detail?'eager':'lazy'}\"")
    public_html=public_html.replace("Research catalog","Product picks")
    from build_seo import TRACK
    public_html=public_html.replace('</body>',TRACK+'</body>')
    public_html=public_html.replace('</footer>','<p><a href="/privacy/">Privacy</a> · <a href="/affiliate-disclosure/">Affiliate disclosure</a></p></footer>',1)
    (dest/'index.html').write_text(public_html,encoding='utf-8')
    (dest/'catalogo.json').write_text(json.dumps(snapshot,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (dest/'capturas.json').write_text(json.dumps(snapshot['items'],ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    (dest/'.nojekyll').touch()
    from build_seo import generate
    combined={d['asin']:d for d in seed}
    combined.update({d['asin']:d for d in snapshot['items']})
    generate(dest,list(combined.values()),datetime.now(timezone.utc),active)
    print(json.dumps({k:v for k,v in snapshot.items() if k!='items'},ensure_ascii=False))
if __name__=='__main__':main()
