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

# Individually researched Brazilian product pages, December 11, 2026.
PRODUCTS.extend(amazon(*row) for row in [["B076PQYBN3","Air fryer Midea 4 L 220 V branca e preta","Casa e cozinha"],["B0DY364D4K","Air fryer Philips Walita digital 7,2 L 220 V NA341/09","Casa e cozinha"],["B0DY2MB9WT","Air fryer Philips Walita duplo cesto 7,1 L 110 V NA150/00","Casa e cozinha"],["B0B8QYKJW2","Air fryer Philips Walita Essential XL conectada 6,2 L","Casa e cozinha"],["B0D98VK8PP","Air fryer Philips Walita Série 1000 XL 6,2 L 110 V","Casa e cozinha"],["B0C2JFGFK9","Liquidificador Oster 1100 Full 3,2 L cinza 127 V","Casa e cozinha"],["B0FRCM6QZS","Forno elétrico Electrolux Experience 80 L OE8EA","Casa e cozinha"],["B0D369SKPK","Cafeteira portátil AeroPress Go Plus crème","Casa e cozinha"],["B0GT6LHMSC","Forno air fryer 12 L 220 V preto","Casa e cozinha"],["B0FQWGG5QV","Cafeteira espresso Spirit SCE1 3 em 1 branca 110 V","Casa e cozinha"],["B08XQWLDKP","Parafusadeira furadeira Bosch GSR 1000 Smart 12 V","Ferramentas"],["B07CTN7X2Y","Kit Bosch X-Line de pontas e brocas 33 peças","Ferramentas"],["B0DK7X4DPD","Teclado mecânico Redragon Ucal Pro ABNT2 switch marrom","Informática"],["B0F3PQHWTZ","Fone Sony WH-1000XM6 preto com cancelamento de ruído","Eletrônicos"],["B0H7L9RK6S","Headset Havit H2015 Pro preto","Eletrônicos"],["B0DVCJ3JSQ","Kit Logitech M170 preto e mouse pad Studio Series grafite","Informática"],["B0CJ9RGJ18","Mouse gamer Logitech G Pro X Superlight 2 preto","Informática"],["B0FC5SJNQX","Mouse Logitech MX Master 4 grafite","Informática"],["B08TMCHQJM","Mouse gamer Logitech G Pro X Superlight preto","Informática"],["B089Y8BR2P","Fone Bluetooth QCY T1C preto","Eletrônicos"],["B0C6KJ3R71","Fone Anker Soundcore Space One branco","Eletrônicos"],["B0C37GPH4B","Redken Extreme Play Safe leave-in 250 ml","Beleza"],["B0CRHVRZWY","Redken Acidic Color Gloss leave-in 190 ml","Beleza"],["B0F8VX632S","Redken All Soft shampoo 500 ml","Beleza"]])
for id,title,cat,url in [["MLB47809248","Caixa de som JBL Flip 7 preta","Eletrônicos","https://www.mercadolivre.com.br/caixa-de-som-bluetooth-jbl-flip-7-jbl-pro-sound-com-ai-sound-boost-ip68-auracast-ate-16h-de-reproducao-playtime-boost-pushlock-e-audio-sem-perdas-usb-c-preta/p/MLB47809248"],["MLB45929271","Fone JBL Tune Flex 2 preto","Eletrônicos","https://www.mercadolivre.com.br/fone-de-ouvido-tws-jbl-tune-flex-2-bluetooth-jbl-pure-bass-som-espacial-drivers-de-12-mm-cancelamento-adaptativo-de-ruido-smart-ambient-6-microfones-ate-48h-de-bateria-preto/p/MLB45929271"],["MLB18610706","Combo Logitech MK235 ABNT2 grafite","Informática","https://www.mercadolivre.com.br/logitech-mk235-abnt2-portugues-teclado-e-mouse-grafite-preto/p/MLB18610706"],["MLB15578949","Liquidificador Mondial Turbo Power L-99 FB preto","Casa e cozinha","https://www.mercadolivre.com.br/liquidificador-turbo-power-mondial-preto-550w-l-99-fb/p/MLB15578949"]]:
 PRODUCTS.append(dict(id=id,catalogId=id,t=title,store='ml',cat=cat,url=url,affiliate=False,kind='product'))
# Batch sourced from individual public Amazon Brazil pages, 2026-12-11.
PRODUCTS.extend(amazon(*row) for row in [["B0FPPJF4Y7","Samsung Galaxy A17 5G 128 GB cinza","Eletrônicos"],["B0DYVNCJB1","Samsung Galaxy A36 5G 128 GB verde","Eletrônicos"],["B0DYVNRG3B","Samsung Galaxy A36 5G 128 GB branco","Eletrônicos"],["B0GVT85MNH","Samsung Galaxy A37 5G 128 GB verde","Eletrônicos"],["B0GVT89H5W","Samsung Galaxy A37 5G 128 GB preto","Eletrônicos"],["B0FTCYVMVC","Samsung Galaxy S25 FE 5G 128 GB azul-marinho","Eletrônicos"],["B0GVT1T3PB","Samsung Galaxy A57 5G 128 GB cinza","Eletrônicos"],["B0H85974N5","Samsung Galaxy A27 5G 128 GB preto","Eletrônicos"],["B0FPJ5GYPG","Samsung Galaxy A07 128 GB verde","Eletrônicos"],["B0GVT7QXF7","Samsung Galaxy A57 5G 128 GB lilás","Eletrônicos"],["B0BBWJH1P8","SSD Kingston NV2 500 GB M.2 NVMe","Informática"],["B0BBWH1R8H","SSD Kingston NV2 1 TB M.2 NVMe","Informática"],["B0DBR3DZWG","SSD Kingston NV3 1 TB M.2 NVMe","Informática"],["B0DBR9RZLV","SSD Kingston NV3 500 GB M.2 NVMe","Informática"],["B0FD2LGBZF","SSD Kingston NV3 1 TB M.2 2230","Informática"],["B0DBR6TRZQ","SSD Kingston NV3 2 TB M.2 NVMe","Informática"],["B0D9HJNR5W","SSD externo Kingston XS1000R 1 TB vermelho","Informática"],["B0CCQG7RS8","SSD externo Kingston XS1000 2 TB","Informática"],["B0D9HL9WKZ","SSD externo Kingston XS1000R 2 TB vermelho","Informática"],["B0H6QJG8FK","Jogo de panelas Tramontina Turim 13 peças com panela de pressão","Casa e cozinha"],["B0G2T157KF","LEGO DUPLO Quartel-general da Equipe Aranha 65 peças","Brinquedos"],["B0DJDLS8Q1","LEGO Horizon Adventures Nintendo Switch","Games"],["B07FTNFM4T","Maleta organizadora Tramontina 17 polegadas","Ferramentas"],["B0DVZSG8D5","Processador AMD Ryzen 9 9950X3D AM5","Informática"],["B0F8BR2H6Z","Placa de vídeo MSI RTX 5060 Ti Shadow OC 16 GB","Informática"],["B07RK4HST7","CeraVe loção hidratante corporal 473 ml","Beleza"],["B0CLDRS18S","Aspirador automotivo WAP Car 12V2","Automotivo"],["B0CQKCQZL7","Shampoo Elseve Glycolic Gloss 400 ml","Beleza"],["B0CTGD2SJY","Cabo USB-C NoirVogel para periféricos Logitech","Informática"],["B08Y1CYNF3","Shampoo Redken All Soft 300 ml","Beleza"],["B0BMKJ9HGT","Fone QCY HT05 Melobuds ANC preto","Eletrônicos"],["B0BKPYLT73","Fone QCY HT05 Melobuds ANC branco","Eletrônicos"],["B0F7CDZ7SB","Shampoo WF Renew 1 L","Beleza"],["B0CFFD7K4F","Headphone QCY H3 ANC preto","Eletrônicos"],["B0CRTYZG5C","Fone Anker Soundcore P30i ANC","Eletrônicos"],["B0D349LCXB","Headphone QCY H2 Pro Bluetooth","Eletrônicos"],["B0CGBCK7MW","Lola Cosmetics Xapadinha shampoo 250 ml","Beleza"],["B093QNKSYR","Shampoo Redken Acidic Bonding Concentrate 1 L","Beleza"]])
# Images matched directly to their exact product pages in the previous build.
MANUAL_IMAGES={"B0DGLXRFXB":"https://m.media-amazon.com/images/I/41WMBnjyitL._AC_SL1000_.jpg","B0BPP8DRKL":"https://m.media-amazon.com/images/I/51adYWoglYL._AC_SL1500_.jpg","B0F99ZZV44":"https://m.media-amazon.com/images/I/514ZR1J3CPL._AC_SL1000_.jpg","B0FNV6GP6K":"https://m.media-amazon.com/images/I/615c1OkxYwL._AC_SL1500_.jpg","B0H4HKXMFH":"https://m.media-amazon.com/images/I/61tiDiU0uQL._AC_SL1000_.jpg","B0HDYHWNGM":"https://m.media-amazon.com/images/I/31Nf3ydWo5L._AC_SY300_SX300_QL70_ML2_.jpg","ml-mondial":"https://http2.mlstatic.com/D_Q_NP_2X_775407-MLA99776749612_122025-AB.webp","ml-jbl":"https://http2.mlstatic.com/D_Q_NP_2X_862111-MLA107458957457_022026-AB.webp","B0GY8QSDYS":"https://m.media-amazon.com/images/I/51Z14xzHX5L._AC_UL600_SR600,400_.jpg","B076PQYBN3":"https://m.media-amazon.com/images/I/51ACuONi+TL._AC_SL1000_.jpg","B0DY364D4K":"https://m.media-amazon.com/images/I/61Q0Yp3n8pL._AC_SL1500_.jpg","B0DY2MB9WT":"https://m.media-amazon.com/images/I/61wMbUKJ0QL._AC_SL1500_.jpg","B0B8QYKJW2":"https://m.media-amazon.com/images/I/51PfNPOdrxL._AC_SL1000_.jpg","B0FRCM6QZS":"https://m.media-amazon.com/images/I/51KrDPasvRL._AC_SL1000_.jpg","B0D369SKPK":"https://m.media-amazon.com/images/I/511l2ZbPGTL._AC_SL1500_.jpg","B0C2JFGFK9":"https://m.media-amazon.com/images/I/61tP626zBVL._AC_SL1500_.jpg","B0D98VK8PP":"https://m.media-amazon.com/images/I/510Uj5C7LdL._AC_SL1334_.jpg","B0GT6LHMSC":"https://m.media-amazon.com/images/I/51NQUspXSzL._AC_SL1024_.jpg","B0FQWGG5QV":"https://m.media-amazon.com/images/I/61veV4yQRSL._AC_SL1500_.jpg","B07CTN7X2Y":"https://m.media-amazon.com/images/I/61dkAeB2rXL._SL1000_.jpg","B08XQWLDKP":"https://m.media-amazon.com/images/I/61nXSgxFHeL._AC_SL1000_.jpg","B0DK7X4DPD":"https://m.media-amazon.com/images/I/61zoXbqrUtL._AC_SL1000_.jpg","B0DVCJ3JSQ":"https://m.media-amazon.com/images/I/41tpg1M7mwL._AC_SL1001_.jpg","B0F3PQHWTZ":"https://m.media-amazon.com/images/I/61ddahpESML._AC_SL1500_.jpg","B0H7L9RK6S":"https://m.media-amazon.com/images/I/71jWpV1m4IL._AC_SL1500_.jpg","B0CJ9RGJ18":"https://m.media-amazon.com/images/I/51q9s7lvdpL._AC_SL1500_.jpg","B0FC5SJNQX":"https://m.media-amazon.com/images/I/61z3ENJubZL._AC_SL1500_.jpg","B08TMCHQJM":"https://m.media-amazon.com/images/I/61WRvXLabPL._AC_SL1500_.jpg","B089Y8BR2P":"https://m.media-amazon.com/images/I/415z+9izwML._AC_SL1000_.jpg","B0C6KJ3R71":"https://m.media-amazon.com/images/I/61PWXbiS9qL._AC_SL1500_.jpg","B0F8VX632S":"https://m.media-amazon.com/images/I/71L9meBO-GL._AC_SL1500_.jpg","B0CRHVRZWY":"https://m.media-amazon.com/images/I/61mVlUd+5kL._AC_SL1500_.jpg","B0C37GPH4B":"https://m.media-amazon.com/images/I/619QEfP1tCL._AC_SL1500_.jpg","ml-mouse":"https://http2.mlstatic.com/D_NQ_NP_2X_740877-MLA111838789216_062026-F.webp","MLB18610706":"https://http2.mlstatic.com/D_NQ_NP_735713-MLA99973706633_112025-F.jpg","B0FPPJF4Y7":"https://m.media-amazon.com/images/I/61-i0SOp0eL._AC_SL1500_.jpg","B0DYVNRG3B":"https://m.media-amazon.com/images/I/613Vrz+GcaL._AC_SL1500_.jpg","B0GVT85MNH":"https://m.media-amazon.com/images/I/51nJuNN5hPL._AC_SL1080_.jpg","B0FTCYVMVC":"https://m.media-amazon.com/images/I/610jDH7uwNL._AC_SL1500_.jpg","B0GVT89H5W":"https://m.media-amazon.com/images/I/515VjUyFG6L._AC_SL1080_.jpg","B0GVT1T3PB":"https://m.media-amazon.com/images/I/51LpX2qhRfL._AC_SL1080_.jpg","B0H85974N5":"https://m.media-amazon.com/images/I/51YHHhZKpJL._AC_SL1000_.jpg","B0GVT7QXF7":"https://m.media-amazon.com/images/I/51VZg1VWMlL._AC_SL1080_.jpg","B0FPJ5GYPG":"https://m.media-amazon.com/images/I/51G8vgohj0L._AC_SL1000_.jpg","B0BBWJH1P8":"https://m.media-amazon.com/images/I/71NfMZKkpQL._AC_SL1500_.jpg","B0BBWH1R8H":"https://m.media-amazon.com/images/I/71NfMZKkpQL._AC_SL1500_.jpg","B0DBR3DZWG":"https://m.media-amazon.com/images/I/71ZnK38jZzL._AC_SL1500_.jpg","B0FD2LGBZF":"https://m.media-amazon.com/images/I/61DRTZhZsiL._AC_SL1500_.jpg","B0DBR9RZLV":"https://m.media-amazon.com/images/I/71lCFgczaBL._AC_SL1500_.jpg","B0DBR6TRZQ":"https://m.media-amazon.com/images/I/71sYA7JZeOL._AC_SL1500_.jpg","B0D9HJNR5W":"https://m.media-amazon.com/images/I/61++HD4-KkL._SL1500_.jpg","B0H6QJG8FK":"https://m.media-amazon.com/images/I/61Il-23kYGL._AC_SL1200_.jpg","B0D9HL9WKZ":"https://m.media-amazon.com/images/I/61++HD4-KkL._SL1500_.jpg","B0CCQG7RS8":"https://m.media-amazon.com/images/I/71NNxdF5D6L._AC_SL1500_.jpg","B0G2T157KF":"https://m.media-amazon.com/images/I/81OYrqZFUML._AC_SL1500_.jpg","B0DJDLS8Q1":"https://m.media-amazon.com/images/I/81MtfFqZWKL._AC_SL1500_.jpg","B07FTNFM4T":"https://m.media-amazon.com/images/I/81PxFLL-KSL._AC_SL1500_.jpg","B0DVZSG8D5":"https://m.media-amazon.com/images/I/71hZfMZNZuL._AC_SL1500_.jpg","B0F8BR2H6Z":"https://m.media-amazon.com/images/I/71ChfNCaoIL._AC_SL1500_.jpg","B07RK4HST7":"https://m.media-amazon.com/images/I/61vyW3Dl-7L._AC_SL1500_.jpg","B0CQKCQZL7":"https://m.media-amazon.com/images/I/71tKEg+KO6L._AC_SL1500_.jpg","B0CLDRS18S":"https://m.media-amazon.com/images/I/71zj-+xJrbL._AC_SL1500_.jpg","B0CTGD2SJY":"https://m.media-amazon.com/images/I/51RmvPfeMcL._AC_SL1200_.jpg","B08Y1CYNF3":"https://m.media-amazon.com/images/I/71ldsxWU0zL._AC_SL1500_.jpg","B0BMKJ9HGT":"https://m.media-amazon.com/images/I/51cf2LQtBXL._AC_SL1000_.jpg","B0BKPYLT73":"https://m.media-amazon.com/images/I/41NXTEK17dL._AC_SL1000_.jpg","B0F7CDZ7SB":"https://m.media-amazon.com/images/I/51E5giTVoSL._AC_SL1200_.jpg","B0CFFD7K4F":"https://m.media-amazon.com/images/I/51MvjUv989L._AC_SL1000_.jpg","B0CRTYZG5C":"https://m.media-amazon.com/images/I/51sd+DRfpXL._AC_SL1500_.jpg","B0CGBCK7MW":"https://m.media-amazon.com/images/I/61JLSYqkKdL._AC_SL1500_.jpg","B093QNKSYR":"https://m.media-amazon.com/images/I/51FpIXYhEXL._AC_SL1500_.jpg"}
for d in PRODUCTS:
 if d["id"] in MANUAL_IMAGES:d["img"]=MANUAL_IMAGES[d["id"]]

def import_curated():
 from urllib.parse import urlsplit
 from datetime import datetime,timezone
 root=Path(__file__).resolve().parent
 paths=[root/"catalog_br_curated.json"]
 byid={(d["store"],d.get("catalogId",d["id"])):d for d in PRODUCTS}
 now=datetime.now(timezone.utc)
 for path in paths:
  if not path.is_file():continue
  batch=json.loads(path.read_text(encoding="utf-8"))
  assert isinstance(batch,list)
  for x in batch:
   if not isinstance(x,dict):continue
   store=x.get("store");id=x.get("id");title=x.get("t");cat=x.get("cat");img=x.get("img");source=x.get("source")
   if store not in ("amazon","ml") or not all(isinstance(v,str) and v.strip() for v in (id,title,cat,img,source)):continue
   if not re.fullmatch(r"[A-Z0-9]{10}" if store=="amazon" else r"MLB\d{6,12}",id):continue
   u=urlsplit(img);src=urlsplit(source)
   if u.scheme!="https" or src.scheme!="https" or u.username or u.password or src.username or src.password:continue
   if store=="amazon":
    if u.hostname not in ("m.media-amazon.com","images-amazon.com","images-na.ssl-images-amazon.com","images-eu.ssl-images-amazon.com") or not u.path.startswith("/images/I/"):continue
    if src.hostname not in ("www.amazon.com.br","amazon.com.br") or id not in src.path:continue
    if x.get("sourceType")=="creators_api":
     try:
      expiry=datetime.fromisoformat(str(x.get("contentExpiry","")).replace("Z","+00:00"))
      image_expiry=datetime.fromisoformat(str(x.get("imgExpiry","")).replace("Z","+00:00"))
      if expiry.tzinfo is None or image_expiry.tzinfo is None or expiry<=now or image_expiry<=now:continue
     except (TypeError,ValueError):continue
    d=amazon(id,title[:240],cat[:80])
   else:
    if u.hostname not in ("http2.mlstatic.com","http2.mlstatic.com.br") or not u.path.startswith("/D_"):continue
    if src.hostname not in ("www.mercadolivre.com.br","mercadolivre.com.br","produto.mercadolivre.com.br") or id not in src.path.replace("-",""):continue
    d=dict(id=id,catalogId=id,t=title[:240],cat=cat[:80],store="ml",url=source.split("?")[0],affiliate=False,kind="product")
    link=x.get("affiliateUrl")
    if isinstance(link,str) and re.fullmatch(r"https://meli\.la/[A-Za-z0-9]+",link):
     d.update(url=link,affiliate=True)
   d.update(img=img,source=source)
   if store=="amazon" and x.get("sourceType")=="creators_api":
    for key in ("imgExpiry","contentExpiry","price","reference","discount","date","priceSource","priceBasis","priceDateKind","priceCheckedAt","priceCurrency","discountExpiry","sourceType"):
     if key in x:d[key]=x[key]
   prior=byid.get((store,id))
   if prior:
    prior.update(img=img,source=source)
    if store=="amazon" and x.get("sourceType")=="creators_api":
     for key in ("imgExpiry","contentExpiry","price","reference","discount","date","priceSource","priceBasis","priceDateKind","priceCheckedAt","priceCurrency","discountExpiry","sourceType"):
      if key in x:prior[key]=x[key]
    if d.get('affiliate'):prior.update(url=d['url'],affiliate=True)
   else:
    PRODUCTS.append(d);byid[(store,id)]=d



def observed_price(d,amount,reference=None):
 from datetime import datetime,timezone,timedelta
 if not isinstance(amount,int) or not 0<amount<=100000000:return
 d["price"]=amount
 d["reference"]=reference if isinstance(reference,int) and amount<reference<=100000000 else None
 d["discount"]=int(100*(d["reference"]-amount)/d["reference"]) if d["reference"] else 0
 d["date"]=datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y")
def money_cents(s):
 s=s.replace("\xa0"," ").strip()
 m=re.fullmatch(r"(?:R\$\s*)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?",s)
 if not m:return None
 return int(m[1].replace(".",""))*100+int(m[2] or 0)

NEW_RESEARCH=[]
def collect_public_ml_listings():
 """One-time collection of product cards from specific publicly indexed ML storefronts.
 No authentication, API, retries, or attempts to bypass verification pages.
 Keep a card only when the original image and a specific item link belong to it."""
 from urllib.request import Request,urlopen
 from urllib.parse import urlsplit, urljoin
 from html.parser import HTMLParser
 from concurrent.futures import ThreadPoolExecutor
 sources=[["Ferramentas","https://www.mercadolivre.com.br/loja/leroy-merlin"],["Brinquedos","https://www.mercadolivre.com.br/loja/ri-happy-466124"],["Moda","https://www.mercadolivre.com.br/loja/farm"],["Informática","https://www.mercadolivre.com.br/loja/kabum"],["Moda","https://www.mercadolivre.com.br/loja/havaianas"],["Brinquedos","https://www.mercadolivre.com.br/loja/ri-happy-466124?category_id=MLB420388&client=recoview-selleritems&item_id=MLB5336509427&official_store_id=466124&recos_listing=true"],["Informática","https://www.mercadolivre.com.br/loja/kabum?category_id=MLB1648&client=recoview-selleritems&item_id=MLB7990798660&official_store_id=439342&recos_listing=true"],["Informática","https://www.mercadolivre.com.br/loja/kabum?category_id=MLB5867&client=recoview-selleritems&item_id=MLB5108717047&official_store_id=439342&recos_listing=true"],["Informática","https://www.mercadolivre.com.br/loja/kabum?category_id=MLB63102&client=recoview-selleritems&item_id=MLB7478993388&official_store_id=439342&recos_listing=true"],["Eletrônicos","https://www.mercadolivre.com.br/loja/kabum?category_id=MLB6777&client=recoview-selleritems&item_id=MLB5108790501&official_store_id=439342&recos_listing=true"],["Informática","https://www.mercadolivre.com.br/loja/kabum?category_id=MLB3843&client=recoview-selleritems&item_id=MLB7500474596&official_store_id=439342&recos_listing=true"],["Eletrônicos","https://www.mercadolivre.com.br/loja/kabum?category_id=MLB1672&client=recoview-selleritems&item_id=MLB7499081732&official_store_id=439342&recos_listing=true"],["Ferramentas","https://www.mercadolivre.com.br/loja/leroy-merlin?category_id=MLB5726&client=recoview-selleritems&item_id=MLB7970230244&official_store_id=52582&recos_listing=true"],["Casa e cozinha","https://www.mercadolivre.com.br/loja/mm-store?category_id=MLB108704&client=recoview-selleritems&item_id=MLB7568685226&official_store_id=215142&recos_listing=true"],["Casa e cozinha","https://www.mercadolivre.com.br/loja/mm-store?category_id=MLB188064&client=recoview-selleritems&item_id=MLB5250885838&official_store_id=215142&recos_listing=true"],["Moda","https://www.mercadolivre.com.br/loja/averse?category_id=MLB421969&client=recoview-selleritems&item_id=MLB6537844334&official_store_id=376674&recos_listing=true"],["Casa e cozinha","https://www.mercadolivre.com.br/loja/koerich?category_id=MLB21168&client=recoview-selleritems&item_id=MLB4776472828&official_store_id=3601&recos_listing=true"],["Eletrônicos","https://www.mercadolivre.com.br/loja/mercado-livre?category_id=MLB6851&client=recoview-selleritems&item_id=MLB6224712940&official_store_id=2707&recos_listing=true"],["Eletrônicos","https://www.mercadolivre.com.br/loja/casas-bahia?category_id=MLB1676&client=recoview-selleritems&item_id=MLB4271667399&official_store_id=60822&recos_listing=true"],["Casa e cozinha","https://www.mercadolivre.com.br/loja/mercado-livre?category_id=MLB16543&client=recoview-selleritems&item_id=MLB4898862211&official_store_id=2707&recos_listing=true"]]
 allowed={"www.mercadolivre.com.br","produto.mercadolivre.com.br","mercadolivre.com.br"}
 def product_link(url):
  p=urlsplit(url)
  if p.scheme!="https" or p.hostname not in allowed:return None
  m=re.search(r"/p/(MLB\d+)(?:/|$)",p.path) or re.search(r"/(MLB-\d+)(?:-|/|$)",p.path)
  if not m:return None
  return m[1].replace("-",""),p._replace(query="",fragment="").geturl()
 def original_image(url):
  p=urlsplit(url)
  return p.scheme=="https" and p.hostname in ("http2.mlstatic.com","http2.mlstatic.com.br") and p.path.startswith("/D_")
 class Cards(HTMLParser):
  def __init__(self,cat):
   super().__init__(convert_charrefs=True)
   self.cat=cat;self.active=None;self.depth=0;self.rows=[];self.title_depth=0;self.stack=[]
  def handle_starttag(self,tag,attrs):
   a=dict(attrs);classes=set(a.get("class","").split())
   void=tag in {"img","input","meta","br","hr","link","source","wbr","area","base","col","embed","param","track"}
   if self.active is None:
    if tag in ("div","li","article") and classes.intersection({"poly-card","ui-search-layout__item"}):
     self.active={"links":{},"images":[],"titles":[],"alt":[],"prices":[]};self.depth=1;self.stack=[(tag,classes,None)]
    return
   if not void:
    self.depth+=1
    mode=next((x[2] for x in reversed(self.stack) if x[2]),None)
    if classes.intersection({"poly-price__current","ui-search-price__second-line"}):mode="current"
    if tag=="s" or classes.intersection({"andes-money-amount--previous","poly-price__original","ui-search-price__original"}):mode="previous"
    self.stack.append((tag,classes,mode))
    if "andes-money-amount" in classes and mode:
     label=a.get("aria-label","")
     m=re.fullmatch(r"(\d+)\s+reais?(?:\s+(?:com|e)\s+(\d+)\s+centavos?)?",label.strip(),re.I)
     value=int(m[1])*100+int(m[2] or 0) if m else money_cents(label)
     self.active["prices"].append({"mode":mode,"depth":self.depth,"amount":value,"fraction":"","cents":""})
   if tag=="a":
    link=product_link(a.get("href",""))
    if link:self.active["links"][link[0]]=link[1]
    if classes.intersection({"poly-component__title","ui-search-link"}):
     self.title_depth=self.depth
   if tag in ("h2","h3"):self.title_depth=self.depth
   if tag=="img":
    for key in ("data-src","src","data-original"):
     val=a.get(key,"")
     if original_image(val) and val not in self.active["images"]:self.active["images"].append(val)
    if a.get("alt"):self.active["alt"].append(a["alt"])
  def handle_data(self,data):
   if self.active and self.title_depth and data.strip():self.active["titles"].append(data.strip())
   if self.active and self.active["prices"] and self.stack:
    p=self.active["prices"][-1];classes=self.stack[-1][1]
    if self.depth>=p["depth"] and "andes-money-amount__fraction" in classes:p["fraction"]+=data.strip()
    if self.depth>=p["depth"] and "andes-money-amount__cents" in classes:p["cents"]+=data.strip()
  def handle_endtag(self,tag):
   if self.active is None:return
   if tag in {"img","input","meta","br","hr","link","source","wbr","area","base","col","embed","param","track"}:return
   if self.title_depth==self.depth:self.title_depth=0
   self.depth-=1
   if self.stack:self.stack.pop()
   if self.depth>0:return
   a=self.active;self.active=None;self.title_depth=0
   if len(a["links"])!=1 or not a["images"]:return
   id,url=next(iter(a["links"].items()))
   title=" ".join(a["titles"]).strip() or (a["alt"][0] if a["alt"] else "")
   if len(title)<8 or len(title)>240:return
   if re.search(r"(?i)\b(?:arma de fogo|muniç|cigarro|vape|whisky|vodka|cerveja|vinho|sildenafil|seringa)\b",title):return
   row=dict(id=id,catalogId=id,t=title,store="ml",cat=self.cat,url=url,affiliate=False,kind="product",img=a["images"][0])
   prices={"current":set(),"previous":set()}
   for p in a["prices"]:
    amount=p["amount"]
    if amount is None and p["fraction"]:
     amount=money_cents(p["fraction"]+(","+p["cents"] if p["cents"] else ""))
    if amount:prices[p["mode"]].add(amount)
   if len(prices["current"])==1:
    observed_price(row,next(iter(prices["current"])),next(iter(prices["previous"])) if len(prices["previous"])==1 else None)
   self.rows.append(row)
 def fetch(source):
  cat,url=source
  try:
   req=Request(url,headers={"Accept":"text/html","Accept-Language":"pt-BR,pt;q=0.9","User-Agent":"NewestPicks/1.0 (public product references)"})
   with urlopen(req,timeout=10) as response:
    final=urlsplit(response.geturl())
    if final.hostname!=urlsplit(url).hostname or "account-verification" in final.path or "/login" in final.path:
     print("BR public ML listing unavailable:",final.hostname,final.path);return []
    raw=response.read(6000000).decode("utf-8","replace")
   parser=Cards(cat);parser.feed(raw)
   print("BR public ML listing:",cat,len(parser.rows));return parser.rows
  except Exception as exc:
   print("BR public ML listing error:",cat,type(exc).__name__,getattr(exc,"code",""));return []
 known={d.get("catalogId",d["id"]):d for d in PRODUCTS if d["store"]=="ml"}
 with ThreadPoolExecutor(max_workers=3) as pool:
  for rows in pool.map(fetch,sources):
   for row in rows:
    if row["id"] in known:
     prior=known[row["id"]]
     if row.get("price"):prior.update({k:row[k] for k in ("price","reference","discount","date")})
     if not prior.get("img"):
      prior["img"]=row["img"];NEW_RESEARCH.append(row)
    else:
     known[row["id"]]=row;PRODUCTS.append(row);NEW_RESEARCH.append(row)
     print("BR NEW",json.dumps([row["id"],row["t"],row["cat"],row["url"],row["img"],row.get("price"),row.get("reference"),row.get("date")],ensure_ascii=False,separators=(",",":")))


def collect_amazon_prices():
 """Read the main offer price from the already identified public product pages.
 Never accept installment amounts, other sellers' prices or mismatched ASINs."""
 from urllib.request import Request,urlopen
 from urllib.parse import urlsplit
 from html.parser import HTMLParser
 from concurrent.futures import ThreadPoolExecutor
 class MainPrice(HTMLParser):
  def __init__(self):
   super().__init__(convert_charrefs=True);self.stack=[];self.current=[];self.previous=[];self.canonical="";self.asin=""
  def handle_starttag(self,tag,attrs):
   a=dict(attrs);cl=set(a.get("class","").split());id=a.get("id","")
   if tag=="link" and a.get("rel")=="canonical":self.canonical=a.get("href","")
   if tag=="input" and id=="ASIN":self.asin=a.get("value","")
   if tag in {"img","input","meta","br","hr","link","source","wbr","area","base","col","embed","param","track"}:return
   main=any(x[1] for x in self.stack) or id in {"corePrice_feature_div","corePriceDisplay_desktop_feature_div","corePrice_desktop","apex_desktop"}
   mode=next((x[2] for x in reversed(self.stack) if x[2]),None)
   if main and cl.intersection({"priceToPay","apexPriceToPay"}):mode="current"
   if main and cl.intersection({"basisPrice","a-text-price"}):mode="previous"
   self.stack.append((tag,main,mode,"a-offscreen" in cl,""))
  def handle_data(self,data):
   if self.stack and self.stack[-1][3]:
    tag,main,mode,off,buf=self.stack[-1];self.stack[-1]=(tag,main,mode,off,buf+data)
  def handle_endtag(self,tag):
   pos=next((i for i in range(len(self.stack)-1,-1,-1) if self.stack[i][0]==tag),None)
   if pos is None:return
   for _,main,mode,off,buf in self.stack[pos:]:
    if main and mode and off and "R$" in buf:
     amount=money_cents(buf)
     if amount:(self.current if mode=="current" else self.previous).append(amount)
   del self.stack[pos:]
 def fetch(d):
  id=d["id"];url="https://www.amazon.com.br/dp/"+id
  try:
   req=Request(url,headers={"Accept":"text/html","Accept-Language":"pt-BR,pt;q=0.9","User-Agent":"NewestPicks/1.0 (public product reference)"})
   with urlopen(req,timeout=8) as res:
    final=urlsplit(res.geturl())
    if final.hostname not in ("www.amazon.com.br","amazon.com.br") or id not in final.path:return
    raw=res.read(8000000).decode("utf-8","replace")
   p=MainPrice();p.feed(raw)
   if p.canonical and id not in urlsplit(p.canonical).path:return
   if p.asin and p.asin!=id:return
   current=set(p.current);previous=set(p.previous)
   if len(current)==1:
    observed_price(d,next(iter(current)),next(iter(previous)) if len(previous)==1 else None)
    print("BR PRICE",id,d["price"],d.get("reference") or 0,d["date"])
  except Exception as exc:print("BR Amazon price unavailable:",id,type(exc).__name__,getattr(exc,"code",""))
 with ThreadPoolExecutor(max_workers=4) as pool:
  list(pool.map(fetch,[d for d in PRODUCTS if d["store"]=="amazon" and d.get("img")]))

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
  if d.get("img") or d["store"]!="amazon":return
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
  "ml-mouse":"https://tanahoradecomprar.com/p/informatica-destaques/mlb56669422/mouse-sem-fio-recarregavel-bluetooth-wireless-optico-ergonomico-sem-fi",
  "MLB47809248":"https://farejapreco.com.br/p/mercadolivre-MLB47809248/caixa-de-som-bluetooth-jbl-flip-7-jbl-pro-sound-com-ai-sound-boost-ip68-auracast",
  "MLB18610706":"https://descontinho.app/ml/logitech-mk235-abnt2-portugues-teclado-e-mouse-grafite-preto-mlb18610706",
  "MLB15578949":"https://mundododesconto.com.br/p/mercadolivre-MLB15578949/liquidificador-turbo-power-mondial-preto-550w-l-99-fb",
  "ml-dual":"https://redeachados.com.br/achado/mouse-sem-fio-2-4ghz-dual-com-bluetooth-conector-usb-recarregavel-para-pc-notebo/",
  "ml-m170":"https://despencando.com.br/oferta/mouse-sem-fio-logitech-m170-cores-usb-pilha-inclusa-cor-azul-3889",
  "ml-mondial":"https://descontinho.app/ml/fritadeira-sem-oleo-air-fryer-4l-mondial-1500w-afn-40-bft-mlb22530387",
  "ml-jbl":"https://descontinho.app/ml/fone-de-ouvido-jbl-tune-780nc-bluetooth-anc-76h-pure-bass-mlb65839916",
 }
 def indexed_reference(d):
  return # Previously blocked reference pages are not retried.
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

GTM="""<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','GTM-5J2QMVVQ');</script>"""
GTM_NOSCRIPT="""<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-5J2QMVVQ" height="0" width="0" style="display:none;visibility:hidden" title="Google Tag Manager"></iframe></noscript>"""
US_JS="""(function(){
try{
 const u=new URL(location.href),p=u.searchParams.get('market');
 const get=()=>{try{return localStorage.getItem('np_market')}catch(e){return null}};
 const set=v=>{try{localStorage.setItem('np_market',v)}catch(e){}};
 if(p==='us'||p==='br'){
  set(p);u.searchParams.delete('market');history.replaceState(null,'',u.pathname+u.search+u.hash);
  if(p==='br'&&location.pathname==='/')location.replace('/br/'+u.search);
  return;
 }
 if(location.pathname!=='/'||location.hash)return;
 const tracking=new URLSearchParams(location.search);
 if([...tracking.keys()].some(k=>!/^utm_|^(gclid|fbclid|msclkid)$/.test(k)))return;
 const target='/br/'+location.search;
 const saved=get();
 if(saved==='us')return;
 if(saved==='br'){location.replace(target);return;}
 const localBR=()=>{
  try{
   const lang=(navigator.language||'').toLowerCase();
   const tz=Intl.DateTimeFormat().resolvedOptions().timeZone;
   return lang==='pt-br'&&['America/Sao_Paulo','America/Bahia','America/Belem','America/Fortaleza','America/Recife','America/Maceio','America/Araguaina','America/Santarem','America/Manaus','America/Boa_Vista','America/Porto_Velho','America/Rio_Branco','America/Cuiaba','America/Campo_Grande','America/Eirunepe','America/Noronha','Brazil/East','Brazil/West','Brazil/Acre','Brazil/DeNoronha'].includes(tz);
  }catch(e){return false}
 };
 const go=()=>{if(location.pathname==='/'&&!location.hash&&!get())location.replace(target)};
 const controller=new AbortController();
 const timer=setTimeout(()=>controller.abort(),2200);
 fetch('/market-region.json',{cache:'no-store',credentials:'same-origin',signal:controller.signal})
 .then(r=>r.ok?r.json():null)
 .then(d=>{if(d?.market==='br'||localBR())go()})
 .catch(()=>{if(localBR())go()})
 .finally(()=>clearTimeout(timer));
}catch(e){}
})();"""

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
 if d.get("price") and d.get("priceBasis")=="amazon_api":
  from datetime import datetime,timezone,timedelta
  try:
   checked=datetime.fromisoformat(str(d.get("priceCheckedAt","")).replace("Z","+00:00")).astimezone(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
  except (TypeError,ValueError):checked=e(d.get("date",""))
  ref=d.get("reference")
  was=f'<span class="price-before">De <s>{brl(ref)}</s></span>' if ref and ref>d["price"] else ""
  saving=f'<span class="price-savings">Economia de {brl(ref-d["price"])}</span>' if ref and ref>d["price"] else ""
  return f'<div class="price-history"><span class="history-label">Preço consultado na Amazon</span><div class="price-line"><strong>{brl(d["price"])}</strong>{was}</div>{saving}<small>Consulta: {checked} · preço e disponibilidade podem mudar</small></div>'
 if d.get("price") and d.get("priceSource"):
  ref=d.get("reference")
  label="Preço típico anterior" if d.get("priceBasis")=="typical" else "Referência informada"
  was=f'<span class="price-before">{label}: <s>{brl(ref)}</s></span>' if ref and ref>d["price"] else ""
  date_label="Registro" if d.get("priceDateKind")=="observed" else "Pesquisa"
  return f'<div class="price-history"><span class="history-label">Preço informado por fonte independente</span><div class="price-line"><strong>{brl(d["price"])}</strong>{was}</div><small>{date_label}: {e(d["date"])} · <a href="{e(d["priceSource"])}" target="_blank" rel="nofollow noopener">Fonte</a> · confirme na loja</small></div>'
 if d.get("price"):
  ref=d.get("reference")
  was=f'<span class="price-before">De <s>{brl(ref)}</s></span>' if ref and ref>d["price"] else ""
  saving=f'<span class="price-savings">Economia de {brl(ref-d["price"])}</span>' if ref and ref>d["price"] else ""
  return f'<div class="price-history"><span class="history-label">Preço histórico encontrado</span><div class="price-line"><strong>{brl(d["price"])}</strong>{was}</div>{saving}<small>{e(d["date"])} · confirme na loja</small></div>'
 return f'<div class="price-fallback"><small>{"Consultar preço na Amazon" if d["store"]=="amazon" else "Veja o preço atualizado na loja."}</small></div>'
def promo(d):
 pct=d.get("discount",0)
 if d.get("priceBasis")=="amazon_api" and d.get("discountExpiry"):
  try:
   from datetime import datetime,timezone
   if datetime.fromisoformat(str(d["discountExpiry"]).replace("Z","+00:00"))<=datetime.now(timezone.utc):pct=0
  except (TypeError,ValueError):pct=0
 if d.get("priceSource") and pct>0:
  if d.get("priceBasis")=="amazon_api":
   label="desconto informado pela Amazon"
   date_label=e(d.get("date",""))
  else:
   label="abaixo do preço típico" if d.get("priceBasis")=="typical" else "desconto informado pela fonte"
   date_label=e(d["date"])
  return f'<div class="history-promo"><strong>{pct}%</strong><span>{label} · {date_label}</span></div>'
 return f'<div class="history-promo"><strong>{pct}% OFF</strong><span>Desconto registrado · {e(d["date"])}</span></div>' if pct>0 else '<span class="timestamp">Desconto não confirmado</span>'
def buy(d):
 rel="sponsored nofollow noopener" if d["affiliate"] else "nofollow noopener"
 label=("Buscar produto no "+merchant(d)) if d["kind"]=="listing" else ("Conferir preço na Amazon" if d["store"]=="amazon" else "Conferir preço no Mercado Livre")
 return f'<a class="buy merchant" href="{e(d["url"])}" target="_blank" rel="{rel}" data-store="{d["store"]}" data-affiliate="{str(d["affiliate"]).lower()}">{e(label)} →</a><span class="paid">{"Link de afiliado" if d["affiliate"] else "Link não remunerado"}</span>'
def card(d):
 badge=f'<span class="tag">{"Amazon Brasil" if d["store"]=="amazon" else "Mercado Livre"}</span>'
 route="#/produto/"+d["id"]
 return f'<article class="product" data-id="{e(d["id"])}" data-store="{d["store"]}" data-cat="{e(d["cat"])}"><div class="imagewrap"><a href="{route}" aria-label="{e(d["t"])}">{photo(d)}</a><button class="save" data-save="{e(d["id"])}" type="button" aria-label="Salvar produto" aria-pressed="false">♡</button></div><div class="cardbody">{badge}<a class="name" href="{route}">{e(d["t"])}</a>{price_controls(d)}{buy(d)}</div></article>'
JS=r"""(function(){const $=id=>document.getElementById(id);let rows=JSON.parse($('br-data').textContent),limit=48;const grid=$('br-grid'),track=$('strip-track'),detail=$('br-detail'),catalog=$('br-catalog');const initialCards=new Map([...grid.querySelectorAll('article.product[data-id]')].map(a=>[a.dataset.id,a.outerHTML]));for(const d of rows){d.card=initialCards.get(d.id)||d.card||'';} let saved=new Set();try{saved=new Set(JSON.parse(localStorage.getItem('np_saved_br')||'[]'))}catch(e){}let onlySaved=false;const norm=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();function refreshSaved(){document.querySelectorAll('[data-save]').forEach(b=>{let on=saved.has(b.dataset.save);b.textContent=on?'♥':'♡';b.setAttribute('aria-pressed',String(on));});}function buttons(){ $('strip-prev').disabled=track.scrollLeft<=2;$('strip-next').disabled=track.scrollLeft+track.clientWidth>=track.scrollWidth-2;}const discountOf=d=>d.discountExpiry&&Date.now()>=Date.parse(d.discountExpiry)?0:(d.discount||0);function filter(){let q=norm($('q').value.trim()),s=$('store').value,c=$('cat').value,p=Number($('budget').value),sort=$('sort').value,min=Number($('min').value),priced=$('priced').checked;let ds=rows.filter(d=>(!q||norm(d.t+' '+d.cat).includes(q))&&(!s||d.store===s)&&(!c||d.cat===c)&&(!p||(d.price&&d.price<=p*100))&&(!min||discountOf(d)>=min)&&(!priced||!!d.price)&&(!onlySaved||saved.has(d.id)));if(sort==='price-low')ds.sort((a,b)=>(a.price??Infinity)-(b.price??Infinity));if(sort==='price-high')ds.sort((a,b)=>(b.price||0)-(a.price||0));if(sort==='off')ds.sort((a,b)=>discountOf(b)-discountOf(a));if(sort==='savings')ds.sort((a,b)=>((b.reference||b.price||0)-(b.price||0))-((a.reference||a.price||0)-(a.price||0)));if(sort==='az')ds.sort((a,b)=>a.t.localeCompare(b.t,'pt-BR'));grid.innerHTML=ds.slice(0,limit).map(d=>d.card).join('');$('count').textContent=Math.min(limit,ds.length)+' de '+ds.length+' produtos';$('load-more').hidden=ds.length<=limit;$('empty').hidden=!!ds.length;refreshSaved();}function route(){let id=location.hash.startsWith('#/produto/')?location.hash.slice(10):null;let d=rows.find(x=>x.id===id);catalog.hidden=!!d;$('brand-hero').hidden=!!d;$('featured-strip').hidden=!!d||!featuredDeals(rows).length;detail.hidden=!d;if(d){detail.innerHTML=d.detail||'<p><a href="#/">← Voltar aos produtos</a></p><div class="panel"><p>Confira o produto e o preço na loja. Os detalhes completos serão exibidos quando o catálogo terminar de carregar.</p><div class="grid" style="grid-template-columns:minmax(0,340px)">'+d.card+'</div></div>';window.scrollTo(0,0);}else{onlySaved=location.hash==='#/salvos';filter();buttons();}}function featuredDeals(items){return items.filter(d=>d.affiliate===true&&discountOf(d)>=25&&Number.isInteger(d.price)&&d.price>0&&Number.isInteger(d.reference)&&d.reference>d.price).sort((a,b)=>discountOf(b)-discountOf(a)||(b.reference-b.price)-(a.reference-a.price)||(a.id<b.id?-1:a.id>b.id?1:0)).slice(0,15);}function renderFeatured(){const picks=featuredDeals(rows);track.innerHTML=picks.map(d=>d.card).join('');$('featured-strip').hidden=!picks.length||!detail.hidden;refreshSaved();buttons();}renderFeatured();$('load-more').onclick=()=>{limit+=48;filter();};fetch('/br/catalogo.json').then(r=>{if(!r.ok)throw Error('catalog');return r.json()}).then(ds=>{if(Array.isArray(ds)){rows=ds;renderFeatured();route();}}).catch(()=>{});$('strip-prev').onclick=()=>window.npAnimateStrip(-1);$('strip-next').onclick=()=>window.npAnimateStrip(1);track.addEventListener('scroll',buttons,{passive:true});window.addEventListener('resize',buttons);for(const id of ['q','store','cat','budget','sort','min','priced'])$(id).addEventListener('input',()=>{limit=48;if(!detail.hidden)location.hash='#/';filter();});$('reset').onclick=()=>{limit=48;for(const id of ['q','store','cat','budget','sort','min','priced'])if(id==='priced')$(id).checked=false;else $(id).value='';onlySaved=false;location.hash='#/';filter();};document.addEventListener('click',ev=>{const b=ev.target.closest('[data-save]');if(b){const id=b.dataset.save;if(saved.has(id))saved.delete(id);else saved.add(id);try{localStorage.setItem('np_saved_br',JSON.stringify([...saved]))}catch(e){}refreshSaved();if(onlySaved)filter();return;}const a=ev.target.closest('a.merchant');if(a){return;} /* Central affiliate-analytics.js handles eligible exits once. */if(!ev.target.closest('a,button,input,select,label')){const c=ev.target.closest('article.product');if(c)location.hash='/produto/'+c.dataset.id;}});
/* Static catalog: recorded prices are historical; no live price service. */
/* Brazilian coupon actions live in /br/coupons.js. */

window.addEventListener('hashchange',route);route();requestAnimationFrame(buttons);document.addEventListener('error',ev=>{const i=ev.target;if(i.tagName==='IMG'&&i.closest('.photo')){i.hidden=true;i.removeAttribute('src');const m=i.parentElement.querySelector('.missing');if(m)m.hidden=false;}},true);function expire(){document.querySelectorAll('img[data-image-expiry]').forEach(i=>{if(Date.now()>=Date.parse(i.dataset.imageExpiry)){i.hidden=true;i.removeAttribute('src');const m=i.parentElement.querySelector('.missing');if(m)m.hidden=false;}});}new MutationObserver(expire).observe(document.body,{childList:true,subtree:true});expire();setInterval(expire,60000);})();"""
def details(d):
 return f'<p class="crumb"><a href="#/">← Voltar aos produtos</a></p><section class="panel detailgrid"><div>{photo(d)}</div><div><span class="tag">{merchant(d)}</span><h1>{e(d["t"])}</h1><p>Confira especificações, vendedor, condições de pagamento e entrega no anúncio da loja.</p><p>{"Este link abre uma lista de resultados para localizar o produto." if d["kind"]=="listing" else "Confira o anúncio e a disponibilidade antes de comprar."}</p></div><aside>{price_controls(d)}{buy(d)}</aside></section>'

# Independent Brazilian price research; not an official real-time Amazon offer.
AMAZON_BR_RESEARCH = {
 "B0FNV6GP6K": {
  "price": 41990,
  "reference": 57475,
  "date": "12/12/2026",
  "source": "https://farejapreco.com.br/p/amazon-B0FNV6GP6K/mouse-sem-fio-logitech-mx-master-3s-bluetooth-edition-grafite",
  "basis": "typical",
  "dateKind": "observed"
 },
 "B07CTN7X2Y": {
  "price": 6590,
  "reference": 8445,
  "date": "11/12/2026",
  "source": "https://farejapreco.com.br/p/amazon-B07CTN7X2Y/bosch-kit-de-pontas-e-brocas-x-line-33-pcs",
  "basis": "typical",
  "dateKind": "observed"
 },
 "B0DBR3DZWG": {
  "price": 91105,
  "reference": 99740,
  "date": "10/12/2026",
  "source": "https://farejapreco.com.br/p/amazon-B0DBR3DZWG/ssd-kingston-nv3-1tb-m-2-2280-nvme-gen4-desempenho-e-eficiencia-para-upgrade-de-",
  "basis": "typical",
  "dateKind": "observed"
 },
 "B0DBR9RZLV": {
  "price": 66405,
  "reference": None,
  "date": "10/12/2026",
  "source": "https://farejapreco.com.br/p/amazon-B0DBR9RZLV/ssd-kingston-nv3-500gb-m-2-2280-nvme-gen4-rapido-e-compacto-para-upgrade-de-pc-o",
  "basis": None,
  "dateKind": "observed"
 },
 "B0CQKCQZL7": {
  "price": 2590,
  "reference": 3629,
  "date": "11/12/2026",
  "source": "https://ninjadasofertas.com/produto/shampoo-l-oreal-paris-elseve-glycolic-gloss-400ml-acido-glicolico-e-perolas-nutritivas-fios-luminosos-desde-a-b0cqkcqzl7",
  "basis": "reported",
  "dateKind": "source_review"
 },
 "B0BPP8DRKL": {
  "price": 5136,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/mause",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0F99ZZV44": {
  "price": 38805,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/philco",
  "basis": None,
  "dateKind": "source_review"
 },
 "B08XQWLDKP": {
  "price": 30990,
  "reference": None,
  "date": "12/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/bosch",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0C6KJ3R71": {
  "price": 49669,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/soundcore",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0CJ9RGJ18": {
  "price": 91999,
  "reference": None,
  "date": "11/12/2026",
  "source": "https://uaibaixou.com.br/produto/B0CJ9RGJ18/mouse-gamer-sem-fio-logitech-g-pro-x-superlight-2-com-tecnologia-lightspeed-ultraleve-switch-lightfo/",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0C2JFGFK9": {
  "price": 12749,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/oster",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0D98VK8PP": {
  "price": 34900,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/airfrayer",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0F3PQHWTZ": {
  "price": 268850,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/780nc",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0FPPJF4Y7": {
  "price": 102284,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/asin-research/BR/B0FPPJF4Y7",
  "basis": None,
  "dateKind": "source_review"
 },
 "B0FPJ5GYPG": {
  "price": 80911,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/samsung",
  "basis": None,
  "dateKind": "source_review"
 },
 "B07RK4HST7": {
  "price": 9299,
  "reference": None,
  "date": "13/12/2026",
  "source": "https://www.xydc.com/opendata/search-term-analysis/BR/cicatribem",
  "basis": None,
  "dateKind": "source_review"
 }
}

def restore_amazon_research():
 from datetime import datetime, timezone, timedelta
 from urllib.parse import urlsplit
 now=datetime.now(timezone(timedelta(hours=-3))).date()
 for d in PRODUCTS:
  if d["store"]!="amazon":continue
  if d.get("priceBasis")=="amazon_api":continue
  p=AMAZON_BR_RESEARCH.get(d["id"])
  if not p:continue
  try:day=datetime.strptime(p["date"],"%d/%m/%Y").date()
  except (ValueError,TypeError):continue
  if not 0<=(now-day).days<=7:continue
  amount=p["price"];ref=p["reference"];u=urlsplit(p["source"])
  if type(amount) is not int or not 0<amount<=100000000 or u.scheme!="https":continue
  ref=ref if type(ref) is int and amount<ref<=100000000 else None
  d.update(price=amount,reference=ref,date=p["date"],priceSource=p["source"],priceBasis=p["basis"],priceDateKind=p["dateKind"],discount=(100*(ref-amount)//ref if ref else 0))

def restore_observed_prices():
 path=Path(__file__).resolve().parent/"catalog_br_prices_observed.json"
 if not path.is_file():return
 observations=json.loads(path.read_text(encoding="utf-8"))
 for d in PRODUCTS:
  if d.get("priceBasis")=="amazon_api":continue
  p=observations.get(d.get("catalogId",d["id"]))
  if not isinstance(p,dict):continue
  amount=p.get("price");ref=p.get("reference");date=p.get("date")
  if not isinstance(amount,int) or not 0<amount<=100000000 or not isinstance(date,str) or not re.fullmatch(r"\d{2}/\d{2}/\d{4}",date):continue
  if d["store"]=="amazon":
   from urllib.parse import urlsplit
   src=urlsplit(str(p.get("source","")))
   if src.scheme!="https" or src.hostname not in ("www.amazon.com.br","amazon.com.br") or not re.search(r"/(?:dp|gp/product)/"+re.escape(d["id"])+r"(?:/|$)",src.path):continue
   d.update(priceSource=p["source"],priceBasis="reported",priceDateKind="observed")
  if d["store"]=="ml" and p.get("source"):
   from urllib.parse import urlsplit
   src=urlsplit(str(p["source"]))
   ident=d.get("catalogId",d["id"]).lower()
   if src.scheme!="https" or src.hostname not in ("farejapreco.com.br","descontinho.app","achadosbr.redevix.com","www.mercadolivre.com.br","produto.mercadolivre.com.br","mercadolivre.com.br") or ident not in src.path.lower().replace("mlb-","mlb"):continue
   d.update(priceSource=p["source"],priceBasis="reported",priceDateKind="observed")
  d.update(price=amount,reference=ref if isinstance(ref,int) and ref>amount else None,date=date)
  d["discount"]=int(100*(d["reference"]-amount)/d["reference"]) if d["reference"] else 0
def price_controls(d):
 return f'<div class="br-price-slot">{promo(d)}{price(d)}</div>'

def apply_affiliate_results():
 path=Path(__file__).resolve().parent/"catalog_br_affiliate_results.json"
 records=json.loads(path.read_text(encoding="utf-8"))
 original_file=Path(__file__).resolve().parent/"mercado-livre-links-originais.txt"
 originals={}
 for u in original_file.read_text(encoding="utf-8").splitlines():
  if not u.strip():continue
  ident=re.findall(r"MLB-?\d+",u)[-1].replace("-","")
  assert ident not in originals
  originals[ident]=u
 results={}
 links=set()
 for x in records:
  ident=x["id"]
  assert ident not in results and x["original"]==originals[ident]
  status=x["status"]
  assert status in ("generated","ineligible")
  if status=="generated":
   link=x["affiliateUrl"]
   assert re.fullmatch(r"https://meli\.la/[A-Za-z0-9]+",link) and link not in links
   links.add(link)
  else:
   assert not x.get("affiliateUrl")
  results[ident]=x
 assert set(results)==set(originals)
 catalog_ids={d.get("catalogId",d["id"]) for d in PRODUCTS if d["store"]=="ml"}
 assert catalog_ids==set(results), "Affiliate export does not match published Mercado Livre products"
 kept=[]
 rejected=0
 for d in PRODUCTS:
  if d["store"]!="ml":
   kept.append(d)
   continue
  ident=d.get("catalogId",d["id"])
  x=results[ident]
  if x["status"]=="ineligible":
   rejected+=1
   continue
  # Preserve the original product destination as metadata; all commercial CTAs use the generated link.
  d.update(source=x["original"],url=x["affiliateUrl"],affiliate=True)
  kept.append(d)
 PRODUCTS[:]=kept
 assert sum(d["store"]=="ml" for d in PRODUCTS)==len(links)
 assert all(d.get("affiliate") and re.fullmatch(r"https://meli\.la/[A-Za-z0-9]+",d["url"]) for d in PRODUCTS if d["store"]=="ml")
 print(f"BR affiliate import: {len(links)} unique links applied; {rejected} rejected products excluded")

# Brazilian coupon experience only: do not filter past codes out of the catalog.
BR_COUPON_CSS = """
.br-coupon-collection{scroll-margin-top:90px;margin:18px 0 24px;padding:20px}
.br-coupon-heading{display:flex;justify-content:space-between;align-items:start;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.br-coupon-heading h1,.br-coupon-heading h2{margin:0 0 5px;letter-spacing:-.025em}
.br-coupon-heading p{margin:0;color:var(--muted)}
.br-coupon-total{display:inline-flex;align-items:center;background:#e8efe9;color:#245449;border-radius:8px;padding:7px 12px;font-weight:800;font-size:12px}
.br-coupon-cards{display:grid;gap:12px}
.br-coupon-card{display:grid;grid-template-columns:105px minmax(0,1fr) minmax(175px,215px);align-items:center;gap:17px;background:#fff;border:1px solid #dfe6df;border-radius:10px;padding:14px}
.br-coupon-visual{min-height:107px;border-radius:9px;background:linear-gradient(140deg,#e8f4eb,#f9fcf9);border:1px solid #d7e8d9;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;gap:2px;color:#245449}
.br-coupon-visual .br-coupon-symbol{font-size:31px;line-height:1}
.br-coupon-visual strong{font-size:14px;line-height:1.2}
.br-coupon-visual small{font-size:11px;letter-spacing:.06em}
.br-coupon-info{min-width:0}
.br-coupon-type{display:inline-block;font-size:10px;letter-spacing:.045em;text-transform:uppercase;font-weight:800;color:#245449;background:#e8efe9;padding:4px 7px;border-radius:4px}
.br-coupon-off{margin:5px 0;color:#a52d35;font-size:25px;font-weight:850;line-height:1.15}
.br-coupon-info h3{font-size:16px;line-height:1.3;margin:4px 0 7px}
.br-coupon-info p{margin:0;color:var(--muted);font-size:12px;line-height:1.5}
.br-coupon-actions{display:flex;flex-direction:column;gap:8px}
.br-coupon-reveal{width:100%;min-height:48px;border-radius:7px;border:1px dashed #669e7c;background:#e8f4eb;color:#245449;font-size:13px;font-weight:800;padding:10px;cursor:pointer;line-height:1.4}
.br-coupon-reveal:hover,.br-coupon-reveal:focus-visible{background:#d6eedc;border-color:#245449}
.br-coupon-card .br-coupon-open{display:block;width:100%;text-align:center;border-radius:7px;min-height:40px;line-height:1.35;padding:10px 12px;font-size:12px;text-decoration:none}
.br-code{display:block;overflow-wrap:anywhere;text-align:center;padding:8px;border:1px dashed #8eb69c;background:#f6fbf7;border-radius:6px;color:#214d36;font-size:15px;letter-spacing:.09em;font-weight:800}
.br-code[hidden]{display:none}
.br-coupon-disclosure{font-size:12px;color:var(--muted);background:#f7f5ec;border-left:3px solid #c5ae6a;padding:12px;margin:16px 0 0;line-height:1.55}
.br-coupon-footer{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:12px}
.br-coupon-footer a{color:#245449;font-weight:800}
.br-coupon-empty{padding:16px;color:var(--muted);border:1px dashed #dbe5dd;border-radius:8px}
@media(max-width:760px){.br-coupon-collection{padding:14px}.br-coupon-card{grid-template-columns:82px minmax(0,1fr);gap:11px;padding:11px}.br-coupon-visual{min-height:86px}.br-coupon-visual .br-coupon-symbol{font-size:24px}.br-coupon-off{font-size:21px}.br-coupon-info h3{font-size:14px}.br-coupon-actions{grid-column:1/-1;display:grid;grid-template-columns:1fr 1fr;align-items:center}.br-coupon-actions .br-code{grid-column:1/-1}}
@media(max-width:420px){.br-coupon-actions{grid-template-columns:1fr}.br-coupon-card{grid-template-columns:72px minmax(0,1fr)}.br-coupon-info p{font-size:11px}}
"""
BR_COUPON_JS = r"""(function(){
document.addEventListener('click',function(event){
 const button=event.target.closest('button[data-br-reveal]');
 if(!button)return;
 const code=button.dataset.brReveal||'',url=button.dataset.brOpen||'';
 const slot=button.parentElement.querySelector('.br-code');
 if(slot){slot.hidden=false;slot.textContent=code;}
 button.setAttribute('aria-expanded','true');
 button.textContent='Código revelado · abrir Amazon ↗';
 try{
  const destination=new URL(url,location.href);
  if(destination.protocol==='https:'&&destination.hostname==='www.amazon.com.br')
   window.open(destination.href,'_blank','noopener,noreferrer');
 }catch(_){}
 window.dataLayer=window.dataLayer||[];
 window.dataLayer.push({event:'coupon_reveal',market:'BR',merchant:'amazon'});
 if(navigator.clipboard&&navigator.clipboard.writeText){
  navigator.clipboard.writeText(code).then(()=>{button.textContent='Código copiado · abrir Amazon ↗';},
    ()=>{button.textContent='Código revelado · abrir Amazon ↗';});
 }
});
})();"""
def br_coupons(full_page=False):
 from urllib.parse import urlsplit,urlunsplit,urlencode,parse_qsl
 path=Path(__file__).resolve().parent/"br-coupons.json"
 rows=[]
 if path.is_file():
  data=json.loads(path.read_text(encoding="utf-8"))
  rows=data.get("coupons",[]) if isinstance(data,dict) else []
 cards=[]
 for row in (rows if full_page else rows[:8]):
  if not isinstance(row,dict):continue
  code=str(row.get("code") or "").strip().upper()
  off=str(row.get("discountLabel") or "Cupom").strip()
  terms=str(row.get("terms") or "Confira as condições na Amazon.").strip()
  url=str(row.get("landingUrl") or "https://www.amazon.com.br/coupons")
  try:
   p=urlsplit(url)
   if p.scheme!="https" or p.hostname!="www.amazon.com.br" or p.username or p.password:raise ValueError("invalid destination")
   query=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if k.lower()!="tag"]
   query.append(("tag",TAG))
   link=urlunsplit((p.scheme,p.netloc,p.path,urlencode(query),p.fragment))
  except ValueError:
   link="https://www.amazon.com.br/coupons?tag="+TAG
  low=terms.lower()
  category="Eletroportáteis" if "eletroport" in low else "Ventilação" if "ventila" in low else "Brinquedos" if "brinqued" in low else "Benefício Prime" if "prime" in low else "Produtos selecionados"
  valid_code=bool(re.fullmatch(r"[A-Z0-9]{4,24}",code))
  action=(f'<button type="button" class="br-coupon-reveal" data-br-reveal="{e(code)}" data-br-open="{e(link)}" aria-expanded="false" aria-label="Revelar e copiar código do cupom {e(category)}, e abrir Amazon">••••{e(code[-2:])} · Revelar e abrir Amazon ↗</button><span class="br-code" hidden></span>' if valid_code else "")
  cards.append(f'<article class="br-coupon-card"><div class="br-coupon-visual" aria-hidden="true"><span class="br-coupon-symbol">🎟️</span><strong>Amazon</strong><small>BRASIL</small></div><div class="br-coupon-info"><span class="br-coupon-type">Cupom informado · {e(category)}</span><div class="br-coupon-off">{e(off)}</div><h3>Cupom Amazon Brasil: {e(terms.split(";",1)[0][:100])}</h3><p>{e(terms)}</p></div><div class="br-coupon-actions">{action}<a class="buy merchant br-coupon-open" data-store="amazon" data-affiliate="true" href="{e(link)}" target="_blank" rel="sponsored nofollow noopener">Ver oferta na Amazon ↗</a></div></article>')
 heading="h1" if full_page else "h2"
 more=('<a href="/br/cupons/">Abrir página de cupons →</a>' if not full_page else '<a href="/br/#catalogo">Ver produtos do Brasil →</a>')
 empty='<p class="br-coupon-empty">Nenhum cupom informado no momento.</p>'
 intro=('<section class="br-coupon-guide" aria-label="Como usar cupons"><h2>Como conferir um cupom da Amazon Brasil</h2><p>Verifique se o código se aplica à sua conta, aos produtos participantes, à variante selecionada e ao pedido mínimo. Revele o código e confira na Amazon se o valor total realmente diminuiu antes de concluir a compra. Estas são campanhas relatadas por fontes públicas; os códigos podem não estar mais disponíveis.</p></section>' if full_page else '<p class="note">Uma amostra de códigos relatados. <a href="/br/cupons/">Ver a lista completa de cupons da Amazon Brasil</a>.</p>')
 return f'<style>{BR_COUPON_CSS}</style><section class="panel br-coupon-collection" id="cupons"><div class="br-coupon-heading"><div><{heading}>Cupons da Amazon Brasil</{heading}><p>Revele, copie e acesse a oferta com um clique.</p></div><span class="br-coupon-total">{len(rows)} cupons informados</span></div>{intro}<div class="br-coupon-cards">{"".join(cards) if cards else empty}</div><p class="br-coupon-disclosure"><strong>Cupons informados por fontes públicas.</strong> Alguns códigos podem não funcionar. Os descontos dependem de produtos, conta, vendedor e condições da Amazon no checkout. Os códigos não foram verificados individualmente.</p><div class="br-coupon-footer">{more}<a class="merchant" data-store="amazon" data-affiliate="true" href="https://www.amazon.com.br/coupons?tag={TAG}" rel="sponsored nofollow noopener" target="_blank">Mais cupons na Amazon ↗</a></div></section>'

def generate(dest):
 import_curated()
 restore_amazon_research()
 restore_observed_prices()
 # Research batches consolidated in catalog_br_curated.json; no network collection during deploy.
 # Validated image URLs are persisted; do not re-request failed listings on each build.
 # Products without a confirmed photo remain in source, not the public grid.
 from datetime import datetime,timezone
 now=datetime.now(timezone.utc)
 def fresh_content(d):
  expiry=d.get("contentExpiry")
  if not expiry:return True
  try:return datetime.fromisoformat(str(expiry).replace("Z","+00:00"))>now
  except (TypeError,ValueError):return False
 missing=[d['id'] for d in PRODUCTS if not d.get('img') or not fresh_content(d)]
 PRODUCTS[:]=[d for d in PRODUCTS if d.get('img') and d['kind']=='product' and fresh_content(d)]
 apply_affiliate_results()
 # Merchant storefront categories are not necessarily the category of each
 # listing. Correct only high-confidence Portuguese product names.
 import unicodedata
 rules=[
 ("Casa e cozinha",r"\b(?:cesto de roupas|cesto para roupas|cesto de lavanderia|lixeira|organizador de gaveta|fritadeira sem oleo|air fryer|airfryer|liquidificador|cafeteira|jogo de panelas|panela de pressao|aspirador de po|robo aspirador|roupa de cama|jogo de lencol|toalha de banho)\b"),
 ("Informática",r"\b(?:mouse sem fio|mouse gamer|teclado mecanico|teclado gamer|monitor gamer|memoria ram|placa mae|placa de video|ssd nvme|notebook gamer|notebook intel|notebook amd)\b"),
 ("Eletrônicos",r"\b(?:fone de ouvido|headphone|caixa de som bluetooth|smartphone|carregador usb c|carregador usb-c|power bank)\b"),
 ("Ferramentas",r"\b(?:furadeira|parafusadeira|serra circular|esmerilhadeira|jogo de chaves|chave de fenda|alicate de corte|multimetro digital)\b"),
 ("Beleza",r"\b(?:secador de cabelo|prancha de cabelo|escova secadora|barbeador eletrico|escova dental eletrica|shampoo|condicionador capilar)\b"),
 ("Pets",r"\b(?:cama para cachorro|cama para gato|comedouro para pets|arranhador para gatos|coleira para cachorro)\b"),
 ]
 changed=0
 for d in PRODUCTS:
  if d.get("store")!="ml":continue
  t="".join(c for c in unicodedata.normalize("NFD",d["t"].lower()) if not unicodedata.combining(c))
  matches={cat for cat,pattern in rules if re.search(pattern,t)}
  if len(matches)==1:
   cat=next(iter(matches))
   if d["cat"]!=cat:d["cat"]=cat;changed+=1
 print("BR precise title-based category corrections:",changed)
 assert len(PRODUCTS)>=1500, 'Brazil catalog must retain at least 1500 verified product-image records'
 assert all(d.get('img') for d in PRODUCTS)
 assert len({(d['store'],d.get('catalogId',d['id'])) for d in PRODUCTS})==len(PRODUCTS)
 from urllib.parse import urlsplit
 assert all(urlsplit(d['img']).scheme=='https' and urlsplit(d['img']).hostname in ('m.media-amazon.com','images-amazon.com','images-na.ssl-images-amazon.com','images-eu.ssl-images-amazon.com','http2.mlstatic.com','http2.mlstatic.com.br') for d in PRODUCTS)
 print('BR pending image records:',','.join(missing))
 print('BR publishable products:',len(PRODUCTS),'Amazon:',sum(d['store']=='amazon' for d in PRODUCTS),'ML:',sum(d['store']=='ml' for d in PRODUCTS))
 home=dest/'index.html';html=home.read_text(encoding='utf-8')
 br=dest/'br';br.mkdir(exist_ok=True)
 helper=Path(__file__).resolve().parent/'gerador-lotes-ml.html'
 if helper.is_file():(br/'gerador-lotes-ml.html').write_bytes(helper.read_bytes())
 for offset in range(0,len(NEW_RESEARCH),25):
  items=NEW_RESEARCH[offset:offset+25]
  (br/f'batch-research-{offset//25}.json').write_text(json.dumps(items,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
 print('BR research export chunks:',(len(NEW_RESEARCH)+24)//25)
 # Extract exactly the existing production stylesheet; share the same external
 # carousel style and animation. No separate visual theme.
 css=''.join(re.findall(r'<style[^>]*>(.*?)</style>',html,re.S))
 assert '.brand-hero' in css and '.product' in css and '.filterpanel' in css
 (br/'style.css').write_text(css,encoding='utf-8')
 (br/'market.js').write_text(JS,encoding='utf-8')
 (br/'coupons.js').write_text(BR_COUPON_JS,encoding='utf-8')
 (dest/'market-region.json').write_text('{"market":"us"}',encoding='utf-8')
 (br/'market-region.json').write_text('{"market":"br"}',encoding='utf-8')
 (dest/'market-selector.js').write_text(US_JS,encoding='utf-8')
 # Prioritize the largest recorded discounts, with absolute savings as a tiebreaker.
 def savings(d):return max(0,(d.get('reference') or 0)-(d.get('price') or 0)) if d.get('price') else 0
 def current_discount(d):
  expiry=d.get("discountExpiry")
  if expiry:
   try:
    from datetime import datetime,timezone
    if datetime.fromisoformat(str(expiry).replace("Z","+00:00"))<=now:return 0
   except (TypeError,ValueError):return 0
  return d.get("discount") or 0
 def discount_rank(d):return (-current_discount(d),-savings(d),not bool(d.get("price")),d['id'])
 PRODUCTS.sort(key=discount_rank)
 featured=[d for d in PRODUCTS if current_discount(d)>=25 and d.get('price') and d.get('reference') and d['reference']>d['price'] and d.get('affiliate')][:15]
 assert all(d in PRODUCTS[:48] for d in featured)
 print('BR featured discounts:',len(featured),'range:',min((d['discount'] for d in featured),default=0),max((d['discount'] for d in featured),default=0))
 print('BR price coverage:',sum(bool(d.get('price')) for d in PRODUCTS),'discounts:',sum(bool(d.get('discount')) for d in PRODUCTS))
 cards=''.join(map(card,PRODUCTS[:48]))
 rows=[dict(d,card=card(d),detail=details(d)) for d in PRODUCTS]
 (br/'catalogo.json').write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
 # Generate stable campaign destinations from approved catalogs without an API.
 from urllib.parse import urlencode,quote
 channels=("facebook","instagram","threads","pinterest","youtube")
 us=json.loads((dest/"catalogo.json").read_text(encoding="utf-8"))
 us_items={d["asin"]:d for d in us["items"] if d.get("img") and d.get("imageAuthorized") is True}
 choices=json.loads((Path(__file__).resolve().parent/"featured-picks.json").read_text(encoding="utf-8"))["items"]
 campaigns=[]
 def links_for(path,market,ident):
  return {ch:BASE+path+"?"+urlencode({"utm_source":ch,"utm_medium":"social","utm_campaign":"newestpicks_"+market+"_products","utm_content":ident}) for ch in channels}
 for choice in choices:
  asin=choice["asin"];d=us_items.get(asin)
  if d is None:raise ValueError("Unapproved social pick "+asin)
  route="/product/"+asin.lower()+"/"
  campaigns.append({"market":"US","productId":asin,"name":d["t"],"image":d["img"],"landingUrl":BASE+route,"guideUrl":BASE+"/"+choice["guide"].strip("/")+"/","links":links_for(route,"us",asin),"currentPriceVerified":False})
 for store,quantity in (("amazon",5),("ml",10)):
  picks=[d for d in PRODUCTS if d.get("store")==store and d.get("affiliate") is True and d.get("img") and d.get("kind")=="product"]
  if len(picks)<quantity:raise ValueError("Insufficient Brazilian product choices: "+store)
  for d in picks[:quantity]:
   ident=d["id"];tail="#/produto/"+quote(str(ident),safe="")
   urls={ch:BASE+"/br/?"+urlencode({"utm_source":ch,"utm_medium":"social","utm_campaign":"newestpicks_br_products","utm_content":ident})+tail for ch in channels}
   campaigns.append({"market":"BR","productId":ident,"store":store,"name":d["t"],"image":d["img"],"landingUrl":BASE+"/br/"+tail,"links":urls,"currentPriceVerified":False})
 (dest/"social-campaigns.json").write_text(json.dumps({"version":1,"purpose":"Product landing routes for authorized cross-channel posts; no current price or stock promises","platforms":channels,"products":campaigns},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
 print("Static social campaign links:",len(campaigns),"products,",len(channels),"platforms")

 # The initial 48 cards already exist in the HTML. Do not serialize duplicate
 # card/detail markup; hydrate cards from the actual DOM and fetch full data.
 initial_rows=[{k:v for k,v in d.items() if k not in ("card","detail")} for d in rows[:48]]
 data=json.dumps(initial_rows,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
 cats=''.join(f'<option>{e(c)}</option>' for c in sorted({d['cat'] for d in PRODUCTS}))
 page=f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><title>Ofertas Amazon e Mercado Livre | NewestPicks Brasil</title><meta name="description" content="Compare ofertas da Amazon Brasil e do Mercado Livre, encontre produtos por preço e categoria e confira cupons informados antes de comprar."><meta property="og:type" content="website"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="NewestPicks Brasil"><meta property="og:title" content="Ofertas Amazon e Mercado Livre | NewestPicks Brasil"><meta property="og:description" content="Compare produtos, preços e cupons informados da Amazon Brasil e do Mercado Livre."><meta property="og:url" content="{BASE}/br/"><meta property="og:image" content="{BASE}/brand-logo.png"><link rel="canonical" href="{BASE}/br/">{alternates()}<link rel="icon" href="/favicon.png"><link rel="stylesheet" href="/br/style.css"><link rel="stylesheet" href="/storefront-carousel-v2.css"><link rel="stylesheet" href="/conversion-ux.css">{GTM}<script src="/storefront-motion-v3.js" defer></script><script src="/br/market.js" defer></script><script src="/br/coupons.js" defer></script><script src="/affiliate-analytics.js" defer></script></head><body>{GTM_NOSCRIPT}<div class="status"><div class="wrap"><span class="pill">🇧🇷 Brasil · R$</span><span class="pill">Amazon Brasil + Mercado Livre</span><span class="right">{len(PRODUCTS)} produtos com fotos</span></div></div><nav class="nav"><div class="wrap"><a class="logo" href="/br/">Newest<span>Picks</span></a><a href="#/">Início</a><a href="#catalogo">Produtos</a><a href="/br/cupons/">Cupons Amazon</a><a href="#/salvos">Favoritos</a><a href="/?market=us" lang="en-US">🇺🇸 United States</a><div class="search"><input type="search" id="q" aria-label="Buscar produtos" placeholder="Buscar produtos..."></div></div></nav><section class="wrap brand-hero" id="brand-hero"><div><h2>Encontre algo que vale a pena comprar.</h2><p>Ofertas, produtos e oportunidades na Amazon Brasil e no Mercado Livre.</p></div><div class="hero-actions"><a class="hero-primary" href="#catalogo">Ver todos os produtos</a></div></section><section class="wrap featured-strip" id="featured-strip"><div class="strip-head"><div><h2>Descontos registrados</h2><p>Percentuais e preços registrados anteriormente, não ofertas atuais confirmadas. Confira o valor na loja.</p></div></div><div class="strip-viewport"><div class="strip-track" id="strip-track" tabindex="0" aria-label="Carrossel de maiores descontos">{''.join(map(card,featured))}</div><div class="strip-controls"><button id="strip-prev" aria-label="Produtos anteriores" type="button">‹</button><button id="strip-next" aria-label="Próximos produtos" type="button">›</button></div></div></section><main class="wrap" id="main"><section id="br-catalog">{br_coupons()}<header class="intro catalog-intro" id="catalogo"><h1>Ofertas da Amazon Brasil e do Mercado Livre</h1><span id="count">{len(PRODUCTS)} produtos</span></header><p class="reviewnote compact-disclosure">Preços e descontos históricos, quando disponíveis. Confira os valores e condições atuais na loja. Links de afiliados são identificados; podemos receber comissão por compras qualificadas.</p><p id="price-status" class="reviewnote compact-disclosure" role="status">Valores e descontos são registros históricos, não preços atuais. Confira o preço e as condições na loja.</p><section class="filterpanel"><div class="filtertop"><h2>Filtrar produtos</h2><button class="chip" id="reset" type="button">Limpar filtros</button></div><div class="filterfields"><label>Loja<select id="store"><option value="">Todas as lojas</option><option value="amazon">Amazon Brasil</option><option value="ml">Mercado Livre</option></select></label><label>Categoria<select id="cat"><option value="">Todas as categorias</option>{cats}</select></label><label>Orçamento<select id="budget"><option value="">Qualquer valor</option><option value="50">Até R$ 50</option><option value="100">Até R$ 100</option><option value="500">Até R$ 500</option></select></label><label>Desconto mínimo<select id="min"><option value="">Qualquer desconto</option><option value="10">10% ou mais</option><option value="25">25% ou mais</option><option value="50">50% ou mais</option><option value="70">70% ou mais</option></select></label><label>Ordenar<select id="sort"><option value="">Relevância</option><option value="price-low">Menor preço encontrado</option><option value="price-high">Maior preço encontrado</option><option value="off">Maior desconto</option><option value="savings">Maior economia</option><option value="az">Nome A–Z</option></select></label></div><div class="filterbottom"><label><input type="checkbox" id="priced"> Apenas produtos com preço encontrado</label></div></section><div class="grid" id="br-grid">{cards}</div><p class="empty" id="empty" hidden>Nenhum produto encontrado.</p><div style="text-align:center;margin:20px 0"><button type="button" class="chip" id="load-more" hidden>Carregar mais produtos</button></div></section><section id="br-detail" hidden></section></main><footer class="wrap foot"><p><strong>NewestPicks Brasil</strong> · Site independente de descoberta de produtos. Como associado da Amazon, ganho com compras qualificadas. Confira preços e disponibilidade nas lojas.</p><p><a href="/?market=us">United States / English</a> · <a href="https://meli.la/2LBqFrs" rel="sponsored nofollow noopener" target="_blank">Seleção NewestPicks no Mercado Livre (link de afiliado)</a> · <a href="mailto:newestpicks81@gmail.com">Contato</a></p></footer><script id="br-data" type="application/json">{data}</script></body></html>"""
 br_schema={"@context":"https://schema.org","@type":"CollectionPage","name":"NewestPicks Brasil — Produtos e cupons","url":BASE+"/br/","inLanguage":"pt-BR","description":"Produtos, descontos registrados e cupons informados da Amazon Brasil e do Mercado Livre; preços sujeitos a conferência.","isPartOf":{"@type":"WebSite","name":"NewestPicks","url":BASE+"/"}}
 page=page.replace("</head>",'<script type="application/ld+json">'+json.dumps(br_schema,ensure_ascii=False).replace("<","\\u003c")+"</script></head>",1)
 (br/'index.html').write_text(page,encoding='utf-8')
 html=html.replace('</head>',alternates()+'<script src="/market-selector.js" defer></script></head>',1)
 link='<a href="/br/" hreflang="pt-BR" lang="pt-BR" style="display:block;text-align:center;padding:5px 12px;background:#e5f6e9;color:#075740;font-size:12px;font-weight:700">🇧🇷 Brasil · Português · Ofertas em R$ →</a>'
 html,n=re.subn(r'<body\b[^>]*>',lambda m:m.group(0)+link,html,count=1)
 assert n==1
 # Shared mobile storefront: preserve links, filters, pricing and existing routing.
 def mobile_nav(markup):
  def wrap_nav(match):
   links=match.group(2)
   assert links.count('<a ')>=4, 'Expected storefront navigation links'
   return match.group(1)+'<div class="np-nav-links">'+links+'</div>'+match.group(3)
  markup,n=re.subn(r'(<nav class="nav"><div class="wrap"><a class="logo"[^>]*>.*?</a>)(.*?)(<(?:form|div) class="search"(?=[\s>]))',wrap_nav,markup,count=1,flags=re.S)
  assert n==1, 'Missing storefront navigation'
  return markup
 html=mobile_nav(html)
 page=mobile_nav(page)
 (br/'index.html').write_text(page,encoding='utf-8')
 with (dest/'storefront-carousel-v2.css').open('a',encoding='utf-8') as mobile:
  mobile.write("""
/* NewestPicks shared mobile layout: US + BR. Desktop layout stays intact. */
.np-nav-links{display:contents}
.nav .np-nav-links>a{color:#fff}
@media(max-width:760px){
 :root{--bg:#edf4ef;--ink:#152923;--muted:#465d51}
 body{background:linear-gradient(180deg,#d4e9da 0,#edf4ef 420px,#edf4ef 100%);font-size:14px}
 .wrap{width:calc(100% - 24px);max-width:100%;margin-inline:auto}
 .status .wrap{min-height:30px;gap:5px;flex-wrap:wrap;padding:5px 0}
 .status .pill{white-space:normal;font-size:10px;line-height:1.3;padding:3px 7px}
 .nav{box-shadow:0 3px 12px #123d2822}
 .nav .wrap{display:grid;grid-template-columns:minmax(0,1fr);gap:9px;padding:12px 0 8px;min-height:0}
 .nav .logo{font-size:26px;line-height:1.15;justify-self:start;min-height:36px;display:flex;align-items:center}
 .nav .search{grid-row:2;width:100%;min-width:0;margin:0;border-radius:11px;min-height:46px;overflow:hidden}
 .nav .search input{flex:1;min-width:0;width:100%;min-height:46px;padding:10px 12px;font-size:16px}
 .nav .search button{min-width:46px;min-height:46px;padding:0 10px}
 .nav .np-nav-links{display:flex;align-items:center;min-width:0;gap:6px;overflow-x:auto;overscroll-behavior-inline:contain;scrollbar-width:thin;scrollbar-color:#8fbd9e transparent;padding:2px 2px 6px}
 .nav .np-nav-links>a{flex:none;display:flex;align-items:center;min-height:44px;padding:7px 12px;border:1px solid #ffffff32;background:#ffffff12;border-radius:9px;font-size:13px;font-weight:650;text-decoration:none}
 .nav .np-nav-links>a:active,.nav .np-nav-links>a:focus-visible{background:#ffffff28}
 .nav .np-nav-links>a:first-child{background:#ffce43;color:#203326;border-color:#ffce43}
 .brand-hero{position:relative;display:flex;flex-direction:column;align-items:stretch;gap:13px;padding:20px 16px;margin:14px auto 12px;border-radius:17px;background:radial-gradient(ellipse at top right,#19895e 0,transparent 67%),linear-gradient(120deg,#064936,#075b40);box-shadow:0 5px 14px #06493624;animation:none}
 .brand-hero h2{font-size:clamp(23px,5.9vw,32px);line-height:1.12;letter-spacing:-.8px;margin:0 0 8px}
 .brand-hero p{font-size:13px;line-height:1.45;color:#e6f7eb}
 .brand-hero .hero-actions{width:100%;margin:0}
 .brand-hero .hero-primary{display:flex;justify-content:center;align-items:center;width:100%;min-height:46px;padding:10px 12px;border-radius:10px;font-size:14px;text-decoration:none}
 .featured-strip{margin:12px auto 18px;padding:13px 10px 8px;border-radius:15px;background:linear-gradient(145deg,#cde7d4,#e5f2e8);animation:none}
 .strip-head{margin:0 2px 10px;align-items:flex-start}
 .strip-head h2{font-size:21px;line-height:1.15;letter-spacing:-.4px}
 .strip-head p{font-size:11px;line-height:1.4;max-width:56ch}
 .strip-track{grid-auto-columns:calc((100% - 16px)/1.85);gap:10px;padding:3px 1px 8px;scroll-snap-type:x mandatory;scroll-padding-inline:1px}
 .strip-track .product{min-width:0}
 .strip-controls button{width:44px;height:44px;border-radius:50%!important;background:#fff;color:#064936;border:1px solid #a8c8b5;font-size:27px;box-shadow:0 3px 10px #143c2430}
 .strip-controls #strip-prev{left:2px}.strip-controls #strip-next{right:2px}
 .intro.catalog-intro{align-items:flex-start;gap:5px;flex-wrap:wrap;margin:15px 0 7px}
 .catalog-intro h1{font-size:clamp(20px,5.3vw,26px);line-height:1.2;letter-spacing:-.5px;max-width:100%}
 .catalog-intro>span{font-size:11px;white-space:normal;background:#dceee3;padding:4px 8px;border-radius:20px}
 .reviewnote.compact-disclosure{font-size:11px;line-height:1.5;margin:0 0 8px;overflow-wrap:anywhere}
 .filterpanel{padding:13px 11px;margin:12px 0 14px;border:1px solid #bad6c3;border-radius:14px;background:#f8fcf9;box-shadow:0 2px 8px #143c240a}
 .filtertop{gap:8px;margin-bottom:10px}
 .filtertop h2{font-size:17px;line-height:1.2;color:#064936}
 .filtertop .chip,.filterreset{display:inline-flex;align-items:center;min-height:44px;padding:6px 9px;font-size:12px;white-space:normal}
 .filterfields{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
 .filterfields label{font-size:12px;font-weight:700;color:#3d5547;gap:4px;min-width:0}
 .filterfields label:last-child{grid-column:1/-1}
 .filterfields select{min-width:0;width:100%;min-height:46px;font-size:16px;padding:8px 6px;border-radius:9px;background:#fff;text-overflow:ellipsis}
 .filterbottom{gap:8px;margin-top:9px;font-size:12px}
 .filterbottom label{min-height:44px;align-items:center;line-height:1.3}
 .filterbottom input{flex:none;width:21px;height:21px;margin:0 4px 0 0}
 .filterbottom span{font-size:11px;line-height:1.4}
 .resultshead{margin:12px 0 8px}
 .grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
 .grid>.product,.strip-track>.product{border-radius:13px;border-color:#d0e1d6;box-shadow:0 2px 9px #163b2410;min-width:0}
 .product .photo{aspect-ratio:1/1;background:#fff}
 .product .photo img,.strip-track .photo img{padding:9px}
 .product .imagewrap{min-width:0}
 .product .save{width:44px;height:44px;top:5px;right:5px;font-size:22px;box-shadow:0 1px 5px #123d2812}
 .product .discount{top:6px;left:6px;max-width:calc(100% - 57px);font-size:12px!important;padding:4px 6px}
 .product .cardbody{padding:10px 9px;gap:7px;min-width:0}
 .product .cardbody .name,.strip-track .cardbody .name{font-size:14px;line-height:1.3;min-height:2.6em;overflow-wrap:anywhere}
 .product .tag,.product .timestamp,.product .history-promo span,.product .paid,.product .couponhint{max-width:100%;overflow-wrap:anywhere}
 .product .tag{align-self:flex-start;white-space:normal}
 .product .price,.product .price-line{gap:4px 6px}
 .product .price,.product .price-history strong{font-size:clamp(18px,5vw,24px);line-height:1.2;letter-spacing:-.4px;color:#087550}
 .product .price s,.product .price-before{font-size:11px;color:#53675e;white-space:normal}
 .product .history-promo strong{font-size:12px;max-width:100%;white-space:normal}
 .product .price-history small,.product .history-label{font-size:11px;line-height:1.35}
 .product .cardbody .buy{min-height:46px;font-size:13px;line-height:1.2;border-radius:9px;padding:8px 5px;white-space:normal;overflow-wrap:anywhere;margin-top:auto}
 .product .paid{font-size:10px;line-height:1.3}
 .codebutton,.chip,.toolbar button{min-height:44px}
 .detailgrid{grid-template-columns:minmax(0,1fr);gap:15px}
 .detailgrid>*{min-width:0;overflow-wrap:anywhere}
 .detailgrid aside{grid-column:auto;padding:14px}
 .detailgrid .buy{min-height:48px;display:flex;justify-content:center;align-items:center;border-radius:10px}
 .detailgrid .detailphoto{max-width:420px;margin-inline:auto;width:100%}
 .panel{padding:15px;overflow-wrap:anywhere}
 .spec{table-layout:fixed;overflow-wrap:anywhere}
 .spec th,.spec td{padding:8px}
 .foot{margin:25px auto 0;padding:16px 0 25px;overflow-wrap:anywhere}
 .foot a{line-height:1.9}
}
@media(max-width:360px){
 .wrap{width:calc(100% - 16px)}
 .grid{gap:7px}
 .product .cardbody{padding:8px 6px}
 .product .cardbody .name{font-size:13px}
 .filterfields{gap:8px}
 .filterfields select{padding-inline:4px}
}
@media(min-width:541px) and (max-width:760px){
 .grid{grid-template-columns:repeat(3,minmax(0,1fr))}
 .strip-track{grid-auto-columns:calc((100% - 22px)/2.75)}
}
""")
 # Floating search uses the original storefront search logic on both markets.
 sticky_css="""
.np-float-search{position:fixed;inset:0 0 auto;z-index:1000;background:#064936;color:#fff;box-shadow:0 4px 16px #062e2538;padding:9px 0; padding-top:calc(9px + env(safe-area-inset-top,0px));}
.np-float-search[hidden]{display:none!important}
.np-float-inner{width:min(1280px,calc(100% - 32px));margin-inline:auto;display:flex;align-items:center;gap:18px}
.np-float-brand{font-size:22px;font-weight:900;letter-spacing:-.7px;color:#fff;white-space:nowrap;text-decoration:none}
.np-float-brand span{color:#a8edc4}
.np-float-form{display:flex;flex:1;min-width:0;align-items:center;background:#fff;border:1px solid #d0e1d6;border-radius:10px;overflow:hidden}
.np-float-form input{flex:1;min-width:0;width:100%;height:44px;border:0;padding:9px 13px;background:#fff;color:#152923;font-size:16px}
.np-float-form button{display:grid;place-items:center;width:48px;min-width:48px;height:44px;border:0;background:#ffce43;color:#203326}
.np-float-form button svg{width:22px;height:22px}
.np-float-form input:focus-visible,.np-float-form button:focus-visible{outline:3px solid #0b9466;outline-offset:-3px}
.np-float-form button:hover{background:#f7bd2e}
@media(max-width:760px){.np-float-inner{width:calc(100% - 24px);gap:8px}.np-float-brand{font-size:18px}.np-float-brand .np-brand-full{display:none}.np-float-brand .np-brand-short{display:inline}.np-float-form input{padding-inline:10px}}
@media(min-width:761px){.np-float-brand .np-brand-short{display:none}}
#catalogo,#catalog-filters,.resultshead{scroll-margin-top:76px}
"""
 sticky_js=r"""(function(){
 'use strict';
 const original=document.querySelector('.nav .search');
 const source=original&&original.querySelector('input[type="search"]');
 if(!source)return;
 const br=document.documentElement.lang.toLowerCase()==='pt-br';
 const bar=document.createElement('div');
 bar.className='np-float-search';
 bar.hidden=true;
 bar.setAttribute('role','region');
 bar.setAttribute('aria-label',br?'Pesquisa rápida':'Quick search');
 bar.innerHTML='<div class="np-float-inner"><a class="np-float-brand" href="'+(br?'/br/':'#/')+'" aria-label="NewestPicks"><span class="np-brand-full">Newest<span>Picks</span></span><span class="np-brand-short">NP</span></a><form class="np-float-form" role="search"><input type="search" autocomplete="off"><button type="submit"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/></svg></button></form></div>';
 document.body.appendChild(bar);
 const field=bar.querySelector('input'),form=bar.querySelector('form');
 field.placeholder=source.placeholder;
 field.setAttribute('aria-label',br?'Buscar produtos':'Search products');
 form.querySelector('button').setAttribute('aria-label',br?'Buscar':'Search');
 let queued=false;
 function update(){
  queued=false;
  const show=original.getBoundingClientRect().bottom<=0;
  if(show===!bar.hidden)return;
  if(show){
   field.value=source.value;
   bar.hidden=false;
  }else{
   if(document.activeElement===field){
    source.value=field.value;
    source.focus({preventScroll:true});
   }
   bar.hidden=true;
  }
 }
 function schedule(){if(!queued){queued=true;requestAnimationFrame(update)}}
 source.addEventListener('input',()=>{if(document.activeElement!==field)field.value=source.value});
 form.addEventListener('submit',e=>{
  e.preventDefault();
  source.value=field.value;
  field.blur();
  if(original.tagName==='FORM'){
   original.requestSubmit();
  }else{
   source.dispatchEvent(new Event('input',{bubbles:true}));
   requestAnimationFrame(()=>requestAnimationFrame(()=>{
    const target=document.getElementById('catalogo');
    if(target&&target.getClientRects().length)target.scrollIntoView({block:'start'});
   }));
  }
 });
 window.addEventListener('scroll',schedule,{passive:true});
 window.addEventListener('resize',schedule,{passive:true});
 window.addEventListener('hashchange',schedule);
 if('ResizeObserver' in window)new ResizeObserver(schedule).observe(original);
 update();
})();"""
 with (dest/'storefront-carousel-v2.css').open('a',encoding='utf-8') as styles:
  styles.write(sticky_css)
 (dest/'storefront-search.js').write_text(sticky_js,encoding='utf-8')
 subprocess.run(['node','--check',str(dest/'storefront-search.js')],check=True)
 search_script='<script src="/storefront-search.js" defer></script>'
 assert '</head>' in html and '</head>' in page
 html=html.replace('</head>',search_script+'</head>',1)
 page=page.replace('</head>',search_script+'</head>',1)
 (br/'index.html').write_text(page,encoding='utf-8')
 # Standalone, indexable coupons destination like a dedicated coupon directory.
 coupons_dir=br/'cupons';coupons_dir.mkdir(parents=True,exist_ok=True)
 coupon_doc=f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><title>Cupons Amazon Brasil | NewestPicks</title><meta name="description" content="Veja cupons informados da Amazon Brasil, revele e copie códigos e acesse as ofertas. Confira sempre as condições no checkout."><meta property="og:type" content="website"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="NewestPicks Brasil"><meta property="og:title" content="Cupons Amazon Brasil | NewestPicks"><meta property="og:description" content="Confira cupons informados e condições de compra na Amazon Brasil."><meta property="og:url" content="{BASE}/br/cupons/"><meta property="og:image" content="{BASE}/brand-logo.png"><link rel="canonical" href="{BASE}/br/cupons/"><link rel="icon" href="/favicon.png"><link rel="stylesheet" href="/br/style.css"><link rel="stylesheet" href="/storefront-carousel-v2.css"><link rel="stylesheet" href="/conversion-ux.css">{GTM}<script src="/br/coupons.js" defer></script><script src="/affiliate-analytics.js" defer></script></head><body>{GTM_NOSCRIPT}<div class="status"><div class="wrap"><span class="pill">🇧🇷 Brasil · R$</span><span class="pill">Cupons Amazon Brasil</span></div></div><nav class="nav"><div class="wrap"><a class="logo" href="/br/">Newest<span>Picks</span></a><div class="np-nav-links"><a href="/br/">Início</a><a href="/br/#catalogo">Produtos</a><a href="/br/cupons/" aria-current="page">Cupons</a><a href="/?market=us" lang="en-US">🇺🇸 United States</a></div></div></nav><main class="wrap">{br_coupons(True)}</main><footer class="wrap foot"><p>Como associado da Amazon, ganho com compras qualificadas. Os códigos foram informados por fontes públicas e podem não funcionar. Confira as condições no checkout.</p><p><a href="/br/">Voltar ao NewestPicks Brasil</a></p></footer></body></html>"""
 coupon_schema={"@context":"https://schema.org","@graph":[{"@type":"CollectionPage","name":"Cupons Amazon Brasil","url":BASE+"/br/cupons/","inLanguage":"pt-BR","description":"Códigos de desconto informados por fontes públicas; confirme a elegibilidade e os valores na Amazon.","isPartOf":{"@type":"WebSite","name":"NewestPicks","url":BASE+"/"}},{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"NewestPicks","item":BASE+"/"},{"@type":"ListItem","position":2,"name":"Brasil","item":BASE+"/br/"},{"@type":"ListItem","position":3,"name":"Cupons Amazon Brasil","item":BASE+"/br/cupons/"}]}]}
 coupon_doc=coupon_doc.replace('</head>','<script type="application/ld+json">'+json.dumps(coupon_schema,ensure_ascii=False).replace("<","\\u003c")+"</script></head>",1)
 coupon_doc=coupon_doc.replace('<main class="wrap">','<main class="wrap"><div class="crumb" aria-label="Breadcrumb" style="margin:15px 0"><a href="/">Início</a> / <a href="/br/">Brasil</a> / <span aria-current="page">Cupons</span></div>',1)
 (coupons_dir/'index.html').write_text(coupon_doc,encoding='utf-8')
 home.write_text(html,encoding='utf-8')
 sitemap=dest/'sitemap.xml';xml=sitemap.read_text(encoding='utf-8')
 assert '</urlset>' in xml and f'<loc>{BASE}/br/</loc>' not in xml
 xml=xml.replace('</urlset>',f'<url><loc>{BASE}/br/</loc></url><url><loc>{BASE}/br/cupons/</loc></url></urlset>')
 ET.fromstring(xml);sitemap.write_text(xml,encoding='utf-8')
 assert {d['store'] for d in PRODUCTS}=={'amazon','ml'}
 assert len({d['id'] for d in PRODUCTS})==len(PRODUCTS)
 assert page.count('<h1>')==1 and "storefront-carousel-v2.css" in page and "storefront-motion-v3.js" in page
 subprocess.run(['node','--check',str(br/'market.js')],check=True)
 subprocess.run(['node','--check',str(br/'coupons.js')],check=True)
 coupon_html=(br/'cupons'/'index.html').read_text(encoding='utf-8')
 coupon_data=json.loads((Path(__file__).resolve().parent/'br-coupons.json').read_text(encoding='utf-8'))['coupons']
 assert coupon_html.count('<article class="br-coupon-card">')==len(coupon_data), 'All BR coupon records must remain visible, even past their reported dates'
 assert (br/'index.html').read_text(encoding='utf-8').count('<article class="br-coupon-card">')==min(8,len(coupon_data)), 'BR homepage must link to full coupon collection, not duplicate the entire list'
 assert '<script type="application/ld+json">' in coupon_html and 'BreadcrumbList' in coupon_html, 'BR coupon structured data missing'
 assert 'Ver a lista completa de cupons' in (br/'index.html').read_text(encoding='utf-8'), 'Full BR coupon link missing'
 assert 'Expired' not in coupon_html and 'Expirado' not in coupon_html, 'Never add expired coupon labels'
 assert 'data-br-reveal' in coupon_html and 'www.amazon.com.br/' in coupon_html and 'newestpicks-20' in coupon_html, 'Coupon actions and affiliate URLs must work'
 assert 'expireBrCoupons' not in JS, 'Do not hide past BR coupons'
 print(f'BR coupons: {len(coupon_data)} records retained; code reveal/open, destination and SEO page validated')
 subprocess.run(['node','-e',"const assert=require('node:assert/strict'),fs=require('node:fs'),rows=JSON.parse(fs.readFileSync(process.argv[1],'utf8')),source=fs.readFileSync(process.argv[2],'utf8'),discountOf=d=>d.discountExpiry&&Date.now()>=Date.parse(d.discountExpiry)?0:(d.discount||0);const match=source.match(/function featuredDeals\\(items\\)\\{[^}]+\\}/);assert.ok(match);const choose=Function('const discountOf=d=>d.discountExpiry&&Date.now()>=Date.parse(d.discountExpiry)?0:(d.discount||0);'+match[0]+';return featuredDeals;')();const actual=choose(rows);assert.equal(actual.length,15);assert.ok(actual.every(x=>discountOf(x)>=25&&x.affiliate&&x.reference>x.price));assert.deepEqual(actual.map(x=>x.id),choose(rows.slice(0,48)).map(x=>x.id));assert.ok(actual.every((x,i)=>!i||discountOf(actual[i-1])>=discountOf(x)));assert.equal(choose([{id:'low',discount:1,price:2499,reference:2535,affiliate:true}]).length,0);console.log('BR featured carousel: minimum discount, expiry, descending rank, affiliate and initial/full catalog consistency passed');",str(br/'catalogo.json'),str(br/'market.js')],check=True)
 print(f"Brazil storefront: {len(PRODUCTS)} mixed catalog records, shared US stylesheet and carousel; JavaScript syntax verified")

# Crawlable, editorial category destinations for Brazilian shoppers.
# Keep the SPA and the complete catalog intact; index only useful collections.
def generate_br_category_pages(dest):
 from datetime import datetime,timezone
 from urllib.parse import quote
 groups = [
  ("casa-e-cozinha","Casa e cozinha","Compare utensílios, eletroportáteis e itens para organização.", "Meça a bancada e o espaço de armazenamento antes de comprar. Em eletroportáteis, confirme a tensão (127 V ou 220 V), a capacidade útil, a potência e a facilidade de limpeza. Compare a quantidade de peças e o custo de acessórios de reposição.", "Para panelas, confira diâmetro, material e compatibilidade com o fogão; para organizadores, use as medidas internas do armário."),
  ("informatica","Informática","Encontre acessórios de computador, periféricos e opções para o escritório.", "Confira o sistema operacional, as portas e os padrões de conexão do seu equipamento. Para memória e armazenamento, valide o formato físico e a compatibilidade com a placa-mãe antes de comparar preços.", "Compare o modelo exato, a garantia nacional e os acessórios inclusos; um adaptador necessário pode alterar o custo final."),
  ("eletronicos","Eletrônicos","Compare eletrônicos, acessórios e dispositivos para uso diário.", "Confira a geração, os conectores, a fonte de alimentação e as especificações do fabricante. Produtos visualmente parecidos podem ter funções e versões diferentes.", "Em áudio, avalie autonomia e compatibilidade; em carregadores, confirme potência, protocolo de carregamento e cabo incluso."),
  ("ferramentas","Ferramentas","Pesquise ferramentas e acessórios para manutenção e projetos domésticos.", "Para ferramentas sem fio, confirme a plataforma de bateria, a tensão e se o carregador acompanha o kit. Compare as dimensões, o material e a aplicação indicada pelo fabricante.", "Inclua brocas, lâminas e equipamentos de proteção no orçamento. Não escolha uma ferramenta apenas pelo desconto."),
  ("beleza","Beleza","Compare itens de beleza e cuidados pessoais disponíveis no catálogo.", "Confira a composição, o volume, a tonalidade e as instruções de uso da versão anunciada. Compare o preço por mililitro ou unidade e a necessidade de refis.", "Em aparelhos de cuidados pessoais, verifique a compatibilidade dos acessórios e a garantia. Uma promoção não comprova eficácia."),
  ("brinquedos","Brinquedos","Veja brinquedos e opções de presentes para diferentes idades.", "Confira a faixa etária recomendada, as advertências, as dimensões e a quantidade de peças. Verifique a certificação aplicável e se pilhas ou outros acessórios são necessários.", "Para jogos, compare o idioma, o número de jogadores e o tempo de partida antes de escolher."),
  ("papelaria","Papelaria","Compare materiais escolares, artigos de escritório e organização.", "Compare número de unidades, gramatura, formato do papel e tipo de ponta. Em kits, confira o conteúdo real para evitar pagar por peças que não serão usadas.", "Calcule o preço por unidade em pacotes e confirme se os refis são compatíveis com os materiais que você já possui."),
  ("esportes","Esportes","Pesquise acessórios de esporte e itens para atividades físicas.", "Confira tamanho, medidas, peso suportado e materiais. Escolha os equipamentos de acordo com a atividade e as instruções do fabricante, não apenas pela aparência.", "Em vestuário e calçados, verifique a tabela de medidas e as condições de troca; em acessórios, confira o encaixe e a manutenção."),
  ("moda","Moda","Compare roupas, calçados e acessórios do catálogo brasileiro.", "Consulte a tabela de medidas da marca, a composição do tecido e as condições de troca. Compare a mesma cor, tamanho e versão, pois o preço pode variar entre opções.", "Em calçados, confirme a medida do pé; em roupas, confira as dimensões da peça em vez de confiar somente na letra do tamanho."),
  ("pets","Pets","Compare acessórios e itens para animais de estimação.", "Confira as dimensões, o material e as instruções de limpeza. Escolha itens adequados ao porte do animal e verifique as advertências de segurança.", "Para coleiras e peitorais, use as medidas do animal; para comedouros e camas, confira capacidade e espaço disponível."),
  ("livros","Livros","Pesquise livros e compare edições e formatos disponíveis.", "Confirme título, autor, idioma, edição e formato. Versões digitais, capa comum e capa dura são produtos distintos e não devem ser comparados apenas pelo preço.", "Em livros didáticos, confira ISBN e ano da edição exigida; em coleções, verifique se o anúncio inclui todos os volumes.")
 ]
 chosen=[]
 for slug,cat,desc,advice,extra in groups:
  items=[d for d in PRODUCTS if d.get("cat")==cat and d.get("img") and d.get("affiliate") and d.get("kind")=="product"]
  if len(items)>=8:chosen.append((slug,cat,desc,advice,extra,items))
 if not chosen:return
 base=BASE+"/br/"
 nav=''.join(f'<a href="/br/ofertas/{e(slug)}/">{e(cat)}</a>' for slug,cat,*_ in chosen)
 directory='<section class="np-category-links" style="margin:24px 0;padding:16px;border:1px solid #dce7e1;border-radius:8px;background:#fff;color:#222"><h2>Ofertas por categoria</h2><div style="display:flex;gap:12px;flex-wrap:wrap">'+nav+'</div></section>'
 for target in (dest/'br'/'index.html',dest/'br'/'cupons'/'index.html'):
  html=target.read_text(encoding='utf-8')
  before,sep,after=html.rpartition('</main>')
  assert sep, f"Missing main: {target}"
  target.write_text(before+directory+sep+after,encoding='utf-8')
 sitemap=dest/'sitemap.xml'
 xml=sitemap.read_text(encoding='utf-8')
 for slug,cat,desc,advice,extra,items in chosen:
  path='br/ofertas/'+slug+'/'
  canonical=BASE+'/'+path
  title=f'Ofertas de {cat.lower()} | NewestPicks Brasil'
  cards=[]
  for d in items[:24]:
   detail='/br/#/produto/'+quote(str(d['id']),safe='')
   price_html=price(d)
   # API prices must not outlive their existing validity window.
   if d.get('priceBasis')=='amazon_api':
    try:
     expiry=datetime.fromisoformat(str(d.get('discountExpiry') or d.get('priceExpiry') or '').replace('Z','+00:00'))
     if expiry<=datetime.now(timezone.utc):price_html='<p>Consulte o preço na loja.</p>'
    except (TypeError,ValueError):price_html='<p>Consulte o preço na loja.</p>'
   cards.append(f'<article class="product"><a href="{e(detail)}">{photo(d)}</a><div class="cardbody"><span class="tag">{e(merchant(d))}</span><h3><a class="name" href="{e(detail)}">{e(d["t"])}</a></h3>{price_html}{buy(d)}</div></article>')
  schema={"@context":"https://schema.org","@graph":[{"@type":"CollectionPage","name":title,"description":desc,"url":canonical,"inLanguage":"pt-BR"},{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Brasil","item":base},{"@type":"ListItem","position":2,"name":cat,"item":canonical}]}]}
  data=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")
  doc=f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><title>{e(title)}</title><meta name="description" content="{e(desc+' Confira modelos, preços informados e condições antes de comprar.')}"><link rel="canonical" href="{e(canonical)}"><link rel="icon" type="image/png" sizes="96x96" href="/favicon.png"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(canonical)}"><meta property="og:locale" content="pt_BR"><meta property="og:image" content="{BASE}/brand-logo.png"><link rel="stylesheet" href="/br/style.css">{GTM}<script src="/affiliate-analytics.js" defer></script><script type="application/ld+json">{data}</script><style>.np-category-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:16px}}.np-category-grid h3{{font-size:15px;line-height:1.4}}.np-category-grid .photo{{aspect-ratio:1;display:grid;place-items:center}}.np-category-grid img{{max-width:100%;max-height:220px;object-fit:contain}}.np-category-copy{{background:white;color:#222;padding:20px;border-radius:10px;margin:18px 0}}.np-category-copy p{{max-width:78ch}}</style></head><body>{GTM_NOSCRIPT}<nav class="nav"><div class="wrap"><a class="logo" href="/br/">Newest<span>Picks</span></a><a href="/br/cupons/">Cupons</a></div></nav><main class="wrap"><div class="np-category-copy"><p><a href="/br/">Brasil</a> / {e(cat)}</p><h1>Ofertas de {e(cat.lower())}</h1><p>{e(desc)} Os preços e a disponibilidade podem mudar; confirme na loja antes de comprar.</p><p>Como associado da Amazon, ganho com compras qualificadas. Esta página contém links de afiliado.</p></div><section><h2>Produtos para comparar</h2><div class="np-category-grid">{''.join(cards)}</div><p><a href="/br/#catalogo">Ver o catálogo completo</a> · <a href="/br/cupons/">Consultar cupons</a></p></section><section class="np-category-copy"><h2>O que avaliar antes de comprar</h2><p>{e(advice)}</p><h2>Como comparar as ofertas</h2><p>{e(extra)}</p><p>Confira o vendedor, o prazo de entrega, o frete e o preço final no checkout. Os valores registrados não são garantia de preço atual.</p></section>{directory}</main><footer class="wrap"><p><a href="/br/">Voltar ao NewestPicks Brasil</a></p></footer></body></html>'''
  target=dest/path/'index.html'
  target.parent.mkdir(parents=True,exist_ok=True)
  target.write_text(doc,encoding='utf-8')
  assert doc.count('<h1>')==1 and len(cards)>=8 and canonical not in xml
  xml=xml.replace('</urlset>',f'<url><loc>{canonical}</loc></url></urlset>')
 ET.fromstring(xml)
 sitemap.write_text(xml,encoding='utf-8')
 print(f"BR SEO: {len(chosen)} crawlable category pages with real catalog products, editorial guidance and internal links")


# Market-specific editorial SEO: stable URLs and genuinely useful buyer guidance.
def generate_market_discovery(dest):
 guides=[
 ("como-usar-cupons-amazon","Como usar cupons da Amazon Brasil","Aprenda a aplicar cupons da Amazon, conferir elegibilidade e calcular o desconto final antes de comprar.",[
 ("Como funciona o cupom","Abra o anúncio da variante que deseja comprar. Se houver opção de ativar um cupom, selecione-a antes de adicionar o produto ao carrinho. Se a promoção exigir um código, informe-o no campo indicado durante a finalização da compra. Nem todos os produtos ou contas são elegíveis."),
 ("Por que o desconto não aparece?","Confira vendedor, tamanho, cor, quantidade, validade, mínimo de compra e restrições de conta. Alterar a variante pode mudar a elegibilidade. Não finalize a compra contando com um desconto que não esteja visível no resumo final."),
 ("Exemplo de economia","Se um item de R$ 120 tiver desconto efetivo de R$ 20, o subtotal será R$ 100. Um frete de R$ 15 leva o total a R$ 115. Compare com outro vendedor que ofereça R$ 110 com frete gratuito. O menor subtotal nem sempre representa o menor gasto."),
 ("Cupons informados e ofertas confirmadas","Nossa lista preserva registros de cupons para consulta; eles podem deixar de funcionar. Confira o código e a condição na Amazon antes de pagar. Não recomendamos comprar algo desnecessário apenas para aproveitar uma promoção.")],
 [("Consultar cupons Amazon Brasil","/br/cupons/"),("Comparar ofertas da Amazon e Mercado Livre","/br/guias/comparar-amazon-mercado-livre/")]),
 ("comparar-amazon-mercado-livre","Amazon ou Mercado Livre: como comparar preços","Compare o custo final, vendedor, garantia, entrega e condições de devolução na Amazon Brasil e no Mercado Livre.",[
 ("Compare o mesmo produto","Use o modelo exato, a capacidade, a voltagem e a quantidade do anúncio. Uma foto parecida não garante que os produtos sejam equivalentes. Em acessórios, confira se a peça é original ou compatível e se inclui o cabo ou adaptador esperado."),
 ("Calcule o preço final","Some o preço do produto, o frete e outros custos aplicáveis, subtraindo somente descontos que você consegue usar. Exemplo: R$ 95 mais R$ 20 de frete custa mais do que R$ 109 com entrega gratuita."),
 ("Verifique vendedor e garantia","Observe quem vende e quem entrega, a reputação disponível, a documentação fiscal, a garantia oferecida e as condições de devolução do anúncio. Não presuma que todos os vendedores seguem as mesmas condições."),
 ("Quando cada opção faz sentido","Se o prazo importa, compare a previsão para seu endereço. Se o produto tiver reposição ou assistência frequente, considere custo e disponibilidade de acessórios. Compare o valor total no momento da compra, porque as duas lojas podem alterar preços e promoções.")],
 [("Ver catálogo brasileiro","/br/"),("Ver cupons Amazon","/br/cupons/"),("Ofertas de eletrônicos","/br/ofertas/eletronicos/")]),
 ("como-escolher-air-fryer","Como escolher air fryer: tamanho e voltagem","Compare capacidade útil, voltagem, dimensões, limpeza e custo de uma air fryer antes de comprar.",[
 ("Capacidade útil e rotina","A litragem informada não revela toda a área disponível no cesto. Compare as dimensões internas e o espaço para distribuir os alimentos. Para cozinhar várias porções ao mesmo tempo, confira também se será necessário preparar em etapas."),
 ("Voltagem e instalação","Confirme a tensão da sua tomada e a tensão do aparelho no anúncio. Consulte as orientações do fabricante sobre instalação, tomada e espaço de ventilação; não assuma que todos os modelos são bivolt."),
 ("Limpeza e manutenção","Confira se cesto e bandeja são removíveis e siga as instruções de limpeza. Verifique se peças de reposição são vendidas para aquele modelo. Compare também as dimensões externas para não comprar um aparelho que não cabe na bancada."),
 ("Quanto custa usar?","Para estimar o consumo máximo teórico, multiplique a potência em kW pelo tempo em horas. Uma potência nominal de 1,5 kW durante 20 minutos equivale a 0,5 kWh se mantida continuamente. O consumo real varia com o controle de temperatura. Multiplique pela tarifa da sua conta para obter uma estimativa de custo.")],
 [("Comparar produtos de casa e cozinha","/br/ofertas/casa-e-cozinha/"),("Ver ofertas brasileiras","/br/")]),
 ("carregador-usb-c-como-escolher","Como escolher carregador USB-C e cabo","Entenda potência, protocolos USB-C, compatibilidade do cabo e requisitos do seu aparelho antes de comprar.",[
 ("Potência não é velocidade garantida","Confira a potência e o protocolo aceitos pelo aparelho e pelo carregador. A carga real depende da combinação dos dois e do cabo. Um carregador de potência maior não obriga um aparelho compatível a consumir toda essa potência."),
 ("USB-C não significa a mesma capacidade","O formato do conector não informa sozinho a velocidade de dados ou a capacidade de energia do cabo. Verifique as especificações do fabricante e a potência suportada, especialmente para notebooks e acessórios com maior demanda."),
 ("Carregadores com várias portas","Leia a tabela de distribuição de potência quando várias portas são usadas ao mesmo tempo. Um valor de potência total não implica que cada porta possa entregar esse valor simultaneamente."),
 ("Compra e segurança","Confira o modelo, o tipo de tomada, as informações de conformidade aplicáveis e a reputação do vendedor. Evite acessórios sem especificações claras. Compare o custo total incluindo o cabo necessário, e não apenas o preço do adaptador.")],
 [("Comparar eletrônicos","/br/ofertas/eletronicos/"),("Ver acessórios de informática","/br/ofertas/informatica/")]),
 ("como-comparar-preco-por-unidade","Como calcular preço por unidade e economizar","Calcule preço por unidade, quilo ou litro para comparar embalagens e kits sem depender de percentuais promocionais.",[
 ("Use a mesma unidade de medida","Divida o preço final pela quantidade útil. Para comparar embalagens diferentes, use reais por unidade, por litro, por quilo ou por 100 g. Inclua o frete se ele fizer parte do custo da compra."),
 ("Exemplo prático","Um pacote com 12 unidades por R$ 36 custa R$ 3 por unidade. Um pacote com 20 unidades por R$ 54 custa R$ 2,70 por unidade. A embalagem maior é mais barata por unidade, mas exige gastar R$ 18 a mais no pedido."),
 ("Evite desperdício","O menor preço por unidade só ajuda quando você usa o conteúdo dentro das condições de armazenamento e validade. Considere o espaço disponível, a necessidade real e se o produto é o mesmo em qualidade e quantidade."),
 ("Confira o desconto final","Se o preço promocional depender de assinatura, cupom ou compra mínima, calcule a economia apenas se essas condições fizerem sentido para você. Compare o valor final do carrinho antes de concluir o pedido.")],
 [("Ver produtos de casa e cozinha","/br/ofertas/casa-e-cozinha/"),("Ver cupons Amazon Brasil","/br/cupons/")])
 ]
 def page_path(url):
  return dest/url.strip("/")/"index.html"
 def links(items):
  return '<ul style="line-height:1.8;padding-left:22px">'+''.join(f'<li><a href="{e(url)}">{e(label)}</a></li>' for label,url in items if page_path(url).is_file() or url.startswith("/br/guias/"))+'</ul>'
 def add_block(target,block):
  html=target.read_text(encoding="utf-8")
  left,sep,right=html.rpartition("</main>")
  assert sep, str(target)
  target.write_text(left+block+sep+right,encoding="utf-8")
 def doc(path,title,desc,body,typ):
  url=BASE+path
  schema={"@context":"https://schema.org","@graph":[{"@type":typ,"name":title,"headline":title,"description":desc,"url":url,"inLanguage":"pt-BR","publisher":{"@type":"Organization","name":"NewestPicks","url":BASE+"/"}},{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Brasil","item":BASE+"/br/"},{"@type":"ListItem","position":2,"name":"Guias de compras","item":BASE+"/br/guias/"}]+([{"@type":"ListItem","position":3,"name":title,"item":url}] if path!="/br/guias/" else [])}]}
  if typ=="Article":
   kind="kitchen" if "air-fryer" in path else "tech" if "usb-c" in path else "shopping"
   image="/editorial-media/"+kind+".svg"
   assert (dest/image.lstrip("/")).is_file()
   schema["@graph"][0].update({"image":BASE+image,"datePublished":"2026-12-17","dateModified":"2026-12-17","author":{"@type":"Organization","name":"NewestPicks","url":BASE+"/about/"},"mainEntityOfPage":url})
   alt={"kitchen":"Ilustração de utensílios de cozinha","tech":"Ilustração de eletrônicos e acessórios","shopping":"Ilustração de compras e comparação de preços"}[kind]
   body='<img src="'+image+'" alt="'+alt+'" width="800" height="520" decoding="async" loading="lazy" style="display:block;width:100%;max-width:400px;height:auto;margin:16px auto">'+body
  ld=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")
  result=f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="index,follow"><title>{e(title)} | NewestPicks</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{e(url)}"><link rel="icon" type="image/png" sizes="96x96" href="/favicon.png"><meta property="og:type" content="{'article' if typ=='Article' else 'website'}"><meta property="og:locale" content="pt_BR"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}"><meta property="og:image" content="{BASE}/brand-logo.png"><meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="/br/style.css"><link rel="stylesheet" href="/conversion-ux.css">{GTM}<script src="/affiliate-analytics.js" defer></script><script type="application/ld+json">{ld}</script></head><body>{GTM_NOSCRIPT}<nav class="nav"><div class="wrap"><a class="logo" href="/br/">Newest<span>Picks</span></a><a href="/br/cupons/">Cupons</a><a href="/br/guias/">Guias de compras</a></div></nav><main class="wrap"><article class="panel" style="max-width:850px;margin:24px auto"><p><a href="/br/">Brasil</a> / <a href="/br/guias/">Guias de compras</a></p><h1>{e(title)}</h1><p>{e(desc)}</p>{body}<p>Pesquisa editorial NewestPicks. Não realizamos testes práticos destes produtos. Como associado da Amazon, ganho com compras qualificadas.</p></article></main><footer class="wrap"><a href="/br/">Ofertas brasileiras</a> · <a href="/br/cupons/">Cupons</a> · <a href="/br/guias/">Guias</a></footer></body></html>'''
  assert len(title+" | NewestPicks")<=60, title
  target=page_path(path)
  target.parent.mkdir(parents=True,exist_ok=True)
  target.write_text(result,encoding="utf-8")
 hub=[(title,"/br/guias/"+slug+"/") for slug,title,*_ in guides]
 doc("/br/guias/","Guias de compras e economia","Aprenda a comparar produtos, calcular descontos e escolher ofertas da Amazon Brasil e do Mercado Livre.",links(hub)+"<h2>Como usar os guias</h2><p>Escolha o assunto da sua compra, confira os critérios do modelo e compare o total do pedido antes de comprar. Os preços e as promoções podem mudar.</p><h2>Comece pelo produto certo</h2><p>Para eletrônicos, confirme a compatibilidade com o aparelho que você já tem. Para eletroportáteis, anote a voltagem, as dimensões disponíveis e o consumo informado. Para itens vendidos em kits, confira a quantidade e as peças inclusas. Exclua os modelos que não atendem às suas necessidades antes de comparar preços.</p><h2>Calcule a economia de verdade</h2><p>Use o valor que será efetivamente cobrado, incluindo frete, juros e acessórios indispensáveis. Compare a mesma variante em cada loja. Um percentual de desconto sem preço de referência confiável não permite avaliar a economia. Se uma oferta exigir mais unidades do que você precisa, compare também quanto terá de desembolsar.</p><h2>Antes de clicar para comprar</h2><p>Verifique quem é o vendedor, o prazo de entrega ao seu CEP, as condições de devolução e a garantia. Confirme se o desconto aparece no resumo do pedido. Não conte com uma promoção antiga ou um código que ainda não tenha sido aceito. Se a condição mudar, volte ao catálogo e compare alternativas.</p><h2>Explore as categorias do catálogo brasileiro</h2>"+links([("Casa e cozinha","/br/ofertas/casa-e-cozinha/"),("Eletrônicos","/br/ofertas/eletronicos/"),("Informática","/br/ofertas/informatica/"),("Beleza","/br/ofertas/beleza/"),("Cupons Amazon Brasil","/br/cupons/")]),"CollectionPage")
 for slug,title,desc,parts,related in guides:
  path="/br/guias/"+slug+"/"
  extra={
   "como-usar-cupons-amazon":[("Checklist antes de confirmar o pedido","Confira se o desconto está aplicado ao produto correto e se a quantidade exigida faz sentido. Veja se há cobrança recorrente por assinatura ou condição de pagamento específica. Registre o valor final e compare com o preço do mesmo modelo sem cupom em outra loja. Se o desconto desaparecer após mudar o endereço ou a forma de entrega, refaça a comparação."),("Cupom percentual ou valor fixo?","Um cupom de 10% em um item de R$ 180 equivale a R$ 18 se não houver limite ou exclusão. Um cupom fixo de R$ 25 seria melhor nesse exemplo, se ambos fossem elegíveis ao mesmo pedido. Não some cupons sem confirmar se podem ser acumulados.")],
   "comparar-amazon-mercado-livre":[("Compare prazo e custo de uma eventual troca","Se precisar do produto para uma data específica, confira a previsão para o CEP e o prazo de postagem. Leia as condições de devolução antes de comprar itens de tamanho incerto, como calçados. Guarde o número do pedido e as informações do modelo para facilitar uma eventual troca."),("Planilha rápida de comparação","Anote em duas colunas: modelo, vendedor, preço, desconto elegível, frete, prazo, garantia e custo final. Para compra parcelada, compare também o total das parcelas, não apenas a parcela mensal. Elimine opções incompatíveis antes de escolher a mais barata.")],
   "como-escolher-air-fryer":[("Escolha entre cesto e forno","O cesto pode ser conveniente para pequenas porções; um formato de forno pode oferecer prateleiras e espaço diferente. Verifique a área útil e os acessórios, sem assumir que a capacidade nominal é comparável entre formatos. Consulte o manual para saber como distribuir alimentos e evitar bloquear a circulação de ar.")],
   "carregador-usb-c-como-escolher":[("Exemplo: telefone e notebook no mesmo carregador","Se o notebook exigir 65 W e o telefone 20 W, um carregador anunciado como 65 W no total não necessariamente atenderá aos dois simultaneamente na potência máxima. Verifique a tabela de potência por porta e por combinação de portas. Se o fabricante indicar distribuição de 45 W e 20 W, confirme se 45 W atende às necessidades do notebook."),("Escolha o cabo pelo uso","Para transferir arquivos, confira a velocidade de dados; para carregar, confira a potência declarada e a compatibilidade. Cabos destinados apenas ao carregamento podem não oferecer o desempenho necessário para vídeo ou armazenamento externo. Não deduza essas funções pela aparência do conector.")],
   "como-comparar-preco-por-unidade":[("Compare tamanhos com números diferentes","Um frasco de 750 ml por R$ 18 custa R$ 24 por litro. Um de 1 litro por R$ 22 é mais barato por litro, mas confirme se a concentração e a finalidade são equivalentes. Para produtos concentrados, compare o rendimento indicado após diluição, quando houver informação confiável."),("Quando o frete muda a decisão","Se o pacote de 12 unidades por R$ 36 tiver R$ 12 de frete e o de 20 por R$ 54 tiver entrega gratuita, o custo efetivo por unidade será R$ 4 e R$ 2,70, respectivamente. Se outros itens compartilharem o frete, considere apenas uma divisão razoável desse custo.")],
  }
  body="".join("<section><h2>"+e(h)+"</h2><p>"+e(p)+"</p></section>" for h,p in parts+extra[slug])
  # Only relevant catalog products with photos and existing affiliate destinations.
  terms={"como-escolher-air-fryer":("air fryer","airfryer","fritadeira sem óleo","fritadeira elétrica"),"carregador-usb-c-como-escolher":("carregador usb-c","carregador usb c","carregador type-c","carregador tipo c")}
  if slug in terms:
   matches=[d for d in PRODUCTS if d.get("kind")=="product" and d.get("affiliate") and d.get("img") and any(t in d.get("t","").lower() for t in terms[slug])]
   if matches:
    cards=[]
    for d in matches[:4]:
     cards.append(f'<article class="product"><div class="photo">{photo(d)}</div><div class="cardbody"><span class="tag">{e(merchant(d))}</span><h3>{e(d["t"])}</h3><p>Confirme o preço e a versão na loja.</p>{buy(d)}</div></article>')
    body+='<section><h2>Produtos do catálogo para comparar</h2><p>Confira as especificações de cada anúncio; não são resultados de testes práticos.</p><div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr))">'+''.join(cards)+'</div></section>'
  body+="<h2>Continue comparando</h2>"+links(related)+links([x for x in hub if x[1]!=path][:2])
  doc(path,title,desc,body,"Article")
 block='<section class="panel np-buyer-guides"><h2>Guias para comprar melhor</h2><p>Compare o preço final, escolha o modelo certo e confira as condições do cupom antes de pagar.</p>'+links(hub+[("Todos os guias de compras","/br/guias/")])+'</section>'
 for p in ["/br/","/br/cupons/","/br/ofertas/casa-e-cozinha/","/br/ofertas/eletronicos/","/br/ofertas/informatica/"]:
  if page_path(p).is_file():add_block(page_path(p),block)
 # Reciprocal localized alternatives only for actual equivalents.
 for us,br in [("/amazon-coupons/","/br/cupons/"),("/blog/how-to-use-amazon-coupons/","/br/guias/como-usar-cupons-amazon/")]:
  for p in [us,br]:
   target=page_path(p)
   html=target.read_text(encoding="utf-8")
   assert 'rel="alternate" hreflang=' not in html
   alt=f'<link rel="alternate" hreflang="en-US" href="{BASE}{us}"><link rel="alternate" hreflang="pt-BR" href="{BASE}{br}"><link rel="alternate" hreflang="x-default" href="{BASE}{us}">'
   target.write_text(html.replace("</head>",alt+"</head>",1),encoding="utf-8")
 # Link the new localized editorial hub from the existing English shopping hub.
 add_block(page_path("/deals/"),'<section class="panel"><h2>Shopping in Brazil?</h2><p><a lang="pt-BR" href="/br/guias/">Guias de compras e economia no Brasil</a> · <a lang="pt-BR" href="/br/cupons/">Cupons Amazon Brasil</a></p></section>')
 # Make the main coupon destination a real, crawlable page rather than a
 # client-side filter that can be empty when no coupon is currently verified.
 ushome=page_path("/")
 html=ushome.read_text(encoding="utf-8")
 old='<a href="#/coupons">Coupons <span id="nav-coupon-count"'
 new='<a href="/amazon-coupons/">Coupons <span id="nav-coupon-count"'
 assert old in html
 html=html.replace(old,new,1)
 oldtitle='<title>NewestPicks | Amazon US deals and coupon research</title>'
 assert oldtitle in html
 html=html.replace(oldtitle,'<title>Amazon Deals, Coupon Finds & Buying Guides | NewestPicks</title>',1)
 olddesc='Explore Amazon US product research, reported coupon codes, buying guides, product comparisons and research-based reviews.'
 newdesc='Compare Amazon US product picks, reported coupon codes, buying guides and model comparisons. Check the latest price and eligibility on Amazon.'
 html=html.replace(olddesc,newdesc,1)
 # Explicit text links to the highest-intent pages, outside the SPA render area.
 quick=[("Amazon coupon codes","/amazon-coupons/"),("How Amazon coupons work","/blog/how-to-use-amazon-coupons/"),("Compare AirPods Pro 3 and Beats Solo 4","/comparisons/airpods-pro-3-vs-beats-solo-4/"),("Owala vs HydroJug","/comparisons/owala-freesip-vs-hydrojug-traveler/"),("Owala FreeSip review","/reviews/owala-freesip-review/"),("Shop by product type","/shopping/")]
 # Compact inline links inside the existing resources panel; preserve the 80 KB HTML budget.
 anchor='<p>Compare products, understand coupon restrictions and choose the right model before buying.</p>'
 assert anchor in html
 concise=[("Coupon guide","/blog/how-to-use-amazon-coupons/"),("AirPods vs Beats","/comparisons/airpods-pro-3-vs-beats-solo-4/"),("Owala vs HydroJug","/comparisons/owala-freesip-vs-hydrojug-traveler/"),("Owala review","/reviews/owala-freesip-review/")]
 extra=' · '.join(f'<a href="{url}">{label}</a>' for label,url in concise if page_path(url).is_file())
 html=html.replace(anchor,anchor+'<p>'+extra+'</p>',1)
 ushome.write_text(html,encoding="utf-8")
 # Preserve all existing URLs and add the six editorial routes to the sitemap.
 sitemap=dest/"sitemap.xml"
 xml=sitemap.read_text(encoding="utf-8")
 for p in ["/br/guias/"]+[x[1] for x in hub]:
  assert BASE+p not in xml
  xml=xml.replace("</urlset>",f"<url><loc>{BASE}{p}</loc><lastmod>2026-12-17</lastmod></url></urlset>")
 ET.fromstring(xml)
 sitemap.write_text(xml,encoding="utf-8")
 print("Market discovery: 5 original Brazilian buyer guides, 1 guide hub, 2 reciprocal language pairs and crawlable market links validated")

if __name__=='__main__':
 dest=Path(sys.argv[1])
 generate(dest)
 generate_br_category_pages(dest)
 generate_market_discovery(dest)
