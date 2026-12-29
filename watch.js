(()=>{
 const strip=document.getElementById('featured-strip');
 if(!strip)return;
 const br=location.pathname.startsWith('/br'),t=(pt,en)=>br?pt:en;
 const prefix=br?'/br/':'/',key='np_watch_v1'+prefix;
 const money=new Intl.NumberFormat(t('pt-BR','en-US'),{style:'currency',currency:t('BRL','USD')});
 const fmt=n=>money.format(n/100);
 let saved={},items={},ready=false,limit=80;
 const displayDate=day=>new Date(day+'T00:00:00Z').toLocaleDateString(t('pt-BR','en-US'),{timeZone:'UTC'});
 const norm=x=>x.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 function parseTarget(raw){
  const v=raw.trim();
  if(!v)return null;
  if(!/^[0-9]{1,7}([.,][0-9]{1,2})?$/.test(v))return NaN;
  const [a,b='']=v.split(/[.,]/);
  return (Number(a)*100+Number(b.padEnd(2,'0')))||NaN;
 }
 try{saved=JSON.parse(localStorage.getItem(key)||'{}')||{}}catch{}
 const params=new URLSearchParams(location.search);
 const requested=params.get('track'),openWatch=params.get('watch')==='1';
 const host=document.createElement('div');
 strip.before(host);
 const root=host.attachShadow({mode:'open'});
 root.innerHTML='<style>:host{display:block;max-width:1180px;margin:10px auto;padding:0 12px;color:#153e33;font:15px/1.5 system-ui}details{background:#eff7f1;border:1px solid #bed7c8;border-radius:14px;padding:12px 16px}summary{cursor:pointer;font-weight:700}button,input,select{font:inherit;border:1px solid #81a998;border-radius:9px;padding:10px;box-sizing:border-box;max-width:100%}button{cursor:pointer;color:white;background:#075f50}form{display:flex;gap:8px;flex-wrap:wrap}select{width:100%}input{flex:1;min-width:120px;width:100%}input[type=search]{flex-basis:100%}button,input,select{min-height:44px;font-size:16px}button:disabled{opacity:.65}button[type=button]{background:white;color:#075f50}li{border-top:1px solid #c6dbce;padding:10px 0}li button{margin-top:6px}div[role=status]{margin-top:8px}a{color:#075f50;font-weight:650}li{margin:8px 0;overflow-wrap:anywhere}li button{padding:5px 10px;margin-left:8px}ul,ol{padding-left:20px}strong{color:#07643e}</style><details><summary></summary><p></p><form><input type="search"><select required></select><button disabled></button></form><div role="status"></div><ul></ul><section></section></details>';
 const el=q=>root.querySelector(q),q=el('input'),list=el('select'),status=el('[role=status]');
 const label=t('Alertas de preço','Price alerts');
 el('summary').textContent=label;
 el('p').textContent=t('Salve o preço registrado. Ao voltar a esta página neste navegador, você verá se surgiu um registro menor. Confira o preço atual na loja.','Save a recorded price. On your next visit in this browser, check for lower observations. Confirm current prices at the store.');
 q.placeholder=t('Buscar pelo nome do produto','Search by product name');
 q.setAttribute('aria-label',q.placeholder);list.setAttribute('aria-label',t('Escolha um produto','Select a product'));
 el('button').textContent=t('Acompanhar','Track price');
 const submit=el('button'),goal=document.createElement('input'),more=document.createElement('button');
 goal.inputMode='decimal';
 goal.placeholder=t('Preço-alvo em R$ (opcional)','Target in USD (optional)');
 goal.setAttribute('aria-label',goal.placeholder);goal.maxLength=10;
 submit.before(goal);
 more.type='button';more.hidden=true;list.after(more);
 more.onclick=()=>{limit+=80;filter();list.focus()};
 list.onchange=()=>{
  const id=list.value,old=saved[id];
  goal.value=old?.[3]?(old[3]/100).toFixed(2).replace('.',t(',','.')):'';
  submit.textContent=old?t('Atualizar meta','Update target'):t('Acompanhar','Track price');
  status.textContent=old?t('Deixe a meta vazia para acompanhar qualquer queda.','Clear the target to track any drop.'):'';
 };
 function link(id,name){
  const a=document.createElement('a');a.href=prefix+(br?'#/produto/':'#/deal/')+encodeURIComponent(id);a.textContent=name;return a;
 }
 function save(next){
  try{localStorage.setItem(key,JSON.stringify(next));saved=next;render()}
  catch{status.textContent=t('Armazenamento local indisponível.','Local storage unavailable.')}
 }
 function render(){
  const ul=el('ul');ul.replaceChildren();let drops=0;
  for(const [id,[name,price,date,target]] of Object.entries(saved)){
   const li=document.createElement('li'),remove=document.createElement('button'),now=items[id];
   li.append(link(id,name),' · '+fmt(price)+' ('+displayDate(date)+')');
   if(target)li.append(t(' · Meta ',' · Target ')+fmt(target));
   if(now&&now[2]>date){
    const change=document.createElement('strong');
    change.textContent=' → '+fmt(now[1])+' ('+displayDate(now[2])+')';
    if(now[1]<price)change.textContent+=' ↓ '+fmt(price-now[1]);
    if(target?now[1]<=target:now[1]<price){
     drops++;
     if(target)change.textContent+=t(' · Meta atingida',' · Target reached');
    }
    li.append(change);
   }else if(now&&target&&now[1]<=target)li.append(t(' · Registro dentro da meta',' · Record meets target'));else if(!now)li.append(t(' · Sem registro disponível',' · No record available'));
   remove.textContent=t('Remover','Remove');remove.onclick=()=>{const next={...saved};delete next[id];save(next);if(!saved[id]){list.onchange();status.textContent=t('Alerta removido.','Alert removed.')}};
   li.append(remove);ul.append(li);
  }
  el('summary').textContent=label+(drops?' · ↓ '+drops:Object.keys(saved).length?' · '+Object.keys(saved).length:t(' · Acompanhar um produto',' · Track a product'))+(el('section ol')?t(' · Mais clicados',' · Most clicked'):'');
 }
 function filter(){
  const words=norm(q.value).trim().split(/\s+/);
  const previous=list.value;
  list.replaceChildren(new Option(t('Selecione um produto','Select a product'),''));
  let count=0;
  for(const [id,[name,cents,day]] of Object.entries(items)){
   const title=norm(name+' '+id);
   if(words.every(w=>title.includes(w))&&++count<=limit)
    list.add(new Option(name+' · '+fmt(cents)+' · '+displayDate(day),id));
  }
  more.hidden=count<=limit;
  more.textContent=t('Mostrar mais','Show more')+' ('+limit+'/'+count+')';
  if(previous)list.value=previous;
  if(!list.value){list.selectedIndex=0;list.onchange()}
  status.textContent=count?'':t('Nenhum registro encontrado.','No matches.');
 }
 q.oninput=()=>{limit=80;if(ready)filter()};
 el('form').onsubmit=e=>{
  e.preventDefault();const id=list.value;if(!items[id])return;
  const target=parseTarget(goal.value);
  if(Number.isNaN(target)){
   status.textContent=t('Use um preço positivo, como 199,90.','Use a positive price, such as 199.90.');goal.focus();return;
  }
  const baseline=(saved[id]||items[id]).slice(0,3);
  const next={...saved,[id]:[...baseline,target]};
  save(next);
  if(saved===next){
   list.onchange();
   status.textContent=target&&items[id][1]<=target?t('O último preço registrado já atende à meta. Confira na loja.','The last recorded price already meets your target. Check the store.'):t('Alerta salvo neste navegador.','Alert saved in this browser.');
  }
 };
 async function load(){
  if(ready)return;ready=true;
  try{
   const data=await (await fetch(prefix+'watch.json',{cache:'no-cache'})).json();
   items=data.items;filter();render();submit.disabled=false;
   if(requested&&Object.hasOwn(items,requested)){
    q.value=requested;filter();list.value=requested;list.onchange();
    requestAnimationFrame(()=>{host.scrollIntoView({block:'center'});goal.focus({preventScroll:true})});
   }
   if(data.top.length&&Date.now()-Date.parse(data.end)<10*86400000){
    const ol=document.createElement('ol'),head=document.createElement('h3');
    head.textContent=t('Mais clicados entre os destaques · 7 dias até ','Most clicked among our picks · 7 days through ')+displayDate(data.end);
    for(const [id,name,n] of data.top){const li=document.createElement('li');li.append(link(id,name),' · '+n);ol.append(li)}
    el('section').append(head,ol);
    el('summary').textContent+=t(' · Mais clicados',' · Most clicked');
   }
  }catch{ready=false;status.textContent=t('Feche e abra para tentar novamente.','Close and reopen to retry.')}
 }
 el('details').ontoggle=()=>{if(el('details').open)load()};
 if(openWatch||requested&&/^[A-Za-z0-9_-]{1,80}$/.test(requested))el("details").open=true;
 if(openWatch&&!requested)requestAnimationFrame(()=>host.scrollIntoView({block:'center'}));
 if(Object.keys(saved).length||document.querySelector('script[data-top]'))load();
 const sync=()=>{host.style.display=strip.hidden?'none':'block'};
 new MutationObserver(sync).observe(strip,{attributes:true,attributeFilter:['hidden']});sync();
})();
