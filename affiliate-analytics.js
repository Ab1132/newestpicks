/* NewestPicks: measure outbound affiliate clicks in the connected GA4 web stream.
   Kept separate from existing GTM custom events; never sends coupon codes, prices,
   visitor-entered search text, or query parameters to Analytics. */
(function(){
  'use strict';
  const measurementId='G-T8EWC5BSV9';
  window.dataLayer=window.dataLayer||[];
  window.gtag=window.gtag||function(){window.dataLayer.push(arguments);};
  window.gtag('js',new Date());
  // The site already receives page views through GTM. Avoid sending them twice.
  window.gtag('config',measurementId,{send_page_view:false});
  const script=document.createElement('script');
  script.async=true;
  script.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(measurementId);
  document.head.appendChild(script);
  function destination(a){
    if(!a||!a.href)return null;
    let url;
    try{url=new URL(a.href,location.href)}catch(_){return null}
    if(url.protocol!=='https:')return null;
    const host=url.hostname.toLowerCase();
    if((host==='amazon.com'||host==='www.amazon.com')&&url.searchParams.get('tag')==='newestpicks20-20')
      return {market:'US',network:'amazon',asin:(url.pathname.match(/\/dp\/([a-z0-9]{10})/i)||[])[1]||''};
    if((host==='amazon.com.br'||host==='www.amazon.com.br')&&url.searchParams.get('tag')==='newestpicks-20')
      return {market:'BR',network:'amazon',asin:(url.pathname.match(/\/dp\/([a-z0-9]{10})/i)||[])[1]||''};
    if(a.dataset&&a.dataset.affiliate==='true'&&a.dataset.store==='ml'&&
       (host==='mercadolivre.com.br'||host.endsWith('.mercadolivre.com.br')||
        host==='mercadolivre.com'||host.endsWith('.mercadolivre.com')||host==='meli.la'))
      return {market:'BR',network:'mercadolivre',asin:''};
    return null;
  }
  // GA4 recommended event for an actual view of one of the curated product
  // details. No price, order, purchase or customer data is fabricated.
  const detail=document.querySelector&&document.querySelector('[data-featured-asin]');
  if(detail&&detail.dataset&&/^[A-Z0-9]{10}$/.test(detail.dataset.featuredAsin||'')){
    window.gtag('event','view_item',{
      send_to:measurementId,
      items:[{
        item_id:detail.dataset.featuredAsin,
        item_name:detail.dataset.featuredTitle||detail.dataset.featuredAsin,
        item_category:detail.dataset.featuredCategory||'other'
      }],
      page_path:location.pathname
    });
  }
  document.addEventListener('click',function(event){
    const a=event.target&&event.target.closest&&event.target.closest('a[href]');
    if(a&&a.dataset&&/^[A-Z0-9]{10}$/.test(a.dataset.curatedAsin||'')&&
       (a.dataset.curatedAction==='details'||a.dataset.curatedAction==='amazon')){
      window.gtag('event','curated_product_click',{
        send_to:measurementId,
        product_asin:a.dataset.curatedAsin,
        click_target:a.dataset.curatedAction,
        market:'US',
        page_path:location.pathname,
        transport_type:'beacon'
      });
      // A selection from the curated product list is a shopping-funnel step,
      // not a purchase or a paid order.
      window.gtag('event','select_item',{
        send_to:measurementId,
        item_list_name:'NewestPicks comparison picks',
        items:[{item_id:a.dataset.curatedAsin}],
        page_path:location.pathname,
        transport_type:'beacon'
      });
    }
    const info=destination(a);
    if(!info)return;
    // Google Analytics custom event; GTM dataLayer messages remain intact.
    window.gtag('event','affiliate_click',{
      send_to:measurementId,
      affiliate_network:info.network,
      market:info.market,
      product_asin:info.asin,
      page_path:location.pathname,
      transport_type:'beacon'
    });
  },true);
})();