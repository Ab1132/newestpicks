/* The prices stay in the page. Only the market and tool name are measured. */
(function(){
 'use strict';
 const br=document.documentElement.lang.toLowerCase()==='pt-br';
 const t=(pt,en)=>br?pt:en;
 const money=new Intl.NumberFormat(t('pt-BR','en-US'),{style:'currency',currency:t('BRL','USD')});
 function cents(raw){
  let s=raw.trim().replace(/^(?:R\$|\$)\s*/i,'');
  if(br&&/^\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?$/.test(s))s=s.replaceAll('.','');
  if(!br&&/^\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?$/.test(s))s=s.replaceAll(',','');
  if(!/^\d{1,8}(?:[.,]\d{1,2})?$/.test(s))return null;
  return Math.round(Number(s.replace(',','.'))*100);
 }
 function gap(a,b,labels){
  if(a===b)return t('Os dois totais são iguais.','Both totals are equal.');
  const delta=money.format(Math.abs(a-b)/100);
  return labels[a<b?0:1]+t(' custa ',' costs ')+delta+t(' a menos.',' less.');
 }
 const panel=document.querySelector('.np-price-gap');
 if(panel){
  const inputs=[...panel.querySelectorAll('input')],out=panel.querySelector('output');
  const names=inputs.map(x=>x.dataset.model);
  let measured=false;
  function render(){
   const values=inputs.map(x=>cents(x.value));
   inputs.forEach((field,i)=>field.setAttribute('aria-invalid',String(!!field.value.trim()&&values[i]===null)));
   if(inputs.some((x,i)=>x.value.trim()&&values[i]===null)){
    out.textContent=t('Use um preço como 149,90.','Enter a price such as 149.90.');
   }else if(values.includes(null)){
    out.textContent=t('Preencha os dois totais.','Enter both totals.');
   }else{
    out.textContent=gap(...values,names);
    if(!measured){
     measured=true;
     window.gtag?.('event','shopping_calculation',{tool:'delivered_price_gap',market:br?'BR':'US'});
    }
   }
  }
  panel.addEventListener('input',render);
  panel.querySelector('button').onclick=()=>{
   for(const input of inputs)input.value='';
   render();inputs[0].focus();
  };
  panel.hidden=false;
 }
 const finder=document.querySelector('.np-guide-finder');
 if(finder){
  const input=finder.querySelector('input'),list=finder.querySelector('ul'),status=finder.querySelector('span');
  const options=[...list.children];
  for(const option of options)option.dataset.key=shoppingKey(option.dataset.search);
  function show(){
   const words=shoppingTerms(input.value);
   let count=0;
   for(const option of options){
    option.hidden=!words.length||!shoppingMatch(option.dataset.key,words);
    if(!option.hidden)count++;
   }
   list.hidden=!count;
   status.textContent=!words.length?'':count?t('Guias encontrados · ','Matching guides · ')+count:
    t('Nenhum guia encontrado. Experimente uma marca ou categoria.','No guide found. Try a brand or category.');
  }
  input.addEventListener('input',show);
  show();finder.hidden=false;
 }
})();

// Reuse the original model rows, including disclosures and affiliate links.
(function(){
 'use strict';
 const br=document.documentElement.lang.toLowerCase().startsWith('pt');
 function track(action,id){
   (window.dataLayer=window.dataLayer||[]).push({event:'np_choice',market:br?'BR':'US',choice_action:action,choice_id:id});
 }
 const picker=document.querySelector('.np-priority');
 if(picker){
   const rows=[...document.querySelectorAll('#product-picks [data-model]')];
   const buttons=[...picker.querySelectorAll('button')];
   if(rows.length===2&&buttons.every(b=>rows.some(r=>r.dataset.model===b.value))){
     const result=picker.querySelector('output');
     for(const b of buttons)b.onclick=()=>{
       const active=b.getAttribute('aria-pressed')!=='true';
       for(const el of buttons)el.setAttribute('aria-pressed',String(active&&el===b));
       for(const row of rows)row.classList.toggle('np-match',active&&row.dataset.model===b.value);
       const row=rows.find(r=>r.dataset.model===b.value);
       result.textContent=active?row.querySelector('.quick-buy-name').textContent+' — '+b.dataset.why:'';
       if(active){
         track('priority',b.dataset.goal);
         if(row.getBoundingClientRect().bottom>innerHeight)row.scrollIntoView({block:'nearest'});
       }
     };
     picker.hidden=false;
   }
 }
 const finder=document.querySelector('.np-guide-finder');
 if(!finder)return;
 const input=finder.querySelector('input'), status=finder.querySelector('span');
 const groups=[...document.querySelectorAll('.pick-topic')];
 const models=groups.flatMap(group=>[...group.querySelectorAll('article')].map(card=>{
   const link=card.querySelector('.shop');
   return {card,id:link.dataset.productId,key:shoppingKey([
     group.querySelector('h2').textContent,card.querySelector('.item strong').textContent,
     link.dataset.store==='ml'?'Mercado Livre':'Amazon',card.querySelector('img')?.alt
   ].join(' '))};
 }));
 const clear=finder.querySelector('button');
 function filter(){
   const words=shoppingTerms(input.value);
   let count=0;
   for(const {card,key,id} of models){
     card.hidden=!shoppingMatch(key,words,id);
     if(!card.hidden)count++;
   }
   for(const group of groups){
     for(const grid of group.querySelectorAll('.choice-products')){
       grid.hidden=!grid.querySelector('article:not([hidden])');
     }
     for(const h of group.querySelectorAll('h3')){
       const grid=h.nextElementSibling;
       h.hidden=!!words.length&&(!grid?.matches('.choice-products')||grid.hidden);
     }
     group.hidden=!group.querySelector('article:not([hidden])');
   }
   document.getElementById('models').hidden=!!words.length;
   clear.hidden=!input.value;
   if(words.length)status.textContent=(br?'Produtos: ':'Products: ')+count+' · '+status.textContent;
 }
 input.addEventListener('input',filter);
 function search(value){
   input.value=value;input.dispatchEvent(new Event('input',{bubbles:true}));
 }
 clear.onclick=()=>{search('');input.focus()};
 for(const chip of finder.querySelectorAll('[data-filter]')){
   chip.onclick=()=>{search(chip.dataset.filter);track('filter',chip.dataset.filter)};
 }
 filter();
})();
