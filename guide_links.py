"""Search terms, related sections and a buying cue for each exact variant."""
# Paths are relative to the market root. Per-product notes follow guidebook order.
LINKS = {
'tilt-head-or-bowl-lift':('stand mixer kitchenaid artisan bowl lift','kitchen-deals blog/practical-kitchen-gifts',[
    'Check the clearance with the head tilted all the way back.',
    'A fixed head suits a tight overhead space if the full height fits.',
    'Compare the opening motion and included attachments at 5.5 qt.']),
'espresso-grinder-or-capsules':('coffee maker espresso nespresso vertuo grinder capsule','shopping/coffee-makers blog/single-serve-coffee-maker-cost-guide coffee-cost-calculator',[
    'For a quick cup. Price the capsules you actually drink.',
    'For adjusting the grind and trying different beans.',
    'For ground coffee if you already have a grinder.']),
'chopper-or-cutting-boards':('vegetable chopper fullstar knife cutting board','shopping/food-prep-tools blog/vegetable-chopper-vs-knife shopping/kitchen-knives',[
    'For repeated cuts in large batches. Check the blade sizes.',
    'For varied cuts. Measure the usable prep area and storage slot.']),
'air-fryer-for-four':('air fryer airfryer chefman basket portions','kitchen-deals blog/air-fryer-size-capacity-buying-guide',[
    'Check how many portions fit side by side in one layer.']),
'vacuum-sealer-bag-cost':('foodsaver vacuum sealer bags food saver','kitchen-deals blog/kitchen-deals-buying-guide',[
    'Check the roll width and price a month of replacement bags.']),
'hand-blender-or-stand-mixer':('kitchenaid hand blender stand mixer immersion','shopping/food-prep-tools blog/kitchen-deals-buying-guide',[
    'For soups and purées. Check the depth of your usual pot.',
    'For repeated batches of dough or creaming butter.']),
'owala-32-vs-hydrojug-40':('owala freesip hydrojug traveler water bottle tumbler','shopping/water-bottles blog/water-bottle-size-for-work-and-gym comparisons/owala-freesip-vs-hydrojug-traveler',[
    'For shorter trips with a refill stop along the way.',
    'For longer trips. Check the cup holder and room for the handle.']),
'nv3-or-990-evo-plus':('ssd kingston nv3 samsung 990 evo storage nvme','electronics-deals blog/electronics-deals-buying-guide',[
    'For a storage upgrade. Confirm a 2280 slot before buying.',
    'Compare sustained transfers if you often move large files.']),
'monitor-or-projector-small-room':('screen monitor projector sceptre','shopping/projectors shopping/computer-monitors',[
    'For reading text at a desk in daylight.',
    'For movie nights. Check the required distance to your wall.']),
'car-charger-or-desk-stand':('charger charging stand car retractable lisen belkin','shopping/car-accessories shopping/phone-accessories shopping/usb-c-chargers',[
    'For the car. Measure the reach from socket to phone mount.',
    'For a desk. Check support for your phone and case.']),
'purifier-filter-budget':('mooka air purifier filters','home-deals blog/home-deals-buying-guide',[
    'Find the matching replacement filter and check its annual cost.']),
'upright-vacuum-apartment':('bissell upright vacuum cleaner apartment','home-deals shopping/vacuum-cleaners',[
    'Compare the floor head width with the narrowest gap at home.']),
'steamer-for-travel':('steamer garment travel clothes jack rose','home-deals blog/home-deals-buying-guide',[
    'Check packed size and destination voltage before your trip.']),
'first-drill-kit':('drill kit pulituo cordless screwdriver','tools-deals blog/cordless-drill-12v-vs-18v-buying-guide',[
    'Match the included bits to your first job and check the battery kit.']),
'oral-b-io-refill-pack-size':('oral b io refill electric toothbrush heads','shopping/electric-toothbrushes blog/electric-toothbrush-head-compatibility-guide',[
    'Check your handle series before comparing cost per head.']),
'air-fryer-4-ou-6-litros':('air fryer airfryer fritadeira midea walita 4l 6l','guias/como-escolher-air-fryer ofertas/casa-e-cozinha',[
    'Para acompanhamentos e porções menores. Versão de 220 V.',
    'Para porções maiores. Confira a área da cesta e a tensão de 110 V.']),
'air-fryer-dois-cestos-ou-visor':('air fryer airfryer fritadeira philco walita visor cesto','guias/como-escolher-air-fryer',[
    'Para preparar dois alimentos com tempos diferentes. Versão de 110 V.',
    'Para acompanhar o ponto sem abrir a gaveta. Versão de 220 V.']),
'aspirador-carro-ou-vertical':('aspirador wap carro vertical portatil','ofertas/casa-e-cozinha',[
    'Para o carro. Confira a tomada e o alcance do cabo até o porta-malas.',
    'Para alternar entre piso e estofados. Confira os bocais incluídos.']),
'cafeteira-para-escritorio':('cafeteira eletrica electrolux cafe escritorio','custo-do-cafe ofertas/casa-e-cozinha',[
    'Compare o volume útil da jarra com o tamanho das canecas.',
    'Confira quantos mililitros a marca considera por xícara.']),
'aeropress-ou-cafeteira-eletrica':('aeropress cafeteira cafe individual','custo-do-cafe guias/como-comparar-preco-por-unidade',[
    'Para preparar uma caneca de cada vez com pouco espaço.',
    'Para servir várias pessoas com a mesma jarra.']),
'liquidificador-para-vitaminas':('liquidificador oster vitamina suco','ofertas/casa-e-cozinha',[
    'Confira o limite útil da jarra para a sua receita e a tensão de 127 V.']),
'mouse-m170-ou-mx-master':('logitech mouse m170 mx master 3s','ofertas/informatica',[
    'Para levar com o notebook. Confira se há uma porta para o receptor.',
    'Para quem passa o dia em planilhas e alterna entre janelas.']),
'teclado-abnt2-ou-americano':('logitech teclado abnt2 pebble mx keys americano','ofertas/informatica',[
    'Para escrever com a tecla Ç e manter o padrão brasileiro.',
    'Para manter os atalhos e a posição das teclas do padrão americano.']),
'suporte-notebook-mesa-pequena':('suporte notebook mesa teclado mouse','ofertas/informatica',[
    'Meça a base aberta e a profundidade que sobra na mesa.',
    'Para digitar com a tela elevada. Reserve espaço para os pulsos.',
    'Confira quanto espaço sobra ao lado do teclado para mover o mouse.']),
'ssd-2230-ou-2280':('ssd kingston nv3 2230 2280 nvme','ofertas/informatica',[
    'Formato curto. Confira se há fixação para 30 mm.',
    'Confirme o código da peça e a fixação para 80 mm.']),
'ssd-interno-ou-externo':('ssd kingston nv2 xs1000 externo interno','ofertas/informatica',[
    'Para instalar aplicativos. Confira a compatibilidade do slot interno.',
    'Para levar arquivos entre computadores. Confira portas e cabos.']),
'qcy-h3-ou-ht05':('fone qcy h3 ht05 bluetooth headphone fones','ofertas/eletronicos',[
    'Para quem prefere um fone com arco e tem espaço na mochila.',
    'Para levar no bolso. Confira os tamanhos de ponteira disponíveis.']),
'parafusadeira-e-kit-de-brocas':('bosch parafusadeira brocas furadeira bits ferramentas','ofertas/ferramentas',[
    'Confira o tipo de serviço e o que acompanha a máquina.',
    'Veja se a ponta que falta está entre as 33 peças.']),
'celular-128-ou-256-gb':('celular smartphone galaxy samsung a17 a57 128gb 256gb','ofertas/eletronicos',[
    'Compare o espaço livre com um mês dos seus vídeos.',
    'Para guardar mais gravações. Confirme se os fones vêm no pacote.']),
'duas-air-fryers-220v':('air fryer airfryer fritadeira 220v midea philco','guias/como-escolher-air-fryer',[
    'Para porções pequenas. Meça a bancada com a gaveta aberta.',
    'Para uma porção maior e para ver o alimento durante o preparo.'])
}

def power_panel(br):
    def t(pt,en):return pt if br else en
    def field(label,n):
        return f'<label style="display:grid;gap:5px;font:600 14px/1.4 system-ui">{label}<input type="number" inputmode="numeric" required min="1" max="999" step="1" value="{n}" style="width:100%;box-sizing:border-box;min-width:0;font:600 17px system-ui;background:white;color:#133027;padding:9px;border:1px solid #8bad9f;border-radius:8px"></label>'
    labels=[t("Aparelho A (W)","Device A (W)"),t("Aparelho B (W)","Device B (W)"),t("Porta 1 (W)","Port 1 (W)"),t("Porta 2 (W)","Port 2 (W)")]
    fields=''.join(field(label,n) for label,n in zip(labels,[65,20,45,20]))
    return f"""<section lang="{t('pt-BR','en-US')}" id="np-watts" hidden style="background:#f1f7f4;color:#19382f;margin:20px auto;padding:clamp(14px,3vw,24px);border:1px solid #c7ddcf;border-radius:16px">
<h2 style="margin:0 0 10px">{t("Dá para carregar os dois ao mesmo tempo?","Can both ports deliver the watts you need?")}</h2>
<p>{t("Substitua o exemplo pelas potências desejadas e pelas saídas da tabela do fabricante com as duas portas em uso. Compare A com a porta 1 e B com a porta 2.","Replace the example with your target wattages and the manufacturer’s output for each port when both are in use. Match A with port 1 and B with port 2.")}</p>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,125px),1fr));gap:12px">{fields}</div>
<output aria-live="polite" style="display:block;margin:14px 0 8px;font:700 17px/1.45 system-ui;color:#07553f"></output>
<small>{t("A conta compara apenas watts. Confira também o cabo e o protocolo de cada aparelho.","This checks watts only. Confirm cable ratings and charging protocols separately.")}</small></section><script src="/watts.js" defer></script>"""
