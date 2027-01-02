// Private amounts stay in memory. Only validated product IDs persist or travel in a link.
(function(){
'use strict';
const valid=id=>typeof id==='string'&&/^[A-Za-z0-9_-]{3,42}$/.test(id);
const clean=ids=>Array.isArray(ids)?[...new Set(ids.filter(valid))].slice(0,3):[];
const bucket=id=>[...id].reduce((n,c,i)=>n+(i+1)*c.charCodeAt(0),0)%96;
function cents(raw,br){
 let s=raw.trim().replace(br?/^R\$\s*/i:/^\$\s*/,'');
 if(br&&/^\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?$/.test(s))s=s.replaceAll('.','');
 if(!br&&/^\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?$/.test(s))s=s.replaceAll(',','');
 if(!/^\d{1,7}([,.]\d{1,2})?$/.test(s))return null;
 return Math.round(Number(s.replace(',','.'))*100);
}
function total([price,shipping,off],br){
 const p=cents(price,br),s=cents(shipping.trim()||'0',br),d=cents(off.trim()||'0',br);
 return p&&s!==null&&d!==null&&p+s>d&&p>=d?p+s-d:null;
}
if(typeof module!=='undefined'&&module.exports){module.exports={cents,total,clean,bucket};return}
const br=location.pathname.startsWith('/br/'),prefix=br?'/br/':'/',key='np_compare_v1_'+(br?'br':'us');
const t=(pt,en)=>br?pt:en;
const fmt=new Intl.NumberFormat(t('pt-BR','en-US'),{style:'currency',currency:t('BRL','USD')});
const money=v=>fmt.format(v/100);
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
let ids=[],revision=0,shared=false;
try{ids=clean(JSON.parse(localStorage.getItem(key)))}catch{}
const sharedIds=clean((new URLSearchParams(location.search).get('compare')||'').split(','));
if(sharedIds.length){ids=sharedIds;shared=true}
const drafts=new Map(),cache=new Map();
function lookup(id){
 const file=prefix+'compare-data/'+bucket(id)+'.json';
 if(!cache.has(file))cache.set(file,fetch(file).then(r=>{
   if(!r.ok)throw Error('lookup');
   return r.json();
 }).catch(e=>{cache.delete(file);throw e}));
 return cache.get(file).then(rows=>Object.hasOwn(rows,id)?rows[id]:null);
}
const dock=document.createElement('button'),box=document.createElement('dialog');
dock.type='button';dock.className='nc-dock';dock.hidden=true;
box.className='nc-dialog';box.setAttribute('aria-labelledby','nc-title');
document.body.append(dock,box);
function event(action){
 window.gtag?.('event','np_compare_'+action,{item_count:ids.length,market:br?'BR':'US'});
}
function paint(){
 dock.hidden=!ids.length;
 dock.textContent=t('Comparar','Compare')+'  '+ids.length+'/3  ↗';
 document.querySelectorAll('button[data-nc]').forEach(b=>{
   const active=ids.includes(b.dataset.nc);
   b.setAttribute('aria-pressed',String(active));
   b.textContent=active?t('✓ Na comparação','✓ Added'):t('＋ Comparar','＋ Compare');
 });
}
function update(next){
 ids=clean(next);
 if(!shared)try{localStorage.setItem(key,JSON.stringify(ids))}catch{}
 paint();
 if(box.open){if(ids.length)openBox();else box.close()}
}
function remove(id){drafts.delete(id);update(ids.filter(i=>i!==id))}
function bind(el,id){
 if(!valid(id)||el.querySelector('[data-nc]'))return;
 const btn=document.createElement('button');
 btn.type='button';btn.className='nc-add';btn.dataset.nc=id;
 btn.onclick=e=>{
  e.stopPropagation();
  if(ids.includes(id)){remove(id);return}
  if(ids.length===3){openBox(true);return}
  update(ids.concat(id));event('add');
 };
 el.append(btn);
}
const targets='article.product,.np-spot-card,.np-product-action,.np-offer .np-find-actions,article.find-card,article.shop-product,.choice-products article,.quick-buy-row[data-model],.detailgrid';
function attach(el){
 const a=el.querySelector('[data-product-id]'),detail=el.querySelector('a[href^="/product/"]');
 const id=el.dataset.findId||el.dataset.model||el.dataset.npFindProduct||el.dataset.id||
   el.dataset.productRoute?.split('/').pop()||el.querySelector('[data-save]')?.dataset.save||a?.dataset.productId||
   detail?.getAttribute('href').split('/')[2]?.toUpperCase()||
   (el.matches('.np-product-action')?location.pathname.split('/')[2]?.toUpperCase():null)||
   (el.matches('.detailgrid')?location.hash.split('/')[2]?.split('?')[0]:null);
 bind(el.querySelector('.cardbody,.find-content,.pick-bottom,.quick-action,.shop-product-copy,aside')||el,id);
}
function setup(){
 document.querySelectorAll(targets).forEach(attach);
 paint();
}
setup();
// A single action for a matching pair. Do not replace a shopper's existing selection.
const pair=document.querySelector('#product-picks')||
 (document.querySelector('.reading')&&!document.querySelector('.np-voltage')?document.querySelector('.choice-products'):null);
if(pair){
 const models=clean([...pair.querySelectorAll('[data-nc]')].map(b=>b.dataset.nc));
 if(models.length===2){
  const shortcut=document.createElement('button');
  shortcut.type='button';shortcut.className='nc-pair';
  shortcut.textContent=t('Comparar estes dois com frete','Compare these two with shipping');
  shortcut.onclick=()=>{
   const merged=[...new Set([...ids,...models])];
   if(merged.length>3){openBox(true);return}
   update(merged);event('pair');openBox();
  };
  pair.after(shortcut);
  const oldGap=document.querySelector('.np-price-gap');
  if(oldGap)oldGap.hidden=true;
 }
}
let pending=false;
new MutationObserver(changes=>{
 if(pending)return;
 if(!changes.some(c=>[...c.addedNodes].some(n=>n.nodeType===1&&(n.matches(targets)||n.querySelector(targets)))))return;
 pending=true;requestAnimationFrame(()=>{pending=false;setup()});
}).observe(document.body,{subtree:true,childList:true});
function line(id,d){
 const removeBtn='<button type="button" data-drop="'+id+'">'+t('Remover','Remove')+' ×</button>';
 if(!d)return '<section>'+removeBtn+'<p>'+t('Item indisponível','Item unavailable')+' · '+esc(id)+'</p></section>';
 const brand=d.store==='ml'?'Mercado Livre':t('Amazon Brasil','Amazon');
 const photo=d.img&&(!d.expires||Date.parse(d.expires)>Date.now())?'<img alt="" referrerpolicy="no-referrer" src="'+esc(d.img)+'">':'';
 const past=d.cents?t('Registro de ','Recorded ')+esc(d.date)+(d.conditional?t(' com cupom',' with code'):'')+' · '+money(d.cents):t('Sem preço registrado','No recorded price');
 const values=drafts.get(id)||['','',''];
 const fields=[t('Preço','Price'),t('Frete e taxas','Shipping & tax'),t('Desconto','Discount')].map((v,i)=>
   '<label>'+v+'<input type="text" inputmode="decimal" autocomplete="off" maxlength="16" placeholder="'+(i?'0':t('R$','$'))+'" value="'+esc(values[i])+'"></label>').join('');
 return '<section data-entry="'+id+'">'+removeBtn+photo+'<h3>'+esc(d.name)+'</h3><p>'+past+'</p>'+
  '<a class="nc-buy" href="'+esc(d.url)+'" data-product-id="'+id+'" data-affiliate="'+!!d.affiliate+'" data-store="'+d.store+'" target="_blank" rel="sponsored nofollow noopener">'+t('Ver na loja','Check price')+' · '+brand+' ↗</a>'+
  '<div>'+fields+'</div><output></output></section>';
}
let measured=false;
function recalc(){
 const entries=[...box.querySelectorAll('[data-entry]')];
 const values=entries.map(el=>{
  const v=[...el.querySelectorAll('input')].map(f=>f.value);
  drafts.set(el.dataset.entry,v);
  const n=total(v,br);
  el.querySelector('output').textContent=n?'Total · '+money(n):v.some(Boolean)?t('Confira os valores','Check amounts'):t('Digite o preço','Enter a price');
  el.classList.remove('nc-best');
  return n;
 });
 const result=box.querySelector('.nc-result');
 result.textContent='';
 if(values.length<2||values.length!==ids.length||values.some(x=>!x))return;
 if(!measured){event('calculated');measured=true}
 const sorted=values.slice().sort((a,b)=>a-b),diff=sorted[1]-sorted[0];
 entries.forEach((el,i)=>el.classList.toggle('nc-best',values[i]===sorted[0]));
 result.textContent=diff?t('Menor total de ','Lowest total of ')+money(sorted[0])+t(' · economia de ',' · save ')+money(diff)+t(' sobre o segundo menor.',' vs. the next lowest.'):t('Empate no menor total de ','Tie for lowest total at ')+money(sorted[0]);
}
async function openBox(full=false){
 const rev=++revision;
 box.innerHTML='<div class="nc-top"><h2 id="nc-title">'+t('Comparar produtos','Compare products')+'</h2><button type="button" data-close>'+t('Fechar','Close')+' ×</button></div><div class="nc-inner"><p class="nc-note"></p><div class="nc-list"></div><p role="status" class="nc-result"></p><div class="nc-end"></div></div>';
 const note=box.querySelector('.nc-note'),end=box.querySelector('.nc-end');
 note.textContent=t('Carregando…','Loading…');
 box.querySelector('[data-close]').onclick=()=>box.close();
 if(!box.open)box.showModal();
 if(shared)event('shared_open');else event('open');
 try{
  const data=await Promise.all(ids.map(lookup));
  if(rev!==revision||!box.open)return;
  note.textContent=(full?t('Remova um item para incluir outro. ','Remove an item to add another. '):ids.length===1?t('Feche e adicione outro produto. ','Close and add another product. '):'')+
   t('Use os valores atuais da loja. Os registros são históricos. Podemos receber comissão.','Enter current store prices. Records are historical. We may earn a commission.');
  const list=box.querySelector('.nc-list');
  list.innerHTML=ids.map((id,i)=>line(id,data[i])).join('');
  list.oninput=recalc;
  list.querySelectorAll('[data-drop]').forEach(b=>b.onclick=()=>remove(b.dataset.drop));
  recalc();
  end.innerHTML='<button type="button" data-share>'+t('Copiar link dos produtos','Copy product list link')+'</button><button type="button" data-clear>'+t('Limpar lista','Clear list')+'</button><small>'+t('O link não inclui os valores digitados.','The link excludes your entered prices.')+'</small>';
  end.querySelector('[data-clear]').onclick=()=>{drafts.clear();update([])};
  end.querySelector('[data-share]').onclick=async()=>{
   const url=location.origin+prefix+'?market='+t('br','us')+'&compare='+ids.join(',');
   try{await navigator.clipboard.writeText(url);end.querySelector('small').textContent=t('Link copiado','Link copied');event('copy')}
   catch{const input=document.createElement('input');input.readOnly=true;input.value=url;end.append(input);input.select()}
  };
 }catch{
  note.textContent=t('Falha ao carregar os dados. ','Could not load products. ');
  const retry=document.createElement('button');retry.textContent=t('Tentar novamente','Retry');retry.onclick=()=>openBox();end.append(retry);
 }
}
dock.onclick=()=>openBox();
if(shared)openBox();
})();

(function(){
 if(typeof document==="undefined")return;
 const form=document.getElementById('nc-shop');
 if(!form)return;
 const {cat,budget}=form.elements;
 const br=location.pathname.startsWith('/br/');
 function adjust(){
  const caps=cat.selectedOptions[0].dataset.caps?.split(',');
  for(const option of budget.options)option.disabled=!!(caps&&option.value&&!caps.includes(option.value));
  if(budget.selectedOptions[0]?.disabled)budget.value='';
 }
 cat.onchange=adjust;adjust();
 form.onsubmit=e=>{
  e.preventDefault();
  const params=new URLSearchParams();
  if(cat.value)params.set('cat',cat.value);
  if(budget.value)params.set('budget',budget.value);
  const route=(br?'#/catalogo':'#/all')+(params.size?'?'+params:'');
  window.gtag?.('event','np_shop_filter',{market:br?'BR':'US',category:cat.value,budget:budget.value});
  location.hash=route;
  requestAnimationFrame(()=>document.getElementById(br?'catalogo':'main')?.scrollIntoView({block:'start'}));
 };
 form.hidden=false;
})();
