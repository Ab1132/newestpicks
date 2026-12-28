/* The preview works without JS. Search over every record, then fetch only matching cards. */
'use strict';
// Pure helpers are shared with the offline regression test.
function couponMatches(ids, index, terms, categories, category, until, now, past){
 return ids.filter(i=>(!category||categories[i]===category)&&(!terms.length||terms.every(k=>index[i].includes(k)))&&(!!until[i]&&until[i]<=now)===past);
}
function couponCatalogURL(br, term){
 const route=br?'/br/#/catalogo':'/#/all';
 const q=term.trim();
 return q?route+'?'+new URLSearchParams({q}):route;
}
if(typeof module!=='undefined'&&module.exports)module.exports={couponMatches,couponCatalogURL};
if(typeof document!=='undefined')(()=>{

 const br=document.documentElement.lang.toLowerCase()==='pt-br';
 const list=document.querySelector(br?'.br-coupon-cards':'#np-coupons .coupon-list');
 if(!list)return;
 const t=(pt,en)=>br?pt:en;
 const original=Array.from(list.querySelectorAll('article'));
 const section=document.querySelector('#np-coupons');
 const total=br?original.length:Number(section.dataset.count);
 const categories=br?[]:(section.dataset.categories||'').split(',');
 const categoryLabels={home:'Home & garden',kitchen:'Kitchen',beauty:'Beauty',tools:'Tools',electronics:'Electronics',toys:'Toys & games',fashion:'Fashion',pets:'Pets',auto:'Automotive',sports:'Sports & outdoors',baby:'Baby',office:'Office',grocery:'Grocery',other:'Other'};
 const controls=document.createElement('div'),more=document.createElement('button');
 controls.className='np-find';
 controls.innerHTML='<label for="np-coupon-q">'+t('Buscar por categoria ou código','Find a product, brand or code')+'</label><div><input type="search" id="np-coupon-q" maxlength="120" autocomplete="off"><button type="button">'+t('Limpar','Clear')+'</button></div><span role="status"></span>';
 const field=controls.querySelector('input'),status=controls.querySelector('span');
 let category=null;
 if(!br&&categories.length===total&&total){
  const categoryLabel=document.createElement('label');
  categoryLabel.htmlFor='np-coupon-category';categoryLabel.textContent='Category';
  category=document.createElement('select');category.id='np-coupon-category';
  category.add(new Option('All categories',''));
  for(const key of [...new Set(categories)].sort((a,b)=>(categoryLabels[a]||a).localeCompare(categoryLabels[b]||b))){
   category.add(new Option(categoryLabels[key]||key,key));
  }
  controls.insertBefore(categoryLabel,status);controls.insertBefore(category,status);
 }
 field.placeholder=t('Ex. cozinha, beleza, eletrônicos','Try headphones or a coupon code');
 more.type='button';more.className='np-next';more.hidden=true;
 list.before(controls);list.after(more);
 const normalize=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 const cached=new Map();
 function get(key){
  if(!cached.has(key))cached.set(key,fetch('/coupon-pages/'+key+'.json').then(r=>{
   if(!r.ok)throw Error('coupons');return r.json();
  }).catch(e=>{cached.delete(key);throw e;}));
  return cached.get(key);
 }
 let pageSize=br?24:48,limit=pageSize,revision=0,timer;
 let index=br?original.map(n=>normalize(n.innerText+' '+(n.querySelector('[data-br-reveal]')?.dataset.brReveal||''))):null;
 const until=br?original.map(n=>Number(n.querySelector('[data-until]')?.dataset.until||0)):
  document.querySelector('#np-coupons').dataset.deadlines.split(',').map(Number);
 const switcher=document.createElement('button');
 switcher.type='button';switcher.className='np-archive';
 controls.append(switcher);
 const params=new URLSearchParams(location.hash.slice(1));
 field.value=(params.get('q')||'').slice(0,120);
 if(category&&[...category.options].some(o=>o.value===params.get('cat')))category.value=params.get('cat');
 let past=params.get('history')==='1';
 const all=Array.from({length:total},(_,i)=>i);
 const nodes=new Map(original.map((n,i)=>[i,n]));
 const other=document.createElement('p');
 other.className='np-other';other.hidden=true;
 list.after(other);
 const catalog=document.createElement('a');
 other.append(catalog);
 function archiveNote(card,ended){
  let notice=card.querySelector('.np-past-notice');
  if(ended&&!notice){
   notice=document.createElement('strong');notice.className='np-past-notice';
   notice.textContent=t('Histórico · prazo informado encerrado','Past the reported end date');
   card.querySelector('.br-coupon-info,.coupon-meta')?.prepend(notice);
   const reveal=card.querySelector('[data-br-reveal],[data-coupon-code]');
   if(reveal){
    const record=document.createElement('details'),label=document.createElement('summary'),code=document.createElement('code');
    record.className='np-coupon-history';
    label.textContent=t('Consultar código anterior','See past code');
    code.textContent=reveal.dataset.brReveal||reveal.dataset.couponCode;
    record.append(label,code);reveal.replaceWith(record);
   }
   const store=card.querySelector('.coupon-actions a.button,.br-coupon-open');
   if(store)store.textContent=t('Consultar na Amazon','View on Amazon');
  }
 }
 async function render(){
  const id=++revision,keys=normalize(field.value.trim()).split(/\s+/).filter(Boolean);
  more.disabled=true;status.textContent=t('Buscando…','Searching…');
  try{
   if(keys.length&&!index)index=(await get('index')).map(normalize);
   if(id!==revision)return;
   const now=Date.now()/1000;
   const ended=i=>!!until[i]&&until[i]<=now;
   const chosen=category?.value||'';
   const found=couponMatches(all,index,keys,categories,chosen,until,now,past);
   const otherCount=couponMatches(all,index,keys,categories,chosen,until,now,!past).length;
   switcher.hidden=!otherCount&&!past;
   switcher.textContent=(past?t('Voltar aos cupons','Back to coupon reports'):t('Ver histórico','View past codes'))+' ('+otherCount+')';
   const badge=document.querySelector('.br-coupon-total');
   if(badge)badge.textContent=(past?'Histórico · ':'Cupons informados · ')+found.length;
   other.hidden=!!found.length||past;
   catalog.href=couponCatalogURL(br,field.value);
   catalog.textContent=keys.length?t('Buscar nos produtos','Search the product catalog'):t('Ver produtos','Shop all products');
   const visible=found.slice(0,limit);
   const missing=visible.filter(i=>!nodes.has(i));
   const pages=[...new Set(missing.map(i=>Math.floor(i/48)))];
   await Promise.all(pages.map(async page=>{
    const cards=await get(page);
    if(id!==revision)return;
    const tmpl=document.createElement('template');
    for(const i of missing)if(Math.floor(i/48)===page){
     tmpl.innerHTML=cards[i%48];nodes.set(i,tmpl.content.firstElementChild);
    }
   }));
   if(id!==revision)return;
   visible.forEach(i=>archiveNote(nodes.get(i),ended(i)));
   if(past)list.setAttribute('data-history','');
   else list.removeAttribute('data-history');
   list.replaceChildren(...visible.map(i=>nodes.get(i)));
   status.textContent=found.length?visible.length+t(' de ',' of ')+found.length+t(' cupons',' coupons'):t('Nenhum cupom encontrado. Limpe a busca ou tente outra palavra.','No matches. Clear your search or try another word.');
   if(past)status.textContent=t('Histórico de cupons · ','Past codes · ')+visible.length+t(' de ',' of ')+found.length;
   if(!keys.length&&!past&&!found.length)status.textContent=t('Sem novos cupons informados.','No new coupon reports.');
   more.textContent=t('Ver mais cupons','Show more coupons');more.hidden=found.length<=limit;more.disabled=false;
  }catch{
   if(id!==revision)return;
   list.replaceChildren();
   status.textContent=t('Não foi possível atualizar a lista.','Could not update these results.');
   more.textContent=t('Tentar novamente','Retry');more.hidden=false;more.disabled=false;
  }
 }
 switcher.onclick=()=>{clearTimeout(timer);past=!past;limit=pageSize;render();};
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)render();});
 field.addEventListener('input',()=>{revision++;clearTimeout(timer);limit=pageSize;timer=setTimeout(render,240);});
 controls.querySelector('button').onclick=()=>{clearTimeout(timer);field.value='';if(category)category.value='';field.focus();limit=pageSize;render();};
 category?.addEventListener('change',()=>{clearTimeout(timer);limit=pageSize;render();});
 more.onclick=async()=>{const n=list.children.length;limit=Math.max(limit,n+pageSize);await render();list.children[n]?.querySelector('a,button')?.focus({preventScroll:true});};
 function rollover(){
  const now=Date.now(),next=until.reduce((n,end)=>end*1000>now?Math.min(n,end*1000):n,Infinity);
  if(Number.isFinite(next))setTimeout(()=>{render();rollover();},Math.min(86400000,next-now+100));
 }
 render();rollover();
})();
