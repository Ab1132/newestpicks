# Amazon publication boundary audit

Audit base: `30026a110b42e79379237c6bf25376361cca707d` (2026-12-27).

## Approved scope and outstanding risk

The site owner explicitly asked to retain all existing product images, prices,
discounts and coupons. No catalog records, pricing fields, discount fields,
historical observations, tracking logic or image URLs were changed. This PR
does not establish rights-holder consent or Amazon authorization to publish
existing price/promotion data; the original copyright and price-data risks
remain open.

| Research source | Records | Reuse permission |
| --- | ---: | --- |
| `coupon-deals.json` | 1,485 | Not established in all records |
| `imported-deals.json` | 589 | Not established in all records |

There are 2,068 distinct ASINs among those 2,074 records. All these records
mark `imageAuthorized: true` with
`imageAuthorizationBasis: site_owner_approved_not_rights_holder_license`
and `imageReusePermission: not established`. The site owner's approval
does not itself establish a rights-holder license. The source records
remain intact per the revised scope.

## Publication

The US capture and offer tools remain in the repository for local use, but are
not copied to the public output:

- `capturar.html`
- `ofertas-admin.html`
- `capture.js`
- `favorito.txt`

Stale copies in a reused output directory are removed before the build.
A fail-closed check runs at the end of the catalog build and during final
deployment verification. It rejects admin artifacts and references, including
in sitemap and discovery documents. The existing US home collector link is
removed by the catalog builder. The Brazil Mercado Livre batch generator and
the generated public catalog data (including `capturas.json`) are outside
this four-file exclusion and remain unchanged.

## Amazon Associates IDs

All 88 tracked files at the audit base were scanned, including code, data,
configuration, workflows and test fixtures. The generated output was scanned
for Amazon URL tags as well. The configured production IDs are:

| Storefront | Tracking ID | Primary configuration |
| --- | --- | --- |
| Amazon US | `newestpicks20-20` | `build_catalog.py`, `affiliate-analytics.js` |
| Amazon Brazil | `newestpicks-20` | `build_markets.py`, `affiliate-analytics.js` |

Both IDs are used across SEO, social and direct click attribution; no
separate campaign IDs are currently configured. The test fixtures
`someoneelse-20` and `other-20` in `verify_public_build.py` are intentionally
foreign tags used only to test rejection/non-rewriting. No Amazon Associates
dashboard access or validation of account ownership was performed.

## Local validation

- Full baseline and updated static builds completed with Python 3.12 and Node 24.
- US catalog: 2,227 products; Brazil: 1,520 products (67 Amazon, 1,453 Mercado Livre).
- `catalogo.json`, `capturas.json`, `catalog-lite.json`, and
  `br/catalogo.json` were identical before/after after ignoring only the
  generation timestamp.
- Sitemap: 210 indexable URLs, byte-for-byte unchanged; neither admin page
  appeared in it before or after.
- Both discovery JSON indexes were byte-for-byte unchanged.
- 2,408 generated HTML pages; 93,436 static first-party link/asset references
  resolved with no missing targets or static anchors.
- Existing tests for affiliate links, analytics, catalogs, coupons,
  filtering and discovery passed.
- Five new public-boundary unit tests passed.
- Only the two configured Amazon tracking IDs appeared in published URLs.

External retailer availability and image-rights authorizations were not
verified; the checks are of the generated static output, not production.
