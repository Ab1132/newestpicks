"""Editorial recommendations shown before the catalog in both markets."""
import json
import re
from html import escape as e
from price_history import historical_block

US_PICKS = {
    'B0764HS4SL': ('Fullstar Pro chopper', 'Dicing onions for a week of meal prep.', 'You chop one shallot at a time. A knife is quicker to wash.'),
    'B0DVD67F76': ('Nespresso Vertuo Pop+', 'A single cup of coffee before work.', 'You already buy Original capsules. They won’t fit.'),
    'B085DVNHHK': ('Owala FreeSip · 32 oz', 'Switching between sipping and drinking from a spout.', 'Your cup holder is narrow. Measure it first.'),
    'B0D5N9L8XC': ('JLab Go Air Pop+', 'Keeping a spare pair of earbuds in your gym bag.', 'You prefer headphones that sit outside the ear.'),
}
BR_PICKS = {
    'B0D98VK8PP': ('Walita 6,2 L · 110 V', 'Assar uma porção grande de uma vez.', 'Sua tomada é 220 V ou você quer dois cestos.'),
    'B0CLDRS18S': ('WAP Car 12V2', 'Tirar farelos dos bancos com a tomada de 12 V do carro.', 'Você quer um aspirador sem fio.'),
    'B0BPP8DRKL': ('Logitech M170', 'Trabalhar com um mouse compacto e sem fio.', 'Você precisa de Bluetooth. Ele usa receptor USB.'),
    'B08XQWLDKP': ('Bosch GSR 1000 Smart', 'Montar móveis e parafusar em madeira.', 'Você precisa de impacto para furar concreto.'),
}


# The linked heading already supplies the model name.
PHOTO_LABELS = {
    'B0764HS4SL': 'Vegetable chopper',
    'B0DVD67F76': 'Single-serve coffee machine',
    'B085DVNHHK': 'Water bottle',
    'B0D5N9L8XC': 'Wireless earbuds',
    'B0D98VK8PP': 'Fritadeira elétrica sem óleo',
    'B0CLDRS18S': 'Aspirador automotivo',
    'B0BPP8DRKL': 'Mouse sem fio',
    'B08XQWLDKP': 'Parafusadeira e furadeira',
}


def cover(items, br):
    picks = BR_PICKS if br else US_PICKS
    if br:
        heading = 'Quanto você quer gastar?'
        sub = 'Preços e descontos históricos. Confira o valor atual e o frete na loja.'
        fit, avoid, cta = 'Boa escolha para', 'Evite se', 'Ver preço na Amazon'
        guides = [('Air fryer de um ou dois cestos?', '/br/air-fryer-walita-62-vs-duplo-cesto/'),
                  ('Kingston NV2 ou NV3?', '/br/kingston-nv2-vs-nv3-1tb/'),
                  ('Comparar preço com frete', '/br/comparar-precos/')]
        notice = 'Como associado da Amazon, ganho com compras qualificadas. Confira o preço atual na loja.'
    else:
        heading = 'Shop Amazon by budget'
        sub = 'Prices and discounts are historical. Check today’s total on Amazon.'
        fit, avoid, cta = 'Best for', 'Skip if', 'Check price on Amazon'
        guides = [('Chopper or knife?', '/blog/vegetable-chopper-vs-knife/'),
                  ('AirPods Pro 3 vs Beats Solo 4', '/comparisons/airpods-pro-3-vs-beats-solo-4/'),
                  ('Check a coupon’s final price', '/amazon-deal-calculator/')]
        notice = 'As an Amazon Associate I earn from qualifying purchases. Check the current price on Amazon.'
    routes = [
        ('Amazon até R$ 100', '#/catalogo?store=amazon&budget=100'),
        ('Até R$ 50', '#/catalogo?budget=50'),
        ('Até R$ 100', '#/catalogo?budget=100'),
        ('Descontos de 25%+', '#/catalogo?min=25'),
        ('Cupons Amazon', '/br/cupons/'),
    ] if br else [
        ('$25 or less', '#/all?budget=25'),
        ('$10 or less', '#/all?budget=10'),
        ('$50 or less', '#/all?budget=50'),
        ('50% off or more', '#/all?min=50'),
        ('Amazon coupons', '/amazon-coupons/'),
    ]
    chip = 'display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 14px;border-radius:10px;font-size:14px;font-weight:700;text-decoration:none;'
    shortcuts = ''.join(
        f'<a data-filter-nav="1" data-np-shortcut="{e(target)}" href="{e(target)}" style="{chip}{color}">{e(label)}</a>'
        for i,(label,target) in enumerate(routes)
        for color in [('background:#075943;color:white' if not i else 'background:#e5f3ec;color:#104936')]
    )
    cards = []
    def amount(key):
        row = items[key]
        return (row.get('price') if br else (row.get('historicalPrice') or {}).get('amountCents')) or 0

    def order(key):
        price = amount(key)
        coupon = (items[key].get('historicalPrice') or {}).get('code')
        return (not price, price > (10000 if br else 3000), bool(coupon), price)

    for i, key in enumerate(sorted(picks, key=order)):
        title, yes, no = picks[key]
        if not br and (items[key].get('historicalPrice') or {}).get('code'):
            no = 'You need the past price. The code may have expired.'
        d = items[key]
        assert d['img'] and d['affiliate' if br else 'imageAuthorized'] and '/dp/'+key in d['url']
        path = ('/br/produto/' if br else '/product/') + key.lower() + '/'
        priority = 'fetchpriority="high"' if not i else 'loading="lazy"'
        cards.append(f'''<article class="np-spot-card">
<a class="pick-model" data-curated-asin="{key}" data-curated-action="details" href="{path}">
<img width="220" height="138" {priority} decoding="async" referrerpolicy="no-referrer" src="{e(d['img'])}" alt="{e(PHOTO_LABELS[key])}">
<h2>{e(title)}</h2></a>
<p><strong>{fit}:</strong> {e(yes)}</p><p><strong>{avoid}:</strong> {e(no)}</p>
<div class="pick-bottom">{historical_block(d,br)}
<a class="pick-go" data-curated-asin="{key}" data-curated-action="amazon" data-store="amazon" data-product-id="{key}" data-affiliate="true" href="{e(d['url'])}" target="_blank" rel="sponsored nofollow noopener">{cta} ↗</a></div></article>''')
    links = ''.join(f'<a data-np-shortcut="{url.strip("/")}" href="{url}">{name} →</a>' for name,url in guides)
    more = ('<a href="/br/modelos/">Ver modelos e dicas →</a>' if br else
            '<a href="/featured-picks/">Shop product picks →</a>')
    return f'''<section class="wrap np-cover" id="brand-hero">
<header><h1>{heading}</h1><p>{sub}</p></header>
<div role="navigation" aria-label="{'Filtrar por preço histórico' if br else 'Filter by historical price'}" style="display:flex;gap:7px;flex-wrap:wrap;margin:0 0 14px">{shortcuts}</div>
<div class="pick-row" role="region" tabindex="0" aria-label="{"Recomendações" if br else "Recommendations"}">{''.join(cards)}</div>
<div class="pick-foot"><small>{notice}</small>{more}</div>
<div class="pick-links">{links}</div></section>'''


def metadata(html, br):
    title, desc = (
        ('Cupons Amazon Brasil e comparativos de preços | NewestPicks',
         'Consulte cupons da Amazon Brasil e compare preços registrados na Amazon e no Mercado Livre. Filtre por orçamento e veja opções até R$ 100.')
        if br else
        ('Amazon Coupons & Product Comparisons | NewestPicks US',
         'Browse Amazon coupon codes, compare kitchen gear and headphones, and find products previously listed at $25 or less. Check current prices on Amazon.')
    )
    html = re.sub(r'<title>.*?</title>', '<title>'+e(title)+'</title>', html, count=1)
    for field, value in [('name="description"', desc), ('property="og:title"', title), ('property="og:description"', desc)]:
        html = re.sub(r'(<meta '+field+' content=")[^"]*"',lambda m:m[1]+e(value)+'"',html)
    def schema(match):
        data = json.loads(match[2])
        for obj in data.get('@graph',[data]):
            if obj.get('@type') in ('WebPage','CollectionPage'):
                obj.update(name=title,description=desc)
        return match[1]+json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')+'</script>'
    return re.sub(r'(<script type="application/ld\+json">)(.*?)</script>',schema,html,flags=re.S)
