/* Share only bounded numeric calculator inputs, by explicit visitor action.
   No analytics payload contains the inputs or the share URL. */
(function(){
'use strict';
const numeric=/^(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d{1,8}(?:[.,]\d{1,4})?)$/;
function valid(value,optional=false){
 return typeof value==='string'&&value.length<=14&&(optional&&value===''||numeric.test(value));
}
function decode(hash,key,fields){
 try{
  if(!hash.startsWith('#npcalc=')||hash.length>1200)return null;
  const data=JSON.parse(decodeURIComponent(hash.slice(8)));
  if(!Array.isArray(data)||data.length!==3||data[0]!==1||data[1]!==key||!Array.isArray(data[2]))return null;
  // The original six-field coffee calculator assumed one pod per drink.
  if(key==='coffee'&&fields.length===7&&data[2].length===6)data[2].push('1');
  if(data[2].length!==fields.length)return null;
  return data[2].every((v,i)=>fields[i].options?fields[i].options.includes(v):valid(v,fields[i].optional))?data[2]:null;
 }catch{return null}
}
function encode(key,fields,values){
 if(values.length!==fields.length||!values.every((v,i)=>fields[i].options?fields[i].options.includes(v):valid(v,fields[i].optional)))return '';
 return '#npcalc='+encodeURIComponent(JSON.stringify([1,key,values]));
}
if(typeof module!=='undefined'&&module.exports)module.exports={valid,decode,encode};
if(typeof document==='undefined')return;
const br=document.documentElement.lang==='pt-BR',t=(pt,en)=>br?pt:en;
const inputs=(form)=>Array.from(form.querySelectorAll('input[type=number],input[type=text]'));
const specs=[];
const sharedHash=window.npCalcShared||location.hash;
delete window.npCalcShared;
const basic=document.getElementById('np-calculator');
if(basic){
 const nodes=inputs(basic);
 if(basic.dataset.mode==='coffee')nodes.push(basic.querySelector('#v-perdrink'));
 specs.push({key:basic.dataset.mode,form:basic,nodes,anchor:basic.querySelector('.np-results'),live:true});
}
document.querySelectorAll('form[data-np-intent]').forEach(form=>specs.push({key:'intent-'+form.dataset.npIntent,form,nodes:inputs(form),anchor:form.querySelector('output'),live:true}));
for(const key of ['discount','unit']){
 const form=document.getElementById(key+'-form');
 if(!form)continue;
 const nodes=[document.getElementById('calc-currency'),...(key==='discount'?[document.getElementById('calc-model')]:[]),...form.querySelectorAll('input[type=number],select')];
 specs.push({key,form,nodes,anchor:document.getElementById(key+'-result'),live:false});
}
for(const spec of specs){
 const {key,form,nodes,anchor,live}=spec;
 if(!anchor||!nodes.length||nodes.some(n=>!n))continue;
 const fields=nodes.map(n=>n.tagName==='SELECT'?{options:Array.from(n.options,o=>o.value)}:{optional:n.id==='calc-list'});
 const values=()=>nodes.map(n=>n.value.trim());
 const restored=decode(sharedHash,key,fields);
 if(restored){
  // Currency affects the optional reference/model control; restore before prices.
  if(nodes[0].id==='calc-currency'){
   nodes[0].value=restored[0];
   nodes[0].dispatchEvent(new Event('change',{bubbles:true}));
  }
  if(nodes[1]?.id==='calc-model'){
   nodes[1].value=restored[0]==='USD'?restored[1]:'';
   nodes[1].dispatchEvent(new Event('change',{bubbles:true}));
  }
  nodes.forEach((n,i)=>{if((n.id!=='calc-model'||restored[0]==='USD')&&!(n.id==='calc-list'&&n.readOnly))n.value=restored[i]});
  if(live)form.dispatchEvent(new Event('input',{bubbles:true}));
  else form.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));
  // The fragment was stripped before GTM loads; retained values stay in this form.
 }
 const box=document.createElement('div');box.className='np-calc-share';
 const heading=document.createElement('strong');heading.textContent=t('Compartilhar esta comparação','Share this calculation');
 const copy=document.createElement('button');copy.type='button';copy.textContent=t('Copiar link com valores','Copy link with values');
 const wa=document.createElement('button');wa.type='button';wa.textContent='WhatsApp';
 const result=document.createElement('span');result.setAttribute('role','status');result.className='np-calc-share-status';
 const info=document.createElement('small');info.textContent=t('Inclui os números digitados. Envie somente se quiser compartilhá-los.','Includes your entered numbers. Share only if you want others to see them.');
 box.append(heading,copy,wa,info,result);anchor.after(box);
 if(restored)result.textContent=t('Valores do link carregados.','Shared values loaded.');
 function link(channel){
  const h=encode(key,fields,values());
  if(!h){result.textContent=t('Confira os números antes de compartilhar.','Check the numbers before sharing.');return ''}
  const url=new URL(location.pathname,location.origin);
  url.searchParams.set('utm_source',channel);url.searchParams.set('utm_medium','social_share');url.searchParams.set('utm_campaign','calculator');
  url.hash=h;return url.href;
 }
 function measure(channel){if(typeof window.gtag==='function')window.gtag('event','calculator_share',{tool:key,market:br?'BR':'US',channel});}
 copy.addEventListener('click',async()=>{
  const url=link('copy_link');if(!url)return;
  try{await navigator.clipboard.writeText(url);measure('copy_link');result.textContent=t('Link copiado!','Link copied!');}
  catch{
   const field=document.createElement('input');field.type='text';field.readOnly=true;field.value=url;field.setAttribute('aria-label',t('Link para copiar','Link to copy'));result.replaceChildren(field);field.focus();field.select();
  }
 });
 wa.addEventListener('click',()=>{
  const url=link('whatsapp');if(!url)return;
  measure('whatsapp');
  const text=t('Veja minha comparação no NewestPicks: ','See my calculation on NewestPicks: ')+url;
  const a=document.createElement('a');a.href='https://wa.me/?'+new URLSearchParams({text});a.target='_blank';a.rel='noopener noreferrer';a.click();
 });
}
})();
