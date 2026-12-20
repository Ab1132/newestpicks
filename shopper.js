(() => {
  'use strict';
  const url=new URL(location.href), br=url.pathname.startsWith('/br/');
  const key='np_market';
  const remember=market=>{try{localStorage.setItem(key,market)}catch{}};
  const emit=name=>window.gtag?.('event',name,{send_to:'G-T8EWC5BSV9',transport_type:'beacon'});
  const query=url.searchParams.get('market');
  if(query==='br'||query==='us')remember(query);
  document.addEventListener('click',event=>{
    const link=event.target.closest('a[href]');
    if(!link||!event.isTrusted||link.origin!==location.origin)return;
    const next=link.pathname.startsWith('/br/');
    if(next!==br&&(link.closest('nav')||link.closest('#np-region')||link.hreflang)){
      remember(next?'br':'us');
      emit(next?'np_switch_br':'np_switch_us');
    }
  },true);
  const volts=document.querySelector('.np-voltage');
  if(volts){
    const control=volts.querySelector('.np-volt-switch');
    const panel=volts.querySelector('[data-group]');
    const original=panel.firstElementChild;
    control.hidden=false;
    control.addEventListener('click',event=>{
      const button=event.target.closest('button[data-volt]');
      if(!button||button.getAttribute('aria-pressed')==='true')return;
      const selection=button.dataset.volt;
      const next=selection==='original'?original:volts.querySelector('template[data-volt-list="'+selection+'"]').content.cloneNode(true);
      panel.replaceChildren(next);
      control.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
      volts.querySelector('.np-volt-status').textContent=(selection==='original'?'Modelos do guia':panel.querySelectorAll('article').length+' modelos de '+selection+' V')+' · Confira a tensão da versão selecionada na loja.';
      if(event.isTrusted)emit('np_voltage_filter');
    });
  }
  const check=document.querySelector('[data-check-price]');
  if(check){
    const input=check.querySelector('input'),out=check.querySelector('output');
    const fmt=new Intl.NumberFormat(br?'pt-BR':'en-US',{style:'currency',currency:br?'BRL':'USD'});
    input.addEventListener('input',()=>out.textContent='');
    input.addEventListener('keydown',event=>{
      if(event.key==='Enter'){event.preventDefault();check.querySelector('button').click()}
    });
    check.querySelector('button').addEventListener('click',event=>{
      const str=input.value.trim();
      const cents=Math.round(Number(str.replace(',','.'))*100);
      if(!/^\d{1,7}([.,]\d{1,2})?$/.test(str)||cents<=0){
        out.textContent=br?'Digite o valor sem separador de milhar. Exemplo 1299,90.':'Enter the total without thousands separators, like 1299.90.';
        return;
      }
      const diff=cents-Number(check.dataset.checkPrice);
      out.textContent=!diff?(br?'Mesmo valor do registro.':'Same as the recorded price.'):
        fmt.format(Math.abs(diff)/100)+(br?(diff>0?' acima do valor registrado.':' abaixo do valor registrado.'):(diff>0?' above the recorded price.':' below the recorded price.'));
      if(event.isTrusted)emit('np_price_compared');
    });
  }
  const guides=document.querySelector('meta[name="np-models"]')?.content.split(' ');
  if(guides){
    const addGuide=()=>{
      const key=location.hash.match(/^#\/(?:deal|product|produto)\/([a-z0-9]{10})(?:$|[/?])/i)?.[1].toUpperCase();
      if(!key||!guides.includes(key))return;
      const panel=document.querySelector('.detailgrid h1');
      if(!panel||panel.parentNode.querySelector('.np-read-guide'))return;
      const guide=document.createElement('a');
      guide.className='np-read-guide';
      guide.href=(br?'/br/produto/':'/product/')+key.toLowerCase()+'/';
      guide.textContent=br?'O que conferir antes de comprar →':'What to check before buying →';
      panel.after(guide);
    };
    const main=document.querySelector('main');
    if(main)new MutationObserver(addGuide).observe(main,{childList:true,subtree:true});
    addGuide();
  }
  if(br||query==='us')return;
  let saved;
  try{saved=localStorage.getItem(key)}catch{}
  if(saved==='us')return;
  const route=()=>{
    const path=location.pathname,hash=location.hash;
    const asin=(path.match(/^\/product\/(\w+)\//)||hash.match(/^#\/deal\/(\w+)/))?.[1]?.toUpperCase();
    if(asin==='B0DBR3DZWG')return ['/br/produto/b0dbr3dzwg/','Ver o mesmo SSD no Brasil'];
    if(path==='/videos/'){
      const topic=['#printing','#engine','#pullback','#sound','#kitchen'].includes(hash)?hash:'';
      return ['/br/videos/'+topic,'Ver temas dos vídeos no Brasil'];
    }
    if(asin==='B0C14M5HR9')return ['/br/videos/#printing','Ver impressora 3D no Brasil'];
    if(asin==='B07QCQNKG7')return ['/br/videos/#engine','Ver carro para montar no Brasil'];
    if(asin==='B08JQ9K7HS')return ['/br/videos/#pullback','Ver carrinho de fricção no Brasil'];
    const routes=[
      [/coffee-cost|espresso|coffee-maker|b0dvd67f76|b0hjr4d8pm|b0cxtjpcmd/i,'/br/custo-do-cafe/','Comparar o custo do café no Brasil'],
      [/air-fryer|b0cny1yvdd/i,'/br/escolhas/air-fryer-4-ou-6-litros/','Comparar air fryers no Brasil'],
      [/ssd|b0dhlfwbq1/i,'/br/escolhas/ssd-2230-ou-2280/','Comparar SSDs no Brasil'],
      [/coupon/i,'/br/cupons/','Ver cupons do Brasil'],
      [/calculator/i,'/br/comparar-precos/','Comparar em reais'],
      [/airpods|headphones|earbuds|electronics|b0d5n9l8xc/i,'/br/ofertas/eletronicos/','Ver eletrônicos no Brasil'],
      [/kitchen/i,'/br/ofertas/casa-e-cozinha/','Ver opções no Brasil']
    ];
    const match=routes.find(([re])=>re.test(path+hash));
    return match?match.slice(1):['/br/','Ir à loja brasileira'];
  };
  function offer(){
    if(document.getElementById('np-region'))return;
    const nav=document.querySelector('nav'),main=document.querySelector('main');
    if(!nav&&!main)return;
    const row=document.createElement('aside');row.id='np-region';row.lang='pt-BR';
    const link=document.createElement('a'),stay=document.createElement('button');
    const update=()=>{
      const [path,label]=route(),to=new URL(path,location.origin);
      url.searchParams.forEach((v,k)=>{if(/^utm_(source|medium|campaign|content|term)$/.test(k))to.searchParams.set(k,v)});
      link.href=to.href;link.textContent=label+' →';
    };
    update();window.addEventListener('hashchange',update);
    stay.type='button';stay.textContent='Continuar nos EUA';
    stay.onclick=()=>{remember('us');row.remove();emit('np_stay_us')};
    row.append('Comprando no Brasil?',link,stay);
    if(nav)nav.after(row);else main.before(row);
  }
  // The existing home selector handles the plain root. Preserve deep links.
  if(location.pathname==='/'&&!location.hash&&!url.search)return;
  if(saved==='br'||navigator.language.toLowerCase()==='pt-br'){offer();return}
  fetch('/market-region.json',{cache:'no-store'}).then(r=>r.ok?r.json():null)
    .then(r=>{if(r?.market==='br')offer()}).catch(()=>{});
})();
