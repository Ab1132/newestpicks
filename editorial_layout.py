"""Self-hosted original editorial illustrations and landing-page layout."""
from html import escape
from pathlib import Path

def e(s): return escape(str(s or ""),quote=True)

THEMES={
"audio":("#193e37","#dfb858","#e5f2e8","Headphones and earbuds"),
"bottle":("#164f49","#c7d97c","#e5f4ee","Water bottles"),
"coffee":("#493328","#e6ae69","#f9ead9","Coffee maker and mug"),
"kitchen":("#345243","#e9bd63","#edf1df","Kitchen tools and cookware"),
"home":("#3c5148","#d9af78","#f2eee4","Home and workspace essentials"),
"beauty":("#644c60","#eab49e","#f9e8e9","Personal care essentials"),
"tech":("#243a51","#8bd4d9","#e8f1f8","Electronics and accessories"),
"shopping":("#174e3e","#f1c95f","#edf5e9","Shopping checklist and price comparison"),
}
def theme(slug):
    if any(x in slug for x in ("headphone","airpods","beats")): return "audio"
    if any(x in slug for x in ("bottle","owala","hydrojug")): return "bottle"
    if any(x in slug for x in ("coffee","keurig")): return "coffee"
    if any(x in slug for x in ("kitchen","chopper","cookware")): return "kitchen"
    if any(x in slug for x in ("home","office","garden")): return "home"
    if "beauty" in slug: return "beauty"
    if any(x in slug for x in ("electronics","tools")): return "tech"
    return "shopping"

def art(kind):
    ink,gold,pale,alt=THEMES[kind]
    shapes={
    "audio":'''<path d="M206 278v-38a154 154 0 0 1 308 0v38" fill="none" stroke="INK" stroke-width="32"/><path d="M226 232a134 134 0 0 1 268 0" fill="none" stroke="GOLD" stroke-width="6"/><rect x="184" y="250" width="95" height="151" rx="36" fill="INK"/><rect x="441" y="250" width="95" height="151" rx="36" fill="INK"/><rect x="195" y="267" width="54" height="118" rx="22" fill="GOLD"/><rect x="471" y="267" width="54" height="118" rx="22" fill="GOLD"/><rect x="455" y="356" width="143" height="98" rx="36" fill="#fff" stroke="INK" stroke-width="5"/><path d="M459 394h135" stroke="INK" stroke-width="4"/><circle cx="526" cy="414" r="5" fill="GOLD"/>''',
    "bottle":'''<rect x="230" y="168" width="118" height="248" rx="30" fill="#fff" stroke="INK" stroke-width="6"/><rect x="244" y="139" width="90" height="48" rx="13" fill="INK"/><path d="M268 223v150" stroke="GOLD" stroke-width="9" stroke-linecap="round"/><path d="M394 130h138l-18 286H412z" fill="INK" stroke="INK" stroke-linejoin="round" stroke-width="8"/><rect x="382" y="117" width="162" height="37" rx="13" fill="GOLD"/><path d="M481 118V83h38" fill="none" stroke="INK" stroke-width="9" stroke-linecap="round"/><path d="M532 186q94-7 76 79-8 36-79 40" fill="none" stroke="INK" stroke-width="19"/><path d="M432 182l8 196" stroke="GOLD" stroke-width="7" stroke-linecap="round"/>''',
    "coffee":'''<rect x="212" y="112" width="287" height="307" rx="34" fill="INK"/><rect x="238" y="137" width="236" height="72" rx="17" fill="GOLD"/><circle cx="448" cy="173" r="12" fill="INK"/><rect x="277" y="223" width="176" height="167" rx="14" fill="PALE"/><path d="M356 210v42" stroke="INK" stroke-width="16"/><path d="M308 276h91v76q-46 36-91 0z" fill="#fff" stroke="INK" stroke-width="6"/><path d="M397 289q51-4 38 35-7 18-38 18" fill="none" stroke="INK" stroke-width="8"/><path d="M330 265q-15-14 0-32m25 32q-15-14 0-32" stroke="GOLD" stroke-width="5" fill="none" stroke-linecap="round"/><rect x="185" y="408" width="344" height="24" rx="12" fill="INK"/><ellipse cx="552" cy="413" rx="43" ry="21" fill="GOLD" stroke="INK" stroke-width="5"/>''',
    "kitchen":'''<rect x="184" y="189" width="286" height="225" rx="26" fill="#fff" stroke="INK" stroke-width="7"/><rect x="168" y="164" width="319" height="57" rx="17" fill="INK"/><path d="M207 271h240M207 330h240" stroke="GOLD" stroke-width="5"/><g fill="GOLD" stroke="INK" stroke-width="2"><rect x="220" y="248" width="52" height="43" rx="8"/><rect x="290" y="248" width="52" height="43" rx="8"/><rect x="360" y="248" width="52" height="43" rx="8"/><rect x="237" y="315" width="52" height="43" rx="8"/><rect x="310" y="315" width="52" height="43" rx="8"/></g><path d="M502 298l100-176 34 45-78 161z" fill="#fff" stroke="INK" stroke-width="6"/><rect x="480" y="296" width="78" height="120" rx="19" fill="INK"/><circle cx="519" cy="379" r="7" fill="GOLD"/>''',
    "home":'''<rect x="167" y="154" width="345" height="199" rx="15" fill="#fff" stroke="INK" stroke-width="8"/><rect x="189" y="176" width="301" height="153" rx="6" fill="GOLD"/><path d="M292 354v41m95-41v41M262 397h157" stroke="INK" stroke-width="15" stroke-linecap="round"/><rect x="142" y="415" width="451" height="25" rx="12" fill="INK"/><path d="M187 441v45m361-45v45" stroke="INK" stroke-width="13"/><path d="M548 395v-150l53-81" fill="none" stroke="INK" stroke-width="14" stroke-linecap="round"/><path d="M556 154l76 44 28-53-75-43z" fill="INK"/><circle cx="337" cy="250" r="48" fill="PALE"/>''',
    "beauty":'''<rect x="222" y="217" width="105" height="196" rx="28" fill="#fff" stroke="INK" stroke-width="6"/><rect x="242" y="179" width="65" height="49" rx="9" fill="INK"/><path d="M271 178v-40h73" stroke="INK" fill="none" stroke-width="11" stroke-linecap="round"/><rect x="371" y="265" width="155" height="148" rx="30" fill="GOLD" stroke="INK" stroke-width="6"/><rect x="356" y="239" width="185" height="47" rx="13" fill="INK"/><rect x="393" y="315" width="111" height="53" rx="12" fill="#fff"/><path d="M550 173l-18 37m41-13l-35 15" stroke="GOLD" stroke-width="8" stroke-linecap="round"/>''',
    "tech":'''<rect x="213" y="112" width="156" height="310" rx="27" fill="INK"/><rect x="227" y="135" width="128" height="247" rx="12" fill="#fff"/><rect x="250" y="156" width="82" height="14" rx="7" fill="GOLD"/><path d="M276 242l44-39-13 48h22l-47 53 12-42h-24z" fill="GOLD"/><rect x="418" y="219" width="116" height="141" rx="26" fill="INK"/><path d="M452 219v-35m49 35v-35" stroke="INK" stroke-width="13"/><rect x="451" y="321" width="50" height="12" rx="6" fill="GOLD"/><path d="M477 360v29q0 40-55 40h-34" fill="none" stroke="INK" stroke-width="11" stroke-linecap="round"/>''',
    "shopping":'''<rect x="230" y="119" width="235" height="306" rx="24" fill="#fff" stroke="INK" stroke-width="7"/><rect x="286" y="100" width="122" height="49" rx="15" fill="INK"/><g stroke="INK" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"><path d="M263 192l12 13 25-31" fill="none"/><path d="M263 260l12 13 25-31" fill="none"/><path d="M263 328l12 13 25-31" fill="none"/><path d="M321 193h111m-111 68h111m-111 68h111" fill="none"/></g><path d="M448 278l106-68 80 54-105 97-81-16z" fill="GOLD" stroke="INK" stroke-width="6" stroke-linejoin="round"/><circle cx="552" cy="250" r="12" fill="PALE" stroke="INK" stroke-width="5"/>'''
    }[kind].replace("INK",ink).replace("GOLD",gold).replace("PALE",pale)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="520" viewBox="0 0 800 520"><title>{e(alt)} — original illustration</title><rect width="800" height="520" fill="{pale}"/><circle cx="400" cy="258" r="212" fill="{gold}" opacity=".26"/><circle cx="400" cy="258" r="240" fill="none" stroke="{ink}" opacity=".14" stroke-width="2"/><path d="M104 448h600" stroke="{ink}" opacity=".2" stroke-width="3" stroke-linecap="round"/><ellipse cx="400" cy="446" rx="230" ry="19" fill="{ink}" opacity=".09"/>{shapes}<g fill="{ink}" opacity=".45"><circle cx="126" cy="119" r="6"/><circle cx="663" cy="129" r="8"/><circle cx="652" cy="406" r="5"/><path d="M103 304h22v3h-22zm9-9h3v22h-3zM683 307h25v3h-25zm11-11h3v25h-3z"/></g></svg>'''

def write_assets(dest):
    folder=Path(dest)/"editorial-media";folder.mkdir(parents=True,exist_ok=True)
    for kind in THEMES: (folder/(kind+".svg")).write_text(art(kind),encoding="utf-8")
    (folder/"layout.css").write_text(CSS,encoding="utf-8")

def image(slug,cls="",lazy=True):
    kind=theme(slug)
    return f'<img class="{e(cls)}" src="/editorial-media/{kind}.svg" alt="{e(THEMES[kind][3])} — illustration" width="800" height="520" {"loading=lazy" if lazy else "fetchpriority=high"} decoding="async">'

def hero(a,category):
    words=sum(len(p.split()) for _,p in a["parts"])
    minutes=max(2,(words+199)//200)
    action=' <a class="ed-secondary" href="/#/all">Explore all picks</a>'
    main='<a class="ed-primary" href="#product-picks">Compare products</a>' if a.get("products") else '<a class="ed-primary" href="#topic-1">Read the guide</a>'
    return f'<header class="ed-hero"><div class="ed-hero-copy"><p class="ed-kicker">{e(category)} <span>·</span> {minutes} min read</p><h1>{e(a["title"])}</h1><p class="ed-lead">{e(a["desc"])}</p><div class="ed-actions">{main}{action}</div></div><div class="ed-hero-art">{image(a["slug"],lazy=False)}</div></header>'

def tile(base,a):
    path=a["section"]+"/"+a["slug"]+"/"
    return f'<a class="ed-tile" href="{e(base)}/{e(path)}">{image(a["slug"])}<div class="ed-tile-copy"><span class="ed-kicker">{e(a["section"].replace("blog","Buying guide").title())}</span><h3>{e(a["title"])}</h3><span class="ed-more">Read guide <span aria-hidden="true">→</span></span></div></a>'

def products(a,approved,buy,base="",price=None):
    if not a.get("products"):return ""
    cards=[]
    for name,asin in a["products"]:
        p=approved.get(asin)
        if p:
            photo=f'<img src="{e(p["img"])}" alt="{e(name)}" width="320" height="240" loading="lazy" decoding="async" referrerpolicy="no-referrer">'
            detail=base+"/product/"+asin.lower()+"/"
            photo_html=f'<a class="ed-product-photo" href="{e(detail)}" aria-label="View details for {e(name)}">{photo}</a>'
            title_html=f'<h3><a href="{e(detail)}">{e(name)}</a></h3>'
        else:
            photo_html=f'<div class="ed-product-photo">{image(a["slug"])}<span class="ed-image-note">Category illustration</span></div>'
            title_html=f'<h3>{e(name)}</h3>'
        price_html=price(p) if price else ''
        cards.append(f'<article class="ed-product">{photo_html}<div class="ed-product-copy">{title_html}{price_html}{buy(asin)}</div></article>')
    return '<section class="ed-picks" id="product-picks"><div class="ed-section-head"><p class="ed-kicker">Explore the options</p><h2>Products in this guide</h2><p class="note">As an Amazon Associate I earn from qualifying purchases. Check current prices and availability on Amazon.</p></div><div class="ed-product-grid">'+''.join(cards)+'</div></section>'

CSS="""
.editorial-layout{--ed-green:#174e3e;--ed-gold:#efc65c;--ed-muted:#586960;max-width:1160px;padding-top:18px}
.editorial-layout .crumb{margin:0 0 12px;font-size:13px}
.ed-hero{display:grid;grid-template-columns:1.12fr .88fr;align-items:stretch;border-radius:18px;overflow:hidden;background:#eaf0e9;border:1px solid #dce4dc;margin-bottom:24px;min-height:300px}
.ed-hero-copy{padding:clamp(24px,4vw,48px);align-self:center}
.ed-kicker{font-weight:750;font-size:12px;text-transform:uppercase;letter-spacing:.12em;color:var(--ed-green,#174e3e);margin:0 0 12px}
.ed-hero h1{font-size:clamp(30px,4.1vw,48px);line-height:1.08;letter-spacing:-.045em;margin:0 0 16px}
.ed-lead{font-size:17px;color:var(--ed-muted);line-height:1.55;margin:0 0 24px}
.ed-hero-art{min-width:0;display:flex;align-items:center;background:#e4ede5}
.ed-hero-art img{display:block;width:100%;height:100%;object-fit:cover}
.ed-actions{display:flex;flex-wrap:wrap;align-items:center;gap:12px}
.ed-primary,.ed-secondary{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:10px 18px;border-radius:8px;font-weight:750;text-decoration:none;font-size:14px}
.ed-primary{background:var(--ed-green);color:#fff}.ed-primary:hover{background:#0e392d}.ed-secondary{border:1px solid #aebdb1;color:var(--ed-green)}
.ed-section-head{margin:0 0 14px}.ed-section-head h2{font-size:27px;margin:0 0 6px;letter-spacing:-.035em}.ed-section-head .note{margin:0}
.ed-picks{padding:8px 0 24px;scroll-margin-top:15px}.ed-product-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:16px}
.ed-product{overflow:hidden;border:1px solid #e0e5dd;border-radius:14px;background:white;display:flex;flex-direction:column}
.ed-product-photo{position:relative;display:grid;place-items:center;background:#f8faf7;min-height:190px;padding:14px;text-decoration:none;color:inherit}
.ed-product-photo img{width:100%;height:206px;object-fit:contain;display:block}
.ed-image-note{position:absolute;bottom:6px;right:9px;font-size:11px;color:#405548;background:white;border-radius:4px;padding:2px 5px}
.ed-product-copy{padding:18px;flex:1;display:flex;flex-wrap:wrap;align-content:flex-start;align-items:center;gap:8px}
.ed-product-copy h3{width:100%;font-size:19px;margin:0 0 7px}.ed-product-copy h3 a{color:inherit;text-decoration:none}.ed-product-copy h3 a:hover{text-decoration:underline}.ed-product-copy .button{flex:1;text-align:center;padding:10px 13px;background:var(--ed-gold,#efc65c);border-radius:8px;font-size:14px}.ed-product-copy .paid{font-size:11px}
.ed-price{width:100%;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;margin:0}.ed-price strong{font-size:20px;color:var(--ed-green,#174e3e)}.ed-price small{width:100%;font-size:11px;color:var(--ed-muted)}.ed-price-before{font-size:12px;color:var(--ed-muted)}.ed-price-savings{font-size:12px;color:var(--ed-green);font-weight:750}.ed-price-note{width:100%;font-size:12px;color:var(--ed-muted);margin:0}
.ed-reading{display:grid;grid-template-columns:minmax(0,1fr) 228px;gap:28px;align-items:start}
.ed-article{background:white;border:1px solid #e0e5dd;border-radius:14px;padding:clamp(22px,3vw,36px)}
.ed-article>section{padding:0 0 23px;margin:0 0 25px;border-bottom:1px solid #e4e8e2;scroll-margin-top:20px}
.ed-article>section:last-child{border-bottom:0;padding-bottom:0;margin-bottom:0}
.ed-article h2{display:flex;gap:12px;align-items:baseline;margin:0 0 10px;font-size:clamp(20px,2.5vw,25px);letter-spacing:-.025em}
.ed-num{font-size:13px;color:var(--ed-green);font-weight:800;flex:none}
.ed-article p{margin:0;max-width:70ch;font-size:16px;line-height:1.75;color:#39463e}
.ed-sidebar{border:1px solid #dce4dc;background:#f0f4ee;border-radius:12px;padding:18px;position:sticky;top:16px}
.ed-sidebar h2{font-size:16px;margin:0 0 12px}.ed-sidebar ol{margin:0 0 16px;padding-left:20px}.ed-sidebar li{margin:8px 0;font-size:13px;line-height:1.45}.ed-sidebar a:not(.ed-primary){color:var(--ed-green);text-decoration:none}.ed-sidebar .ed-primary{width:100%}
.ed-related{margin:30px 0 0}.ed-related h2{font-size:27px;letter-spacing:-.035em;margin:0 0 14px}
.ed-tile-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:16px}
.ed-tile{overflow:hidden;display:flex;flex-direction:column;background:white;border:1px solid #e0e5dd;border-radius:12px;text-decoration:none;color:inherit;transition:transform .18s,border-color .18s}
.ed-tile:hover{transform:translateY(-3px);border-color:#769785}.ed-tile img{width:100%;height:auto;aspect-ratio:800/420;object-fit:cover;display:block}
.ed-tile-copy{padding:16px;display:flex;flex-direction:column;gap:8px;flex:1}.ed-tile-copy .ed-kicker{font-size:10px;margin:0}.ed-tile h3{font-size:17px;line-height:1.35;margin:0}.ed-more{font-size:13px;font-weight:750;color:var(--ed-green,#174e3e);margin-top:auto}
.ed-source{margin:18px 0 0;font-size:13px;background:white;border:1px solid #e0e5dd;border-radius:10px;padding:14px 18px}.ed-source summary{cursor:pointer;font-weight:750;color:var(--ed-green)}
.ed-method{font-size:13px;color:var(--ed-muted);margin:0 0 16px}.ed-table{margin:0 0 22px;border-radius:12px}
@media(max-width:780px){.ed-hero{grid-template-columns:1fr}.ed-hero-art{max-height:245px}.ed-hero-art img{object-fit:contain}.ed-reading{grid-template-columns:1fr;gap:14px}.ed-sidebar{position:static;order:-1}.ed-sidebar ol{display:flex;gap:8px 18px;flex-wrap:wrap;padding-left:18px}.ed-sidebar .ed-primary{width:auto}.ed-article{padding:22px}.ed-product-grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr))}}
@media(max-width:460px){.ed-hero-copy{padding:22px}.ed-hero h1{font-size:32px}.ed-hero-art{max-height:190px}.ed-tile-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.ed-tile-copy{padding:12px}.ed-tile h3{font-size:14px}.ed-product-photo img{height:180px}}
@media(prefers-reduced-motion:reduce){.ed-tile:hover{transform:none}}
"""
