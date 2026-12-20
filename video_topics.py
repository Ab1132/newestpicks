"""Curated paths from a topic in a short video to a locally available product."""
from html import escape as e
from price_history import historical_block

US=[
 ('printing','3D printing','B0C14M5HR9','ELEGOO PLA Plus · 2 kg','Printing in midair starts with a short bridge between supported edges. Check your printer’s filament diameter and compare the cost per kilogram before ordering more material.'),
 ('engine','Inside a V8','B07QCQNKG7','Playz V8 engine model','Follow the motion from one piston to the crankshaft. Choose this kit for the assembly experience and check the power requirements before wrapping it as a gift.'),
 ('pullback','Pull-back cars','B08JQ9K7HS','Carrier truck and pull-back cars','Compare how far each car rolls from the same starting mark on a hard floor. Check which cars have the pull-back mechanism and the age guidance on the box.'),
 ('light','Polarized light','B0FWJFFRJH','Vcarsian round sunglasses','Rotating a polarized lens in front of a screen can change its brightness. For everyday wear, compare the bridge width and lens height with a pair that fits.'),
 ('metal','Metal detection','B0CXPXZKB7','GoGonova PD70','Look at the coil size and shaft adjustment before comparing accessory counts. If two people share the detector, check both of their reach measurements.'),
 ('sound','Sound and fit','B0D5N9L8XC','JLab Go Air Pop+','A poor seal can change the sound of an earbud. Compare the included tip sizes and the listening time per charge, separately from the charging case.'),
 ('kitchen','Air circulation','B0CNY1YVDD','Chefman TurboFry','Leave space between pieces so the air can move. Measure the basket floor to check how many portions will fit in one layer.'),
 ('coffee','Coffee pods','B0DVD67F76','Nespresso Vertuo Pop+','Include the pods in the budget. At two drinks a day, even a difference of 20 cents per capsule adds up to $12 over 30 days.')]
BR=[
 ('printing','Impressão 3D','MLB53254557','Bambu Lab A1 Combo AMS Lite','Para imprimir uma ponte, a primeira linha de plástico precisa se apoiar nas duas extremidades. Antes de escolher a impressora, meça a bancada com espaço para as bobinas e o movimento da mesa.'),
 ('pullback','Carrinho de fricção','MLB44895109','LEGO Ninjago Pull-Back 71828','Puxe o carrinho para trás e compare a distância percorrida no piso e no tapete. Para montar o mecanismo, confira a faixa etária e o número do conjunto na embalagem.'),
 ('engine','Modelos de carro','MLB62786454','LEGO Speed Champions Bugatti 77253','Este conjunto é para montar a carroceria e observar o formato do carro. Se você procura um motor com pistões móveis, verifique essa função em outro kit antes de comprar.'),
 ('sound','Cancelamento de ruído','B0DGLXRFXB','AirPods 4 com cancelamento ativo','Há versões diferentes do AirPods 4. Confira se o anúncio menciona cancelamento ativo e se o formato sem ponteira de silicone combina com seu ouvido.'),
 ('kitchen','Circulação de ar','B0F99ZZV44','Philco Visor Glass 6,5 L · 220 V','O ar precisa passar entre os alimentos. Confira a largura do cesto e a tensão da tomada. Para comparar versões de 110 V e 220 V, abra o guia de air fryers.'),
 ('mouse','Sensor do mouse','B0FNV6GP6K','Logitech MX Master 3S','Quem alterna entre dois computadores deve conferir as conexões disponíveis em cada um e se a versão escolhida inclui o receptor.'),
 ('storage','Memória e arquivos','B0DBR3DZWG','Kingston NV3 de 1 TB · 2280','A capacidade do SSD não diz se ele cabe no aparelho. Confira o comprimento aceito pelo slot e se existe ponto de fixação para uma placa de 80 mm.')]

def publish(br,rows,models,layout,put):
    def t(pt,en):return pt if br else en
    path=t('/br/videos/','/videos/')
    title=t('Produtos por tema dos vídeos | NewestPicks','Shop by video topic | NewestPicks')
    desc=t('Da impressão 3D ao carrinho de fricção, encontre produtos relacionados aos vídeos e compare preços registrados na Amazon Brasil e no Mercado Livre.',
           'Explore products related to our science videos, from 3D printer filament to model engines. Compare past prices and check the details before buying.')
    data=BR if br else US
    notice=t('Links de afiliado. Podemos ganhar comissão em compras qualificadas na Amazon Brasil e no Mercado Livre. Confira o valor na loja.',
             'As an Amazon Associate I earn from qualifying purchases. Check the current price on Amazon.')
    labels=''.join(f'<a href="#{anchor}">{e(topic)}</a>' for anchor,topic,*_ in data)
    cards=[]
    for n,(anchor,topic,key,name,tip) in enumerate(data):
        d=rows[key]
        ml=d.get('store')=='ml'
        assert d['img'] and d['affiliate' if br else 'imageAuthorized']
        assert (d['url'].startswith('https://meli.la/') if ml else '/dp/'+key+'?tag=' in d['url'])
        store='Mercado Livre' if ml else t('Amazon Brasil','Amazon US')
        detail=('/br/produto/'+key.lower()+'/' if key in models else '/br/#/produto/'+key) if br else '/product/'+key.lower()+'/'
        action=t('Ver no Mercado Livre' if ml else 'Ver na Amazon Brasil','Check price on Amazon')
        guide=t('Ver detalhes','Product details')
        if br and anchor=='kitchen':
            detail='/br/escolhas/air-fryer-4-ou-6-litros/'
            guide='Comparar por voltagem'
        cards.append(f'''<section class="np-topic" id="{anchor}">
<a class="np-topic-image" href="{detail}"><img width="190" height="150" loading="{'eager' if n<2 else 'lazy'}" src="{e(d['img'])}" referrerpolicy="no-referrer" alt="{e(name)}"></a>
<div class="np-topic-caption"><small>{e(topic)} · {store}</small><h2>{e(name)}</h2>{historical_block(d,br)}</div>
<p>{e(tip)}</p><div class="np-topic-actions"><a class="np-topic-buy" rel="sponsored nofollow noopener" target="_blank" data-affiliate="true" data-store="{'ml' if ml else 'amazon'}" data-product-id="{key}" href="{e(d['url'])}">{action} ↗</a>
<a href="{detail}">{guide} →</a></div></section>''')
    cross=t('/videos/?market=us','/br/videos/')
    content=f'''<div class="np-topic-title"><h1>{t('O que você viu no vídeo?','What did you see in the video?')}</h1>
<a href="{cross}" hreflang="{t('en-US','pt-BR')}">{t('US products','Comprar no Brasil')} →</a></div>
<p>{t('Escolha o assunto para ver produtos relacionados. Os modelos podem variar em relação à animação.','Choose a topic to find related products. Models may differ from the animation.')}</p>
<div class="np-jump">{labels}</div><p class="note">{notice}</p><div class="np-topic-grid">{''.join(cards)}</div>'''
    put(path,layout(path,title,desc,content,rows[data[0][2]]['img']))
