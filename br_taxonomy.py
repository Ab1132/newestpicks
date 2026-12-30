"""Correct high-confidence Brazilian product categories before building any view."""
import re
import unicodedata

# Match the product itself, not words buried in a compatibility list. Preserve
# the feed's category when the title alone doesn't identify the kind of item.
PREFIXES = (
    ('Automotivo', r'oleo (?:de motor|para moto)'),
    ('Esportes', r'(?:bomba oficial penalty|mochila (?:17 )?esportiva)'),
    ('Papelaria', r'(?:mochila escolar|(?:kit [0-9]+ )?cadernos?|[0-9]+ adesivos)'),
    ('Suplementos', r'(?:creatina|mega dha|omega 3|coenzima q10|suplemento em capsula|proteina black skull whey)'),
    ('Pets', r'(?:bravecto|defenza msd|kit saude oral virbac|racao umida)'),
    ('Brinquedos', r'(?:boneco|boneca|funko pop|fandombox|brinquedo|ursinho de pelucia|urso de pelucia|pelucia mini|jogo detetive|jogo imitatrix|jogo lig 4|jogo de mesa (?:genius|cara a cara|super banco imobiliario)|jogo de tabuleiro|jogo banco imobiliario|mini carregadeira com acessorios usual brinquedos|jogo da memoria|lego)'),
    ('Livros', r'(?:livro|biblia infantil|biblia do)'),
    ('Moda', r'(?:vestido|macacao farm|saia farm|blusa farm|shorts? farm|calca farm|sapatenis|sandalia|tenis casual)'),
    ('Casa e cozinha', r'(?:(?:wap )?ventilador(?:es)?|batedeira|espremedor|micro ondas|geladeira|ar condicionado|climatizador|aspirador (?:robo|vertical|po|de po)|robo (?:aspirador|limpador)|extratora (?:e|de)|umidificador|espumador de leite|chaleira|sanduicheira|press grill|mixer [0-9]|pipoqueira|fogao|aquecedor eletrico|cooktop|bebedouro|cafeteira|fritadeira|liquidificador|air ?fryer|lavadora de roupas|caneca (?:disney|ceramica|royal)|kit [0-9]+ canecas|jogo de jantar|electrolux kit (?:3 bowls?|12 potes)|(?:electrolux )?filtro (?:refil original )?de agua|suporte para controle remoto|wap turbo flow)'),
    ('Informática', r'(?:ssd|m 2 wd|monitor (?:lg|gamer)|notebook|impressora|mouse|leitor de codigo barras|teclado (?:para computado|mecanico|sem fio|gamer|logitech)|webcam|cadeira gamer|nobreak|estabilizador ts|bambu lab)'),
    ('Eletrônicos', r'(?:caixa de som|caixa amplificada|suporte fixo de parede tv|smart tv|soundbar|fones? de ouvido|headphones?|headset|iphone [0-9]+|smartphone|nintendo switch|camera intelbras|campainha sem fio|porteiro residencial)'),
    ('Beleza', r'(?:escova (?:rotativa|alisadora|modeladora|secadora|cadence secadora)|secador de cabelos?|aparador de pelos|listerine|hastes flexiveis)'),
    ('Ferramentas', r'(?:lavadora de alta pressao|caixa (?:para|de) ferramentas|kit parafusadeira|parafusadeira|martelete|furadeira|serra circular)'),
)
RULES = [(cat, re.compile('^' + words + r'\b')) for cat, words in PREFIXES]


def category(title, current):
    text = unicodedata.normalize('NFKD', title.casefold())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text = ' '.join(re.findall(r'[a-z0-9]+', text))
    if re.search(r' - capa (?:mole|dura)$', title, re.I) or 'companhia das letras' in text:
        return 'Livros'
    for cat, pattern in RULES:
        if pattern.search(text):
            return cat
    if current == 'Casa e cozinha' and text.startswith(('mochila ', 'moch g notebook ')):
        return 'Moda'
    return current


def showcase(rows, limit=24):
    """Keep the best-ranked variant per model, without dropping it from search."""
    from commercial_finds import family_key
    seen = set()
    for row in rows:
        keys = {('model',family_key(row['t'], True)), ('photo',row['img']),
                ('url',row['url']), ('id',row['id'])}
        if seen & keys:
            continue
        seen.update(keys)
        yield row
        limit -= 1
        if not limit:
            return


def shortcuts(cat, slug, items):
    """Each link applies a working filter to the entire catalog, including variants."""
    from html import escape
    from urllib.parse import quote
    topics = {
        'casa-e-cozinha': ['Cafeteira', 'Air fryer', 'Aspirador', 'Ventilador'],
        'informatica': ['SSD', 'Mouse', 'Teclado', 'Monitor'],
        'eletronicos': ['Fone', 'Smart TV', 'Caixa de som', 'Smartphone'],
        'ferramentas': ['Furadeira', 'Parafusadeira', 'Serra', 'Alicate'],
        'beleza': ['Escova', 'Secador', 'Shampoo', 'Barbeador'],
        'brinquedos': ['LEGO', 'Boneco', 'Jogo', 'Pelúcia'],
        'papelaria': ['Caderno', 'Caneta', 'Lápis', 'Mochila'],
        'esportes': ['Bola', 'Mochila', 'Tênis', 'Bicicleta'],
        'moda': ['Vestido', 'Sandália', 'Camiseta', 'Tênis'],
        'livros': ['Capa dura', 'Capa mole', 'Infantil'],
        'pets': ['Ração', 'Antipulgas']
    }
    base = '/br/#/catalogo?cat='+quote(cat)
    anchors = [f'<a href="{base}">Ver todos</a>']
    for topic in topics.get(slug, []):
        if any(topic.casefold() in row['t'].casefold() for row in items):
            anchors.append(f'<a href="{base}&amp;q={quote(topic)}">{escape(topic)}</a>')
    return '<div class="np-browse" role="navigation" aria-label="Filtrar produtos">'+''.join(anchors)+'</div>'
