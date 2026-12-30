// Exercise the emitted code on the full catalogs, without firing analytics or merchant clicks.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const read=name=>fs.readFileSync(path.join(process.argv[2],name),'utf8');
const home=read('index.html'),brHome=read('br/index.html');
const src=read(home.match(/src="(\/assets\/np\/storefront-[a-f0-9]+\.js)"/)[1]);
const market=read('br/market.js');
const unpack=s=>JSON.parse(s.match(/id="np-guide-list" type="application\/json">(.*?)<\/script>/)[1]);
const us=JSON.parse(read('catalog-browse.json')).items,br=JSON.parse(read('br/catalog-lite.json'));
const full=JSON.parse(read('catalog-lite.json')).items;
assert(src.includes("fetch('./catalog-browse.json'"));
assert.equal(us.length,full.length);
for(let i=0;i<us.length;i++){
 const d=full[i];
 for(const k of ['historicalPrice','historicalPromo']){
  if(!d[k])continue;
  delete d[k].source;delete d[k].hideAfter;
  if(k==='historicalPrice')delete d[k].currency;
 }
 assert.deepEqual(us[i],d);
}
const filter=Function(src.match(/const active=.*$/m)[0]+'\n'+src.slice(src.indexOf('const filterPrice='),src.indexOf('const opts='))+';return filterCatalog')();
const match=Function('const onlySaved=false,discountOf=d=>d.discount||0;'+market.slice(market.indexOf('function matchBR('),market.indexOf('function refreshFacets('))+';return matchBR')();
const inUS=q=>filter(us,{q,offer:'all',sort:'new'}).map(d=>d.asin);
const inBR=q=>match(br,{q}).map(d=>d.id);
for(const [fn,a,b] of [[inUS,'kingston 1TB','Kingston 1 TB'],[inUS,'USB-C','usb c'],[inBR,'ssd 1tb','SSD de 1 TB'],[inBR,'Air Fryer 6,2 litros 110V','airfryer 6.2L 110 V']]){
 const ids=fn(a);assert(ids.length,a);assert.deepEqual(ids,fn(b));
 console.log(a,ids.length);
}
assert(inBR('fritadeira 4 litros 220v').includes('B076PQYBN3'));
assert(!inBR('fritadeira 4 litros 110v').includes('B076PQYBN3'));
assert.equal(filter([{t:'Power tower 2USB-C',asin:'TEST'}],{q:'usb c'}).length,1);
assert.equal(filter([{t:'SSD 11 TB',asin:'TEST'}],{q:'1TB'}).length,0);
assert(inUS('B0DBR3DZWG').includes('B0DBR3DZWG'));
const ui=read(home.match(/src="(\/assets\/np\/storefront-ui-[a-f0-9]+\.js)"/)[1]);
const guides=Function('guides',src.slice(src.indexOf('function shoppingKey'),src.indexOf('function filterCatalog'))+
 'const window={npBrowse:()=>({shoppingTerms})};'+ui.slice(ui.indexOf(' const searchable='),ui.indexOf(' function guideLink'))+';return guideMatches');
for(const [html,tests] of [[home,['beats solo 4','AirPods Pro 3','hydro jug vs owala','keurig','dog food']],[brHome,['kingston nv3 1tb','cafÉ por xícara','mouse logitech','air fryer 6,2l']]]){
 const list=unpack(html),search=guides(list);
 for(const g of list){
  assert.equal(g.path.startsWith('/br/'),html===brHome);
  assert(read(g.path+'index.html').includes('rel="canonical"'));
 }
 for(const term of tests){
  const results=search(term);
  assert(results.length,term);console.log(term,results[0].path);
 }
}
for(const br of [true,false]){
 const fields=['A','B'].map(model=>({dataset:{model},value:'',setAttribute(){},focus(){}}));
 const output={},button={},listeners={};
 const panel={querySelectorAll:()=>fields,querySelector:s=>s==='output'?output:button,addEventListener:(key,f)=>listeners[key]=f};
 const document={documentElement:{lang:br?'pt-BR':'en-US'},querySelector:s=>s==='.np-price-gap'?panel:null};
 Function('document','window',read('guide-tools.js'))(document,{});
 assert.equal(panel.hidden,false);
 [fields[0].value,fields[1].value]=br?['1.100,90','990,89']:['1,100.90','990.89'];
 listeners.input();assert.match(output.textContent,/^B .*110[.,]01/);
 fields[0].value='-5';listeners.input();assert.match(output.textContent,/149/);
 fields[0].value=fields[1].value;listeners.input();assert.match(output.textContent,/iguais|equal/);
 button.onclick();assert(fields.every(x=>!x.value));
}
console.log('Verified catalog parity, localized search, guide destinations and delivered price comparisons.');
