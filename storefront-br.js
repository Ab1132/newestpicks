/* BR catalog. The server renders a usable first row and the featured strip. */
(function(){
'use strict';
const $=id=>document.getElementById(id);
const grid=$('br-grid'), track=$('strip-track'), detail=$('br-detail'), catalog=$('br-catalog');
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const discountOf=d=>d.discountExpiry&&Date.now()>=Date.parse(d.discountExpiry)?0:(d.discount||0);
const fields=['q','store','cat','budget','min','sort','priced'];
let rows=JSON.parse($('br-data').textContent), limit=12, fullBR=false, failedBR=false;
let onlySaved=false, saved=new Set(), listHash='#/', lastDetail='', timer;
try{saved=new Set(JSON.parse(localStorage.getItem('np_saved_br')||'[]'));}catch{}
const lookup=shoppingRow;
// Use Brazil's calendar day, not elapsed hours or the visitor's timezone.
function recordDay(d){
 const m=String(d.date||'').match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
 return m?Date.UTC(+m[3],+m[2]-1,+m[1]):NaN;
}
function recentBR(items,now=new Date()){
 const p=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now);
 const part=k=>Number(p.find(x=>x.type===k)?.value);
 const today=Date.UTC(part('year'),part('month')-1,part('day'));
 return items.filter(d=>d.price>0&&today-recordDay(d)>=0&&today-recordDay(d)<=7*86400000)
   .sort((a,b)=>recordDay(b)-recordDay(a));
}
function matchBR(items,f){
 const words=shoppingTerms(f.q);
 return items.filter(d=>(!onlySaved||saved.has(d.id))&&(!f.s||d.store===f.s)&&(!f.c||d.cat===f.c)&&
   (!f.p||(Number.isInteger(d.price)&&d.price>0&&d.price<=f.p*100))&&(!f.min||discountOf(d)>=f.min)&&
   (!f.priced||(Number.isInteger(d.price)&&d.price>0))&&
   shoppingMatch(shoppingRow(d),words,d.id));
}
/*SHOPPING_SEARCH*/
function refreshFacets(f){
 for(const [id,k] of [['store','s'],['cat','c'],['budget','p'],['min','min']]){
  const select=$(id);
  let pool=fullBR?matchBR(rows,{...f,[k]:null}):[];
  if($('sort').value==='recent')pool=recentBR(pool);
  for(const o of select.options){
   if(!o.dataset.label)o.dataset.label=o.textContent;
   const v=o.value;
   let n=pool.length;
   if(v)n=pool.reduce((sum,d)=>sum+Number(k==='s'?d.store===v:k==='c'?d.cat===v:
     k==='p'?Number.isInteger(d.price)&&d.price>0&&d.price<=Number(v)*100:discountOf(d)>=Number(v)),0);
   const label=o.dataset.label+' ('+(fullBR?n:'…')+')';
   if(o.textContent!==label)o.textContent=label;
  }
 }
}
function featuredDeals(items){return items.filter(d=>!/*BR_PICKS*/[].includes(d.id)&&d.affiliate===true&&d.price>0&&d.img).slice(0,15);}
const merchant=d=>d.store==='amazon'?'Amazon Brasil':'Mercado Livre';
function picture(d,large=false){
 const src=d.imgExpiry&&Date.parse(d.imgExpiry)<=Date.now()?'':d.img;
 return '<div class="photo">'+(src?'<img src="'+esc(src)+'" alt="'+esc(d.t)+'" loading="'+(large?'eager':'lazy')+'" width="320" height="320" decoding="async" referrerpolicy="no-referrer"'+(d.imgExpiry?' data-image-expiry="'+esc(d.imgExpiry)+'"':'')+'>':'')+
 '<span class="missing"'+(src?' hidden':'')+'>Foto não disponível</span></div>';
}
function purchase(d){
 const tag=d.affiliate?'sponsored nofollow noopener':'nofollow noopener';
 const label=d.store==='amazon'?'Ver na Amazon':'Ver no Mercado Livre';
 const expired=[d.priceExpiry,d.discountExpiry].some(x=>x&&Date.parse(x)<=Date.now());
 const price=expired?'<p>Conferir preço na loja</p>':d.priceHtml;
 return price+'<a class="buy merchant" href="'+esc(d.url)+'" target="_blank" rel="'+tag+'" data-product-id="'+esc(d.id)+'" data-store="'+esc(d.store)+'" data-affiliate="'+!!d.affiliate+'">'+label+' →</a><span class="paid">'+(d.affiliate?'Link de afiliado':'Link não remunerado')+'</span>';
}
function card(d){
 const id=esc(d.id),t=esc(d.t),href='#/produto/'+id;
 return '<article class="product" data-id="'+id+'" data-store="'+esc(d.store)+'" data-cat="'+esc(d.cat)+'"><div class="imagewrap"><a href="'+href+'" aria-label="'+t+'">'+picture(d)+'</a><button class="save" data-save="'+id+'" type="button" aria-label="Salvar '+t+'" aria-pressed="false">♡</button></div><div class="cardbody"><span class="tag">'+merchant(d)+'</span><a class="name" href="'+href+'">'+t+'</a>'+purchase(d)+'</div></article>';
}
function refreshSaved(){
 document.querySelectorAll('[data-save]').forEach(b=>{
  const on=saved.has(b.dataset.save);
  if(b.getAttribute('aria-pressed')!==String(on)){
   b.textContent=on?'♥':'♡';b.setAttribute('aria-pressed',String(on));
  }
 });
}
let frame=0;
function buttons(){
 if(frame)return;
 frame=requestAnimationFrame(()=>{
  frame=0;
  const atStart=track.scrollLeft<=2,atEnd=track.scrollLeft+track.clientWidth>=track.scrollWidth-2;
  $('strip-prev').disabled=atStart;$('strip-next').disabled=atEnd;
 });
}
const moreButton=$('load-more');
const autoMore='IntersectionObserver' in window ? new IntersectionObserver(entries=>{
 if(entries.some(entry=>entry.isIntersecting)&&fullBR&&!moreButton.hidden&&limit<300) appendBatch();
},{rootMargin:'600px 0px'}) : null;
let filteredRows=[];
function updateMore(){
 autoMore?.disconnect();
 moreButton.hidden=filteredRows.length<=limit;
 if(fullBR&&!moreButton.hidden&&limit<300)autoMore?.observe(moreButton);
}
function appendBatch(){
 const end=limit+24;
 grid.insertAdjacentHTML('beforeend',filteredRows.slice(limit,end).map(card).join(''));
 limit=end;
 $('count').textContent=Math.min(limit,filteredRows.length)+' de '+filteredRows.length+' produtos';
 updateMore();
}
function filter(){
 if(!detail.hidden)return;
 const f={q:$('q').value.trim(),s:$('store').value,c:$('cat').value,p:Number($('budget').value),min:Number($('min').value),priced:$('priced').checked};
 const sort=$('sort').value;
 let ds=matchBR(rows,f);
 refreshFacets(f);
 if(sort==='recent')ds=recentBR(ds);
 if(sort==='price-low')ds.sort((a,b)=>(a.price??Infinity)-(b.price??Infinity));
 if(sort==='price-high')ds.sort((a,b)=>(b.price||0)-(a.price||0));
 if(sort==='off')ds.sort((a,b)=>discountOf(b)-discountOf(a));
 if(sort==='savings')ds.sort((a,b)=>((b.reference||b.price||0)-(b.price||0))-((a.reference||a.price||0)-(a.price||0)));
 if(sort==='az')ds.sort((a,b)=>a.t.localeCompare(b.t,'pt-BR'));
 const home=(!location.hash||location.hash==='#/')&&!onlySaved&&!Object.values(f).some(Boolean)&&!sort;
 if(home){
  const shown=new Set(featuredDeals(rows).map(d=>d.id).concat(/*BR_PICKS*/[]));
  ds=ds.filter(d=>!shown.has(d.id));
 }
 grid.innerHTML=ds.slice(0,limit).map(card).join('');
 $('count').textContent=fullBR?(ds.length===1?'1 produto':ds.length?Math.min(limit,ds.length)+' de '+ds.length+' produtos':'0 produtos'):failedBR?'Catálogo indisponível. Tentando novamente…':'Carregando catálogo…';
 filteredRows=ds;
 updateMore();
 $('empty').hidden=!!ds.length||!fullBR;
 if(fullBR&&!ds.length)$('empty').textContent=onlySaved&&!saved.size?'Toque no coração de um produto para guardá-lo aqui.':sort==='recent'?'Nenhum registro dos últimos 7 dias com esses filtros. Escolha outra ordenação para ver registros anteriores.':'Nenhum resultado. Tente outro nome ou limpe os filtros.';
 const oldHeading=$('catalogo').querySelector('h1,h2');
 const heading=document.createElement(home?'h2':'h1');
 oldHeading.replaceWith(heading);
 heading.textContent=onlySaved?'Seus favoritos':f.q?'Resultados para “'+f.q+'”':f.c||'Amazon Brasil e Mercado Livre';
 $('brand-hero').hidden=!home;
 $('featured-strip').hidden=!home||!featuredDeals(rows).length;
 $('cupons').hidden=!home&&location.hash!=='#cupons';
 refreshSaved(); buttons();
 document.dispatchEvent(new CustomEvent('np:results',{detail:{total:ds.length,ready:fullBR}}));
}
function updateOptions(){
 for(const d of rows)d.searchKey=lookup(d);
 const categories=[...new Set(rows.map(d=>d.cat))];
 for(const cat of categories)if(![...$('cat').options].some(o=>o.value===cat))$('cat').add(new Option(cat,cat));
}
function route(){
 clearTimeout(timer);
 const hash=location.hash||'#/';
 if(hash==='#main'&&lastDetail){ $('main').tabIndex=-1;$('main').focus();return true; }
 const id=hash.startsWith('#/produto/')?hash.slice(10).split('?')[0]:'';
 catalog.hidden=!!id;detail.hidden=!id;
 if(id){
  $('brand-hero').hidden=true;$('featured-strip').hidden=true;
  const d=rows.find(x=>x.id===id);
  const back='<p class="crumb"><a href="'+esc(listHash)+'">← Voltar aos produtos</a></p>';
  if(d){
   // Do not compare unrelated items just because they share a broad department.
   const ignore=new Set(['para','com','sem','preto','branco','cinza','azul','preta','branca','kit','novo','original','mais','usb']);
   const terms=s=>shoppingTerms(s).filter(w=>w.length>=3&&!ignore.has(w)&&!/^[0-9]/.test(w));
   const wanted=new Set(terms(d.t)),seenImages=new Set([d.img]),seenNames=new Set([shoppingKey(d.t)]);
   const candidates=[];
   for(const item of rows){
    if(item.id===id||item.cat!==d.cat||!item.img||item.url===d.url)continue;
    const matches=[...new Set(terms(item.t))].filter(w=>wanted.has(w));
    if(!matches.length)continue;
    candidates.push({item,score:matches.length*4+Number(!!item.price)});
   }
   const next=[];
   for(const {item} of candidates.sort((a,b)=>b.score-a.score)){
    const name=shoppingKey(item.t);
    if(seenImages.has(item.img)||seenNames.has(name))continue;
    next.push(item);seenImages.add(item.img);seenNames.add(name);
    if(next.length===4)break;
   }
   detail.innerHTML=back+'<section class="panel detailgrid"><div>'+picture(d,true)+'</div><div><span class="tag">'+merchant(d)+'</span><h1>'+esc(d.t)+'</h1><p>Confira a versão, o vendedor e o frete para seu CEP.</p></div><aside>'+purchase(d)+'</aside></section>'+
    (next.length?'<h2>Compare em '+esc(d.cat)+'</h2><div class="grid">'+next.map(card).join('')+'</div>':'');
   refreshSaved();
  }else detail.innerHTML=back+'<p class="panel" role="status">'+(fullBR?'Este item não está disponível no catálogo.':failedBR?'Não foi possível carregar o produto. Tentando novamente…':'Carregando produto…')+'</p>';
  if(lastDetail!==id)window.scrollTo(0,0);
  lastDetail=id;
  return;
 }
 if(detail.firstChild)detail.replaceChildren();
 const [page,params='']=hash.split('?');
 onlySaved=page==='#/salvos';
 const qs=new URLSearchParams(params);
 for(const key of fields){
  const el=$(key);
  if(key==='priced')el.checked=qs.get(key)==='1';
  else{el.value=qs.get(key)||'';if(el.tagName==='SELECT'&&el.selectedIndex<0)el.value='';}
 }
 const returning=lastDetail&&hash===listHash;
 const previous=lastDetail;
 if(hash!==listHash)limit=12;
 listHash=hash;lastDetail='';
 filter();
 if(returning){
  const found=[...grid.children].find(c=>c.dataset.id===previous);
  if(found){found.scrollIntoView({block:'center'});return true;}
 }else if(page==='#/catalogo'&&params){
  requestAnimationFrame(()=>{if(location.hash===hash)$('catalogo').scrollIntoView({block:'start'});});
  return true;
 }else if(page==='#cupons')$('cupons').scrollIntoView({block:'start'});
}
function capture(){
 const params=new URLSearchParams();
 for(const id of fields){
  const v=id==='priced'?($(id).checked?'1':''):$(id).value.trim();
  if(v)params.set(id,v);
 }
 limit=12;
 listHash=(onlySaved?'#/salvos':'#/catalogo')+(params.size?'?'+params:'');
 if(!detail.hidden){lastDetail='';location.hash=listHash;return;}
 history.replaceState(history.state,'',location.pathname+location.search+listHash);
 filter();
}
function runSearch(){
 clearTimeout(timer);capture();
 document.activeElement?.blur();
 requestAnimationFrame(()=>$('catalogo').scrollIntoView({block:'start'}));
}
function valid(d){
 if(!d||!/^[-\w]{1,80}$/.test(d.id)||!d.img||!d.t||typeof d.priceHtml!=='string')return false;
 try{
  const u=new URL(d.url);
  return u.protocol==='https:'&&(d.store==='amazon'?u.hostname==='www.amazon.com.br'&&u.searchParams.get('tag')==='newestpicks-20':
    d.store==='ml'&&(u.hostname==='meli.la'||u.hostname==='mercadolivre.com.br'||u.hostname.endsWith('.mercadolivre.com.br')));
 }catch{return false;}
}
async function loadBR(){
 try{
  const response=await fetch('/br/catalog-lite.json',{cache:'no-cache'});
  if(!response.ok)throw Error('catalog');
  const data=await response.json();
  if(!Array.isArray(data)||!data.length||!data.every(valid))throw Error('snapshot');
  rows=data;fullBR=true;failedBR=false;
  updateOptions();
  const picks=featuredDeals(rows);
  if(picks.map(d=>d.id).join()!==Array.from(track.children,x=>x.dataset.id).join())track.innerHTML=picks.map(card).join('');
  if(!detail.hidden)route();else filter();
  document.dispatchEvent(new Event('np:catalog'));
 }catch(e){
  failedBR=true;
  if(!detail.hidden)route();else filter();
  setTimeout(loadBR,15000);
 }
}
moreButton.onclick=appendBatch;
$('strip-prev').onclick=()=>window.npAnimateStrip(-1);
$('strip-next').onclick=()=>window.npAnimateStrip(1);
track.addEventListener('scroll',buttons,{passive:true});
window.addEventListener('resize',buttons);
$('q').addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(capture,160);});
$('q').form.addEventListener('submit',e=>{e.preventDefault();runSearch();});
for(const key of fields.slice(1))$(key).addEventListener('change',capture);
$('reset').onclick=()=>{
 for(const key of fields)if(key==='priced')$(key).checked=false;else $(key).value='';
 onlySaved=false;runSearch();
};
document.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-save]');
 if(b){
  const id=b.dataset.save;
  if(saved.has(id))saved.delete(id);else saved.add(id);
  try{localStorage.setItem('np_saved_br',JSON.stringify([...saved]));}catch{}
  refreshSaved();if(onlySaved)filter();return;
 }
 if(!ev.target.closest('a,button,input,select,label')){
  const c=ev.target.closest('article.product[data-id]');if(c)location.hash='/produto/'+c.dataset.id;
 }
});
document.addEventListener('error',ev=>{
 const i=ev.target;
 if(i.tagName==='IMG'&&i.closest('.photo')){
  i.hidden=true;i.removeAttribute('src');const m=i.parentElement.querySelector('.missing');if(m)m.hidden=false;
 }
},true);
function expire(){
 document.querySelectorAll('img[data-image-expiry]').forEach(i=>{
  if(Date.now()>=Date.parse(i.dataset.imageExpiry)){
   i.hidden=true;i.removeAttribute('src');const m=i.parentElement.querySelector('.missing');if(m)m.hidden=false;
  }
 });
}
window.npBrowse=()=>({items:rows,ready:fullBR,shoppingKey,shoppingTerms,shoppingMatch,shoppingRow});
window.addEventListener('hashchange',()=>{const restored=route();if(!restored&&!lastDetail&&!['#cupons','#catalogo'].includes(location.hash))window.scrollTo(0,0);});
document.querySelector('.skiplink')?.addEventListener('click',ev=>{
 ev.preventDefault();$('main').tabIndex=-1;$('main').focus();$('main').scrollIntoView({block:'start'});
});
updateOptions();route();loadBR();expire();setInterval(expire,60000);
})();
