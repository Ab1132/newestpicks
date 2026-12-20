"""Extract shopper-facing information from NewestPicks static templates."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
import re

# Only these collections represent editorial articles in the RSS feeds.
ARTICLES = {'blog', 'guias', 'comparisons', 'choose', 'escolhas', 'reviews'}
KINDS = {'shopping':'category', 'ofertas':'category', 'reviews':'review',
         'escolhas':'decision', 'choose':'decision', 'product':'product-guide',
         'produto':'product-guide', 'blog':'article', 'guias':'article',
         'comparisons':'comparison'}

def classify(path, group):
    if group in KINDS:
        return KINDS[group]
    slug = path.rstrip('/').split('/')[-1]
    if slug in ('amazon-coupons','cupons'):
        return 'coupons'
    if slug in ('amazon-deal-calculator','coffee-cost-calculator','custo-do-cafe','comparar-precos'):
        return 'calculator'
    if slug in ('models','modelos','videos'):
        return 'models' if slug != 'videos' else 'videos'
    if slug in ('about','privacy','terms','affiliate-disclosure'):
        return 'site'
    return 'directory'

def tidy(text):
    return ' '.join(text.split()).replace('[','(').replace(']',')').replace('<','&lt;').replace('>','&gt;')

class Reader(HTMLParser):
    """Keep prose, model labels, citations and table structure. Ignore offer widgets."""
    void = set('area base br col embed hr img input link meta param source track wbr'.split())
    ignore = set('script style aside footer form button svg template noscript select output'.split())
    omit = set('product shop-product curated-card coupon-card br-coupon-card np-spot-card '
               'np-record ed-num crumb np-path ed-kicker kicker np-compare np-inputs np-results '
               'calculator-result calculator-fields paid np-category-grid shop-product-grid '
               'br-coupon-cards br-coupon-total np-topic-actions'.split())
    block = {'h2':'## ','h3':'### ','h4':'#### ','p':'','li':'- ','dt':'- ',
             'dd':'','blockquote':'> ','summary':'### '}
    stop = {'Keep exploring','Continue your research','More buying decisions',
            'Outras escolhas','More options to explore','Ofertas por categoria',
            'Continue comparando','Guias para comprar melhor','Continue researching before checkout'}
    def __init__(self, url, pages, desc):
        super().__init__()
        self.url, self.pages, self.desc = url, pages, desc
        self.stack, self.lines, self.models, self.sources, self.related = [], [], [], [], []
        self.seen = {desc, ''}
        self.rows = []
        self.done = False

    def handle_starttag(self, tag, attrs):
        if tag in self.void:
            if tag == 'br':
                self.handle_data(' ')
            return
        a = dict(attrs)
        cls = set((a.get('class') or '').split())
        parent = self.stack[-1] if self.stack else {}
        skip = bool(parent.get('skip') or tag in self.ignore or cls & self.omit or 'hidden' in a)
        source = parent.get('source') or 'ed-source' in cls
        item = parent.get('item') or bool({'item','np-card'} & cls)
        node = dict(tag=tag, cls=cls, parts=[], skip=skip, source=source, item=item,
                    nav=parent.get('nav') or tag=='nav', href='', model='')
        self.stack.append(node)
        if skip:
            return
        if tag=='a' and a.get('href') and 'sponsored' not in (a.get('rel') or ''):
            target = urljoin(self.url, a['href'])
            if target in self.pages and target!=self.url:
                node['href'] = target
                if target not in self.related:
                    self.related.append(target)
            elif source and target.startswith('https://') and not any(c in target for c in ' \r\n()'):
                node['href'] = target
        if tag=='table':
            self.rows=[]
        if tag=='tr':
            node['cells']=[]

    def handle_data(self, data):
        if self.stack and not self.stack[-1]['skip']:
            self.stack[-1]['parts'].append(data)

    def add(self, line):
        if not self.done and line not in self.seen:
            self.lines.append(line)
            self.seen.add(line)

    def handle_endtag(self, tag):
        if tag in self.void:
            return
        for k in range(len(self.stack)-1,-1,-1):
            if self.stack[k]['tag']==tag:
                break
        else:
            return
        node = self.stack[k]
        del self.stack[k:]
        if node['skip']:
            return
        parent = self.stack[-1] if self.stack else None
        raw = ''.join(node['parts'])
        label = tidy(raw)
        link = node['href']
        if tag=='a' and link and label and node['source'] and link not in self.pages:
            if link not in [x['url'] for x in self.sources]:
                self.sources.append(dict(title=label,url=link))
            raw = f'[{label}]({link})'
        if tag=='a' and link in self.pages and label and parent and parent['tag'] in ('p','li'):
            raw=f'[{label}]({link})'
        if parent and tag not in ('table','tr','section','div','article','header','nav','ul','ol'):
            parent['parts'].append(raw)
        if self.done or node['nav']:
            return
        if (tag=='h1' and re.search(r'/(product|produto)/',self.url)) or (
                tag=='h2' and self.url.endswith('/videos/')):
            if label and label not in self.models:
                self.models.append(label)
        if tag=='strong' and node['item'] and parent:
            parent['model']=label
        if (tag=='a' and node['model']) or 'quick-buy-name' in node['cls']:
            model=node['model'] or label
            if model and model not in self.models:
                self.models.append(model)
                note = tidy(raw[len(model):]) if raw.startswith(model) else ''
                ref = f'[{model}]({link})' if link in self.pages else model
                self.add('- '+ref+(' — '+note if note else ''))
        if tag in ('th','td') and parent and parent['tag']=='tr':
            parent['cells'].append(label.replace('|',r'\|'))
        if tag=='tr' and node['cells']:
            self.rows.append(node['cells'])
        if tag=='table' and self.rows:
            width=max(map(len,self.rows))
            rows=['| '+' | '.join(cells+['']*(width-len(cells)))+' |' for cells in self.rows]
            rows.insert(1,'| '+' | '.join(['---']*width)+' |')
            self.add('\n'.join(rows))
        if tag not in self.block or not label:
            return
        if tag=='h2' and label in self.stop:
            self.done=True
            return
        if (label.startswith('(Brasil)(') and ' / ' in label) or label.startswith(('Useful next steps','Ver todos em ','Próximos passos')) or label.endswith(('→','↗')) or (tag=='p' and re.match(r'^Brasil / ',label)):
            return
        if '](' in raw and tag in ('li','p'):
            label=' '.join(raw.split())
        self.add(self.block[tag]+label)

    def body(self):
        # Drop empty headings left by removed purchase controls or navigation.
        lines=[]
        for line in self.lines:
            if line.startswith('##') and lines and lines[-1].startswith('##'):
                lines.pop()
            lines.append(line)
        if lines and lines[-1].startswith('##'):
            lines.pop()
        return '\n\n'.join(lines)

def related_links(reader, pages, br):
    body = reader.body()
    targets = [s for s in reader.related if urlsplit(s).path not in ('/','/br/') and '('+s+')' not in body]
    targets.sort(key=lambda s: not bool(pages[s][0]))
    if not targets:
        return ''
    return '\n'.join(['## Leituras relacionadas' if br else '## Related pages','']+
                     [f'- [{pages[url][1]}]({url})' for url in targets[:5]])
