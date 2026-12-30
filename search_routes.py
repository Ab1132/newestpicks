"""Editorial matches for catalog searches. No synthetic offers or store URLs."""
US = [
    ('comparisons/airpods-pro-3-vs-beats-solo-4', 'Beats Solo 4 vs AirPods Pro 3', 'apple headphones earbuds anc noise cancellation B0FQFB8FMG B0CZPLV566'),
    ('reviews/beats-solo-4-review', 'Beats Solo 4 review', 'beats headphones wired battery B0CZPLV566'),
    ('comparisons/owala-freesip-vs-hydrojug-traveler', 'Owala FreeSip 24 oz vs HydroJug Traveler 40 oz', 'bottle water bottles B085DTZQNZ B0CQVWW5QK'),
    ('reviews/keurig-k-express-review', 'Keurig K-Express review', 'kexpress coffee maker k cups pods B09715G57M'),
    ('coffee-cost-calculator', 'Coffee cost calculator', 'coffee pods vs drip price per cup'),
    ('blog/nespresso-vertuo-vs-original-capsule-compatibility', 'Nespresso Vertuo vs Original capsules', 'pods coffee compatibility'),
    ('amazon-deal-calculator', 'Coupon and unit price calculator', 'amazon discount shipping pack cost'),
    ('dog-food-deals', 'Dog food deals and cost per pound', 'dry kibble prices lb'),
    ('blog/cordless-drill-12v-vs-18v-buying-guide', 'Cordless drills compared · 12V vs 18V', 'drill volt volts battery'),
    ('samsung-990-evo-plus-vs-kingston-nv3-1tb', 'Samsung 990 EVO Plus vs Kingston NV3', '1 TB SSD nvme')
]
BR = [
    ('kingston-nv2-vs-nv3-1tb','Kingston NV2 ou NV3 de 1 TB?', 'ssd nvme preço'),
    ('logitech-m170-vs-mx-master-3s','Logitech M170 ou MX Master 3S?', 'mouse sem fio bluetooth'),
    ('air-fryer-walita-62-vs-duplo-cesto','Walita de 6,2 L ou duplo cesto?', 'air fryer fritadeira 7,1 L philips 110 V'),
    ('guias/air-fryer-medidas-bancada','A air fryer cabe na bancada?', 'fritadeira medidas espaco tamanho'),
    ('guias/ssd-sata-ou-nvme-notebook','SSD SATA ou NVMe para notebook?', 'ssd notebook m.2'),
    ('custo-do-cafe','Cápsulas ou café coado por xícara', 'preço custo capsula cafeteira calculadora unidade'),
    ('comparar-precos','Comparar preços com frete e cupom', 'desconto mercado livre amazon preço por unidade calculadora'),
    ('guias/carregador-usb-c-como-escolher','Como escolher um carregador USB-C', 'carregadores cabo celular potencia watts'),
    ('guias/mouse-bluetooth-ou-receptor-usb','Mouse Bluetooth ou receptor USB?', 'sem fio notebook'),
    ('guias/cafeteira-xicaras-capacidade-ml','Capacidade da cafeteira em xícaras e ml', 'cafe filtro coado tamanho')
]

def add_routes(root, br, finder):
    base='/br/' if br else '/'
    added=[]
    for slug,title,terms in BR if br else US:
        path=base+slug+'/'
        if not (root/path.strip('/')/'index.html').is_file():
            raise ValueError('Missing guide '+path)
        added.append(dict(path=path,title=title,terms=terms,ids=[]))
    return added+finder
