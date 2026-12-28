# NewestPicks

Static bilingual Amazon US and Brazil/Mercado Livre affiliate storefront.

The catalog, product photos, recorded prices and coupons are compiled from checked-in source data; prices are historical observations and must be confirmed on the retailer's site. No shopping, product-price, coupon or social-login API credential is needed to serve the site.

The public `/catalogo.json`, `/br/catalogo.json`, and `/market-region.json` URLs are static files, not backend APIs. The country-based rewrite uses Vercel request headers and falls back to the browser's language and timezone.

Google Analytics and Tag Manager remain optional external tracking scripts; they are not required for shopping or affiliate redirects.

Build:
```sh
SITE_BASE_URL=https://www.newestpicks.com python3 build_catalog.py _site
python3 build_markets.py _site
python3 build_videos.py _site
python3 discovery.py _site
python3 verify_public_build.py _site
```

For social campaigns, the build exports `/social-campaigns.json`: 10 approved US product destinations, 15 Brazilian destinations, and separate platform UTMs. Product prices are not claimed as current. Rotate themes against the publication history before posting.

The capture and offer administration tools are repository-only: the public build excludes `capturar.html`, `ofertas-admin.html`, `capture.js` and `favorito.txt` and checks that they are absent from published documents and the sitemap. This does not establish image reuse permission or price-data authorization. See [the compliance audit](COMPLIANCE-AUDIT.md).
