# NewestPicks SEO

The production storefront uses the Google Tag Manager container \`GTM-5J2QMVVQ\` on the US homepage, generated US editorial and shopping pages, and the Brazilian storefront. Affiliate clicks push the \`affiliate_click\` event into the shared data layer; the corresponding GA4 event tag must remain configured in that GTM container.

The sitemap includes the homepage, editorial hubs, buying guides, comparisons, research-based reviews, and commercial category landings. Product detail pages remain \`noindex,follow\` and are excluded from the sitemap until each page has enough distinct, useful product information to justify indexing. Internal product cards lead to those detail pages first; the Amazon CTA is the outbound affiliate link.

Budget landing pages (\`/deals-under-25/\` and \`/deals-under-50/\`) only display products with an unexpired price returned by the Amazon Creators API. Products without a current API price are not presented as meeting those budgets. Prices can still change at checkout.

Editorial pages use canonical URLs, concise titles and descriptions, Article structured data, and BreadcrumbList structured data. A publication date is omitted from Article markup unless the editorial source supplies a reliable date. Commercial category pages use product cards with catalog imagery, internal detail links, a current price when the Amazon API has supplied one, and a clearly labeled Amazon CTA.

Editorial content lives in \`editorial.json\`. Reviews are research-based and do not imply hands-on tests. Product research pages are excluded from the sitemap. Webmaster verification files are preserved by the build.
