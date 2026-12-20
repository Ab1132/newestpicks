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
