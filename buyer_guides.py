"""Useful, independent buyer guides and contextual links for the US and BR editions."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit,urljoin
import json, re
from xml.etree import ElementTree as ET
from build_seo import GTM_HEAD,GTM_BODY
from price_history import historical_block

BASE='https://www.newestpicks.com'
DATE='2026-12-26'
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'
RECORDS=json.loads("[\n  {\n    \"path\": \"blog/nespresso-vertuo-vs-original-capsule-compatibility\",\n    \"title\": \"Nespresso Vertuo vs Original: Which Capsules Fit?\",\n    \"desc\": \"Check capsule systems, drink sizes and recurring costs before buying a Nespresso machine. Avoid paying for capsules that cannot fit.\",\n    \"intro\": \"Start with the capsule system printed on the machine and box. Vertuo and Original use different capsules, so a discounted sleeve is only a saving if it fits the brewer you own. A machine upgrade can also turn your existing stock into a sunk cost.\",\n    \"sections\": [\n      [\n        \"Identify your capsule system\",\n        \"Look for the exact model name and the system in the seller's specification or manual. Do not rely on the word Nespresso alone. Vertuo machines read their compatible capsules and offer drink formats that depend on the capsule. Original machines use the Original system. If you mostly want espresso-sized drinks, compare those recipes rather than treating every advertised cup size as interchangeable.\"\n      ],\n      [\n        \"Calculate the cost of switching\",\n        \"Suppose you have 30 compatible capsules left, worth $0.60 each. A switch leaves $18 of stock unless you can use it in another machine. If the new system saves $0.15 per drink and costs $45 more upfront, the combined $63 takes 420 drinks to recover. Count your actual drinks per week and use prices from both capsule packages, including delivery.\"\n      ],\n      [\n        \"Check the space around the brewer\",\n        \"Measure clearance above the machine with its lid open, and leave space to remove the tank and used-capsule bin. Bring your tallest mug to the comparison by measuring it from base to rim. A machine that fits under a cabinet when closed may need to move forward every time you brew.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Your routine\",\n        \"Compare first\"\n      ],\n      [\n        \"Small espresso drinks\",\n        \"Capsule cost per espresso and milk preparation\"\n      ],\n      [\n        \"Large morning mugs\",\n        \"Supported cup size and mug clearance\"\n      ],\n      [\n        \"Existing capsule stock\",\n        \"System compatibility and switching cost\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/product/b0dvd67f76/\",\n        \"Nespresso Vertuo Pop+ model\"\n      ],\n      [\n        \"/choose/espresso-grinder-or-capsules/\",\n        \"Compare capsules with espresso machines\"\n      ],\n      [\n        \"/tools/coffee-break-even/\",\n        \"Calculate the break-even period\"\n      ],\n      [\n        \"/blog/single-serve-coffee-maker-cost-guide/\",\n        \"Set your first-year coffee budget\"\n      ]\n    ],\n    \"parents\": [\n      \"/shopping/coffee-makers/\",\n      \"/blog/single-serve-coffee-maker-cost-guide/\",\n      \"/choose/espresso-grinder-or-capsules/\",\n      \"/coffee-cost-calculator/\"\n    ],\n    \"products\": [\n      \"B0DVD67F76\"\n    ]\n  },\n  {\n    \"path\": \"blog/headphones-for-glasses-and-long-calls\",\n    \"title\": \"Headphones for Glasses: Earbuds or a Headband?\",\n    \"desc\": \"Compare earbuds, on-ear and over-ear headphones if you wear glasses and take long calls. Check fit, microphone and return conditions.\",\n    \"intro\": \"Glasses can sit under headphone pads and change pressure around your temples. The best design depends on your frames, how long you wear the headphones and where you take calls. Earbuds remove pressure from the glasses arms, but their fit and isolation depend on your ears.\",\n    \"sections\": [\n      [\n        \"A fit check before spending\",\n        \"Put on your normal frames. If their arms are thick, check whether the pads can rest evenly against your head. On-ear models sit on the outer ear; over-ear cups surround it. Neither guarantees comfort. For earbuds, check whether the package includes multiple tip sizes. Do not assume a reviewer's fit will match yours.\"\n      ],\n      [\n        \"Separate music quality from call quality\",\n        \"Your microphone has to capture your voice through the background noise of your actual room. If the day includes laptop meetings and a phone, check how the device switches between them. A wired connection may be useful when a meeting runs past the battery charge, but only if the product supports audio through that connection.\"\n      ],\n      [\n        \"Make a repeatable return decision\",\n        \"With permission to try a product under the seller's return policy, use a typical meeting-length session and note pressure, heat and whether you need to keep adjusting the frames. Then repeat while walking. Keep a short list of non-negotiables: call compatibility, comfort and the ability to recharge around your schedule.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Use\",\n        \"First design to consider\"\n      ],\n      [\n        \"Frames press behind the ears\",\n        \"Earbuds with a suitable tip\"\n      ],\n      [\n        \"Want ears uncovered between calls\",\n        \"On-ear headband or removable earbuds\"\n      ],\n      [\n        \"Prefer a cup around the ear\",\n        \"Over-ear model with enough cup depth\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/comparisons/airpods-pro-3-vs-beats-solo-4/\",\n        \"AirPods Pro 3 vs Beats Solo 4\"\n      ],\n      [\n        \"/reviews/beats-solo-4-review/\",\n        \"Beats Solo 4 review\"\n      ],\n      [\n        \"/product/b0d5n9l8xc/\",\n        \"JLab Go Air Pop+ model\"\n      ],\n      [\n        \"/shopping/headphones-earbuds/\",\n        \"Compare headphones and earbuds\"\n      ]\n    ],\n    \"parents\": [\n      \"/shopping/headphones-earbuds/\",\n      \"/blog/headphones-for-commuting-and-travel/\",\n      \"/comparisons/airpods-pro-3-vs-beats-solo-4/\",\n      \"/reviews/beats-solo-4-review/\"\n    ],\n    \"products\": [\n      \"B0D5N9L8XC\"\n    ]\n  },\n  {\n    \"path\": \"blog/water-bottle-ice-capacity\",\n    \"title\": \"Water Bottle With Ice: How Much Water Actually Fits?\",\n    \"desc\": \"Estimate real drink capacity after adding ice. Compare refill frequency and full carrying weight instead of relying only on the stated ounces.\",\n    \"intro\": \"The capacity printed on a bottle describes its nominal internal volume. Ice takes up room, and the useful amount of liquid changes with the number and size of cubes. If you carry a bottle for a long shift, use your measured fill volume instead of guessing from the nominal size.\",\n    \"sections\": [\n      [\n        \"Measure a realistic fill\",\n        \"Add the amount of ice you normally use. Pour water from a marked measuring cup until the lid can close comfortably; record the water you added. Repeat with a different amount of ice. The two values are useful for comparing a bottle at a desk with a bottle for an outing. As ice melts it adds water, so a liquid-only estimate is conservative when you drink the melted ice.\"\n      ],\n      [\n        \"Compare trips to the fountain\",\n        \"Imagine that a 32 oz bottle holds 26 oz of water with ice, and a 40 oz model holds 34 oz. For a planned 72 oz of water, the smaller bottle starts full and needs two refills; the larger also needs two. For 64 oz, the larger needs only one refill. That is a concrete reason to consider the larger bottle for one routine and not the other.\"\n      ],\n      [\n        \"Measure loaded weight and fit\",\n        \"Weigh a filled bottle on a kitchen scale if you have one. Water adds roughly one pound for every 16 US fluid ounces. Compare full weight, not only empty bottle weight. Check the narrowest bag pocket and the holder in your car, leaving space for the lid and handle.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Plan\",\n        \"If measured usable capacity is 26 / 34 oz\"\n      ],\n      [\n        \"48 oz total\",\n        \"1 / 1 refill\"\n      ],\n      [\n        \"64 oz total\",\n        \"2 / 1 refills\"\n      ],\n      [\n        \"72 oz total\",\n        \"2 / 2 refills\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/comparisons/owala-freesip-vs-hydrojug-traveler/\",\n        \"Owala FreeSip vs HydroJug Traveler\"\n      ],\n      [\n        \"/tools/bottle-refill-planner/\",\n        \"Compare your refill counts\"\n      ],\n      [\n        \"/choose/owala-32-vs-hydrojug-40/\",\n        \"Compare 32 oz and 40 oz models\"\n      ],\n      [\n        \"/shopping/water-bottles/\",\n        \"Browse water bottles\"\n      ]\n    ],\n    \"parents\": [\n      \"/shopping/water-bottles/\",\n      \"/tools/bottle-refill-planner/\",\n      \"/comparisons/owala-freesip-vs-hydrojug-traveler/\",\n      \"/blog/water-bottle-size-for-work-and-gym/\"\n    ],\n    \"products\": [\n      \"B085DVNHHK\",\n      \"B0CQVWW5QK\"\n    ]\n  },\n  {\n    \"path\": \"blog/amazon-coupon-vs-larger-pack\",\n    \"title\": \"Amazon Coupon vs Larger Pack: Which Costs Less?\",\n    \"desc\": \"Compare coupon savings with a larger pack using cost per usable item. Include delivery, eligibility, maximum discounts and waste.\",\n    \"intro\": \"A coupon with a lower displayed price can still cost more per use than a full-price multipack. Compare the checkout total for equivalent units and allow for how many you will actually use. Keep subscription and one-time orders separate.\",\n    \"sections\": [\n      [\n        \"Normalize the quantities\",\n        \"For a $16 pack of eight and a $28 pack of twenty, the unit prices before discounts are $2 and $1.40. With a 25% coupon off the smaller pack, it costs $12 or $1.50 per item. The larger pack wins by ten cents per item before any shipping or eligibility differences.\"\n      ],\n      [\n        \"Add the terms that change your total\",\n        \"Check whether the discount applies to one pack or every pack, whether another purchase is required and whether the advertised code has a cap. For example, if the small pack adds $4 shipping, its actual unit cost is $2. If half the larger pack will expire or remain unused, its effective cost per used item becomes $2.80. Compare the checkout totals for the same delivery address.\"\n      ],\n      [\n        \"Make a rule for a second purchase\",\n        \"If this is a refill you purchase monthly, estimate your consumption before choosing a large pack. Reorder later only when the price and conditions still make sense. For a one-time purchase, avoid paying extra to hit a coupon minimum unless the additional goods replace something you already need.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Offer (example)\",\n        \"Cost per usable item\"\n      ],\n      [\n        \"8 for $16, 25% off\",\n        \"$1.50\"\n      ],\n      [\n        \"20 for $28\",\n        \"$1.40\"\n      ],\n      [\n        \"20 for $28, only 10 used\",\n        \"$2.80\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/amazon-deal-calculator/\",\n        \"Calculate coupon and unit price\"\n      ],\n      [\n        \"/blog/how-to-use-amazon-coupons/\",\n        \"Amazon coupon conditions\"\n      ],\n      [\n        \"/amazon-coupons/\",\n        \"Browse recorded Amazon coupons\"\n      ],\n      [\n        \"/blog/how-to-compare-amazon-deals/\",\n        \"Compare deal totals\"\n      ]\n    ],\n    \"parents\": [\n      \"/amazon-coupons/\",\n      \"/amazon-deal-calculator/\",\n      \"/blog/how-to-use-amazon-coupons/\",\n      \"/deals/\"\n    ],\n    \"products\": []\n  },\n  {\n    \"path\": \"br/guias/ssd-sata-ou-nvme-notebook\",\n    \"title\": \"SSD SATA ou NVMe para notebook: qual é compatível?\",\n    \"desc\": \"Confira o encaixe, protocolo e espaço do SSD antes de comprar. Entenda SATA, NVMe e os tamanhos M.2 2230 e 2280.\",\n    \"intro\": \"Antes de comprar um SSD para notebook, descubra o tipo de armazenamento aceito pelo modelo exato do aparelho. M.2 é um formato físico, enquanto SATA e NVMe descrevem interfaces ou protocolos distintos. Um módulo que parece caber pode não ser reconhecido.\",\n    \"sections\": [\n      [\n        \"Identifique a conexão sem adivinhar\",\n        \"Procure o manual de serviço ou a ficha técnica do modelo completo do notebook. Veja se há entrada para SSD SATA de 2,5 polegadas, M.2 SATA ou M.2 PCIe NVMe. Se o fabricante não confirma suporte ao protocolo desejado, não compre apenas pela aparência do conector. Alguns aparelhos aceitam mais de um tipo, outros não.\"\n      ],\n      [\n        \"Compare comprimento e espaço útil\",\n        \"Os números 2230 e 2280 se referem a módulos de 22 mm de largura e 30 ou 80 mm de comprimento. Confira onde existe o parafuso de fixação. Verifique ainda se o manual permite módulos de dupla face ou com dissipador. Uma versão com dissipador alto pode não caber sob a tampa do notebook.\"\n      ],\n      [\n        \"Decida a capacidade pelo uso real\",\n        \"Se o armazenamento atual contém 380 GB, você precisa de mais do que 380 GB para migrar e continuar instalando programas. Reserve espaço para os próximos arquivos e atualizações. Compare SSDs de mesma capacidade, confirme a garantia e faça backup antes de qualquer migração. Não escolha apenas pela velocidade máxima do anúncio; ela depende do sistema e da carga de trabalho.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Informação no manual\",\n        \"O que procurar\"\n      ],\n      [\n        \"SATA de 2,5 polegadas\",\n        \"SSD SATA e suporte físico\"\n      ],\n      [\n        \"M.2 SATA\",\n        \"Módulo M.2 com protocolo compatível\"\n      ],\n      [\n        \"M.2 PCIe NVMe\",\n        \"NVMe no comprimento indicado\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/br/escolhas/ssd-2230-ou-2280/\",\n        \"SSD 2230 ou 2280\"\n      ],\n      [\n        \"/br/kingston-nv2-vs-nv3-1tb/\",\n        \"Kingston NV2 vs NV3 de 1 TB\"\n      ],\n      [\n        \"/br/tools/ssd-espaco-para-jogos/\",\n        \"Calcule o espaço para jogos\"\n      ],\n      [\n        \"/br/ofertas/informatica/\",\n        \"Ver opções de informática\"\n      ]\n    ],\n    \"parents\": [\n      \"/br/ofertas/informatica/\",\n      \"/br/escolhas/ssd-2230-ou-2280/\",\n      \"/br/kingston-nv2-vs-nv3-1tb/\",\n      \"/br/tools/ssd-espaco-para-jogos/\"\n    ],\n    \"products\": [\n      \"B0DBR3DZWG\",\n      \"B0FD2LGBZF\"\n    ]\n  },\n  {\n    \"path\": \"br/guias/air-fryer-medidas-bancada\",\n    \"title\": \"Medidas da air fryer: como saber se cabe na bancada?\",\n    \"desc\": \"Meça largura, profundidade com a gaveta aberta e espaço de ventilação. Compare air fryers de diferentes formatos antes de comprar.\",\n    \"intro\": \"A capacidade em litros não informa quanto espaço a air fryer ocupa na cozinha. Duas fritadeiras de capacidade parecida podem ter larguras e profundidades diferentes. Compare as dimensões externas do modelo exato e o espaço exigido no manual.\",\n    \"sections\": [\n      [\n        \"Faça três medidas da bancada\",\n        \"Meça largura e profundidade livres, além da altura até o armário que fica acima. Reserve espaço para puxar a gaveta sem bater no puxador, na parede ou em outro eletrodoméstico. Marque as dimensões fornecidas pelo vendedor em uma folha de jornal no local onde pretende deixar o aparelho.\"\n      ],\n      [\n        \"Considere o uso durante o preparo\",\n        \"Se o cesto precisa sair pela frente, a área livre na hora de cozinhar pode ser maior que a área ocupada com a gaveta fechada. Se o modelo abre por cima, meça a altura com a tampa aberta. O espaço de ventilação deve respeitar o manual e o aparelho deve ser colocado em superfície apropriada. Não use uma folga genérica como substituta da orientação do fabricante.\"\n      ],\n      [\n        \"Escolha o formato pela receita\",\n        \"Para batatas ou carnes em uma camada, a área útil do fundo pode importar mais do que a capacidade em litros. Dois cestos permitem separar preparos quando o modelo tem controles adequados, mas podem ocupar mais largura. Defina as porções que pretende preparar e compare as medidas internas e externas. Confira ainda a tensão e a tomada indicada na etiqueta do produto.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Medida\",\n        \"Por que importa\"\n      ],\n      [\n        \"Largura total\",\n        \"Canto e espaço entre aparelhos\"\n      ],\n      [\n        \"Profundidade com gaveta aberta\",\n        \"Retirada do cesto\"\n      ],\n      [\n        \"Altura e ventilação\",\n        \"Armário superior e manual\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/br/guias/como-escolher-air-fryer/\",\n        \"Como escolher uma air fryer\"\n      ],\n      [\n        \"/br/air-fryer-walita-62-vs-duplo-cesto/\",\n        \"Walita 6,2 L vs duplo cesto\"\n      ],\n      [\n        \"/br/tools/air-fryer-tempo-porcoes/\",\n        \"Calcule porções e tempo\"\n      ],\n      [\n        \"/br/ofertas/casa-e-cozinha/\",\n        \"Ver produtos de casa e cozinha\"\n      ]\n    ],\n    \"parents\": [\n      \"/br/guias/como-escolher-air-fryer/\",\n      \"/br/air-fryer-walita-62-vs-duplo-cesto/\",\n      \"/br/escolhas/air-fryer-4-ou-6-litros/\",\n      \"/br/ofertas/casa-e-cozinha/\"\n    ],\n    \"products\": [\n      \"B0D98VK8PP\",\n      \"B0DY2MB9WT\"\n    ]\n  },\n  {\n    \"path\": \"br/guias/cafeteira-xicaras-capacidade-ml\",\n    \"title\": \"Cafeteira de 15 ou 30 xícaras: quantos ml rendem?\",\n    \"desc\": \"Compare cafeteiras pelo volume útil em ml, tamanho da caneca e número de pessoas. Evite confundir xícaras pequenas com canecas.\",\n    \"intro\": \"A xícara usada na capacidade anunciada de uma cafeteira pode ser menor que a sua caneca. Antes de comparar números como 15 ou 30 xícaras, confira o volume útil da jarra em ml na ficha técnica do modelo.\",\n    \"sections\": [\n      [\n        \"Transforme a capacidade em bebidas reais\",\n        \"Imagine uma cafeteira anunciada para 15 xícaras de 50 ml: ela renderia 750 ml. Para uma caneca de 200 ml, isso significa três canecas completas e 150 ml restantes. Uma capacidade de 30 xícaras de 50 ml corresponderia a 1.500 ml, ou sete canecas completas e mais 100 ml. Esses são exemplos de conversão, e o volume de cada fabricante precisa ser confirmado.\"\n      ],\n      [\n        \"Calcule quantas passadas serão necessárias\",\n        \"Se quatro pessoas tomam uma caneca de 180 ml e duas repetem, são seis bebidas, totalizando 1.080 ml. Uma jarra de 750 ml exige duas passadas; uma de 1.500 ml comporta esse volume. Em um escritório onde as pessoas chegam em horários diferentes, uma jarra menor pode evitar desperdício.\"\n      ],\n      [\n        \"Cheque limpeza e reposição\",\n        \"Veja se o filtro é permanente ou de papel, qual tamanho utiliza e se existe jarra de reposição para o modelo. Compare o custo dos filtros ao longo do mês. Confira a tensão e o espaço para abrir o reservatório. Para servir café imediatamente, compare o volume preparado de uma vez; se for preparar pequenas porções, confira o volume mínimo recomendado.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Volume útil (exemplo)\",\n        \"Canecas de 200 ml completas\"\n      ],\n      [\n        \"750 ml\",\n        \"3\"\n      ],\n      [\n        \"1.000 ml\",\n        \"5\"\n      ],\n      [\n        \"1.500 ml\",\n        \"7\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/br/tools/cafe-para-visitas/\",\n        \"Calcular jarras para visitas\"\n      ],\n      [\n        \"/br/custo-do-cafe/\",\n        \"Calcular custo mensal do café\"\n      ],\n      [\n        \"/br/escolhas/cafeteira-para-escritorio/\",\n        \"Comparar cafeteiras para escritório\"\n      ],\n      [\n        \"/br/escolhas/aeropress-ou-cafeteira-eletrica/\",\n        \"Preparo individual ou cafeteira elétrica\"\n      ]\n    ],\n    \"parents\": [\n      \"/br/custo-do-cafe/\",\n      \"/br/escolhas/cafeteira-para-escritorio/\",\n      \"/br/tools/cafe-para-visitas/\",\n      \"/br/ofertas/casa-e-cozinha/\"\n    ],\n    \"products\": [\n      \"MLB18927373\",\n      \"MLB18723192\"\n    ]\n  },\n  {\n    \"path\": \"br/guias/mouse-bluetooth-ou-receptor-usb\",\n    \"title\": \"Mouse Bluetooth ou receptor USB: qual comprar?\",\n    \"desc\": \"Compare mouse sem fio por conexão, portas disponíveis, troca entre aparelhos, pilha e ergonomia antes de escolher.\",\n    \"intro\": \"Um mouse anunciado como sem fio pode usar Bluetooth, um receptor USB próprio ou oferecer os dois modos. A escolha depende das conexões disponíveis no computador e de como você alterna entre os aparelhos.\",\n    \"sections\": [\n      [\n        \"Conte as portas livres\",\n        \"Confira se o receptor é USB-A ou USB-C e se você precisará de um adaptador. Para um notebook com poucas portas, Bluetooth pode deixar uma conexão livre, desde que o computador tenha suporte. Para um desktop sem Bluetooth, um modelo com receptor compatível pode simplificar a instalação. Confirme o conteúdo da caixa para não comprar um receptor separado sem necessidade.\"\n      ],\n      [\n        \"Planeje a troca de dispositivo\",\n        \"Se você usa um notebook pessoal e outro para trabalhar, verifique se o mouse mantém emparelhamento com mais de um aparelho e como funciona o botão de troca. Um modelo que usa apenas receptor normalmente precisa que o acessório acompanhe o computador. Para uso em equipamento corporativo, confirme se emparelhamento e instalação do software são permitidos.\"\n      ],\n      [\n        \"Compare conforto e manutenção\",\n        \"Meça o tamanho da sua mão e observe como segura o mouse: palma, claw ou ponta dos dedos. Um mouse compacto facilita transporte, mas a pegada durante horas pode pesar mais na decisão. Compare o tipo de alimentação e se o dispositivo pode ser utilizado durante a recarga. Se a bateria usa pilhas, inclua reposições no custo ao longo do tempo.\"\n      ]\n    ],\n    \"table\": [\n      [\n        \"Cenário\",\n        \"Conexão a verificar\"\n      ],\n      [\n        \"Notebook com poucas portas USB\",\n        \"Bluetooth compatível\"\n      ],\n      [\n        \"Desktop sem Bluetooth\",\n        \"Receptor USB incluso\"\n      ],\n      [\n        \"Dois computadores na mesa\",\n        \"Troca de dispositivo anunciada\"\n      ]\n    ],\n    \"links\": [\n      [\n        \"/br/logitech-m170-vs-mx-master-3s/\",\n        \"Logitech M170 vs MX Master 3S\"\n      ],\n      [\n        \"/br/escolhas/mouse-m170-ou-mx-master/\",\n        \"Comparar os dois formatos\"\n      ],\n      [\n        \"/br/ofertas/informatica/\",\n        \"Ver opções de informática\"\n      ],\n      [\n        \"/br/escolhas/suporte-notebook-mesa-pequena/\",\n        \"Organizar a mesa do notebook\"\n      ]\n    ],\n    \"parents\": [\n      \"/br/ofertas/informatica/\",\n      \"/br/logitech-m170-vs-mx-master-3s/\",\n      \"/br/escolhas/mouse-m170-ou-mx-master/\",\n      \"/br/escolhas/suporte-notebook-mesa-pequena/\"\n    ],\n    \"products\": [\n      \"B0BPP8DRKL\",\n      \"B0FNV6GP6K\"\n    ]\n  }\n]")


SOURCE_NOTES=json.loads("{\"blog/nespresso-vertuo-vs-original-capsule-compatibility\":[[\"Nespresso service FAQ — Original and Vertuo\",\"https://www.nespresso.com/ch/en/service-faq\",\"Nespresso confirms the two systems use different capsule shapes and extraction methods. Check the exact drink formats available in your market.\"]],\"blog/headphones-for-glasses-and-long-calls\":[[\"Apple Support — choosing AirPods Pro tips\",\"https://support.apple.com/en-gb/119849\",\"Apple provides a fit check for the AirPods Pro family; the supported procedure varies by generation.\"]],\"blog/water-bottle-ice-capacity\":[[\"Owala — FreeSip dimensions and capacity\",\"https://owalalife.com/products/freesip?Color=Open+Air&Material=Stainless+Steel&Size=32oz&selectionType=local\",\"The manufacturer's dimensions for the 32 oz stainless model list a diameter of 3.43 inches. Compare the holder opening against the exact size and version before buying.\"]],\"blog/amazon-coupon-vs-larger-pack\":[[\"Amazon — coupon terms and conditions\",\"https://digprjsurvey.amazon.com/csad/help/node/G202029180\",\"Amazon describes coupon eligibility and expiration rules; check the specific qualifying item and final discount before ordering.\"]],\"br/guias/ssd-sata-ou-nvme-notebook\":[[\"Kingston — SSD M.2 SATA e NVMe\",\"https://www.kingston.com/br/blog/PC-performance/two-types-m2-vs-ssd\",\"A Kingston distingue os SSDs M.2 pela interface. O manual da placa-mãe ou notebook é a confirmação necessária para o encaixe e o protocolo.\"]],\"br/guias/air-fryer-medidas-bancada\":[[\"Philips — capacidade de alimentos por Airfryer\",\"https://www.philips.com.br/c-f/XC000003730/que-quantidade-de-alimentos-a-philips-airfryer-suporta\",\"A Philips orienta consultar o manual do modelo e considera tipo de alimento e dimensão do cesto para definir a quantidade útil.\"]],\"br/guias/cafeteira-xicaras-capacidade-ml\":[[\"Philips — ficha técnica da cafeteira RI7458/00\",\"https://www.philips.com.br/c-p/RI7458_00/walita-daily-collection-cafeteira\",\"A ficha de um modelo descontinuado indica 1,3 L para até 40 xícaras. Isso equivale a aproximadamente 32,5 ml por xícara anunciada e ilustra por que o volume é importante.\"]],\"br/guias/mouse-bluetooth-ou-receptor-usb\":[[\"Logitech — configuração de mouse sem fio\",\"https://www.logitech.com/pt-br/setup/ergosetup/mouse-setup.html\",\"A fabricante distingue o emparelhamento Bluetooth da conexão por receptor USB. Verifique os modos disponíveis no modelo escolhido.\"]]}")
def source_panel(key, br):
    records=SOURCE_NOTES.get(key,[])
    if not records:return ''
    title='Fontes para conferir especificações' if br else 'Sources to verify specifications'
    return '<section class="ed-source" style="margin:22px 0"><h2>'+title+'</h2>'+''.join('<p><a href="'+escape(url)+'" target="_blank" rel="noopener noreferrer">'+escape(label)+'</a> — '+escape(note)+'</p>' for label,url,note in records)+'</section>'

CSS="""*{box-sizing:border-box}body{margin:0;font:16px/1.65 system-ui,-apple-system,sans-serif;color:#23332d;background:#f4f7f3}a{color:#075943;text-underline-offset:3px}header,footer{background:white;border-bottom:1px solid #dce6df}header nav,footer div{max-width:1080px;margin:auto;padding:14px 20px;display:flex;flex-wrap:wrap;align-items:center;gap:18px}header .brand{font-weight:850;font-size:21px;text-decoration:none;color:#104d47}main{max-width:880px;margin:28px auto;padding:32px 38px;background:white;border:1px solid #dee8e1;border-radius:18px}h1{font-size:clamp(28px,4vw,43px);line-height:1.16;letter-spacing:-.03em;margin:12px 0}h2{line-height:1.25;font-size:23px;margin:30px 0 12px}.lead{font-size:18px;color:#354b41}.note{color:#53665a;font-size:13px}.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;border:1px solid #d8e4db;padding:12px}th{background:#e7f3ea;color:#164f3e}tbody tr:nth-child(even){background:#f8faf8}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}.product{border:1px solid #dde6de;border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:10px}.product img{float:left;width:100%;height:156px;object-fit:contain}.product h3{font-size:17px;line-height:1.3;margin:0}.buy{margin-top:auto;text-align:center;background:#ffd65d;color:#20382d;border-radius:8px;padding:10px;font-weight:750;text-decoration:none}.related{padding:18px;border:1px solid #dce9de;border-radius:10px;background:#f4f9f5}.related li{margin:6px 0}footer{border-top:1px solid #dce6df;border-bottom:0}footer div{font-size:13px}@media(max-width:650px){main{margin:12px 9px;padding:24px 16px}header nav{gap:12px}.cards{grid-template-columns:1fr}}"""
class Links(HTMLParser):
    def __init__(self,url):
        super().__init__(); self.url=url; self.links=set()
    def handle_starttag(self,tag,attrs):
        if tag!='a': return
        href=dict(attrs).get('href','')
        if href and not href.startswith(('#','javascript:')):
            u=urlsplit(urljoin(self.url,href))
            if u.netloc==urlsplit(BASE).netloc:
                self.links.add(u.path)

def render(dest):
    # Use the existing product records, preserving images, prices and affiliate links.
    dest=Path(dest)
    catalogs={}
    for br in (False,True):
        raw=json.loads((dest/('br/catalogo.json' if br else 'catalogo.json')).read_text(encoding='utf8'))
        catalogs[br]={x['id' if br else 'asin']:x for x in (raw if br else raw['items'])}
    from picks import US,BR
    sitemap=dest/'sitemap.xml'
    tree=ET.parse(sitemap); ET.register_namespace('',NS[1:-1])
    known={urlsplit(el.text).path for el in tree.findall('./'+NS+'url/'+NS+'loc')}
    (dest/'buyer-guides.css').write_text(CSS,encoding='utf8')
    pending={}
    for row in RECORDS:
        path='/'+row['path']+'/'
        assert path not in known and len(row['title'])<=60 and len(row['desc'])<=160
        br=path.startswith('/br/')
        lang='pt-BR' if br else 'en-US'
        home='/br/' if br else '/'
        index='/br/guias/' if br else '/blog/'
        coupons='/br/cupons/' if br else '/amazon-coupons/'
        affiliate='Como associado da Amazon, ganho com compras qualificadas. Também posso ganhar comissão por compras no Mercado Livre.' if br else 'As an Amazon Associate I earn from qualifying purchases.'
        method='Guia editorial de compra, com critérios e exemplos calculados. Não realizamos testes físicos dos produtos nesta página. Confirme especificações, preço e estoque na loja.' if br else 'Editorial buying guide with decision criteria and worked examples. We have not physically tested the products on this page. Confirm specifications, price and availability with the retailer.'
        e=escape
        cards=[]
        for key in row['products']:
            d=catalogs[br].get(key)
            if not d or not d.get('img') or not d.get('url'): continue
            label=(BR if br else US)[key]
            ml=br and d.get('store')=='ml'
            shop='Mercado Livre' if ml else 'Amazon'
            cta=('Ver preço no ' if ml else 'Ver preço na ') + shop if br else 'Check price on Amazon'
            cards.append(f'<article class="product"><img src="{e(d["img"])}" alt="{e(label)}" width="220" height="156" loading="lazy" decoding="async" referrerpolicy="no-referrer"><h3>{e(label)}</h3>{historical_block(d,br)}<a class="buy" href="{e(d["url"])}" data-affiliate="true" data-store="{"ml" if ml else "amazon"}" data-product-id="{key}" target="_blank" rel="sponsored nofollow noopener">{cta} ↗</a></article>')
        product_section=('<h2>'+('Modelos para comparar' if br else 'Models to compare')+'</h2><p class="note">'+e(affiliate)+'</p><div class="cards">'+''.join(cards)+'</div>') if cards else ''
        content=''.join('<section><h2>'+e(h)+'</h2><p>'+e(p)+'</p></section>' for h,p in row['sections'])
        cells=lambda r,tag: '<tr>'+''.join(f'<{tag}>'+e(value)+f'</{tag}>' for value in r)+'</tr>'
        table='<div class="table-wrap"><table><thead>'+cells(row['table'][0],'th')+'</thead><tbody>'+''.join(cells(r,'td') for r in row['table'][1:])+'</tbody></table></div>'
        assert all(url in known for url,label in row['links']), (path,row['links'])
        links=''.join(f'<li><a href="{url}">{e(label)}</a></li>' for url,label in row['links'])
        data={'@context':'https://schema.org','@graph':[
          {'@type':'Article','headline':row['title'],'description':row['desc'],'url':BASE+path,'mainEntityOfPage':BASE+path,'inLanguage':lang,'datePublished':DATE,'dateModified':DATE,'author':{'@type':'Organization','name':'NewestPicks','url':BASE+'/about/'},'publisher':{'@type':'Organization','name':'NewestPicks','logo':{'@type':'ImageObject','url':BASE+'/brand-logo.png'}}},
          {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i+1,'name':name,'item':BASE+route} for i,(name,route) in enumerate([('NewestPicks',home),('Guias' if br else 'Buying guides',index),(row['title'],path)])]}]}
        navtitle='Guias de compra' if br else 'Buying guides'
        html=f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(row['title'])}</title><meta name="description" content="{e(row['desc'])}"><meta name="robots" content="index,follow"><link rel="canonical" href="{BASE+path}"><link rel="icon" type="image/png" sizes="96x96" href="/favicon.png"><link rel="stylesheet" href="/buyer-guides.css"><link rel="stylesheet" href="/price-history.css"><meta property="og:title" content="{e(row['title'])}"><meta property="og:description" content="{e(row['desc'])}"><meta property="og:url" content="{BASE+path}"><meta property="og:type" content="article"><meta property="og:image" content="{BASE}/brand-logo.png"><meta name="twitter:card" content="summary_large_image">{GTM_HEAD}<script src="/affiliate-analytics.js" defer></script><script type="application/ld+json">{json.dumps(data,ensure_ascii=False).replace('<',chr(92)+'u003c')}</script></head>
<body>{GTM_BODY}<header><nav><a class="brand" href="{home}">NewestPicks</a><a href="{index}">{navtitle}</a><a href="{coupons}">{'Cupons' if br else 'Coupons'}</a></nav></header><main><p class="note"><a href="{index}">{navtitle}</a> · <time datetime="{DATE}">{'26 de dezembro de 2026' if br else 'December 26, 2026'}</time></p><h1>{e(row['title'])}</h1><p class="lead">{e(row['intro'])}</p><section><h2>{'Comparação rápida' if br else 'Quick comparison'}</h2>{table}</section>{content}{source_panel(row['path'],br)}{product_section}<section class="related"><h2>{'Continue a pesquisa' if br else 'Continue your research'}</h2><ul>{links}</ul></section><p class="note">{e(method)}</p></main><footer><div><a href="{home}">NewestPicks</a><a href="/about/">{'Sobre' if br else 'About'}</a><a href="/affiliate-disclosure/">{'Afiliados' if br else 'Affiliate disclosure'}</a><a href="/privacy/">{'Privacidade' if br else 'Privacy'}</a></div></footer></body></html>"""
        # The shared stylesheet path is generated by existing builds when available.
        if not (dest/'price-history.css').exists(): html=html.replace('<link rel="stylesheet" href="/price-history.css">','')
        target=dest/path.strip('/')/'index.html'; target.parent.mkdir(parents=True,exist_ok=True); target.write_text(html,encoding='utf8')
        item=ET.SubElement(tree.getroot(),NS+'url'); ET.SubElement(item,NS+'loc').text=BASE+path; ET.SubElement(item,NS+'lastmod').text=DATE
        for parent in [index,*row['parents']]:
            assert parent in known, parent
            pending.setdefault(parent,[]).append((path,row['title'],row['desc']))
    tree.write(sitemap,encoding='utf-8',xml_declaration=True)
    # Contextual links on the pages where readers are already making these decisions.
    for parent,rows in pending.items():
        file=dest/parent.strip('/')/'index.html'
        doc=file.read_text(encoding='utf8')
        parser=Links(BASE+parent); parser.feed(doc)
        br=parent.startswith('/br/')
        bits=''.join(f'<li style="margin:8px 0"><a style="color:#075943;font-weight:700;text-decoration:underline" href="{path}">{escape(title)}</a><div style="font-size:14px;color:#44574c">{escape(desc)}</div></li>' for path,title,desc in rows if path not in parser.links)
        if not bits: continue
        panel=f'<section data-buyer-guides="true" aria-label="{"Guias relacionados" if br else "Related buying guides"}" style="max-width:1000px;margin:24px auto;padding:20px;background:#f2f8f3;border:1px solid #d9e8dd;border-radius:12px;color:#173e30"><h2 style="font-size:22px;margin:0 0 12px">{"Antes de comprar" if br else "Before you buy"}</h2><ul style="margin:0;padding-left:20px">{bits}</ul></section>'
        anchor='</main>' if '</main>' in doc else '<footer'
        assert anchor in doc,parent
        file.write_text(doc.replace(anchor,panel+anchor,1),encoding='utf8')
    # Give priority Brazilian buying guides an authoritative starting point for verification.
    for page,key in {
        '/br/kingston-nv2-vs-nv3-1tb/':'br/guias/ssd-sata-ou-nvme-notebook',
        '/br/guias/como-escolher-air-fryer/':'br/guias/air-fryer-medidas-bancada',
        '/br/escolhas/cafeteira-para-escritorio/':'br/guias/cafeteira-xicaras-capacidade-ml',
        '/br/logitech-m170-vs-mx-master-3s/':'br/guias/mouse-bluetooth-ou-receptor-usb',
    }.items():
        target=dest/page.strip('/')/'index.html'
        document=target.read_text(encoding='utf8')
        panel=source_panel(key,True)
        anchor='</main>' if '</main>' in document else '<footer'
        target.write_text(document.replace(anchor,panel+anchor,1),encoding='utf8')
    audit_navigation(dest)
    print('New buyer guides:',len(RECORDS),'Contextual link placements:',sum(len(v) for v in pending.values()),'Updated pages:',len(pending))


class SiteLinks(Links):
    def __init__(self,url):
        super().__init__(url)
        self.title=[]
        self.in_title=False
        self.canonical=''
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        props=dict(attrs)
        if tag=='title': self.in_title=True
        if tag=='link' and props.get('rel')=='canonical': self.canonical=props.get('href','')
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
    def handle_data(self,data):
        if self.in_title:self.title.append(data)

def audit_navigation(dest):
    """Make sure each indexable URL is reachable in its own language without JS."""
    from collections import deque,Counter
    paths={urlsplit(n.text).path for n in ET.parse(dest/'sitemap.xml').findall('./'+NS+'url/'+NS+'loc')}
    original={}
    graph={}
    titles={}
    static_swaps=0
    def load_page(path):
        return dest/path.strip('/')/'index.html'
    for path in sorted(paths):
        file=load_page(path)
        doc=file.read_text(encoding='utf8')
        # Preserve SPA behavior on the storefront; replace hash product links only on guides
        # when the destination has a real indexable canonical.
        if path.startswith(('/br/escolhas/','/br/guias/','/choose/','/blog/','/comparisons/','/reviews/')):
            def replace_hash(m):
                nonlocal static_swaps
                target=('/br/produto/' if m.group(1).startswith('/br/') else '/product/')+m.group(2).lower()+'/'
                if target in paths:
                    static_swaps+=1
                    return 'href="'+target+'"'
                return m.group(0)
            repaired=re.sub(r'href="(/br/#/produto/|/#/deal/)([A-Za-z0-9_-]+)"',replace_hash,doc)
            if repaired!=doc:
                file.write_text(repaired,encoding='utf8')
                doc=repaired
        p=SiteLinks(BASE+path)
        p.feed(doc)
        assert p.canonical==BASE+path, (path,p.canonical)
        title=' '.join(''.join(p.title).split())
        titles[path]=title
        graph[path]={link if link in paths else link+'/' for link in p.links if link in paths or link+'/' in paths}
    def market(path):return path.startswith('/br/')
    def reached(br):
        start='/br/' if br else '/'
        seen={start:0}
        queue=deque([start])
        while queue:
            path=queue.popleft()
            for to in graph[path]:
                if market(to)==br and to not in seen:
                    seen[to]=seen[path]+1
                    queue.append(to)
        return seen
    repairs={}
    for br in (False,True):
        before=reached(br)
        reachable=before
        all_market={p for p in paths if market(p)==br}
        remaining=all_market-set(reachable)
        for path in sorted(remaining,key=lambda item:(item.count('/'),item)):
            if path in reachable:continue
            parts=path.strip('/').split('/')
            parent='/'+'/'.join(parts[:-1])+'/'
            fallback='/br/guias/' if br else '/blog/'
            # Standalone calculators and guides can be accessed from the editorial index.
            if parent not in reachable or parent in ('/','/br/'):
                if '/product/' in path or '/br/produto/' in path:
                    parent='/br/modelos/' if br else '/models/'
                else: parent=fallback
            if parent not in reachable:
                parent='/br/' if br else '/'
            repairs.setdefault(parent,[]).append(path)
            graph[parent].add(path)
            reachable=reached(br)
        assert set(reachable)==all_market
        counts=Counter(reachable.values())
        print('Navigation audit', 'BR' if br else 'US', 'indexed pages',len(all_market),'reachable before repair',len(before),'after',len(reachable),'click depth',dict(sorted(counts.items())))
    for parent,items in repairs.items():
        br=market(parent)
        file=load_page(parent)
        doc=file.read_text(encoding='utf8')
        title='Mais guias e comparativos' if br else 'More guides and comparisons'
        li=''.join(f'<li><a href="{path}">{escape(titles[path])}</a></li>' for path in items)
        panel=f'<section aria-label="{title}" style="max-width:1000px;margin:24px auto;padding:16px;background:#f2f8f3;border:1px solid #d9e8dd;border-radius:12px"><h2>{title}</h2><ul>{li}</ul></section>'
        anchor='</main>' if '</main>' in doc else '<footer'
        assert anchor in doc,parent
        file.write_text(doc.replace(anchor,panel+anchor,1),encoding='utf8')
    inverse={}
    for path,title in titles.items():
        inverse.setdefault(title.casefold(),[]).append(path)
    duplicates=[v for v in inverse.values() if len(v)>1]
    print('Navigation audit: static product links repaired',static_swaps,'unreachable pages linked',sum(map(len,repairs.values())),'duplicate title groups',len(duplicates))
    if duplicates: print('Duplicate titles:',duplicates)
