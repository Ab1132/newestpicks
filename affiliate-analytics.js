/* NewestPicks: measure outbound affiliate clicks in the connected GA4 web stream.
   Kept separate from existing GTM custom events; never sends coupon codes, prices,
   visitor-entered search text, or query parameters to Analytics. */
(function(){
  'use strict';
  if(window.__newestPicksAffiliateAnalyticsLoaded)return;
  window.__newestPicksAffiliateAnalyticsLoaded=true;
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
  function recordClick(event){
    if(event.type==='auxclick'&&event.button!==1)return;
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
    }
    // Track the step before the affiliate exit, without recording visitor search text.
    if(a&&a.href){
      try{
        const url=new URL(a.href,location.href);
        const product=url.pathname.match(/^\/product\/([a-z0-9]{10})\/?$/i);
        if(product&&url.origin===new URL(location.href).origin){
          window.gtag('event','product_detail_click',{
            send_to:measurementId,
            product_asin:product[1].toUpperCase(),
            market:'US',
            page_path:location.pathname,
            transport_type:'beacon'
          });
        }
      }catch(_){}
    }
    const info=destination(a);
    if(!info)return;
    // Capture commercial placement without visitor search or retailer URL data.
    const inside=selector=>!!(a&&a.closest&&a.closest(selector));
    const placement=inside('.np-spotlight')?'home_spotlight':
      inside('.featured-strip')?'featured_carousel':
      inside('.quick-buy')?'guide_quick_buy':
      inside('.shop-product')?'editorial_product_card':
      inside('.br-coupon-card')?'br_coupon':
      inside('.product')?'catalog_product_card':
      inside('.curated-card')?'featured_product_card':'other';
    // Diagnostic event for GTM, distinct from the GA4 conversion name.
    // Do not expose the destination query, search text or coupon codes.
    window.dataLayer.push({
      event:'np_affiliate_outbound',
      affiliate_network:info.network,
      market:info.market,
      product_asin:info.asin,
      click_placement:placement,
      page_path:location.pathname
    });
    window.gtag('event','affiliate_click',{
      send_to:measurementId,
      affiliate_network:info.network,
      market:info.market,
      product_asin:info.asin,
      click_placement:placement,
      page_path:location.pathname,
      transport_type:'beacon'
    });
  }
  document.addEventListener('click',recordClick,true);
  document.addEventListener('auxclick',recordClick,true);
})();