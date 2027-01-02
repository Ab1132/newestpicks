(function(){
 'use strict';
 function calc(kind,v){
  if(v.some(x=>!Number.isFinite(x)||x<0||x>1000000))return null;
  const [a,b,c,d,e,f]=v;
  const cents=x=>Math.round(x*100);
  if(kind==='discount'){
   if(a<=b||c>=100)return null;
   const left=cents(a)-cents(b);
   const max=Math.floor(left*10000/(10000-cents(c)));
   return [Math.min(max,d?left+cents(d):Infinity)/100];
  }
  if(kind==='kit')return a&&d?[(cents(a)+cents(b)+cents(c))/100,(cents(d)+cents(e)+cents(f))/100]:null;
  if(kind==='pods'&&a&&d&&[b,c,e,f].every(x=>Number.isInteger(x)&&x>0)&&b>=c&&e>=f)
   return [a/Math.floor(b/c),d/Math.floor(e/f)];
  return null;
 }
 if(typeof module!=='undefined'&&module.exports){module.exports=calc;return}
 const br=document.documentElement.lang.toLowerCase().startsWith('pt');
 const money=new Intl.NumberFormat(br?'pt-BR':'en-US',{style:'currency',currency:br?'BRL':'USD'});
 for(const form of document.querySelectorAll('.dc form[data-check]')){
  const kind=form.dataset.check,out=form.querySelector('output');
  function render(){
   const values=Array.from(form.querySelectorAll('input'),f=>/^\d{1,7}([.,]\d{1,2})?$/.test(f.value.trim())?Number(f.value.replace(',','.')):NaN);
   const result=calc(kind,values);
   if(!result){out.textContent=br?'Confira os valores e a quantidade de bebidas completas.':'Check the amounts, quantities and discount rate.';return}
   const [a,b]=result,m=x=>money.format(x);
   if(kind==='discount'){out.textContent='Maximum shelf price · '+m(a);return}
   const labels=kind==='kit'?['12V','18V']:['A','B'];
   const diff=Math.abs(a-b)*(kind==='kit'?1:30);
   out.textContent=labels[0]+' · '+m(a)+'   /   '+labels[1]+' · '+m(b)+'\n'+
     (diff<0.005?(br?'Mesmo custo':'Same cost'):labels[Number(a>b)]+(br?' economiza ':' saves ')+m(diff)+(kind==='kit'?'':br?' em 30 bebidas':' over 30 drinks'));
  }
  form.oninput=render;form.onreset=()=>requestAnimationFrame(render);
  form.onsubmit=e=>{e.preventDefault();render()};
  form.hidden=false;render();
 }
})();
