/* Run after the public build with playwright-core and CHROME_BIN. All requests stay local. */
'use strict';
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const base='https://www.newestpicks.com';
const root=path.resolve('_site');
const read=name=>JSON.parse(fs.readFileSync(path.join(root,name),'utf8'));
const errors=[], brRows=read('br/catalog-lite.json'),usRows=read('catalog-lite.json').items;
const codes=read('coupon-pages/index.json');
const pixel=Buffer.from('R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs=','base64');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',headless:true});
 try{
  const page=await browser.newPage({viewport:{width:390,height:844},locale:'en-US',timezoneId:'America/New_York'});
  page.setDefaultTimeout(5500);
  page.on('pageerror',e=>{errors.push(e.message);console.log('PAGE ERROR',page.url(),e.message);});
  await page.route('**/*',route=>{
   const req=route.request(),url=new URL(req.url());
   const file=path.resolve(root,'.'+url.pathname+(url.pathname.endsWith('/')?'index.html':''));
   if(url.origin===base&&file.startsWith(root+path.sep)&&fs.existsSync(file))return route.fulfill({path:file});
   if(req.resourceType()==='image')return route.fulfill({contentType:'image/gif',body:pixel});
   return route.abort();
  });
  const go=async url=>{
   await page.goto(base+url,{waitUntil:'domcontentloaded'});
   if(['/','/br/'].includes(new URL(page.url()).pathname))await page.waitForFunction(()=>window.npBrowse?.().ready);
   await page.waitForTimeout(130);
  };
  const checkLayout=async label=>{
   const r=await page.evaluate(()=>{
    const w=document.documentElement.clientWidth,over=document.documentElement.scrollWidth-w;
    const out=[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>w+1&&!el.closest('.strip-track,.np-scroll,nav,pre')).slice(0,3).map(el=>el.tagName+'.'+el.className);
    const rect=sel=>{const el=document.querySelector(sel);if(!el?.offsetWidth)return null;const r=el.getBoundingClientRect();return [r.x,r.y,r.width,r.height].map(Math.round);};
    const cta=rect('.np-cta')||rect('.np-product-action .button')||rect('.detailgrid a.buy');
    const blocked=cta&&cta[1]+cta[3]/2<innerHeight&&!document.elementFromPoint(cta[0]+cta[2]/2,cta[1]+cta[3]/2)?.closest('a');
    return {w,over,out:over?out:[],cta,blocked,strip:rect('#featured-strip .product .buy')};
   });
   console.log('LAYOUT',label,JSON.stringify(r));
   if(r.over>1||r.blocked)errors.push(label+' layout '+JSON.stringify(r));
   if(/home/.test(label)&&(!r.cta||r.cta[1]+r.cta[3]>540||r.cta[3]<42))errors.push(label+' first purchase action');
  };
  for(const [w,h] of [[320,640],[390,844],[768,1024],[1360,860]]){
   await page.setViewportSize({width:w,height:h});
   for(const route of ['/','/br/','/product/b0764hs4sl/','/br/#/produto/B0D98VK8PP','/models/','/br/modelos/','/br/produto/b0d98vk8pp/','/amazon-coupons/','/br/cupons/','/coffee-cost-calculator/','/br/comparar-precos/','/reviews/owala-freesip-review/']){
    await go(route);
    const home=route==='/'||route==='/br/';
    await checkLayout((home?'home':'page')+route+' '+w);
    if(home){
     const br=route!=='/';
     assert.equal(await page.evaluate(()=>npBrowse().items.length),br?brRows.length:usRows.length);
     assert.equal(await page.locator('.np-cta').getAttribute('data-product-id'),br?'B0D98VK8PP':'B0DVD67F76');
     await page.evaluate(()=>window.scrollBy(0,document.getElementById('search').getBoundingClientRect().top+8));
     await page.locator('.np-float-form input').waitFor();
     await page.evaluate(()=>window.scrollTo(0,0));
     await page.locator('.np-float-form input').waitFor({state:'hidden'});
    }
   }
  }
  await page.setViewportSize({width:390,height:844});
  for(const br of [false,true]){
   await go(br?'/br/':'/');
   console.log('Testing catalog',br?'Brazil':'USA');
   const q=page.locator('#q'),term=br?'walita':'owala';
   await q.fill(term);
   await page.locator('#search .np-suggestions a').first().waitFor();
   await q.press('ArrowDown');await page.keyboard.press('Enter');
   await page.locator('.detailgrid .buy').first().waitFor();
   await page.locator('#q').fill(term);await page.locator('#q').press('Enter');
   await page.waitForFunction(()=>location.hash.includes('q=')&&document.querySelector('#main .grid .product'));
   assert.equal(await page.locator('#featured-strip').isVisible(),false);
   await page.waitForFunction(()=>['#q','.np-float-form input'].some(sel=>{
    const r=document.querySelector(sel).getBoundingClientRect();
    return r.top>=0&&r.height>0&&r.bottom<=innerHeight;
   }));
   assert.equal(await page.locator('.filterfields').isVisible(),false);
   await page.locator('.np-filter-toggle').click();
   await page.locator('.filterfields').waitFor();
   await page.locator('#sort').selectOption('az');
   await page.waitForFunction(()=>location.hash.includes('sort=az'));
   await page.reload({waitUntil:'domcontentloaded'});await page.waitForFunction(()=>window.npBrowse?.().ready);
   assert.equal(await q.inputValue(),term);
   const heart=page.locator('#main .product .save').first();
   await heart.click();
   await page.locator('#main .product [aria-pressed="true"]').first().waitFor();
   await page.locator('.np-actions a').nth(1).click();
   await page.waitForFunction(()=>/#\/(saved|salvos)/.test(location.hash));
   await page.getByRole('heading',{level:1,name:br?'Seus favoritos':'Your saved picks'}).waitFor();
   const saved=page.locator('#main .grid .product:visible');
   assert.equal(await saved.count(),1);
   assert.equal(await saved.locator('button.save').getAttribute('aria-pressed'),'true');
   console.log('Confirmed one saved product',br?'BR':'US');
  }
  await go('/br/#/catalogo?cat=Inform%C3%A1tica');
  assert.equal(await page.inputValue('#cat'),'Informática');
  assert.ok(await page.locator('#br-grid .product').count()>0);
  await go('/br/#/produto/MLB17949789');
  const link=page.locator('#br-detail .detailgrid a.buy');
  const url=await link.getAttribute('href');
  assert.equal(url,brRows.find(d=>d.id==='MLB17949789').url);
  await page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));
  await page.locator('#np-mobile-buy a').waitFor();
  assert.equal(await page.locator('#np-mobile-buy a').getAttribute('href'),url);
  for(const [route,field,currency] of [['/#/all?offer=priced&budget=50&min=20&sort=price-low','#offer','$'],['/br/#/catalogo?store=amazon&priced=1&min=10&sort=price-low','#store','R$']]){
   await go(route);
   assert.equal(await page.locator(field).inputValue(),field==='#store'?'amazon':'priced');
   assert.ok(await page.locator('#budget').isEnabled() && await page.locator('#min').isEnabled());
   const cards=page.locator('#main .grid .product:visible');
   assert.ok(await cards.count()>0);
   const prices=await cards.locator('.np-record strong').allTextContents();
   assert.equal(prices.length,await cards.count());
   assert.ok(prices.every(v=>v.startsWith(currency)));
   const cents=prices.map(v=>Number(v.replace(/[^0-9]/g,'')));
   assert.deepEqual(cents,[...cents].sort((a,b)=>a-b));
   assert.equal(await cards.locator('.np-record b').count(),prices.length);
   await cards.first().locator('a.name').click();
   await page.locator('.detailgrid .np-record strong').waitFor();
   assert.equal(await page.locator('.detailgrid .np-record strong').first().textContent(),prices[0]);
  }
  console.log('Testing coupon pagination and search');
  await go('/amazon-coupons/');
  assert.ok(await page.locator('.coupon-list .np-record strong').count()>0);
  await page.locator('.np-next').click();
  await page.waitForFunction(()=>document.querySelectorAll('.coupon-list article').length===96);
  const needle=codes.at(-1).trim().split(' ').at(-1);
  await page.fill('#np-coupon-q',needle);
  await page.waitForFunction(needle=>[...document.querySelectorAll('.coupon-list button')].some(b=>b.dataset.couponCode===needle),needle);
  await page.locator('.coupon-list button').first().click();
  await page.locator('.coupon-code:visible').first().waitFor();
  await go('/br/cupons/');
  await page.fill('#np-coupon-q','ELETROPORT10');
  await page.waitForFunction(()=>document.querySelectorAll('.br-coupon-card').length===1);
  await go('/br/custo-do-cafe/');
  assert.match(await page.innerText('.np-results'),/108,00/);
  await page.fill('#v-qty','0');assert.match(await page.innerText('.np-results'),/inteiro/);
  await go('/coffee-cost-calculator/');
  assert.match(await page.innerText('.np-results'),/28.24/);
  await go('/br/comparar-precos/');
  assert.match(await page.innerText('.np-results'),/21,00/);
  await page.fill('#v-aoff','90');assert.match(await page.innerText('.np-results'),/cupom/);
  await page.fill('#v-aoff','4,90');assert.match(await page.innerText('.np-results'),/67,10/);
  await page.evaluate(()=>localStorage.removeItem('np_market'));
  await page.route('**/market-region.json',route=>route.fulfill({json:{market:'br'}}));
  await go('/product/b0dbr3dzwg/?utm_source=facebook');
  await page.waitForSelector('#np-region a');
  assert.equal(await page.locator('#np-region a').getAttribute('href'),base+'/br/produto/b0dbr3dzwg/?utm_source=facebook');
  await page.click('#np-region a');
  await page.waitForSelector('.np-offer a.merchant');
  await page.locator('.np-offer a.merchant').dispatchEvent('contextmenu');
  assert.match(await page.locator('.np-offer a.merchant').getAttribute('href'),/amazon.com.br\/dp\/B0DBR3DZWG.*npbrfb-20/);
  await page.fill('#np-total','1,00');
  await page.click('.np-compare button');
  assert.match(await page.innerText('.np-compare output'),/abaixo/);
  assert.deepEqual(errors,[]);
  console.log('PASS storefront mobile, tablet, desktop, saved products, filters, search, sticky destination, calculators and coupons');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
