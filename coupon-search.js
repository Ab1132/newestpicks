/* The preview works without JS. Search over every record, then fetch only matching cards. */
(()=>{
 'use strict';
 const br=document.documentElement.lang.toLowerCase()==='pt-br';
 const list=document.querySelector(br?'.br-coupon-cards':'#np-coupons .coupon-list');
 if(!list)return;
 const t=(pt,en)=>br?pt:en;
 const original=Array.from(list.querySelectorAll('article'));
 const total=br?original.length:Number(document.querySelector('#np-coupons').dataset.count);
 const controls=document.createElement('div'),more=document.createElement('button');
 controls.className='np-find';
 controls.innerHTML='<label for="np-coupon-q">'+t('Buscar por categoria ou código','Find a product, brand or code')+'</label><div><input type="search" id="np-coupon-q" maxlength="120" autocomplete="off"><button type="button">'+t('Limpar','Clear')+'</button></div><span role="status"></span>';
 const field=controls.querySelector('input'),status=controls.querySelector('span');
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
 const all=Array.from({length:total},(_,i)=>i);
 const nodes=new Map(original.map((n,i)=>[i,n]));
 async function render(){
  const id=++revision,keys=normalize(field.value.trim()).split(/\s+/).filter(Boolean);
  more.disabled=true;status.textContent=t('Buscando…','Searching…');
  try{
   if(keys.length&&!index)index=(await get('index')).map(normalize);
   if(id!==revision)return;
   const found=keys.length?all.filter(i=>keys.every(k=>index[i].includes(k))):all;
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
   list.replaceChildren(...visible.map(i=>nodes.get(i)));
   status.textContent=found.length?visible.length+t(' de ',' of ')+found.length+t(' cupons',' coupons'):t('Nenhum cupom encontrado. Limpe a busca ou tente outra palavra.','No matches. Clear your search or try another word.');
   more.textContent=t('Ver mais cupons','Show more coupons');more.hidden=found.length<=limit;more.disabled=false;
  }catch{
   if(id!==revision)return;
   status.textContent=t('Não foi possível atualizar a lista.','Could not update these results.');
   more.textContent=t('Tentar novamente','Retry');more.hidden=false;more.disabled=false;
  }
 }
 field.addEventListener('input',()=>{revision++;clearTimeout(timer);limit=pageSize;timer=setTimeout(render,240);});
 controls.querySelector('button').onclick=()=>{clearTimeout(timer);field.value='';field.focus();limit=pageSize;render();};
 more.onclick=async()=>{const n=list.children.length;limit=Math.max(limit,n+pageSize);await render();list.children[n]?.querySelector('a,button')?.focus({preventScroll:true});};
 render();
})();
