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
