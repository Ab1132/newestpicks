"""Build market-specific discovery files from the final public sitemap."""
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
import re
import sys

base = 'https://www.newestpicks.com'
root = Path(sys.argv[1])

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = {}
        self.field = None

    def handle_starttag(self, tag, attrs):
        if tag in ('title', 'h1') and tag not in self.values:
            self.field = tag
        if tag == 'meta':
            a = dict(attrs)
            self.values[a.get('name')] = a.get('content') or ''

    def handle_data(self, data):
        if self.field:
            self.values[self.field] = self.values.get(self.field, '') + data

    def handle_endtag(self, tag):
        if tag == self.field:
            self.field = None

def clean(s):
    return ' '.join(s.split()).replace('[','(').replace(']',')')

markets = {'/': {}, '/br/': {}}
sections = set()
for loc in ET.parse(root/'sitemap.xml').findall('./{*}url/{*}loc'):
    url = loc.text.strip()
    path = urlsplit(url).path
    if url != base + path or not path.endswith('/') or '..' in path:
        continue
    page = root / path.lstrip('/') / 'index.html'
    if not page.is_file():
        continue
    meta = Metadata()
    meta.feed(re.split(r'</head>', page.read_text(encoding='utf8'), 1, flags=re.I)[0])
    v = meta.values
    if 'noindex' in v.get('robots','').lower():
        continue
    title = clean(v.get('title') or path)
    desc = clean(v.get('description',''))
    prefix = '/br/' if path.startswith('/br/') else '/'
    slug = path[len(prefix):].strip('/')
    group = slug.split('/')[0] if '/' in slug else ''
    if group and re.fullmatch('[a-z0-9-]+',group):
        sections.add(prefix + group + '/')
    markets[prefix][url] = (group,title,desc)

for prefix, pages in markets.items():
    br = prefix == '/br/'
    folder = root / prefix.strip('/')
    guide = folder/'llms.txt'
    intro = guide.read_text(encoding='utf8').split('\n## Índice automático\n')[0].split('\n## Automatic index\n')[0].rstrip()
    lines = [intro, '', '## Índice automático' if br else '## Automatic index', '',
             (f'- [Diretório detalhado de {len(pages)} páginas brasileiras]({base}{prefix}llms-full.txt): títulos e descrições disponíveis no site. Confirme preço, frete e estoque na loja.' if br else
              f'- [Detailed directory of {len(pages)} US pages]({base}/llms-full.txt): page titles and available summaries. Confirm current prices, shipping and stock with the retailer.')]
    if not br:
        lines.append(f'- [Brazilian directory in Portuguese]({base}/br/llms-full.txt): BRL, Amazon Brasil and Mercado Livre.')
    full = ['# NewestPicks Brasil | Diretório de páginas' if br else '# NewestPicks US | Page directory', '', intro.split('\n\n')[1]]
    for group in sorted({row[0] for row in pages.values()}):
        heading = '## ' + (group.replace('-', ' ').capitalize() if group else ('Páginas principais' if br else 'Main pages'))
        full.extend(['',heading,''])
        entries = []
        for url,(section,title,desc) in sorted(pages.items()):
            if section != group:
                continue
            link = f'- [{title}]({url})'
            full.append(link + (': '+desc if desc and desc != title else ''))
            if '('+url+')' not in intro:
                entries.append(link)
        if entries:
            lines.extend(['',heading,'',*entries])
    if not pages:
        raise ValueError('No sitemap pages for '+prefix)
    guide.write_text('\n'.join(lines)+'\n',encoding='utf8')
    (folder/'llms-full.txt').write_text('\n'.join(full)+'\n',encoding='utf8')
    print(prefix,len(pages),'discovery pages')

rules = ['# NewestPicks | US (en-US, USD) and Brazil (pt-BR, BRL)',
         '# Public directories for search engines and AI readers']
for prefix in markets:
    for filename in ('llms.txt','llms-full.txt'):
        rules.append('# '+base+prefix+filename)
rules.extend(['', '# All crawlers may fetch public pages and rendering resources.',
              'User-agent: *','Allow: /','Allow: /br/', 'Allow: /assets/',
              '', '# Content sections from the current sitemap'])
rules.extend('Allow: '+path for path in sorted(sections-{'/assets/','/br/'}))
rules.extend(['', '# Official sitemap for both editions','Sitemap: '+base+'/sitemap.xml'])
(root/'robots.txt').write_text('\n'.join(rules)+'\n',encoding='utf8')

# Publish read-only alternatives after filtering sitemap URLs by market.
import json
from datetime import datetime, timedelta, timezone

def save(path, body):
    target = root / path.lstrip('/')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body.rstrip()+'\n', encoding='utf8')

class Reader(HTMLParser):
    """Extract prose and lists, excluding navigation and interactive cards."""
    def __init__(self):
        super().__init__()
        self.lines = []
        self.skip = []
        self.tag = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','aside','footer','nav','form','button','svg','template','noscript') or (
            tag in ('article','div','section') and set((dict(attrs).get('class') or '').split()) &
            {'product','shop-product','curated-card','coupon-card','br-coupon-card','np-shortcuts','np-spot-card'}):
            self.skip.append(tag)
        elif not self.skip and tag in ('h2','h3','h4','p','li','dt','dd','blockquote','tr'):
            self.tag, self.parts = tag, []
        elif tag in ('br','td','th'):
            self.parts.append(' ')

    def handle_data(self, data):
        if self.tag and not self.skip:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
        elif tag == self.tag:
            line = clean(''.join(self.parts)).replace('<','&lt;').replace('>','&gt;')
            if line:
                self.lines.append({'h2':'## ','h3':'### ','h4':'#### ','li':'- ','tr':'- '}.get(tag,'')+line)
            self.tag = None

dates = {node.findtext('{*}loc'):node.findtext('{*}lastmod','') for node in
         ET.parse(root/'sitemap.xml').findall('./{*}url')}
for prefix,pages in markets.items():
    br = prefix == '/br/'
    lang = 'pt-BR' if br else 'en-US'
    name = 'NewestPicks Brasil' if br else 'NewestPicks US'
    rss = ET.Element('rss',version='2.0')
    channel = ET.SubElement(rss,'channel')
    for key,value in [('title',name),('link',base+prefix),('language',lang),
                      ('description','Guias de compra e comparações' if br else 'Buying guides and comparisons')]:
        ET.SubElement(channel,key).text = value
    book = ['# '+name, 'Guias e resumos das páginas. Confira os valores na loja. Podemos receber comissão.' if br else
            'Guides and page summaries. Verify prices with the retailer. We may earn affiliate commissions.']
    for url in sorted(pages,key=lambda u:(dates.get(u) or '',u),reverse=True):
        group,title,desc = pages[url]
        path = urlsplit(url).path
        page = root/path.lstrip('/')/'index.html'
        html = page.read_text(encoding='utf8')
        reader = Reader()
        main = re.search(r'<main\b[^>]*>(.*?)</main>',html,re.I|re.S)
        if main:
            reader.feed(main[1])
        prose = '\n\n'.join(reader.lines)
        doc = '\n\n'.join(filter(None, ['# '+title, '[NewestPicks]('+url+')',desc,prose]))
        save(path+'index.md',doc)
        book.append('## ['+title+']('+url+') · [Markdown]('+url+'index.md)')
        if desc:
            book.append(desc)
        if group in ('blog','guias','comparisons','choose','reviews','models') and prose:
            book.append(re.sub(r'(?m)^##','###',prose))
            item = ET.SubElement(channel,'item')
            for field,value in [('title',title),('link',url),('guid',url),('description',desc or title)]:
                ET.SubElement(item,field).text = value
        links = (f'<link rel="alternate" type="text/markdown" href="{path}index.md">'
                 f'<link rel="alternate" type="application/rss+xml" title="{name}" href="{prefix}feed.xml">'
                 f'<link rel="manifest" href="{prefix}site.webmanifest">')
        if 'application/ld+json' not in html:
            data = {'@context':'https://schema.org','@type':'WebPage','url':url,'name':title,
                    'description':desc,'inLanguage':lang,'isPartOf':{'@type':'WebSite','name':'NewestPicks','url':base+'/'}}
            links += '<script type="application/ld+json">'+json.dumps(data).replace('<',r'\u003c')+'</script>'
        if 'type="text/markdown"' not in html:
            save(path+'index.html',html.replace('</head>',links+'</head>',1))
    count = len(channel.findall('item'))
    if not count:
        raise ValueError('Empty RSS '+prefix)
    feed = ET.tostring(rss,encoding='utf-8',xml_declaration=True)
    ET.fromstring(feed)
    save(prefix+'feed.xml',feed.decode())
    save(prefix+'llms-full.txt','\n\n'.join(book))
    save(prefix+'site.webmanifest',json.dumps(dict(name=name,short_name='NewestPicks',lang=lang,
         start_url=prefix,scope=prefix,display='browser',background_color='#ffffff',theme_color='#104d47',
         icons=[dict(src='/favicon.png',type='image/png')]),indent=2))
    print('Reader exports',lang,len(pages),'Markdown',count,'RSS items')

expires = (datetime.now(timezone.utc)+timedelta(days=330)).strftime('%Y-%m-%dT%H:%M:%SZ')
save('/.well-known/security.txt',f"""Contact: mailto:newestpicks81@gmail.com
Expires: {expires}
Canonical: {base}/.well-known/security.txt
""")
save('/humans.txt',f"""NewestPicks
Contact: newestpicks81@gmail.com
Markets: United States (en-US), Brasil (pt-BR)
Site: Python, HTML, CSS, JavaScript
About: {base}/about/
Affiliate disclosure: {base}/affiliate-disclosure/
""")
save('/AGENTS.md',f"""# NewestPicks public reading guide

- US shoppers (USD): [directory]({base}/llms.txt), [RSS]({base}/feed.xml).
- Compras no Brasil (BRL): [diretório]({base}/br/llms.txt), [RSS]({base}/br/feed.xml).
- [Canonical URL inventory]({base}/sitemap.xml). Append index.md to a listed directory URL for a text summary or guide. Cite the HTML URL.
- Prices are observations. Check the retailer for the current variant, seller, shipping, coupon eligibility and stock. NewestPicks may earn commissions and does not process orders.
- [Terms]({base}/terms/). [Security contact]({base}/.well-known/security.txt).
""")
save('/ai.txt',f"""NewestPicks
Terms: {base}/terms/
Affiliate disclosure: {base}/affiliate-disclosure/
Crawl rules: {base}/robots.txt
Reading guide: {base}/AGENTS.md
""")
