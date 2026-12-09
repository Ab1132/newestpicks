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
    # Keep the home useful when there are no approved recent offers.
    articles=json.loads((ROOT/'editorial.json').read_text(encoding='utf-8'))
    featured=[a for a in articles if a.get('products')][-6:]
    cards=''.join('<a class="panel" style="display:block;text-decoration:none" href="/'+escape(a['section'],quote=True)+'/'+escape(a['slug'],quote=True)+'/"><strong>'+escape(a['title'])+'</strong><p>'+escape(a['desc'])+'</p></a>' for a in featured)
    public_html=public_html.replace('<section class="wrap panel" aria-labelledby="shopping-resources">','<section class="wrap" aria-labelledby="featured-guides"><h2 id="featured-guides">Featured buying guides</h2><div class="guidegrid">'+cards+'</div></section><section class="wrap panel" aria-labelledby="shopping-resources">',1)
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
