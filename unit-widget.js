/* A stand-alone price comparison. The embedded document has no network access,
   storage, trackers or connection to the publisher's page. */
(function(){
 'use strict';
 function compare(a,qa,b,qb){
   const nums=[a,qa,b,qb].map(v=>{
     const raw=String(v).trim();
     return /^\d{1,9}(?:[.,]\d{1,4})?$/.test(raw)?Number(raw.replace(',','.')):NaN;
   });
   if(!nums.every(n=>Number.isFinite(n)&&n>0))return null;
   const x=nums[0]/nums[1],y=nums[2]/nums[3];
   return {a:x,b:y,better:Math.abs(x-y)<.000005?'':x<y?'A':'B'};
 }
 function run(br,compare){
   const el=document.querySelector('output');
   const money=new Intl.NumberFormat(br?'pt-BR':'en-US',{style:'currency',currency:br?'BRL':'USD',maximumFractionDigits:5});
   function render(){
     const pair=compare(...Array.from(document.querySelectorAll('input'),i=>i.value));
     if(!pair){el.textContent=br?'Insira quatro valores positivos.':'Enter four positive numbers.';return;}
     const verdict=pair.better?pair.better+(br?' custa menos por unidade.':' costs less per unit.'):(br?'Mesmo custo por unidade.':'Same cost per unit.');
     el.textContent='A '+money.format(pair.a)+'  ·  B '+money.format(pair.b)+'\n'+verdict;
   }
   document.addEventListener('input',render);
   render();
 }
 if(typeof module!=='undefined'&&module.exports)module.exports={compare,run};
 if(typeof document==='undefined')return;
 const root=document.getElementById('np-embed');
 if(!root)return;
 const br=document.documentElement.lang==='pt-BR',t=(pt,en)=>br?pt:en;
 const title=t('Qual pacote compensa?','Which pack costs less?');
 function pack(name,price,qty){
   return '<fieldset><legend>'+name+'</legend><label>'+t('Total (R$)','Total ($)')+'<input maxlength="14" inputmode="decimal" value="'+price+'"></label><label>'+t('Quantidade','Quantity')+'<input maxlength="14" inputmode="decimal" value="'+qty+'"></label></fieldset>';
 }
 function mount(){
   if(!root.open||root.dataset.ready)return;
   root.dataset.ready='1';
   const frame=document.createElement('iframe');
   frame.title=title;frame.style.cssText='display:block;width:100%;max-width:580px;height:340px;border:0';
   frame.setAttribute('sandbox','allow-scripts');
   frame.srcdoc='<!doctype html><html lang="'+t('pt-BR','en-US')+'"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'"><title>'+title+'</title>'+
    '<style>*{box-sizing:border-box}body{font:14px/1.3 system-ui;margin:0;background:#f3f8f5;color:#12392b;padding:12px;border-radius:12px;border:1px solid #d1e3d9}h1{font-size:19px;margin:0}p{margin:5px 0 10px}section{display:flex;gap:8px}fieldset{flex:1;min-width:0;padding:7px;border:1px solid #b6d1c2;margin:0;border-radius:9px}legend{font-weight:bold}input{font:16px system-ui;display:block;width:100%;min-width:0;padding:8px;border:1px solid #849e91;border-radius:5px;margin:3px 0 6px}output{display:block;font-weight:700;white-space:pre-line;margin-top:8px;overflow-wrap:anywhere}</style></head><body>'+
    '<h1>'+title+'</h1><p>'+t('Inclua frete e descontos. Use a mesma unidade.','Include delivery and discounts. Use matching units.')+'</p><section>'+
    pack('A',24,12)+pack('B',18,10)+'</section><output aria-live="polite"></output><script>('+run.toString()+')('+br+','+compare.toString()+')</script></body></html>';
   root.querySelector('.np-widget-preview').append(frame);
   const field=root.querySelector('textarea'),opt=root.querySelector('input[type=checkbox]'),status=root.querySelector('[role=status]');
   const link=document.createElement('a');
   const url=new URL(location.pathname,location.origin);
   url.search='?utm_source=unit_widget&utm_medium=referral&utm_campaign=price_comparison';
   link.href=url.href;link.rel='nofollow noopener';link.target='_blank';
   link.textContent=t('Comparador completo no NewestPicks','Full calculator at NewestPicks');
   function update(){field.value=frame.outerHTML+(opt.checked?'\n'+link.outerHTML:'');status.textContent='';}
   opt.addEventListener('change',update);update();
   root.querySelector('button').addEventListener('click',async()=>{
     try{
       await navigator.clipboard.writeText(field.value);
       status.textContent=t('Código copiado.','Code copied.');
       if(typeof window.gtag==='function')window.gtag('event','unit_widget_copy',{market:br?'BR':'US'});
     }catch{
       field.focus();field.select();status.textContent=t('Copie o texto selecionado.','Copy the selected text.');
     }
   });
 }
 root.addEventListener('toggle',mount);mount();
})();
