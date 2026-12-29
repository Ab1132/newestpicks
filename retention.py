"""Re-use the existing per-market saved lists on the commercial and SEO pages."""
from html import escape as esc, unescape
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit
import re
import shutil
import json

BASE='https://www.newestpicks.com'
ROOT=Path(__file__).parent

def share_url(route, channel, br=False):
    parts=urlsplit(BASE+route)
    params={'utm_source':channel,'utm_medium':'social_share','utm_campaign':'product_find'}
    if parts.fragment:params['market']='br' if br else 'us'
    return urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(params),parts.fragment))

def saved_route(br):
    return '/br/?market=br#/salvos' if br else '/?market=us#/saved'

def controls(key,title,route,br,watch=False):
    assert re.fullmatch(r'[A-Za-z0-9_-]{1,80}',key)
    text=('Veja este achadinho no NewestPicks: ' if br else 'See this find on NewestPicks: ')+title+' '+share_url(route,'whatsapp',br)
    wa='https://wa.me/?'+urlencode({'text':text})
    save='Salvar' if br else 'Save'
    copy='Copiar link' if br else 'Copy link'
    track='Acompanhar preço' if br else 'Track price'
    home='/br/?market=br' if br else '/?market=us'
    alert=f'<a data-np-shortcut="watch" href="{home}&amp;track={esc(key)}">{track}</a>' if watch else ''
    return f'<div class="np-find-actions" data-np-find-product="{esc(key)}"><button type="button" data-np-find-save aria-pressed="false" hidden>{save}</button><a href="{esc(wa)}" target="_blank" rel="noopener noreferrer" data-np-find-share="whatsapp" aria-label="{esc(("Compartilhar no WhatsApp: " if br else "Share on WhatsApp: ")+title)}">WhatsApp</a><button type="button" data-np-find-copy="{esc(share_url(route,"copy_link",br))}" hidden>{copy}</button>{alert}<span role="status" class="np-find-status"></span></div>'

def assets():
    return '<link rel="stylesheet" href="/find-actions.css"><script src="/find-actions.js" defer></script>'

def publish(root):
    for name in ('find-actions.css','find-actions.js'):
        shutil.copyfile(ROOT/name,root/name)
    for br in (False,True):
        folder=root/('br' if br else '')
        raw=json.loads((folder/'catalogo.json').read_text())
        records={r['id' if br else 'asin']:r for r in (raw if br else raw['items'])}
        watches=json.loads((folder/'watch.json').read_text())['items']
        count=0
        for page in (folder/('produto' if br else 'product')).glob('*/index.html'):
            key=page.parent.name.upper()
            if key not in records:continue
            html=page.read_text(encoding='utf8')
            # Append after the primary shopping action, not ahead of it.
            pattern=(r'(<p class="note">Link de afiliado\..*?</p>)' if br else r'(<div class="np-product-action">.*?</div>)')
            anchor=re.search(pattern,html,re.S)
            if not anchor:continue
            route='/'+page.parent.relative_to(root).as_posix()+'/'
            title=re.search(r'<h1>(.*?)</h1>',html,re.S)
            if not title:continue
            title=unescape(re.sub(r'<[^>]+>','',title[1]))
            extra=controls(key,title,route,br,key in watches and 'data-np-shortcut="watch"' not in html)
            extra+=f'<p class="np-find-saved"><a href="{esc(saved_route(br))}" data-np-saved-count>{"Seus favoritos" if br else "Your saved products"}</a></p>'
            html=html[:anchor.end()]+extra+html[anchor.end():]
            html=html.replace('</head>',assets()+'</head>',1)
            page.write_text(html,encoding='utf8')
            count+=1
        print(('BR' if br else 'US')+f' retention actions on {count} exact product pages')
