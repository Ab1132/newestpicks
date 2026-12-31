"""Commercial improvements driven by actual Search Console queries (2026-12-29).

No unverified live deals, copied retailer images, invented reviews or extra product
inventory. The new dog-food comparison uses known exact affiliate destinations,
manufacturer-confirmed pack sizes and visitor-entered checkout prices.
"""
from html import escape as e
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from xml.etree import ElementTree as ET
import json,re
from build_seo import document

BASE='https://www.newestpicks.com'
DATE='2026-12-29'
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'
DOG='dog-food-deals/'
DOG_KEYS=(
 ('B0FWQ4LTRR','Nutrish Beef, Pea & Brown Rice',5,'Same recipe, smaller bag'),
 ('B0FWPGVSNQ','Nutrish Beef, Pea & Brown Rice',13,'Same recipe, larger bag'),
 ('B0FWPMYNF9','Nutrish Chicken & Veggies',5,'Different recipe; verify the label'),
 ('B09K8YYVWV','Blue Buffalo Life Protection Chicken Adult',5,'Adult formula; verify exact variant'),
 ('B09K9FDLFN','Blue Buffalo Life Protection Chicken Small Breed',5,'Small-breed formula; verify exact variant'),
)
CSS='''
.np-intent{background:#f2f8f4;border:1px solid #c5dacf;padding:clamp(13px,2.6vw,24px);border-radius:12px;margin:18px 0;color:#163c30;line-height:1.55}
.np-intent h2{font-size:clamp(19px,3vw,24px);margin:0 0 8px;color:#07513e}
.np-intent p{margin:8px 0}.np-intent a{color:#07513e;text-decoration:underline;font-weight:700}
.np-intent .np-intent-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.np-intent fieldset{border:1px solid #c8dbd0;border-radius:9px;background:white;min-width:0;padding:12px;margin:0}
.np-intent legend{color:#07513e;font-weight:700}.np-intent label{display:grid;gap:4px;font-size:14px;font-weight:600;margin:8px 0}
.np-intent input{width:100%;min-width:0;box-sizing:border-box;border:1px solid #99b4a5;border-radius:7px;padding:10px;font:inherit;color:#163c30;background:white}
.np-intent button{background:#07513e;color:white;border:0;border-radius:8px;min-height:44px;font:700 15px system-ui;padding:10px 16px;cursor:pointer;margin:12px 0 0}
.np-intent output{display:block;font-weight:700;white-space:pre-line;margin:12px 0 0;padding:12px;background:#fff;border-radius:7px;min-height:42px}
.np-intent small{display:block;color:#52665d}.np-intent-table{width:100%;border-collapse:collapse;min-width:380px}.np-intent-table td,.np-intent-table th{text-align:left;padding:10px;border-bottom:1px solid #c5dacf;vertical-align:top}
.np-intent .np-buy{display:inline-flex;background:#ffce52;color:#203729;text-decoration:none;padding:10px 14px;min-height:42px;align-items:center;border-radius:8px;font-weight:750}
.np-intent .np-intent-links{display:flex;flex-wrap:wrap;gap:10px 20px}
@media(max-width:540px){.np-intent .np-intent-grid{grid-template-columns:1fr}}
'''
JS=r'''
(function(){
  "use strict";
  function calculate(type,values){
    if(values.some(v=>!Number.isFinite(v)||v<0))throw Error('invalid');
    if(type==='weight'){
      const [priceA,weightA,priceB,weightB]=values;
      if(weightA<=0||weightB<=0)throw Error('invalid');
      const a=priceA/weightA,b=priceB/weightB;
      const threshold=a*weightB;
      return {a,b,threshold,winner:Math.abs(a-b)<0.00001?'tie':a<b?'A':'B'};
    }
    if(type==='coffee'){
      const [budget,weekly,pods,pack,other]=values;
      if(weekly<=0||pack<=0)throw Error('invalid');
      const consumables=weekly*365/7*pods/pack,remaining=budget-consumables-other;
      return {consumables,remaining:Math.max(0,remaining),over:Math.max(0,-remaining)};
    }
    if(type==='installment'){
      const [cash,shippingA,count,payment,shippingB]=values;
      if(count<1||!Number.isInteger(count))throw Error('invalid');
      const a=cash+shippingA,b=count*payment+shippingB;
      return {a,b,difference:Math.abs(a-b),winner:Math.abs(a-b)<0.005?'tie':a<b?'A':'B'};
    }
    throw Error('invalid');
  }
  if(typeof module!=='undefined'&&module.exports)module.exports={calculate};
  if(typeof document==='undefined')return;
  const usd=n=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(n);
  const brl=n=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(n);
  document.querySelectorAll('form[data-np-intent]').forEach(form=>{
    const type=form.dataset.npIntent,output=form.querySelector('output');
    function render(){
      const inputs=Array.from(form.querySelectorAll('input'));
      try{
        if(inputs.some(i=>i.value===''||!i.validity.valid))throw Error('invalid');
        const r=calculate(type,inputs.map(i=>Number(i.value)));
        if(type==='weight') output.textContent='Bag A: '+usd(r.a)+'/lb · Bag B: '+usd(r.b)+'/lb\n'+(r.winner==='tie'?'Same cost per pound.':'Bag '+r.winner+' costs less per pound.')+' Bag B would match A at '+usd(r.threshold)+'.';
        if(type==='coffee') output.textContent='Estimated annual pods: '+usd(r.consumables)+'\n'+(r.over>0?'The budget is already short by '+usd(r.over)+'.':'Maximum left for the machine: '+usd(r.remaining)+'.');
        if(type==='installment')output.textContent='Oferta A: '+brl(r.a)+' · Oferta B: '+brl(r.b)+'\n'+(r.winner==='tie'?'Mesmo preço final.':'Oferta '+r.winner+' custa '+brl(r.difference)+' a menos.');
      }catch(e){output.textContent=type==='installment'?'Confira os valores, frete e quantidade de parcelas.':'Enter valid prices, quantities and sizes.';}
    }
    form.addEventListener('submit',ev=>{ev.preventDefault();render();});
    form.addEventListener('input',render);render();
  });
})();
'''

def field(label,value,minval=0,step='0.01',maxval=100000):
    return f'<label>{e(label)}<input type="number" inputmode="decimal" min="{minval}" max="{maxval}" step="{step}" required value="{value}"></label>'

def form(kind,groups,heading,intro,initial,foot,br=False):
    fields=''.join(f'<fieldset><legend>{e(label)}</legend>'+''.join(field(*f) for f in items)+'</fieldset>' for label,items in groups)
    return f'<section class="np-intent" id="np-intent-{kind}"><h2>{e(heading)}</h2><p>{e(intro)}</p><form data-np-intent="{kind}"><div class="np-intent-grid">{fields}</div><button type="submit">{"Calcular" if br else "Calculate"}</button><output role="status" aria-live="polite">{e(initial)}</output></form><small>{e(foot)}</small></section>'

def add_assets(doc,script=False):
    css='<link rel="stylesheet" href="/search-intent.css">'
    js='<script defer src="/search-intent.js"></script>'
    return doc.replace('</head>',(css if css not in doc else '')+(js if script and js not in doc else '')+'</head>',1)

def metadata(doc,title,desc,update=False):
    if title:
        assert len(title)<=60 and len(desc)<=160
        doc=re.sub(r'<title>.*?</title>',lambda _: '<title>'+e(title)+'</title>',doc,count=1,flags=re.S)
        for key,val in [('description',desc),('og:description',desc),('twitter:description',desc),('og:title',title),('twitter:title',title)]:
            doc=re.sub(r'(<meta (?:name|property)="'+key+r'" content=")[^"]*"',lambda m:m[1]+e(val,quote=True)+'"',doc)
    if update:
        doc=re.sub(r'("dateModified"\s*:\s*")[0-9]{4}-[0-9]{2}-[0-9]{2}"',r'\g<1>'+DATE+'"',doc)
    return doc

def linkblock(title,body,links):
    return f'<section class="np-intent" data-search-intent="true"><h2>{e(title)}</h2><p>{e(body)}</p><div class="np-intent-links">'+''.join(f'<a href="{e(url)}">{e(label)} →</a>' for url,label in links)+'</div></section>'

def add_before(doc,block,anchor='</main>'):
    assert anchor in doc,anchor
    return doc.replace(anchor,block+anchor,1)

def render(root):
    root=Path(root)
    (root/'search-intent.css').write_text(CSS,encoding='utf8')
    (root/'search-intent.js').write_text(JS,encoding='utf8')
    sitemap=root/'sitemap.xml';tree=ET.parse(sitemap)
    ET.register_namespace('',NS[1:-1])
    paths={urlsplit(el.findtext(NS+'loc')).path.strip('/')+'/':el for el in tree.getroot().findall(NS+'url')}
    def touch(route):
        el=paths[route];tag=el.find(NS+'lastmod')
        if tag is None:tag=ET.SubElement(el,NS+'lastmod')
        # Preserve a later material update supplied by the underlying content feed.
        tag.text=max(tag.text or '', DATE)
    def edit(route,block,title=None,desc=None,script=False,anchor='</main>'):
        f=root/route/'index.html';doc=f.read_text(encoding='utf8')
        assert route in paths,route
        doc=add_before(doc,block,anchor)
        f.write_text(add_assets(metadata(doc,title,desc,True),script),encoding='utf8')
        touch(route)
    # Answer the highest-impression coffee buying query with an actual budget tool.
    coffee=form('coffee',[('Your year of coffee',[('Total first-year budget ($)',250),('Cups each week',7,1,'1',200)]),('Pod and other costs',[('Pack price ($)',12),('Cups per pack',24,1,'1',10000),('Other annual costs ($)',20)])],
         'How much can you spend on the machine?','Enter the discounted checkout price of the pods you would actually buy. The calculator reserves your running costs before pricing the brewer.',
         'At one cup a day for 365 days, pods cost $182.50. After $20 for upkeep, $47.50 remains from a $250 budget.',
         'Example inputs are not retailer prices. Use the total after applicable discounts and delivery; include filters or descaling in other costs.')
    coffee_title='How Much Should You Spend on a Coffee Maker?'
    edit('blog/single-serve-coffee-maker-cost-guide/',coffee,coffee_title,'Calculate how much to spend on a coffee maker after pods, discounts and upkeep. Compare your first-year budget before buying.',True,'<section class="panel np-example">')
    # Unit price is a real commercial search: separate the cost of goods from diet choice.
    raw=json.loads((root/'catalogo.json').read_text(encoding='utf8'))
    rows={r['asin']:r for r in raw['items']}
    entries=[]
    for key,name,weight,note in DOG_KEYS:
        r=rows.get(key)
        if r is None:continue
        url=r.get('url','');u=urlsplit(url)
        if u.hostname!='www.amazon.com' or u.path.upper()!=('/dp/'+key).upper() or parse_qs(u.query).get('tag')!=['newestpicks20-20']:continue
        entries.append(f'<tr data-dog-asin="{key}"><td><strong>{e(name)}</strong><small>{e(note)}</small></td><td>{weight} lb</td><td><a class="np-buy" data-affiliate="true" data-product-id="{key}" rel="sponsored nofollow noopener" target="_blank" href="{e(url)}">Check price</a></td></tr>')
    assert len(entries)>=3
    weight=form('weight',[('Bag A',[('Total checkout price ($)',12),('Bag weight (lb)',5,0.01,'0.01',1000)]),('Bag B',[('Total checkout price ($)',26),('Bag weight (lb)',13,0.01,'0.01',1000)])],
        'Compare dog food by cost per pound','Use the delivered total for the same food and recipe, including only discounts you are eligible for.',
        'Example: $12 / 5 lb = $2.40/lb; $26 / 13 lb = $2.00/lb. Bag B costs less per pound.',
        'Illustrative prices only. A larger bag is not a better deal if you cannot use it before it spoils.')
    title='Dog Food Deals: Compare Cost per Pound'
    desc='Compare exact dog food bag sizes, calculate the cost per pound and check current Amazon prices. Avoid confusing different recipes and pack sizes.'
    body=f'''<header class="hero"><h1>{title}</h1><p>{desc}</p></header>
<section class="np-intent" id="dog-food-picks"><h2>Check these exact bag sizes</h2><p>Compare the food your dog already uses. We have no confirmed live discount for these bags. Current prices and availability are on Amazon. As an Amazon Associate I earn from qualifying purchases.</p>
<div style="overflow-x:auto"><table class="np-intent-table"><thead><tr><th>Product</th><th>Size</th><th>Retailer</th></tr></thead><tbody>{''.join(entries)}</tbody></table></div><p><a href="https://www.nutrish.com/product/nutrish-real-beef-pea-brown-rice-recipe-dry-dog-food/" rel="noopener" target="_blank">Manufacturer's Nutrish pack sizes</a> · <a href="/amazon-coupons/">Check reported Amazon coupons</a></p></section>
{weight}<section class="np-intent"><h2>Check the deal before you order</h2><ol><li>Compare the exact recipe and life stage listed on the bag, not just the brand or package price.</li><li>Use the final price after any applicable coupon, shipping and subscription terms. Compare one-time orders separately from subscriptions.</li><li>For the example above, a 13 lb bag at $31.20 would match the $12 five-pound bag. Above that threshold, the smaller bag costs less per pound.</li></ol><p>Do not switch foods solely because a price is lower. Product names and bag sizes are comparison identifiers, not dietary recommendations or hands-on reviews.</p><a href="/shopping/pet-accessories/">Browse pet accessories</a> · <a href="/amazon-deal-calculator/">Calculate other pack discounts</a></section>'''
    schema={'@context':'https://schema.org','@type':'CollectionPage','name':title,'url':BASE+'/'+DOG,'description':desc,'inLanguage':'en-US','isPartOf':{'@id':BASE+'/#website'}}
    path=root/DOG/'index.html';path.parent.mkdir(parents=True,exist_ok=True)
    assert DOG not in paths
    path.write_text(add_assets(document(BASE,DOG,title,desc,body,schema=schema),True),encoding='utf8')
    el=ET.SubElement(tree.getroot(),NS+'url');ET.SubElement(el,NS+'loc').text=BASE+'/'+DOG;ET.SubElement(el,NS+'lastmod').text=DATE
    # A real static route accessible from existing commercial pages. No duplicate product cards.
    doglink=linkblock('Buying dog food?','Compare the cost of the same recipe in two bag sizes before choosing a discount.',[('/'+DOG,'Compare dog food deals by weight')])
    for route in ('shopping/pet-accessories/','deals/','finds/','amazon-coupons/'):
        edit(route,doglink)
    # Brazilian searches showed demand for installment and capsule price comparisons.
    inst=form('installment',[('Oferta A — à vista',[('Preço à vista (R$)',180),('Frete (R$)',15)]),('Oferta B — parcelada',[('Número de parcelas',6,1,'1',120),('Valor por parcela (R$)',35),('Frete (R$)',0)])],
        'Compare o preço à vista e parcelado','Use o total informado no checkout, incluindo juros já embutidos nas parcelas.',
        'Exemplo: R$ 195 à vista com frete; R$ 210 em seis parcelas. A primeira opção custa R$ 15 a menos.',
        'Valores ilustrativos. Verifique se há outras tarifas no total final. A ferramenta não simula crédito nem solicita seus dados.',True)
    edit('br/comparar-precos/',inst,'Comparador de preços: unidade, frete e parcelas','Compare preço por unidade, cupom, frete e parcelas de duas ofertas. Calcule o valor final antes de comprar.',True)
    edit('br/custo-do-cafe/',linkblock('Como comparar o preço por unidade de cápsulas de café?','Divida o valor final da caixa pelo número de cápsulas utilizáveis. Em uma caixa de 16 cápsulas por R$ 32 com frete de R$ 8, cada cápsula sai por R$ 2,50. Se a receita usa duas, são R$ 5 por bebida.',[('/br/comparar-precos/','Comparar duas caixas com frete'),('/br/escolhas/cafeteira-para-escritorio/','Comparar cafeteiras')]),'Preço por cápsula de café: calcule o custo por xícara','Compare o preço por unidade de cápsulas de café, frete e custo por xícara. Calcule os gastos mensais com cápsula ou café coado.')
    edit('br/cupons/',linkblock('Como colocar cupom na Amazon?','Copie o código divulgado, abra a oferta correspondente e confira se o produto e sua conta são elegíveis. Na finalização, insira o código quando houver campo de cupom ou ative o desconto apresentado no produto. Veja o total antes de pagar.',[('/br/comparar-precos/','Comparar preço final e frete'),('/br/achadinhos/','Explorar achadinhos')]),'Cupons Amazon Brasil: códigos e como usar','Confira códigos de cupons informados, como aplicar descontos na Amazon Brasil e comparar o preço final. Confirme a elegibilidade no checkout.')
    # Extend the precise non-indexed guides with different, practical purchase paths.
    recovery={
      'br/guias/ssd-sata-ou-nvme-notebook/':('Antes de abrir a oferta do SSD','Anote quatro dados do manual: protocolo, comprimento, capacidade máxima e espaço para dissipador. Se apenas o protocolo estiver correto, ainda pode haver incompatibilidade física. Compare modelos somente após preencher os quatro.',[('/br/kingston-nv2-vs-nv3-1tb/','Ver diferenças entre NV2 e NV3'),('/br/ofertas/informatica/','Ver informática')]),
      'blog/nespresso-vertuo-vs-original-capsule-compatibility/':('Shop by the capsule system first','If a sleeve of ten costs $8 and the compatible alternative costs $11, the difference is $0.30 per drink. Over 365 drinks it is $109.50. Before buying the cheaper machine, compare that running cost for capsules that actually fit.',[('/blog/single-serve-coffee-maker-cost-guide/','Calculate your machine budget'),('/shopping/coffee-makers/','Compare coffee makers')]),
      'br/guias/cafeteira-xicaras-capacidade-ml/':('Quanto café cabe nas suas canecas?','Uma jarra medida de 900 ml serve quatro canecas completas de 200 ml e sobra 100 ml. A mesma jarra rende seis xícaras de 150 ml. Compare o volume útil em mililitros, e não apenas o número de xícaras da caixa.',[('/br/tools/cafe-para-visitas/','Calcular jarras para visitas'),('/br/escolhas/cafeteira-para-escritorio/','Comparar cafeteiras')]),
      'br/tools/air-fryer-tempo-porcoes/':('Compare a cesta que será usada','Se a cesta comporta duas porções em uma camada e você precisa de cinco, serão três levas; com três porções por leva, serão duas. Confira a área interna útil e as instruções do aparelho — não estime a área pelos litros.',[('/br/guias/air-fryer-medidas-bancada/','Conferir medidas'),('/br/air-fryer-walita-62-vs-duplo-cesto/','Comparar modelos')]),
      'br/tools/cafe-para-visitas/':('O tamanho da jarra muda o resultado','Para oito pessoas com canecas de 200 ml, planeje 1,6 L. Uma jarra com 800 ml úteis exige duas preparações; uma de 1,2 L também exige duas. Nesse cenário maior capacidade não reduz o número de passadas.',[('/br/guias/cafeteira-xicaras-capacidade-ml/','Entender xícaras e mililitros'),('/br/escolhas/cafeteira-para-escritorio/','Conferir modelos')]),
      'tools/meal-prep-chopper-time/':('When is a chopper worth buying?','If preparing one batch with a knife takes 8 minutes and cleanup takes 2, total time is 10 minutes. A chopper that takes 4 minutes plus 6 to wash saves nothing for that batch. Repeat the comparison at your typical batch size.',[('/blog/vegetable-chopper-vs-knife/','Compare chopper vs knife'),('/shopping/food-prep-tools/','Explore food prep tools')]),
      'tools/coffee-break-even/':('Make the break-even purchase decision','If a machine costs $60 more but saves $0.20 per drink, you need 300 drinks to recover the difference. At five drinks weekly, that is 60 weeks. Compare your actual pod or ground-coffee cost, not an advertised percentage.',[('/blog/single-serve-coffee-maker-cost-guide/','Set an annual budget'),('/shopping/coffee-makers/','Compare coffee makers')]),
      'shopping/usb-c-chargers/':('Check the multi-port power table before buying','A charger marked 65 W may provide 45 W plus 20 W when two ports are used. If your devices require 60 W and 15 W, that example does not supply enough power to the laptop at the same time. Check the exact port combination, protocol and cable rating.',[('/choose/car-charger-or-desk-stand/','Compare charging setups'),('/electronics-deals/','Browse electronics')]),
    }
    for route,(heading,body,links) in recovery.items():
        assert all((root/url.strip('/')/'index.html').exists() for url,_ in links),(route,links)
        edit(route,linkblock(heading,body,links))
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
    print('Search-intent: dog food landing, 2 cost calculators plus dog weight tool, 4 internal entry links, 8 recovered buying paths')
