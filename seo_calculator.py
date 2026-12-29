"""Original, browser-only shopping calculations. No prices sent to NewestPicks."""
from html import escape

STYLE = """
main .hero.calc-intro{padding:14px 16px;margin:0}
main .calc-intro h1{font-size:clamp(24px,4vw,36px);line-height:1.15;margin:0 0 5px}
main .calc-intro .lead{font-size:15px;margin:0}
main .calculator-currency{margin:10px 0}
main .calculator-grid{margin-top:8px}
main .calculator-panel h2{font-size:21px;line-height:1.2}
main .calculator-panel p{margin:5px 0}
#calc-store:not([hidden]){display:inline-flex;align-items:center;justify-content:center;min-height:44px;margin:0 12px 4px 0;text-decoration:none}
#calc-paid:not([hidden]){display:block;color:#445c52;margin-top:5px}
#calc-model{min-height:44px;font-size:16px}
.calculator-panel .calc-model:has(#calc-store[hidden]){display:none}
.calculator-panel input{min-width:0;box-sizing:border-box;width:100%}

.calc-model{margin-top:14px}.calc-model select{width:100%;max-width:100%;padding:10px 8px;border-radius:8px;background:white;color:#143b30;border:1px solid #9bb7a9;font:inherit}.calc-model label{display:block;font-weight:700}.calc-model a{display:inline-block;font-weight:700;color:#095943}.calc-model a[hidden]{display:none}.calc-model .button{margin-top:12px;padding:10px 16px;color:#15291c;background:#ffce62;border-radius:12px}.calculator-fields select{min-width:0}.calculator-intro{max-width:80ch}.calculator-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:20px 0 28px}
.calculator-panel{border:1px solid #dce7e1;background:#fff;border-radius:12px;padding:22px;min-width:0}
.calculator-panel h2{margin:0 0 8px}.calculator-panel p{font-size:14px;color:#506159;line-height:1.6}
.calculator-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:18px 0}
.calculator-fields label,.calculator-currency label{display:flex;flex-direction:column;gap:5px;font-size:13px;font-weight:750;color:#273a30}
.calculator-fields select,.calculator-fields input,.calculator-currency select{display:block;width:100%;min-height:44px;border:1px solid #b8c9be;border-radius:7px;background:#fff;padding:9px 11px;color:#152923;font:inherit}
.calculator-fields input:focus-visible,.calculator-currency select:focus-visible{outline:3px solid #26865e;outline-offset:2px}
.calculator-panel button{min-height:44px;background:#245449;color:#fff;border:0;border-radius:7px;padding:10px 15px;font:inherit;font-weight:800;cursor:pointer}
.calculator-panel button:hover{background:#173e32}.calculator-result{display:block;margin-top:15px;border-radius:8px;padding:13px 15px;background:#e8f4eb;color:#173e32;line-height:1.55;font-size:15px;min-height:66px}
.calculator-currency{max-width:220px;margin:13px 0 18px}.calculator-checklist{padding:16px 20px;background:#fff;border:1px solid #dce7e1;border-radius:9px}
.calculator-checklist li{margin:8px 0}.calculator-muted{font-size:13px;color:#596760}
@media(max-width:740px){.calculator-grid{grid-template-columns:1fr}.calculator-panel{padding:16px}}
@media(max-width:380px){.calculator-fields{grid-template-columns:1fr}}
"""

SCRIPT = r"""(function(){
'use strict';
const currency=document.getElementById('calc-currency');
const byId=id=>document.getElementById(id);
const model=byId('calc-model'),mode=byId('calc-mode');
const resetResult=()=>{byId('discount-result').textContent='Enter the current offer and calculate the difference.';};
function selectModel(){
  const row=model.selectedOptions[0],id=row.value;
  const enabled=currency.value==='USD'&&/^[A-Z0-9]{10}$/.test(id)&&Number(row.dataset.cents)>0;
  const guide=byId('calc-guide'),store=byId('calc-store');
  guide.hidden=store.hidden=byId('calc-paid').hidden=!enabled;
  byId('calc-list').readOnly=enabled;
  byId('calc-list').value=enabled?(Number(row.dataset.cents)/100).toFixed(2):'';
  byId('calc-price').value='';
  byId('calc-coupon').value=byId('calc-shipping').value='0';
  if(enabled){
    guide.href='/product/'+id.toLowerCase()+'/';
    store.href='https://www.amazon.com/dp/'+id+'?tag=newestpicks20-20';
  }else{
    guide.removeAttribute('href');store.removeAttribute('href');
  }
  resetResult();
}
model.addEventListener('change',selectModel);
byId('discount-form').addEventListener('input',resetResult);
byId('unit-form').addEventListener('input',()=>byId('unit-result').textContent='Recalculate after changing the pack details.');
if(location.search){
  const requested=new URLSearchParams(location.search).get('model');
  if(requested&&Array.from(model.options).some(o=>o.value===requested)){
    currency.value='USD';model.value=requested;selectModel();
  }
}
const money=function(value){
  return new Intl.NumberFormat(currency.value==='BRL'?'pt-BR':'en-US',
    {style:'currency',currency:currency.value,maximumFractionDigits:2}).format(value);
};
const num=function(id){
  const el=document.getElementById(id);
  if(!el||el.value.trim()==='')return null;
  const value=Number(el.value);
  return Number.isFinite(value)&&value>=0?value:null;
};
const measure=function(name){
  window.dataLayer=window.dataLayer||[];
  window.dataLayer.push({event:'calculator_use',calculator:name,page_path:location.pathname});
};
document.getElementById('discount-form').addEventListener('submit',function(event){
  event.preventDefault();
  const old=num('calc-list'),price=num('calc-price'),coupon=num('calc-coupon'),shipping=num('calc-shipping');
  const result=document.getElementById('discount-result');
  const compare=byId('calc-list').value.trim()!=='';
  if((compare&&(old===null||old<=0))||price===null||coupon===null||shipping===null){
    result.textContent='Enter the current price. Use zero or more for discounts and shipping, and leave the optional reference blank or enter a positive price.';
    return;
  }
  const percentMode=mode.value==='percent';
  if(percentMode&&coupon>100){
    result.textContent='A percentage coupon must be between 0 and 100.';
    return;
  }
  if(!percentMode&&coupon>price){
    result.textContent='The coupon amount cannot be larger than the item price.';
    return;
  }
  if([price,coupon,old,shipping].some(v=>v>100000000)){
    result.textContent='Check the amounts and try again.';
    return;
  }
  const priceCents=Math.round(price*100);
  const discountCents=percentMode?Math.round(priceCents*Math.round(coupon*100)/10000):Math.round(coupon*100);
  const total=(priceCents-discountCents+Math.round(shipping*100))/100;
  const difference=compare?Math.round((old-total)*100)/100:0, percent=compare?(difference/old)*100:0;
  let message='Estimated total before tax: '+money(total)+'. ';
  if(discountCents>0)message+='Coupon savings: '+money(discountCents/100)+'. ';
  if(!compare)message+='Add a reference price to compare savings.';
  else if(difference>0)message+='Difference from the entered reference: '+money(difference)+' ('+percent.toFixed(1)+'% lower).';
  else if(difference===0)message+='This matches the entered reference price.';
  else message+='This is '+money(-difference)+' ('+Math.abs(percent).toFixed(1)+'%) higher than the entered reference.';
  result.textContent=message+' Verify coupon eligibility, tax and delivery at checkout.';
  if(event.isTrusted!==false)measure(compare?'reference_price':'coupon_total');
});
document.getElementById('unit-form').addEventListener('submit',function(event){
  event.preventDefault();
  const a=num('calc-a-price'),aq=num('calc-a-size'),b=num('calc-b-price'),bq=num('calc-b-size');
  const result=document.getElementById('unit-result');
  if(a===null||b===null||aq===null||bq===null||aq<=0||bq<=0){
    result.textContent='Enter valid non-negative prices and quantities greater than zero. Use the same unit for both.';
    return;
  }
  const one=a/aq,two=b/bq;
  const unit=document.getElementById('calc-unit').value;
  const fmt=function(x){return new Intl.NumberFormat(currency.value==='BRL'?'pt-BR':'en-US',
    {style:'currency',currency:currency.value,maximumFractionDigits:4}).format(x);};
  let message='A: '+fmt(one)+' per '+unit+'; B: '+fmt(two)+' per '+unit+'. ';
  if(Math.abs(one-two)<0.000000001)message+='The unit prices are equal.';
  else message+=(one<two?'A':'B')+' has the lower listed unit price.';
  result.textContent=message+' Compare quality, shipping and actual pack contents before deciding.';
  if(event.isTrusted!==false)measure('unit_price');
});
currency.addEventListener('change',function(){
  model.value='';model.disabled=currency.value!=='USD';selectModel();
  const link=byId('calc-coupons');
  link.href=currency.value==='BRL'?'/br/cupons/':'/amazon-coupons/';
  link.textContent=currency.value==='BRL'?'Consultar cupons no Brasil →':'Browse Amazon US coupons →';
  document.getElementById('discount-result').textContent='Currency changed. Recalculate with the values you entered.';
  document.getElementById('unit-result').textContent='Currency changed. Recalculate with the values you entered.';
});
})();"""

BODY = """
<header class="hero calc-intro">
<h1>Amazon Coupon &amp; Unit Price Calculator</h1>
<p class="lead calculator-intro">Calculate your total with shipping or compare two pack sizes. Prices stay in your browser.</p></header>
<div class="calculator-currency"><label for="calc-currency">Currency for the values you enter
<select id="calc-currency"><option value="USD">US dollars (USD)</option><option value="BRL">Brazilian reais (BRL)</option></select></label></div>
<div class="calculator-grid">
<section class="calculator-panel" aria-labelledby="discount-title">
<h2 id="discount-title">Discount and final-price estimator</h2>
<p>Enter the listing price or choose a model to check its price on Amazon.</p>
<div class="calc-model"><label for="calc-model">Compare with a past US price (optional)</label>
<select id="calc-model"><option value="">Choose a model or enter prices below</option><!-- model-options --></select>
</div>
<div class="calc-model"><a id="calc-store" class="button" hidden target="_blank" rel="sponsored nofollow noopener">Check price on Amazon ↗</a>
<a id="calc-guide" hidden>Read the buying guide →</a><small id="calc-paid" hidden> Paid link. Check the exact variant and total at checkout.</small></div>
<form id="discount-form">
<div class="calculator-fields">
<label for="calc-list">Reference price (optional)<input id="calc-list" type="number" min="0.01" step="0.01" inputmode="decimal" placeholder="e.g. 80"></label>
<label for="calc-price">Current item price<input id="calc-price" type="number" min="0" step="0.01" inputmode="decimal" placeholder="e.g. 60" required></label>
<label for="calc-mode">Coupon type<select id="calc-mode"><option value="flat">Flat amount</option><option value="percent">Percentage (%)</option></select></label>
<label for="calc-coupon">Coupon value<input id="calc-coupon" type="number" min="0" step="0.01" inputmode="decimal" value="0" required></label>
<label for="calc-shipping">Shipping before tax<input id="calc-shipping" type="number" min="0" step="0.01" inputmode="decimal" value="0" required></label>
</div>
<button type="submit">Calculate estimated savings</button>
<output class="calculator-result" id="discount-result" role="status" aria-live="polite">Enter your actual listing values, then calculate the estimated difference.</output>
</form><p><a id="calc-coupons" href="/amazon-coupons/">Browse Amazon US coupons →</a></p></section>
<section class="calculator-panel" aria-labelledby="unit-title">
<h2 id="unit-title">Compare price per unit</h2>
<p>Use the same unit for both products (for example, ounces, grams, items or sheets). Enter the pack's total price and its genuine usable quantity; this is a price comparison, not a judgment of product quality.</p>
<form id="unit-form">
<div class="calculator-fields">
<label for="calc-a-price">Pack A price<input id="calc-a-price" type="number" min="0" step="0.01" inputmode="decimal" value="12" required></label>
<label for="calc-a-size">Pack A quantity<input id="calc-a-size" type="number" min="0.001" step="any" inputmode="decimal" value="24" required></label>
<label for="calc-b-price">Pack B price<input id="calc-b-price" type="number" min="0" step="0.01" inputmode="decimal" value="16" required></label>
<label for="calc-b-size">Pack B quantity<input id="calc-b-size" type="number" min="0.001" step="any" inputmode="decimal" value="40" required></label>
</div>
<label for="calc-unit">Unit of quantity</label>
<select id="calc-unit"><option value="item">Item</option><option value="ounce">Ounce</option><option value="gram">Gram</option><option value="sheet">Sheet</option><option value="milliliter">Milliliter</option></select>
<p><button type="submit">Compare the two packs</button></p>
<output class="calculator-result" id="unit-result" role="status" aria-live="polite">Enter both packs with the same units to compare their listed unit prices.</output>
</form></section>
</div>
<section class="panel calculator-checklist"><h2>How to compare Amazon deals responsibly</h2>
<p>A crossed-out reference price is not always proof of a genuine saving. First identify the exact model, quantity, size and merchant. Then check whether a coupon applies automatically, needs to be clipped on the listing or requires a code at checkout. A coupon reported by a third-party website is not guaranteed.</p>
<ol>
<li><strong>Match identical items.</strong> Compare model numbers, product generations, seller, color, pack count and size. Similar product images can represent different listings.</li>
<li><strong>Confirm the actual coupon.</strong> Check account eligibility, minimum purchase, selected variant and redemption conditions. Do not subtract a coupon that is rejected at checkout.</li>
<li><strong>Account for delivery and tax.</strong> Shipping can reduce savings, and applicable tax changes the actual total. This tool deliberately does not invent taxes or shipping rates.</li>
<li><strong>Use unit prices for different packs.</strong> Divide each package's verified total price by the quantity in an identical unit. Compare usable product weight or count, not just the outer package size.</li>
<li><strong>Check whether you need the product.</strong> A lower unit price on a bigger pack can be poor value when items might expire, do not fit or require costly accessories.</li>
</ol>
<p>Example: a pack of 24 items at $12 costs $0.50 each, while a pack of 40 items at $16 costs $0.40 each. The larger pack has a lower unit price, but only if the items really are equivalent and you expect to use the extra quantity.</p>
<p>The amounts you enter stay in your browser. Optional reference prices are dated records. NewestPicks does not validate merchant offers through this calculator or process purchases. Any Amazon affiliate links elsewhere on our site are labeled and may earn us a commission on qualifying purchases.</p>
</section>
<section class="panel"><h2>Continue researching before checkout</h2>
<p>For more detail on coupon eligibility, read <a href="/blog/how-to-use-amazon-coupons/">how to use Amazon coupon codes</a>. Our <a href="/blog/how-to-compare-amazon-deals/">Amazon price comparison checklist</a> explains why exact variants and the final checkout total matter. Browse <a href="/amazon-deals/">Amazon shopping picks</a> or <a href="/amazon-coupons/">reported Amazon coupons</a>, which may no longer be valid.</p>
<p class="calculator-muted">This is an independent shopping calculator, not a live Amazon price tracker. No estimated saving is guaranteed until the retailer accepts the final order.</p>
</section>
"""
