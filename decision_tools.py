"""Practical checkout scenarios for existing pages with search demand."""
from pathlib import Path
from html import escape
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
import shutil,subprocess,re,json

DATE='2027-01-02'
ROOT=Path(__file__).parent
BREWER='blog/single-serve-coffee-maker-cost-guide/'
DRILL='blog/cordless-drill-12v-vs-18v-buying-guide/'
PODS='coffee-cost-calculator/'
CAPS='br/custo-do-cafe/'
UPDATED={BREWER,DRILL,PODS,CAPS}

def calculator(kind,heading,summary,explanation,groups,result,link,label,br=False):
    parts=[]
    for name,fields in groups:
        inputs=''
        for title,value,integer in fields:
            inputs+=f'<label>{escape(title)}<input inputmode="{"numeric" if integer else "decimal"}" type="text" maxlength="12" autocomplete="off" value="{value}"></label>'
        parts.append('<fieldset><legend>'+escape(name)+'</legend>'+inputs+'</fieldset>')
    reset='Restaurar exemplo' if br else 'Reset example'
    demo='Simulação com valores de exemplo' if br else 'Try the example or enter your prices'
    return f'''<section class="dc" id="checkout-example"><h2>{heading}</h2><p>{summary}</p>
<details><summary>{demo}</summary><form data-check="{kind}" hidden><div>{"".join(parts)}</div>
<output aria-live="polite">{result}</output><button type="reset">{reset}</button></form>
<p>{explanation}</p></details><a href="{link}">{label} →</a></section>'''

def content(path):
    if path==DRILL:
        return calculator('kit','12V vs 18V drill kits: what will you actually pay?',
        'For shelves and furniture, compare the weight with a battery installed and the space behind a screw. For larger holes, check the rated bit diameter in your material. Voltage alone cannot tell you whether the tool fits the job.',
        'A $69 bare drill plus $49 for a battery and $24 for a charger costs $142. A $119 kit including both saves $23. If you own compatible accessories, the $69 tool saves $50 instead. Match the exact battery platform before counting that saving.',
        [(name,[('Tool or kit ($)',price,0),('Missing battery ($)',battery,0),('Missing charger ($)',charger,0)]) for name,price,battery,charger in [('12V',69,49,24),('18V',119,0,0)]],
        '12V $142.00 · 18V $119.00','/choose/first-drill-kit/','Check what belongs in a first kit')
    if path==BREWER:
        return calculator('discount','What can I spend before a coffee maker discount?',
        'If you have $80 left for the machine and shipping costs $8, a 20% coupon puts a $90 brewer within budget. A $10 coupon cap lowers your maximum shelf price to $82. Both examples assume zero tax.',
        'Subtract shipping and tax from your machine budget. Divide what remains by one minus the discount rate. When the coupon has a cap, use the lower of that answer and the remaining budget plus the cap. Use the actual checkout tax amount and check seller exclusions.',
        [('Machine budget',[('Available after pods ($)',80,0),('Shipping and tax ($)',8,0)]),('Coupon',[('Discount (%)',20,0),('Maximum savings ($), 0 if uncapped',10,0)])],
        'Maximum shelf price $82.00','#np-intent-coffee','Calculate the budget after pods')
    br=path==CAPS
    def t(a,b):return a if br else b
    return calculator('pods',t('Qual caixa rende o café mais barato?','Which pod pack costs less per drink?'),
        t('Uma caixa de 16 cápsulas por R$ 32 custa R$ 2 por cápsula. Se a receita pede duas, rende oito bebidas de R$ 4. Uma caixa de 10 por R$ 30 que usa uma por bebida sai R$ 1 mais barata por xícara.',
          'A $12 box of 24 pods costs 50¢ per pod. If a drink needs two, that is $1 per drink. A $9 box of 12 single-pod drinks costs 75¢ each, saving $7.50 over 30 drinks.'),
        t('Inclua o frete e desconte o cupom do total. A conta usa bebidas completas por caixa. Uma cápsula avulsa que sobra não conta como bebida. Confira se as duas caixas funcionam na sua máquina.',
          'Use delivered prices after coupons. We count complete drinks from each box and exclude leftover single pods. Check both boxes for compatibility with your brewer.'),
        [(t('Caixa ','Box ')+name,[(t('Total com frete (R$)','Delivered total ($)'),cost,0),(t('Cápsulas na caixa','Pods per box'),count,1),(t('Cápsulas por bebida','Pods per drink'),dose,1)]) for name,cost,count,dose in
        ([('A',32,16,2),('B',30,10,1)] if br else [('A',12,24,2),('B',9,12,1)])],
        t('A · R$ 4,00 / B · R$ 3,00','A · $1.00 / B · $0.75'),
        t('/br/escolhas/aeropress-ou-cafeteira-eletrica/','/blog/nespresso-vertuo-vs-original-capsule-compatibility/'),t('Comparar opções sem cápsula','Check capsule compatibility'),br)

def publish(root):
    for file in ('checkout.js','checkout.css'):shutil.copyfile(ROOT/file,root/file)
    subprocess.run(['node',str(ROOT/'checkout-test.cjs')],check=True)
    for path in UPDATED:
        page=root/path/'index.html'
        doc=page.read_text()
        block=content(path)
        if path==BREWER:
            anchor='<section class="np-intent" id="np-intent-coffee">'
            pos=doc.index(anchor)
            end=doc.index('</section>',pos)+len('</section>')
            doc=doc[:end]+block+doc[end:]
            doc=doc.replace('Calculate my budget</a>','Calculate my budget</a> · <a href="#checkout-example">Check a discount cap</a>',1)
        else:
            pos=doc.index('</h1>')+5
            if path==DRILL and '</header>' in doc[pos:]:pos=doc.index('</header>',pos)+9
            doc=doc[:pos]+block+doc[pos:]
        def update(m):
            data=json.loads(m[1])
            nodes=data.get('@graph',[data]) if isinstance(data,dict) else data
            for node in nodes:
                if isinstance(node,dict) and 'dateModified' in node:node['dateModified']=DATE
            return '<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')+'</script>'
        doc=re.sub(r'<script type="application/ld\+json">(.*?)</script>',update,doc,flags=re.S)
        page.write_text(doc.replace('</head>','<link rel="stylesheet" href="/checkout.css"><script defer src="/checkout.js"></script></head>',1))
    for path,target,copy,lang in [
        ('br/ofertas/pets/','dog-food-deals/','Shopping in the US? Compare dog food by cost per pound','en-US'),
        ('dog-food-deals/','br/ofertas/pets/','Comprando no Brasil? Veja a categoria de pets','pt-BR')]:
        page=root/path/'index.html'
        doc=page.read_text()
        page.write_text(doc.replace('</h1>',f'</h1><p lang="{lang}"><a href="/{target}">{copy} →</a></p>',1))
    tree=ET.parse(root/'sitemap.xml')
    updated=set()
    for entry in tree.getroot():
        path=urlsplit(entry.findtext('{*}loc')).path.lstrip('/')
        if path in UPDATED:
            entry.find('{*}lastmod').text=DATE
            updated.add(path)
    assert updated==UPDATED
    tree.write(root/'sitemap.xml',encoding='utf-8',xml_declaration=True)
