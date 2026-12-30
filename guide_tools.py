"""Show model lookups and local price comparisons only where the products match."""
from html import escape,unescape
from pathlib import Path
import re

ROOT=Path(__file__).parent
CSS="""
.np-price-gap,.np-guide-finder{font:15px/1.45 system-ui;color:#163d30;margin:12px 0;border:1px solid #badbcd;border-radius:12px;padding:12px 15px;background:#f4fbf7}
.np-price-gap summary{font-weight:750;color:#07563f;cursor:pointer;padding:10px 0}
.np-price-gap{padding-block:3px}
.np-price-gap div{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.np-price-gap label,.np-guide-finder label{display:flex;flex-direction:column;justify-content:space-between;gap:6px;font-weight:650}
.np-price-gap input,.np-guide-finder input{width:100%;min-width:0;border-radius:8px;padding:10px 12px;font:16px system-ui;box-sizing:border-box;background:white;color:#173b2f;border:1px solid #719783;min-height:44px}
.np-price-gap input[aria-invalid=true]{border:2px solid #ae3b26}
.np-price-gap output{display:block;margin-top:12px;font-weight:750;overflow-wrap:anywhere}
.np-price-gap button{cursor:pointer;font:650 14px system-ui;border:0;background:none;color:#07563f;text-decoration:underline;padding:10px 0;min-height:44px}
.np-guide-finder ul{padding:0;list-style:none;margin:4px 0}
.np-guide-finder a{display:block;padding:12px 0;color:#07563f;font-weight:650;border-top:1px solid #c3decf}
.np-guide-finder span:not(:empty){display:block;margin-top:8px}
@media(max-width:480px){.np-price-gap div{grid-template-columns:1fr}.np-guide-finder,.np-price-gap{padding-inline:12px}}
"""
def publish_assets(root):
    src=(ROOT/'shopping-search.js').read_text()+'\n'+(ROOT/'guide-tools.js').read_text()
    (root/'guide-tools.js').write_text(src)

def enhance(doc,route,audio,bottle):
    br=route.startswith('br/')
    def t(pt,en):return pt if br else en
    if route in ('choose/','br/escolhas/'):
        # Keep the original category links and all 25 products accessible without JS.
        links=[]
        for block in doc.split('<h3>')[1:]:
            m=re.match(r'<a href="([^"]+)">([^<]+)</a>',block)
            if not m or not m[1].startswith('/'+route):continue
            models=' '.join(re.findall(r'<a class="item".*?<strong>([^<]+)</strong>',block.split('</section>')[0],re.S))
            label=unescape(m[2]).rstrip(' →')
            key=escape(label+' '+unescape(models),quote=True)
            links.append(f'<li data-search="{key}"><a href="{m[1]}">{escape(label)} →</a></li>')
        assert len(links)==15,(route,len(links))
        label=t('Encontre um comparativo','Find a comparison')
        hint=t('Ex. Logitech, cafeteira, SSD','Try KitchenAid, SSD or coffee')
        box=f'<div class="np-guide-finder" hidden><label>{label}<input type="search" maxlength="100" placeholder="{hint}" autocomplete="off"></label><span role="status"></span><ul hidden>{"".join(links)}</ul></div>'
        doc=doc.replace('</h1>','</h1>'+box,1)
    elif route in (audio,bottle) or route.startswith(('choose/','br/escolhas/')):
        if 'class="np-voltage"' in doc or 'parafusadeira-e-kit' in route:return doc
        if route in (audio,bottle):
            names=re.findall(r'<strong class="quick-buy-name">([^<]+)</strong>',doc)
            pos=doc.index('<section id="compare-specs"')
        else:
            names=re.findall(r'<a class="item".*?<strong>([^<]+)</strong>',doc.split('<div class="reading">')[0],re.S)
            pos=doc.index('<div class="reading">')
        if len(names)!=2:return doc
        title=t('Comparar os preços com frete','Compare delivered prices')
        help_text=t('Digite os totais das lojas em reais, já com frete e descontos.','Enter both checkout totals in USD, including shipping, taxes and discounts.')
        fields=''.join(f'<label>{name}<input inputmode="decimal" autocomplete="off" maxlength="18" data-model="{escape(unescape(name))}" placeholder="{t("R$","$")}"></label>' for name in names)
        box=f'<details class="np-price-gap" hidden><summary>{title}</summary><p>{help_text}</p><div>{fields}</div><output aria-live="polite"></output><button type="button">{t("Limpar","Clear")}</button></details>'
        doc=doc[:pos]+box+doc[pos:]
    else:return doc
    return doc.replace('</head>','<script defer src="/guide-tools.js"></script></head>',1)
