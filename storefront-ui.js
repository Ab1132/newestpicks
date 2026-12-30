/* Search suggestions go to internal product details. The search form still works independently. */
(()=>{
 'use strict';
 const br=document.documentElement.lang.toLowerCase()==='pt-br';
 const t=(pt,en)=>br?pt:en;
 const main=document.getElementById('main'),form=document.getElementById('search');
 let expanded=false,pending=false;
 const mobile=matchMedia('(max-width:760px)');
 function filters(){
  const panel=document.getElementById('catalog-filters');
  if(!panel)return;
  const top=panel.querySelector('.filtertop h2');
  if(!top)return;
  let toggle=top.querySelector('.np-filter-toggle');
  if(!toggle){
   const title=document.createElement('span');title.className='np-filter-label';title.textContent=top.textContent;
   toggle=document.createElement('button');toggle.type='button';toggle.className='np-filter-toggle';
   toggle.textContent=t('Filtrar e ordenar','Filter & sort');
   toggle.addEventListener('click',()=>{expanded=!expanded;filters();});
   top.replaceChildren(title,toggle);
  }
  panel.classList.toggle('np-folded',!expanded&&mobile.matches);
  toggle.setAttribute('aria-expanded',String(expanded));
  if(!br){
   const priced=panel.querySelector('#priced');
   if(priced&&!priced.checked&&panel.querySelector('#offer option[value="deals"]:disabled'))priced.closest('label').hidden=true;
  }
 }
 filters();
 new MutationObserver(filters).observe(main,{childList:true});
 mobile.addEventListener('change',filters);
 document.addEventListener('np:catalog',filters);
 form.addEventListener('submit',()=>{pending=true;expanded=false;filters();},true);
 document.addEventListener('np:results',ev=>{
  if(!pending||!ev.detail.ready)return;
  pending=false;
  const n=ev.detail.total;
  window.gtag?.('event','np_search_results',{market:br?'BR':'US',result_range:!n?'zero':n<6?'1-5':n<21?'6-20':'21+'});
 });
 const currency=new Intl.NumberFormat(t('pt-BR','en-US'),{style:'currency',currency:t('BRL','USD')});
 const dateFormat=new Intl.DateTimeFormat(t('pt-BR','en-US'),{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
 const allForms=[form,document.querySelector('.np-float-form')].filter(Boolean);
 allForms.forEach((f,i)=>{
  const field=f.querySelector('input'),box=document.createElement('div');
  box.id='np-suggestions-'+i;box.className='np-suggestions';box.hidden=true;
  box.setAttribute('role','group');box.setAttribute('aria-label',t('Produtos e guias','Products and guides'));
  f.appendChild(box);field.setAttribute('aria-controls',box.id);
  let timer;
  function hide(){
   clearTimeout(timer);
   box.hidden=true;box.replaceChildren();
  }
  function show(){
   const data=window.npBrowse?.(),q=data?.shoppingKey?.(field.value)||'';
   if(q.length<2||document.activeElement!==field){hide();return;}
   const words=data.shoppingTerms(q);
   const suggestions=guideMatches(q);
   if(!words.length){hide();return;}
   const found=[],prefix=[];
   if(data.ready)for(const row of data.items){
    const key=data.shoppingRow(row);
    if(!data.shoppingMatch(key,words,row.id||row.asin)||!row.img||row.linkOnly||(row.imgExpiry&&Date.parse(row.imgExpiry)<=Date.now()))continue;
    (key.startsWith(q)?prefix:found).push(row);
    if(prefix.length===4)break;
   }
   box.replaceChildren();
   const suggested=suggestions[0];
   if(suggested){
    const link=guideLink(suggested,'suggestion');
    link.className='np-guide-match';
    link.textContent=t('Guia · ','Guide · ')+link.textContent;
    box.append(link);
   }
   if(!found.length&&!prefix.length){box.hidden=!suggested;return;}
   for(const p of prefix.concat(found).slice(0,4)){
    const a=document.createElement('a'),img=document.createElement('img'),name=document.createElement('span');
    img.alt='';img.width=44;img.height=44;img.src=p.img;img.referrerPolicy='no-referrer';
    name.textContent=p.t;
    const history=p.historicalPrice;
    if(!br&&history?.amountCents>0&&!history.code&&Number.isFinite(Date.parse(history.checkedAt))){
     const line=document.createElement('small');
     line.style.display='block';
     line.textContent='Past price '+currency.format(history.amountCents/100)+' · '+dateFormat.format(new Date(history.checkedAt));
     name.append(line);
    }else if(br&&p.price>0&&p.priceBasis!=='amazon_api'&&p.priceHtml){
     const day=p.priceHtml.match(/\b\d{2}\/\d{2}\/\d{4}\b/);
     if(day){
      const line=document.createElement('small');
      line.style.display='block';
      line.textContent='Registro de '+day[0]+' · '+currency.format(p.price/100);
      name.append(line);
     }
    }
    img.onerror=()=>{img.hidden=true};
    a.href=br?'#/produto/'+p.id:'#/deal/'+p.asin;
    a.append(img,name);box.append(a);
   }
   const button=document.createElement('button');
   button.type='button';button.textContent=t('Ver todos os resultados','Show all results')+' →';
   button.onclick=()=>f.requestSubmit();
   box.append(button);box.hidden=false;
  }
  field.addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(show,120);});
  field.addEventListener('focus',show);
  field.addEventListener('click',show);
  document.addEventListener('np:catalog',show);
  f.addEventListener('submit',hide);
  f.addEventListener('focusout',()=>setTimeout(()=>{if(!f.contains(document.activeElement))hide();},0));
  f.addEventListener('keydown',e=>{
   if(box.hidden)return;
   if(e.key==='Escape'){e.preventDefault();field.focus();hide();return;}
   if(!['ArrowDown','ArrowUp'].includes(e.key))return;
   const els=[field,...box.children],pos=els.indexOf(document.activeElement);
   e.preventDefault();els[(pos+(e.key==='ArrowDown'?1:-1)+els.length)%els.length].focus();
  });
  document.addEventListener('pointerdown',e=>{if(!f.contains(e.target))hide();});
  window.addEventListener('hashchange',hide);
  window.addEventListener('pageshow',hide);
  if(i===0)new MutationObserver(()=>{if(document.querySelector('.np-float-search:not([hidden])'))hide();}).observe(document.querySelector('.np-float-search')||f,{attributeFilter:['hidden']});
 });
 // Keep search terms local. Only expose links from the build's market-specific list.
 const guides=JSON.parse(document.getElementById('np-guide-list')?.textContent||'[]');
 const searchable=value=>window.npBrowse?.().shoppingTerms?.(value)||[];
 for(const g of guides)g.tokens=new Set(searchable([g.title,g.terms,...g.ids].join(' ')));
 function guideMatches(value){
  const words=searchable(value).filter(w=>!['vs','ou','or','vs.','versus'].includes(w));
  if(!words.some(w=>w.length>=3||/^\d+[a-z]+$/.test(w)))return [];
  return guides.filter(g=>words.every(w=>g.tokens.has(w))).slice(0,2);
 }
 function guideLink(g,source){
  const a=document.createElement('a');
  a.href=g.path;a.textContent=g.title+' →';
  a.addEventListener('click',()=>window.gtag?.('event','np_guide_open',{guide_path:g.path,market:br?'BR':'US',guide_source:source}));
  return a;
 }
 function relatedGuides(){
  const panel=document.getElementById('catalog-filters');
  const product=location.hash.match(/^#\/(?:deal|produto)\/([a-z0-9_-]+)(?:[?\/]|$)/i);
  const target=product?main.querySelector('.detailgrid'):panel;
  const previous=main.querySelector('.np-guide-shortcuts');
  if(!target||location.hash.startsWith('#/saved')||location.hash.startsWith('#/salvos')){
   previous?.remove();return;
  }
  const results=product?guides.filter(g=>g.ids.includes(product[1])).slice(0,2):guideMatches(document.getElementById('q')?.value||'');
  if(!results.length){previous?.remove();return;}
  const key=results.map(g=>g.path).join(' ');
  if(previous&&previous.dataset.paths===key&&target.nextElementSibling===previous)return;
  previous?.remove();
  const box=document.createElement('aside');
  box.className='np-guide-shortcuts';box.dataset.paths=key;
  const title=document.createElement('strong');
  title.textContent=t('Ajuda para escolher','Buying guides');
  box.append(title);
  for(const g of results)box.append(guideLink(g,product?'product':'search'));
  target.after(box);
 }
 if(guides.length){
  relatedGuides();
  document.addEventListener('np:results',()=>queueMicrotask(relatedGuides));
  document.addEventListener('np:catalog',relatedGuides);
  window.addEventListener('hashchange',()=>queueMicrotask(relatedGuides));
 }
 for(const photo of document.querySelectorAll('.pick-model img')){
  const fail=()=>photo.remove();
  if(photo.complete&&!photo.naturalWidth)fail();else photo.addEventListener('error',fail,{once:true});
 }
})();
