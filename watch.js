(()=>{
 const strip=document.getElementById('featured-strip');
 if(!strip)return;
 const br=location.pathname.startsWith('/br'),t=(pt,en)=>br?pt:en;
 const prefix=br?'/br/':'/',key='np_watch_v1'+prefix;
 const money=new Intl.NumberFormat(t('pt-BR','en-US'),{style:'currency',currency:t('BRL','USD')});
 const fmt=n=>money.format(n/100);
 let saved={},items={},ready=false;
 try{saved=JSON.parse(localStorage.getItem(key)||'{}')||{}}catch{}
 const host=document.createElement('div');
 strip.before(host);
 const root=host.attachShadow({mode:'open'});
 root.innerHTML='<style>:host{display:block;max-width:1180px;margin:10px auto;padding:0 12px;color:#153e33;font:15px/1.5 system-ui}details{background:#eff7f1;border:1px solid #bed7c8;border-radius:14px;padding:12px 16px}summary{cursor:pointer;font-weight:700}button,input,select{font:inherit;border:1px solid #81a998;border-radius:9px;padding:10px;box-sizing:border-box;max-width:100%}button{cursor:pointer;color:white;background:#075f50}form{display:flex;gap:8px;flex-wrap:wrap}select{width:100%}input{flex:1;min-width:120px}a{color:#075f50;font-weight:650}li{margin:8px 0;overflow-wrap:anywhere}li button{padding:5px 10px;margin-left:8px}ul,ol{padding-left:20px}strong{color:#07643e}</style><details><summary></summary><p></p><form><input type="search"><select required></select><button disabled></button></form><div role="status"></div><ul></ul><section></section></details>';
 const el=q=>root.querySelector(q),q=el('input'),list=el('select'),status=el('[role=status]');
 const label=t('Alertas de preço','Price alerts');
 el('summary').textContent=label;
 el('p').textContent=t('Salve o preço registrado. Ao voltar a esta página neste navegador, você verá se surgiu um registro menor. Confira o preço atual na loja.','Save a recorded price. On your next visit in this browser, check for lower observations. Confirm current prices at the store.');
 q.placeholder=t('Buscar pelo nome do produto','Search by product name');
 q.setAttribute('aria-label',q.placeholder);list.setAttribute('aria-label',t('Escolha um produto','Select a product'));
 el('button').textContent=t('Acompanhar','Track price');
 function link(id,name){
  const a=document.createElement('a');a.href=prefix+(br?'#/produto/':'#/deal/')+encodeURIComponent(id);a.textContent=name;return a;
 }
 function save(next){
  try{localStorage.setItem(key,JSON.stringify(next));saved=next;render()}
  catch{status.textContent=t('Armazenamento local indisponível.','Local storage unavailable.')}
 }
 function render(){
  const ul=el('ul');ul.replaceChildren();let drops=0;
  for(const [id,[name,price,date]] of Object.entries(saved)){
   const li=document.createElement('li'),remove=document.createElement('button'),now=items[id];
   li.append(link(id,name),' · '+fmt(price)+' ('+date+')');
   if(now&&now[2]>date){
    const change=document.createElement('strong');
    change.textContent=' → '+fmt(now[1])+' ('+now[2]+')';
    if(now[1]<price){drops++;change.textContent+=' ↓ '+fmt(price-now[1])}
    li.append(change);
   }else if(!now)li.append(t(' · Sem registro disponível',' · No record available'));
   remove.textContent=t('Remover','Remove');remove.onclick=()=>{const next={...saved};delete next[id];save(next)};
   li.append(remove);ul.append(li);
  }
  el('summary').textContent=label+(drops?' · ↓ '+drops:t(' · Acompanhar um produto',' · Track a product'))+(el('section ol')?t(' · Mais clicados',' · Most clicked'):'');
 }
 function filter(){
  const norm=x=>x.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const words=norm(q.value).trim().split(/\s+/);
  list.replaceChildren(new Option(t('Selecione um produto','Select a product'),''));
  for(const [id,[name,cents,day]] of Object.entries(items)){
   const title=norm(name+' '+id);
   if(words.every(w=>title.includes(w)))list.add(new Option(name+' · '+fmt(cents)+' · '+day,id));
   if(list.length>80)break;
  }
  status.textContent=list.length===1?t('Nenhum registro encontrado.','No matches.'):'';
 }
 q.oninput=filter;
 el('form').onsubmit=e=>{
  e.preventDefault();const id=list.value;if(!items[id])return;
  if(saved[id]){status.textContent=t('Já está na lista.','Already tracked.');return}
  status.textContent='';save({...saved,[id]:items[id]});
 };
 async function load(){
  if(ready)return;ready=true;
  try{
   const data=await (await fetch(prefix+'watch.json',{cache:'no-cache'})).json();
   items=data.items;filter();render();el('button').disabled=false;
   if(data.top.length&&Date.now()-Date.parse(data.end)<10*86400000){
    const ol=document.createElement('ol'),head=document.createElement('h3');
    head.textContent=t('Mais clicados entre os destaques · 7 dias até ','Most clicked among our picks · 7 days through ')+data.end;
    for(const [id,name,n] of data.top){const li=document.createElement('li');li.append(link(id,name),' · '+n);ol.append(li)}
    el('section').append(head,ol);
    el('summary').textContent+=t(' · Mais clicados',' · Most clicked');
   }
  }catch{ready=false;status.textContent=t('Feche e abra para tentar novamente.','Close and reopen to retry.')}
 }
 el('details').ontoggle=()=>{if(el('details').open)load()};
 if(Object.keys(saved).length||document.querySelector('script[data-top]'))load();
 const sync=()=>{host.style.display=strip.hidden?'none':'block'};
 new MutationObserver(sync).observe(strip,{attributes:true,attributeFilter:['hidden']});sync();
})();
