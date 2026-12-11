"""Brazilian catalog sharing the US storefront's generated stylesheet and carousel."""
from pathlib import Path
from html import escape
import json,re,sys,subprocess
import xml.etree.ElementTree as ET
BASE="https://www.newestpicks.com"
TAG="newestpicks-20"
def e(v): return escape(str(v),quote=True)
def amazon(asin,title,cat):
 return dict(id=asin,t=title,store="amazon",cat=cat,url=f"https://www.amazon.com.br/dp/{asin}?tag={TAG}",affiliate=True,kind="product")
def ml(id,title,cat,url,old=None,price=None):
 return dict(id=id,t=title,store="ml",cat=cat,url=url,affiliate=False,kind="listing",reference=old,price=price,date="2026-12-11" if price else None)
# Publicly identifiable Amazon BR listings, and ML search/listing results.
# No Amazon prices or images without an authorized current feed. ML snapshot
# prices are explicitly labelled reports, not live checkout prices.
PRODUCTS=[
 amazon("B0BPP8DRKL","Mouse sem fio Logitech M170 – azul claro","Informática"),
 ml("ml-mouse","Mouse sem fio recarregável Nixzen Bluetooth RGB","Informática","https://lista.mercadolivre.com.br/informatica/perifericos-pc/mouses-teclados/mouses/_Container_lpsm-cupons-2026_SALE%2AFORMAT_1359391_SHIPPING%2AORIGIN_10215068_pickup%2Astate_TUxCUE1JTlMxNTAyZA_promotion%2Atype_lightning",4990,2090),
 amazon("B0DGLXRFXB","Apple AirPods 4 com cancelamento ativo de ruído","Eletrônicos"),
 ml("ml-dual","Mouse sem fio dual Bluetooth 2.4 GHz USB recarregável","Informática","https://lista.mercadolivre.com.br/informatica/perifericos-pc/mouses-teclados/mouses/_Container_lpsm-cupons-2026_SALE%2AFORMAT_1359391_SHIPPING%2AORIGIN_10215068_pickup%2Astate_TUxCUE1JTlMxNTAyZA_promotion%2Atype_lightning",4500,2390),
 amazon("B0F99ZZV44","Air Fryer Philco Visor Glass 6,5 L 220 V","Casa e cozinha"),
 ml("ml-mondial","Air Fryer Mondial 4 L AFN-40-BFT","Casa e cozinha","https://lista.mercadolivre.com.br/eletrodomesticos/pequenos-eletrodomesticos/_Deal_lpsm-cupons-2026_Container_lpsm-cupons-2026_BRAND_246_pickup%2Astate_TUxCUFJJT08xODM5Zg"),
 amazon("B0FNV6GP6K","Mouse Logitech MX Master 3S Bluetooth – grafite","Informática"),
 ml("ml-jbl","Fone JBL Tune 780NC branco","Eletrônicos","https://lista.mercadolivre.com.br/loja/jbl/_Container_parcelas-21x-mp-ddmm_SHIPPING%2AORIGIN_10215069?filter=official_store"),
 amazon("B0GY8QSDYS","Fone Bluetooth Dapon H02d – preto","Eletrônicos"),
 ml("ml-m170","Mouse Logitech M170 sem fio","Informática","https://lista.mercadolivre.com.br/logitech-m170"),
 amazon("B0HDYHWNGM","Samsung Galaxy A57 5G 256 GB + Galaxy Buds Core","Eletrônicos"),
 amazon("B0H4HKXMFH","Smart TV LG OLED evo AI 4K C6 55 polegadas","Eletrônicos"),
 dict(id="ml-affiliate",t="Produto recomendado pelo NewestPicks",store="ml",cat="Outros",url="https://meli.la/2LBqFrs",affiliate=True,kind="unknown"),
]
# Exact catalog IDs verified against product pages, not search result thumbnails.
ML_CATALOG = {"ml-mouse":["MLB56669422","https://www.mercadolivre.com.br/mouse-sem-fio-recarregavel-bluetooth-wireless-optico-ergonomico-sem-fio-led-rgb-gamer-para-notebook-pc-tablet-smartphone-preto-nixzen/p/MLB56669422"],"ml-dual":["MLB79109631","https://www.mercadolivre.com.br/mouse-sem-fio-24ghz-dual-com-bluetooth-conector-usb-recarregavel-para-pc-notebooks-tablets/p/MLB79109631"],"ml-mondial":["MLB22530387","https://www.mercadolivre.com.br/fritadeira-sem-oleo-air-fryer-4l-mondial-1500w-afn-40-bft/p/MLB22530387"],"ml-jbl":["MLB65839916","https://www.mercadolivre.com.br/fone-de-ouvido-jbl-tune-780nc-bluetooth-anc-76h-pure-bass/p/MLB65839916"],"ml-m170":["MLB61457738","https://www.mercadolivre.com.br/mouse-sem-fio-logitech-m170-cores-usb-pilha-inclusa-cor-azul/p/MLB61457738"]}
for d in PRODUCTS:
 if d["id"] in ML_CATALOG:
  d["catalogId"],d["url"]=ML_CATALOG[d["id"]]
  d["kind"]="product"
  # Old search-list prices cannot be attributed to these exact catalog IDs.
  d["price"]=d["reference"]=d["date"]=None
# Images matched directly to their exact product pages in the previous build.
MANUAL_IMAGES={"B0DGLXRFXB":"https://m.media-amazon.com/images/I/41WMBnjyitL._AC_SL1000_.jpg","B0BPP8DRKL":"https://m.media-amazon.com/images/I/51adYWoglYL._AC_SL1500_.jpg","B0F99ZZV44":"https://m.media-amazon.com/images/I/514ZR1J3CPL._AC_SL1000_.jpg","B0FNV6GP6K":"https://m.media-amazon.com/images/I/615c1OkxYwL._AC_SL1500_.jpg","B0H4HKXMFH":"https://m.media-amazon.com/images/I/61tiDiU0uQL._AC_SL1000_.jpg","B0HDYHWNGM":"https://m.media-amazon.com/images/I/31Nf3ydWo5L._AC_SY300_SX300_QL70_ML2_.jpg","ml-mondial":"https://http2.mlstatic.com/D_Q_NP_2X_775407-MLA99776749612_122025-AB.webp","ml-jbl":"https://http2.mlstatic.com/D_Q_NP_2X_862111-MLA107458957457_022026-AB.webp","B0GY8QSDYS":"https://m.media-amazon.com/images/I/51Z14xzHX5L._AC_UL600_SR600,400_.jpg"}
for d in PRODUCTS:
 if d["id"] in MANUAL_IMAGES:d["img"]=MANUAL_IMAGES[d["id"]]
def refresh_images():
 """Read public product pages individually; no API or account credentials."""
 from html.parser import HTMLParser
 from urllib.parse import urlsplit
 import urllib.request
 from concurrent.futures import ThreadPoolExecutor
 class ProductPage(HTMLParser):
  def __init__(self):
   super().__init__(convert_charrefs=True);self.main=[];self.og=[];self.canonical="";self.asin=""
  def handle_starttag(self,tag,attrs):
   a=dict(attrs)
   if tag=="link" and a.get("rel")=="canonical":self.canonical=a.get("href","")
   if tag=="input" and a.get("id")=="ASIN":self.asin=a.get("value","")
   if tag=="meta" and a.get("property") in ("og:image","og:image:secure_url"):self.og.append(a.get("content",""))
   if tag=="img" and a.get("id") in ("landingImage","imgBlkFront"):
    self.main.extend([a.get("data-old-hires",""),a.get("src","")])
 def valid(u,store):
  if not isinstance(u,str):return False
  p=urlsplit(u)
  hosts={"amazon":{"m.media-amazon.com","images-amazon.com","images-na.ssl-images-amazon.com","images-eu.ssl-images-amazon.com"},"ml":{"http2.mlstatic.com","http2.mlstatic.com.br"}}
  return p.scheme=="https" and p.hostname in hosts[store] and not p.username and not p.password and (p.path.startswith("/images/I/") if store=="amazon" else p.path.startswith("/D_"))
 def fetch(d):
  if d.get("img"):return
  if d["kind"]!="product":
   print("BR image skipped: unidentified destination",d["id"]);return
  ident=d["id"] if d["store"]=="amazon" else d.get("catalogId")
  if not ident:return
  url=d["url"].split("?")[0]
  if ident=="B0GY8QSDYS":url="https://www.amazon.com.br/Dapon-Bluetooth-Headphone-Over-Ear-Microfone/dp/B0GY8QSDYS"
  try:
   req=urllib.request.Request(url,headers={"Accept":"text/html","Accept-Language":"pt-BR,pt;q=0.9","User-Agent":"NewestPicks/1.0 (product image reference)"})
   with urllib.request.urlopen(req,timeout=12) as res:
    final=res.geturl();raw=res.read(8000000).decode("utf-8","replace")
   page=ProductPage();page.feed(raw)
   if ident.lower() not in urlsplit(final).path.lower():
    print("BR page identity mismatch:",d["id"],urlsplit(final).path);return
   if page.canonical and ident.lower() not in urlsplit(page.canonical).path.lower():
    print("BR canonical identity mismatch:",d["id"],urlsplit(page.canonical).path);return
   if d["store"]=="amazon" and page.asin and page.asin!=ident:return
   candidates=page.main+page.og if d["store"]=="amazon" else page.og
   if d["store"]=="ml":
    # The catalog page can identify its exact main photograph in Product JSON-LD.
    for block in re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',raw,re.S|re.I):
     try:
      obj=json.loads(block)
      objs=obj if isinstance(obj,list) else obj.get("@graph",[obj])
      for item in objs:
       if isinstance(item,dict) and item.get("@type")=="Product":
        im=item.get("image") or []
        candidates.extend(im if isinstance(im,list) else [im])
     except (ValueError,TypeError,AttributeError):pass
   for pic in candidates:
    if valid(pic,d["store"]):
     d["img"]=pic;print("BR image matched:",d["id"],pic);return
   print("BR image not found:",d["id"])
  except Exception as exc:
   print("BR public product page unavailable:",d["id"],type(exc).__name__,getattr(exc,"code",""))
 # Independently indexed public product references: accept only original store CDN
 # URLs from the exact product's metadata. Never use another site's hosted photo.
 references={
  "B0GY8QSDYS":"https://promos.mrhuboficial.com.br/oferta/dapon-h02d-fone-de-ouvido-bluetooth-headphone-sem-fio-over-ear-com-microfone-ate-22-horas-de-bat",
  "ml-mouse":"https://farejapreco.com.br/p/mercadolivre-MLB56669422/mouse-sem-fio-recarregavel-bluetooth-wireless-optico-ergonomico-sem-fio-led-rgb-",
  "ml-dual":"https://redeachados.com.br/achado/mouse-sem-fio-2-4ghz-dual-com-bluetooth-conector-usb-recarregavel-para-pc-notebo/",
  "ml-m170":"https://despencando.com.br/oferta/mouse-sem-fio-logitech-m170-cores-usb-pilha-inclusa-cor-azul-3889",
  "ml-mondial":"https://descontinho.app/ml/fritadeira-sem-oleo-air-fryer-4l-mondial-1500w-afn-40-bft-mlb22530387",
  "ml-jbl":"https://descontinho.app/ml/fone-de-ouvido-jbl-tune-780nc-bluetooth-anc-76h-pure-bass-mlb65839916",
 }
 def indexed_reference(d):
  if d.get("img") or d["id"] not in references:return
  ident=d.get("catalogId") or d["id"]
  source=references[d["id"]]
  try:
   req=urllib.request.Request(source,headers={"Accept":"text/html","User-Agent":"NewestPicks/1.0 (product image reference)"})
   with urllib.request.urlopen(req,timeout=10) as res:raw=res.read(4000000).decode("utf-8","replace")
   if ident.lower() not in raw.lower():return
   page=ProductPage();page.feed(raw)
   for pic in page.og:
    if valid(pic,d["store"]):
     d["img"]=pic;print("BR original CDN image indexed reference:",d["id"],pic);return
  except Exception as exc:print("BR indexed reference unavailable:",d["id"],type(exc).__name__,getattr(exc,"code",""))
 with ThreadPoolExecutor(max_workers=4) as pool:
  list(pool.map(fetch,PRODUCTS))
  list(pool.map(indexed_reference,PRODUCTS))
 print("BR image coverage:",sum(bool(d.get("img")) for d in PRODUCTS),"/",len(PRODUCTS),"Amazon:",sum(bool(d.get("img")) and d["store"]=="amazon" for d in PRODUCTS),"ML:",sum(bool(d.get("img")) and d["store"]=="ml" for d in PRODUCTS))

GTM="""<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','GTM-PLTTF4WB');</script>"""
US_JS="""(function(){try{const u=new URL(location.href),p=u.searchParams.get('market');if(p==='us'||p==='br'){localStorage.setItem('np_market',p);u.searchParams.delete('market');history.replaceState(null,'',u.pathname+u.search+u.hash);if(p==='br'&&location.pathname==='/')location.replace('/br/');return;}if(location.pathname!=='/'||location.hash)return;const tracking=new URLSearchParams(location.search);if([...tracking.keys()].some(k=>!/^utm_|^(gclid|fbclid|msclkid)$/.test(k)))return;const brTarget='/br/'+location.search;const saved=localStorage.getItem('np_market');if(saved==='us')return;if(saved==='br'){location.replace(brTarget);return;}fetch('/market-region.json',{cache:'no-store',credentials:'same-origin'}).then(r=>r.ok?r.json():null).then(d=>{if(d&&d.market==='br'&&location.pathname==='/'&&!location.hash&&!localStorage.getItem('np_market'))location.replace(brTarget);}).catch(()=>{});}catch(e){}})();"""

def alternates():
 return '<link rel="alternate" hreflang="en-US" href="'+BASE+'/"><link rel="alternate" hreflang="pt-BR" href="'+BASE+'/br/"><link rel="alternate" hreflang="x-default" href="'+BASE+'/">'
def brl(cents):
 return "R$ "+f"{cents/100:,.2f}".replace(",","_").replace(".",",").replace("_",".")
def merchant(d): return "Amazon Brasil" if d["store"]=="amazon" else "Mercado Livre"
def photo(d):
 if not d.get("img"):return '<div class="photo"><span class="missing">Foto não disponível</span></div>'
 expiry=f' data-image-expiry="{e(d["imgExpiry"])}"' if d.get("imgExpiry") else ""
 return f'<div class="photo"><img src="{e(d["img"])}" alt="{e(d["t"])}" loading="lazy" decoding="async" referrerpolicy="no-referrer"{expiry}><span class="missing" hidden>Foto não disponível</span></div>'
def price(d):
 if d.get("price"):
  return f'<div class="price-history"><span class="history-label">Preço encontrado em {e(d["date"])}</span><div class="price-line"><strong>{brl(d["price"])}</strong><span class="price-before"><s>{brl(d["reference"])}</s></span></div><small>Listagem consultada · confirme na loja</small></div>'
 return '<div class="price-fallback"><small>Consulte o preço atual na loja.</small></div>'
def buy(d):
 rel="sponsored nofollow noopener" if d["affiliate"] else "nofollow noopener"
 label=("Buscar produto no "+merchant(d)) if d["kind"]=="listing" else ("Ir para "+merchant(d))
 return f'<a class="buy merchant" href="{e(d["url"])}" target="_blank" rel="{rel}" data-store="{d["store"]}" data-affiliate="{str(d["affiliate"]).lower()}">{e(label)} →</a><span class="paid">{"Link de afiliado" if d["affiliate"] else "Link não remunerado"}</span>'
def card(d):
 badge=f'<span class="tag">{"Amazon Brasil" if d["store"]=="amazon" else "Mercado Livre"}</span>'
 route="#/produto/"+d["id"]
 return f'<article class="product" data-id="{e(d["id"])}" data-store="{d["store"]}" data-cat="{e(d["cat"])}"><div class="imagewrap"><a href="{route}" aria-label="{e(d["t"])}">{photo(d)}</a><button class="save" data-save="{e(d["id"])}" type="button" aria-label="Salvar produto" aria-pressed="false">♡</button></div><div class="cardbody">{badge}<a class="name" href="{route}">{e(d["t"])}</a>{price(d)}{buy(d)}</div></article>'
JS=r"""(function(){const $=id=>document.getElementById(id),rows=JSON.parse($('br-data').textContent),grid=$('br-grid'),track=$('strip-track'),detail=$('br-detail'),catalog=$('br-catalog');let saved=new Set();try{saved=new Set(JSON.parse(localStorage.getItem('np_saved_br')||'[]'))}catch(e){}let onlySaved=false;const norm=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();function refreshSaved(){document.querySelectorAll('[data-save]').forEach(b=>{let on=saved.has(b.dataset.save);b.textContent=on?'♥':'♡';b.setAttribute('aria-pressed',String(on));});}function buttons(){ $('strip-prev').disabled=track.scrollLeft<=2;$('strip-next').disabled=track.scrollLeft+track.clientWidth>=track.scrollWidth-2;}function filter(){let q=norm($('q').value.trim()),s=$('store').value,c=$('cat').value,p=Number($('budget').value),sort=$('sort').value;let ds=rows.filter(d=>(!q||norm(d.t+' '+d.cat).includes(q))&&(!s||d.store===s)&&(!c||d.cat===c)&&(!p||(d.price&&d.price<=p*100))&&(!onlySaved||saved.has(d.id)));if(sort==='price-low')ds.sort((a,b)=>(a.price??Infinity)-(b.price??Infinity));if(sort==='az')ds.sort((a,b)=>a.t.localeCompare(b.t,'pt-BR'));grid.innerHTML=ds.map(d=>d.card).join('');$('count').textContent=ds.length+' produtos';$('empty').hidden=!!ds.length;refreshSaved();}function route(){let id=location.hash.startsWith('#/produto/')?location.hash.slice(10):null;let d=rows.find(x=>x.id===id);catalog.hidden=!!d;$('brand-hero').hidden=!!d;$('featured-strip').hidden=!!d;detail.hidden=!d;if(d){detail.innerHTML=d.detail;window.scrollTo(0,0);}else{onlySaved=location.hash==='#/salvos';filter();buttons();}}track.innerHTML=rows.map(d=>d.card).join('');$('strip-prev').onclick=()=>window.npAnimateStrip(-1);$('strip-next').onclick=()=>window.npAnimateStrip(1);track.addEventListener('scroll',buttons,{passive:true});window.addEventListener('resize',buttons);for(const id of ['q','store','cat','budget','sort'])$(id).addEventListener('input',()=>{if(!detail.hidden)location.hash='#/';filter();});$('reset').onclick=()=>{for(const id of ['q','store','cat','budget','sort'])$(id).value='';onlySaved=false;location.hash='#/';filter();};document.addEventListener('click',ev=>{const b=ev.target.closest('[data-save]');if(b){const id=b.dataset.save;if(saved.has(id))saved.delete(id);else saved.add(id);try{localStorage.setItem('np_saved_br',JSON.stringify([...saved]))}catch(e){}refreshSaved();if(onlySaved)filter();return;}const a=ev.target.closest('a.merchant');if(a){window.dataLayer=window.dataLayer||[];window.dataLayer.push({event:a.dataset.affiliate==='true'?'affiliate_click':'merchant_click',market:'BR',merchant:a.dataset.store,destination_url:a.href});return;}if(!ev.target.closest('a,button,input,select,label')){const c=ev.target.closest('article.product');if(c)location.hash='/produto/'+c.dataset.id;}});window.addEventListener('hashchange',route);route();requestAnimationFrame(buttons);document.addEventListener('error',ev=>{const i=ev.target;if(i.tagName==='IMG'&&i.closest('.photo')){i.hidden=true;i.removeAttribute('src');const m=i.parentElement.querySelector('.missing');if(m)m.hidden=false;}},true);function expire(){document.querySelectorAll('img[data-image-expiry]').forEach(i=>{if(Date.now()>=Date.parse(i.dataset.imageExpiry)){i.hidden=true;i.removeAttribute('src');const m=i.parentElement.querySelector('.missing');if(m)m.hidden=false;}});}new MutationObserver(expire).observe(document.body,{childList:true,subtree:true});expire();setInterval(expire,60000);})();"""
def details(d):
 return f'<p class="crumb"><a href="#/">← Voltar aos produtos</a></p><section class="panel detailgrid"><div>{photo(d)}</div><div><span class="tag">{merchant(d)}</span><h1>{e(d["t"])}</h1><p>Confira especificações, vendedor, condições de pagamento e entrega no anúncio da loja.</p><p>{"Este link abre uma lista de resultados para localizar o produto." if d["kind"]=="listing" else "Confira o anúncio e a disponibilidade antes de comprar."}</p></div><aside>{price(d)}{buy(d)}</aside></section>'
def generate(dest):
 refresh_images()
 home=dest/'index.html';html=home.read_text(encoding='utf-8')
 br=dest/'br';br.mkdir(exist_ok=True)
 # Extract exactly the existing production stylesheet; share the same external
 # carousel style and animation. No separate visual theme.
 css=''.join(re.findall(r'<style[^>]*>(.*?)</style>',html,re.S))
 assert '.brand-hero' in css and '.product' in css and '.filterpanel' in css
 (br/'style.css').write_text(css,encoding='utf-8')
 (br/'market.js').write_text(JS,encoding='utf-8')
 (dest/'market-region.json').write_text('{"market":"us"}',encoding='utf-8')
 (br/'market-region.json').write_text('{"market":"br"}',encoding='utf-8')
 (dest/'market-selector.js').write_text(US_JS,encoding='utf-8')
 cards=''.join(map(card,PRODUCTS))
 data=json.dumps([dict(d,card=card(d),detail=details(d)) for d in PRODUCTS],ensure_ascii=False).replace('<','\\u003c')
 cats=''.join(f'<option>{e(c)}</option>' for c in sorted({d['cat'] for d in PRODUCTS}))
 page=f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><title>NewestPicks Brasil | Ofertas e produtos</title><meta name="description" content="Encontre produtos, ofertas e recomendações da Amazon Brasil e do Mercado Livre em um só catálogo."><link rel="canonical" href="{BASE}/br/">{alternates()}<link rel="icon" href="/favicon.png"><link rel="stylesheet" href="/br/style.css"><link rel="stylesheet" href="/storefront-carousel-v2.css">{GTM}<script src="/storefront-motion-v3.js" defer></script><script src="/br/market.js" defer></script></head><body><div class="status"><div class="wrap"><span class="pill">🇧🇷 Brasil · R$</span><span class="pill">Amazon Brasil + Mercado Livre</span><span class="right">{len(PRODUCTS)} produtos e seleções</span></div></div><nav class="nav"><div class="wrap"><a class="logo" href="/br/">Newest<span>Picks</span></a><a href="#/">Início</a><a href="#catalogo">Produtos</a><a href="#/salvos">Favoritos</a><a href="/?market=us" lang="en-US">🇺🇸 United States</a><div class="search"><input type="search" id="q" aria-label="Buscar produtos" placeholder="Buscar produtos..."></div></div></nav><section class="wrap brand-hero" id="brand-hero"><div><h2>Encontre algo que vale a pena comprar.</h2><p>Ofertas, produtos e oportunidades na Amazon Brasil e no Mercado Livre.</p></div><div class="hero-actions"><a class="hero-primary" href="#catalogo">Ver todos os produtos</a></div></section><section class="wrap featured-strip" id="featured-strip"><div class="strip-head"><div><h2>Produtos em destaque</h2><p>Descobertas das duas lojas · confira as condições atuais</p></div></div><div class="strip-viewport"><div class="strip-track" id="strip-track" tabindex="0" aria-label="Carrossel de produtos"></div><div class="strip-controls"><button id="strip-prev" aria-label="Produtos anteriores" type="button">‹</button><button id="strip-next" aria-label="Próximos produtos" type="button">›</button></div></div></section><main class="wrap" id="main"><section id="br-catalog"><header class="intro catalog-intro" id="catalogo"><h1>Ofertas e produtos no Brasil</h1><span id="count">{len(PRODUCTS)} produtos</span></header><p class="reviewnote compact-disclosure">Preços encontrados em listagens não garantem o preço atual. Links de afiliados são identificados; podemos receber comissão por compras qualificadas.</p><section class="filterpanel"><div class="filtertop"><h2>Filtrar produtos</h2><button class="chip" id="reset" type="button">Limpar filtros</button></div><div class="filterfields"><label>Loja<select id="store"><option value="">Todas as lojas</option><option value="amazon">Amazon Brasil</option><option value="ml">Mercado Livre</option></select></label><label>Categoria<select id="cat"><option value="">Todas as categorias</option>{cats}</select></label><label>Orçamento<select id="budget"><option value="">Qualquer valor</option><option value="50">Até R$ 50</option><option value="100">Até R$ 100</option><option value="500">Até R$ 500</option></select></label><label>Ordenar<select id="sort"><option value="">Relevância</option><option value="price-low">Menor preço encontrado</option><option value="az">Nome A–Z</option></select></label></div></section><div class="grid" id="br-grid">{cards}</div><p class="empty" id="empty" hidden>Nenhum produto encontrado.</p></section><section id="br-detail" hidden></section></main><footer class="wrap foot"><p><strong>NewestPicks Brasil</strong> · Site independente de descoberta de produtos. Como associado da Amazon, ganho com compras qualificadas. Confira preços e disponibilidade nas lojas.</p><p><a href="/?market=us">United States / English</a> · <a href="mailto:newestpicks81@gmail.com">Contato</a></p></footer><script id="br-data" type="application/json">{data}</script></body></html>"""
 (br/'index.html').write_text(page,encoding='utf-8')
 html=html.replace('</head>',alternates()+'<script src="/market-selector.js" defer></script></head>',1)
 link='<a href="/br/" hreflang="pt-BR" lang="pt-BR" style="display:block;text-align:center;padding:5px 12px;background:#e5f6e9;color:#075740;font-size:12px;font-weight:700">🇧🇷 Brasil · Português · Ofertas em R$ →</a>'
 html,n=re.subn(r'<body\b[^>]*>',lambda m:m.group(0)+link,html,count=1)
 assert n==1
 home.write_text(html,encoding='utf-8')
 sitemap=dest/'sitemap.xml';xml=sitemap.read_text(encoding='utf-8')
 assert '</urlset>' in xml and f'<loc>{BASE}/br/</loc>' not in xml
 xml=xml.replace('</urlset>',f'<url><loc>{BASE}/br/</loc></url></urlset>')
 ET.fromstring(xml);sitemap.write_text(xml,encoding='utf-8')
 assert {d['store'] for d in PRODUCTS}=={'amazon','ml'}
 assert len({d['id'] for d in PRODUCTS})==len(PRODUCTS)
 assert page.count('<h1>')==1 and "storefront-carousel-v2.css" in page and "storefront-motion-v3.js" in page
 subprocess.run(['node','--check',str(br/'market.js')],check=True)
 print(f"Brazil storefront: {len(PRODUCTS)} mixed catalog records, shared US stylesheet and carousel; JavaScript syntax verified")
if __name__=='__main__':generate(Path(sys.argv[1]))
