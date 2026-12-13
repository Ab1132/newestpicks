# Amazon Creators API catalog import

The NewestPicks catalog importer uses Amazon's official Creators API. It does not scrape Amazon pages or bypass access controls.

## What it imports

- Up to 2,000 additional products for Amazon.com.br and 2,000 for Amazon.com.
- Exact ASIN, title, official product image URL and affiliate product link.
- Current price only when the API returns an in-stock, new Buy Box offer.
- Previous/reference price and discount only when Amazon returns a valid saving basis.
- No fabricated price, discount, stock status or coupon code.

The importer rejects duplicates, products without an official image, and products without a current qualifying price. If it cannot validate 2,000 products in a marketplace, it refuses to publish a partial batch.

Official product content and image links expire after 23 hours and are refreshed by the scheduled workflow. If a refresh fails, expired API content is not kept visible.

## Required Amazon access

The Amazon Associates account must:
1. Be enrolled in the Amazon Associates program for both the US and Brazil marketplaces.
2. Have Creators API access approved for each target marketplace.
3. Meet Amazon's current Creators API eligibility requirements (the documentation currently specifies at least 10 qualifying sales in the past 30 days).
4. Have a valid Associates tracking ID for each marketplace.

The API credentials can be used across marketplaces, but Amazon requires access approval in each region and the correct marketplace tracking ID.

## GitHub secrets

In the repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:

- `AMAZON_CREATORS_CLIENT_ID`
- `AMAZON_CREATORS_CLIENT_SECRET`

Do not paste these credentials into ChatGPT, commit them to GitHub, or put them in site JavaScript.

The importer uses the existing tracking IDs:
- US: `newestpicks20-20`
- Brazil: `newestpicks-20`

## Run

Open **Actions → Import Amazon catalog (US + Brazil) → Run workflow**.

Choose `refresh` to update the API catalog (and to perform the first import if the catalog files do not exist), or `initial` to rebuild the 2,000-product API catalogs. The workflow also runs daily to refresh product content, image links, prices and reported savings.

If Amazon has not approved Creators API access for a marketplace, the workflow will report that marketplace's API error and will not publish an incomplete catalog.
