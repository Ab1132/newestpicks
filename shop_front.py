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
    'B0BBWH1R8H': ('Kingston NV2 · 1 TB', 'Ampliar o espaço em um PC com slot NVMe 2280.', 'Seu computador aceita apenas SSD SATA.'),
    'B0BPP8DRKL': ('Logitech M170', 'Trabalhar com um mouse compacto e sem fio.', 'Você precisa de Bluetooth. Ele usa receptor USB.'),
    'B08XQWLDKP': ('Bosch GSR 1000 Smart', 'Montar móveis e parafusar em madeira.', 'Você precisa de impacto para furar concreto.'),
}


def cover(items, br):
    picks = BR_PICKS if br else US_PICKS
    if br:
        heading = 'O que vale a pena comprar para casa?'
        sub = 'Compare modelos para a cozinha, o trabalho e o dia a dia antes de escolher.'
        fit, avoid, cta = 'Boa escolha para', 'Evite se', 'Ver na Amazon'
        guides = [('Air fryer de um ou dois cestos?', '/br/air-fryer-walita-62-vs-duplo-cesto/'),
                  ('Kingston NV2 ou NV3?', '/br/kingston-nv2-vs-nv3-1tb/'),
                  ('Comparar preço com frete', '/br/comparar-precos/')]
        notice = 'Como associado da Amazon, ganho com compras qualificadas. Confira o preço atual na loja.'
    else:
        heading = 'Kitchen and tech picks for everyday use'
        sub = 'Compare models before you buy. See who each one suits and when to skip it.'
        fit, avoid, cta = 'Best for', 'Skip if', 'View on Amazon'
        guides = [('Chopper or knife?', '/blog/vegetable-chopper-vs-knife/'),
                  ('AirPods Pro 3 vs Beats Solo 4', '/comparisons/airpods-pro-3-vs-beats-solo-4/'),
                  ('Check a coupon’s final price', '/amazon-deal-calculator/')]
        notice = 'As an Amazon Associate I earn from qualifying purchases. Check the current price on Amazon.'
    cards = []
    for i, (key, (title, yes, no)) in enumerate(picks.items()):
        d = items[key]
        assert d['img'] and d['affiliate' if br else 'imageAuthorized'] and '/dp/'+key in d['url']
        path = ('/br/produto/' if br else '/product/') + key.lower() + '/'
        priority = 'fetchpriority="high"' if not i else 'loading="lazy"'
        cards.append(f'''<article class="np-spot-card">
<a class="pick-model" data-curated-asin="{key}" data-curated-action="details" href="{path}">
<img width="220" height="138" {priority} decoding="async" referrerpolicy="no-referrer" src="{e(d['img'])}" alt="">
<h2>{e(title)}</h2></a>
<p><strong>{fit}:</strong> {e(yes)}</p><p><strong>{avoid}:</strong> {e(no)}</p>
<div class="pick-bottom">{historical_block(d,br)}
<a class="pick-go" data-curated-asin="{key}" data-curated-action="amazon" data-store="amazon" data-product-id="{key}" data-affiliate="true" href="{e(d['url'])}" target="_blank" rel="sponsored nofollow noopener">{cta} ↗</a></div></article>''')
    links = ''.join(f'<a data-np-shortcut="{url.strip("/")}" href="{url}">{name} →</a>' for name,url in guides)
    more = ('<a href="/br/modelos/">Ver modelos e dicas →</a>' if br else
            '<a href="/featured-picks/">Shop product picks →</a>')
    return f'''<section class="wrap np-cover" id="brand-hero">
<header><h1>{heading}</h1><p>{sub}</p></header>
<div class="pick-row" role="region" tabindex="0" aria-label="{"Recomendações" if br else "Recommendations"}">{''.join(cards)}</div>
<div class="pick-foot"><small>{notice}</small>{more}</div>
<div class="pick-links">{links}</div></section>'''


def metadata(html, br):
    title, desc = (
        ('Guias de compra, comparativos e cupons | NewestPicks Brasil',
         'Compare modelos de air fryer, SSD e acessórios. Confira para quem cada produto serve, veja alternativas e consulte cupons da Amazon Brasil.')
        if br else
        ('Product Comparisons, Buying Guides & Coupons | NewestPicks',
         'Compare kitchen gear, headphones and everyday essentials. See who each pick suits, when to skip it and how to check Amazon coupon savings.')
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
