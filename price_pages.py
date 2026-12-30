"""Useful search landings, with editable examples and internal product links."""
from html import escape
import json
import xml.etree.ElementTree as ET

from build_seo import GTM_HEAD, GTM_BODY, base_url

US_COFFEE = "coffee-cost-calculator/"
BR_COFFEE = "br/custo-do-cafe/"
BR_COMPARE = "br/comparar-precos/"


def calculator(br, coffee):
    def tr(pt, en):
        return pt if br else en

    if coffee:
        title = tr("Café em cápsula ou coado?", "Coffee pods or drip coffee?")
        description = tr("Quanto custa cada xícara? Compare o gasto com café em cápsulas e coado por dia, mês e ano. Ajuste o preço e o consumo na calculadora.",
                         "Calculate the cost per cup of coffee pods versus drip coffee. Adjust pack prices, dose and daily cups to compare monthly and yearly costs.")
        intro = tr("Compare o custo por xícara, por mês e por ano. Use os preços das embalagens que você compra.",
                   "Compare cost per cup, month and year. Use the prices on the packs you buy.")
        sets = [
            (tr("Seu consumo", "Your routine"), [("cups", tr("Xícaras por dia","Cups per day"),"2")]),
            (tr("Cápsulas","Pods"), [("pack",tr("Preço da caixa (R$)", "Pack price ($)"),tr("24,00","10.00")),
                                    ("qty",tr("Cápsulas na caixa","Pods in pack"),"10")]),
            (tr("Café coado","Drip coffee"), [("bag",tr("Preço do pacote (R$)", "Bag price ($)"),tr("30,00","12.00")),
                                             ("weight",tr("Peso do pacote (g)","Bag weight (g)"),tr("500","340")),
                                             ("dose",tr("Gramas por xícara","Grams per cup"),tr("10","15"))])]
        info = tr("""<h2>Como calcular o custo de uma xícara</h2><p>Divida o preço da caixa pelo número de cápsulas. Uma caixa de dez por R$ 24 rende uma xícara a R$ 2,40 se você usar uma cápsula por vez. Para o coado, divida R$ 30 por 500 g e multiplique pelos 10 g de cada preparo. A xícara sai a R$ 0,60.</p>
        <h2>Quando a máquina se paga?</h2><p>Com duas xícaras ao dia, a diferença do exemplo é de R$ 108 em 30 dias. Se a cafeteira que economiza café custar R$ 216 a mais, você recupera essa diferença em dois meses. Se ela também custar menos, a economia já começa na compra.</p>
        <p>Se a caixa tem 16 cápsulas e cada bebida usa uma de café e outra de leite, selecione duas por xícara. Ela rende oito bebidas. Compare porções de volume parecido. O cálculo exclui máquina, filtros, energia e leite comprado à parte.</p>""",
        """<h2>How much does one cup of coffee cost?</h2><p>Divide the price of a box by its pod count. A $10 box of ten works out to $1 per cup with one pod per drink. For a $12 bag of coffee, divide $12 by 340 grams and multiply by a 15-gram dose. That comes to about 53 cents per cup.</p>
        <h2>When will a different brewer pay for itself?</h2><p>In this example, switching two cups a day to drip saves about $28.24 every 30 days. If a new brewer costs $100 more up front, divide $100 by $28.24. It takes roughly three and a half months to recover the difference.</p>
        <p>For a 16-pod box with eight coffee pods and eight milk pods, select two pods per cup. That box makes eight drinks. Compare similar serving sizes. Estimates exclude the brewer, filters, electricity and separately purchased milk.</p>""")
        links = ([("Cafeteira de filtro Oster","/br/#/produto/MLB17949789"),("Dolce Gusto Genio S Basic","/br/#/produto/MLB44389497"),
                  ("Comparar preço com frete e cupom","/"+BR_COMPARE)] if br else
                 [("Nespresso Vertuo Pop+","/product/b0dvd67f76/"),("Compare coffee makers","/shopping/coffee-makers/"),
                  ("What to check before buying a single-serve brewer","/blog/single-serve-coffee-maker-cost-guide/")])
    else:
        title = "Qual oferta sai mais barata?"
        description = "Compare duas ofertas da Amazon, do Mercado Livre ou de outras lojas. Calcule o preço final com cupom e frete, o valor por unidade e quanto dá para economizar."
        intro = "Compare duas lojas ou embalagens pelo preço final com frete e pelo custo por unidade."
        sets = [("Oferta "+k.upper(),[(k+"price","Preço do pacote (R$)",price),
                                     (k+"qty","Quantidade no pacote",qty),
                                     (k+"ship","Frete (R$)",ship),
                                     (k+"off","Cupom em reais (R$)",off)])
                for k,price,qty,ship,off in (("a","60,00","6","12,00","5,00"),("b","88,00","8","0,00","0,00"))]
        info = """<h2>Quando vale a pena levar o pacote maior?</h2>
        <p>Some o frete ao valor dos produtos, desconte o cupom aceito e divida pela quantidade. No exemplo, a oferta A custa R$ 67 por seis unidades, ou R$ 11,17 cada. A oferta B custa R$ 88 por oito, ou R$ 11 cada. O segundo pacote ganha por unidade, mas o primeiro poupa R$ 21 no caixa.</p>
        <h2>Como comparar Amazon e Mercado Livre</h2><p>Confira se a marca, o modelo e a voltagem coincidem. Use o frete para o seu CEP. Se o desconto veio em porcentagem, informe em reais o valor que a loja aceitou, respeitando o teto do cupom. Não desconte o mesmo cupom duas vezes.</p>
        <p>Use a mesma unidade nos dois campos de quantidade. Para comparar 500 g com 1 kg, informe 500 e 1.000 gramas. Para um produto avulso, use 1.</p>"""
        links = [("Amazon ou Mercado Livre?","/br/guias/comparar-amazon-mercado-livre/"),
                 ("Cupons da Amazon Brasil","/br/cupons/"),("Conferir produtos","/br/#/catalogo")]
    fields = ""
    for label, group in sets:
        fields += '<fieldset><legend>'+label+'</legend>'
        for key, name, value in group:
            fields += f'<label>{name}<input type="text" maxlength="14" inputmode="decimal" autocomplete="off" id="v-{key}" value="{value}"></label>'
            if key=='qty':
                fields += f'<label>{tr("Cápsulas por xícara","Pods per cup")}<select id="v-perdrink"><option value="1">1</option><option value="2">2</option></select></label>'
        fields += '</fieldset>'
    cards = "".join(f'<a href="{escape(url)}">{text} →</a>' for text,url in links)
    body=f'''<header><p class="np-label">{tr("Calculadora de compras","Shopping calculator")}</p>
    <h1>{title}</h1><p>{intro}</p></header>
    <form id="np-calculator" data-mode="{"coffee" if coffee else "compare"}" autocomplete="off">
    <div class="np-inputs"><p>{tr("Valores de exemplo. Edite para calcular.","Illustrative values. Edit to calculate.")}</p>{fields}
    <button type="reset">{tr("Restaurar exemplo","Reset example")}</button></div>
    <div><div class="np-results" role="status" aria-live="polite" aria-atomic="true"><p>{tr("Ative o JavaScript para recalcular os valores.","Enable JavaScript to update the estimates.")}</p></div>
    <div class="np-choices"><h2>{tr("Continue a comparação","Compare your options")}</h2>{cards}</div></div></form>
    <section class="np-method">{info}</section>'''
    return title,description,body


def add_pages(dest):
    base = base_url().rstrip("/")
    sitemap = ET.parse(dest/"sitemap.xml")
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("",ns)
    paths = {US_COFFEE:"Coffee Cost per Cup Calculator | Pods vs. Drip",
             BR_COFFEE:"Calculadora de café por xícara | Cápsula ou coado?",
             BR_COMPARE:"Comparador de preços com frete, cupom e valor por unidade"}
    logo = base+"/brand-logo.png"
    for path,meta_title in paths.items():
        br=path.startswith("br/")
        coffee=path!=BR_COMPARE
        lang,home=("pt-BR","/br/") if br else ("en-US","/")
        title,desc,body=calculator(br,coffee)
        url=base+"/"+path
        alternate="".join(f'<link rel="alternate" hreflang="{code}" href="{base}/{other}">' for code,other in
                          (("pt-BR",BR_COFFEE),("en-US",US_COFFEE),("x-default",US_COFFEE))) if coffee else ""
        menu=('<a href="/br/#/catalogo">Produtos</a><a href="/br/cupons/">Cupons</a><a href="/br/guias/">Guias</a>' if br else
              '<a href="/#/all">Products</a><a href="/amazon-coupons/">Coupons</a><a href="/blog/">Guides</a>')
        schema={"@context":"https://schema.org","@type":"WebPage","name":title,"url":url,"description":desc,
                "inLanguage":lang,"isPartOf":{"@type":"WebSite","@id":base+"/#website","name":"NewestPicks","url":base+"/"}}
        content=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8">{GTM_HEAD}
        <meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(meta_title)}</title>
        <link rel="canonical" href="{url}">{alternate}<meta name="robots" content="index,follow">
        <meta name="description" content="{escape(desc)}"><meta property="og:title" content="{escape(meta_title)}">
        <meta property="og:description" content="{escape(desc)}"><meta property="og:type" content="website">
        <meta property="og:url" content="{url}"><meta property="og:image" content="{logo}">
        <link rel="icon" href="/favicon.png"><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script>
        </head><body class="np-tools">{GTM_BODY}<nav><div><a class="logo" href="{home}">Newest<span>Picks</span></a>{menu}</div></nav>
        <main>{body}</main><footer><a href="{home}">NewestPicks</a> · <a href="/privacy/">{"Privacidade" if br else "Privacy"}</a> ·
        <a href="/affiliate-disclosure/">{"Links de afiliados" if br else "Affiliate disclosure"}</a></footer></body></html>'''
        file=dest/path/"index.html"
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_text(content,encoding="utf-8")
        entry=ET.SubElement(sitemap.getroot(),f"{{{ns}}}url")
        ET.SubElement(entry,f"{{{ns}}}loc").text=url
        ET.SubElement(entry,f"{{{ns}}}lastmod").text="2026-12-17"
    sitemap.write(dest/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    for paths_to_link,tool,label in (
        (["blog/single-serve-coffee-maker-cost-guide","shopping/coffee-makers","amazon-deal-calculator"],US_COFFEE,"Calculate your monthly coffee cost"),
        (["br/guias/como-comparar-preco-por-unidade","br/guias/comparar-amazon-mercado-livre","br/guias/como-usar-cupons-amazon","br/cupons"],BR_COMPARE,"Comparar preços com frete e cupom"),
        (["br/ofertas/casa-e-cozinha","br/guias"],BR_COFFEE,"Calcular custo do café por xícara")):
        for route in paths_to_link:
            file=dest/route/"index.html"
            html=file.read_text(encoding="utf-8")
            cta=f'<p class="np-calc-link"><a href="/{tool}">{label} →</a></p>'
            hook="</header>" if "</header>" in html and html.index("</header>")>html.index("<main") else "</h1>"
            if route=='amazon-deal-calculator':
                html=html.replace('<section class="panel calculator-checklist">',cta+'<section class="panel calculator-checklist">',1)
            elif route=='blog/single-serve-coffee-maker-cost-guide' and 'id="product-picks"' in html:
                end=html.index('</section>',html.index('id="product-picks"'))+len('</section>')
                html=html[:end]+cta+html[end:]
            else:
                html=html.replace(hook,hook+cta,1)
            file.write_text(html,encoding="utf-8")
