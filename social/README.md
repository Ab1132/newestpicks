# NewestPicks social pipeline

Scope: Facebook, Instagram, Threads and YouTube. Pinterest is on hold pending appeal and approval. No paid services, no automatic public posting, no credentials committed.

The preview workflow selects up to three catalog products. It prioritizes current offers but can fall back to ordinary product picks, with no price, coupon or discount claim. It produces English copy, links with UTM campaign parameters, affiliate disclosure, original typography-only JPEG cards for Instagram and silent vertical MP4 previews for YouTube. No third-party photos or audio are reused. A preview run on this development branch never publishes.

| Network | Status / configuration |
|---|---|
| Facebook | FB_PAGE_ID, FB_PAGE_TOKEN; account access verified previously, feed read permission still restricted |
| Threads | THREADS_USER_ID, THREADS_ACCESS_TOKEN; authentication verified, actual publishing still unverified |
| Instagram | IG_USER_ID, IG_ACCESS_TOKEN; Facebook Login and Graph Facebook endpoint; original rights-cleared hosted image required for live publication |
| YouTube | YOUTUBE_TOKEN_JSON; OAuth refresh and upload scope verified previously; video upload integration and audit remain pending |
| Pinterest | Await approval before adding publishing |

Use the repository Actions secrets and variables. Do not paste tokens into chat or commit them. Live Facebook, Threads or Instagram posting still requires an explicit platform and ASIN, publish=true, SOCIAL_PUBLISH_ENABLED=true, and review. Do not retry a failed or ambiguous submission before checking the provider account. Preview assets are drafts only, not hosted public media. Do not present expired prices as current offers. An upload workflow, duplicate prevention, access checks and actual publishing tests are needed before scheduling. This development branch does not modify production.
