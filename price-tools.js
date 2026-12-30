/* Computations stay in the visitor's browser. No prices, quantities or search terms are logged. */
(()=>{
 'use strict';
 const form=document.getElementById('np-calculator');
 if(!form)return;
 const br=document.documentElement.lang==='pt-BR';
 const t=(pt,en)=>br?pt:en;
 const currency=n=>new Intl.NumberFormat(t('pt-BR','en-US'),{style:'currency',currency:t('BRL','USD'),maximumFractionDigits:n}).format;
 const money=currency(2),unit=currency(5);
 const result=form.querySelector('.np-results');
 function read(id,allowZero=false,whole=false){
  const input=document.getElementById('v-'+id);
  let raw=input.value.trim();
  if(br&&/^\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?$/.test(raw))raw=raw.replaceAll('.','');
  if(!br&&/^\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?$/.test(raw))raw=raw.replaceAll(',','');
  const val=/^\d+(?:[.,]\d{1,2})?$/.test(raw)?Number(raw.replace(',','.')):NaN;
  if(!Number.isFinite(val)||val>10000000||val<0||(!allowZero&&val===0)||(whole&&!Number.isInteger(val))){
   input.setAttribute('aria-invalid','true');
   throw Error(input.parentNode.firstChild.textContent+' — '+(whole?t('use um número inteiro positivo.','enter a positive whole number.'):allowZero?t('use zero ou um valor positivo.','enter zero or more.'):t('use um valor maior que zero.','enter a value greater than zero.')));
  }
  return val;
 }
 function coffee(){
  const cups=read('cups'),perDrink=read('perdrink',false,true);
  const pod=read('pack')/read('qty',false,true),a=pod*perDrink,b=read('bag')/read('weight')*read('dose');
  const diff=(a-b)*cups;
  return [Math.abs(diff)*30<.005?t('Custo mensal equivalente','Similar monthly cost'):
   (diff>0?t('Economia com o coado','Drip saves'):t('Economia com cápsulas','Pods save'))+' '+money(Math.abs(diff)*30)+t(' em 30 dias',' in 30 days'),
   [t('Período','Period'),t('Cápsulas','Pods'),t('Coado','Drip')],
   [[t('Xícara','Per cup'),money(a),money(b)],[t('Dia','Day'),money(a*cups),money(b*cups)],[t('30 dias','30 days'),money(a*cups*30),money(b*cups*30)],[t('Ano','Year'),money(a*cups*365),money(b*cups*365)]],
   t('Cada cápsula custa ','Each pod costs ')+unit(pod)+'. '+t('Diferença em 365 dias de ','365-day difference of ')+money(Math.abs(diff)*365)+'.'];
 }
 function compare(){
  const offer=k=>{
   const price=read(k+'price'),qty=read(k+'qty'),shipping=read(k+'ship',true),discount=read(k+'off',true);
   if(discount>price){
    document.getElementById('v-'+k+'off').setAttribute('aria-invalid','true');
    throw Error('Oferta '+k.toUpperCase()+' — o cupom não pode superar o preço do pacote.');
   }
   const total=Math.round((price+shipping-discount)*100)/100;
   return {total,each:total/qty};
  };
  const a=offer('a'),b=offer('b');
  const diff=a.each-b.each,delta=a.total-b.total;
  return [Math.abs(diff)<.000005?'Mesmo valor por unidade':'Oferta '+(diff<0?'A':'B')+' economiza '+unit(Math.abs(diff))+' por unidade',
   ['Custo','Oferta A','Oferta B'],[['Com frete',money(a.total),money(b.total)],['Por unidade',unit(a.each),unit(b.each)]],
   Math.abs(delta)<.005?'As duas custam o mesmo no caixa.':'No caixa, a oferta '+(delta<0?'A':'B')+' custa '+money(Math.abs(delta))+' a menos.'];
 }
 function update(){
  form.querySelectorAll('[aria-invalid]').forEach(x=>x.removeAttribute('aria-invalid'));
  try{
   const [title,headers,rows,note]=form.dataset.mode==='coffee'?coffee():compare();
   const tr=(row,tag)=>'<tr>'+row.map((s,i)=>'<'+(i?tag:'th')+'>'+s+'</'+(i?tag:'th')+'>').join('')+'</tr>';
   result.innerHTML='<h2>'+title+'</h2><table><thead>'+tr(headers,'th')+'</thead><tbody>'+rows.map(r=>tr(r,'td')).join('')+'</tbody></table><p>'+note+'</p>';
   return true;
  }catch(e){result.textContent=e.message;return false;}
 }
 let measured=false;
 form.addEventListener('input',update);
 form.addEventListener('change',event=>{if(update()&&event.isTrusted&&!measured&&window.gtag){measured=true;window.gtag('event','shopping_calculation',{tool:form.dataset.mode,market:br?'BR':'US'});}});
 form.addEventListener('reset',()=>setTimeout(update,0));
 form.addEventListener('submit',e=>{e.preventDefault();update();});
 update();
})();
