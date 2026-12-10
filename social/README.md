# Social publishing / NewestPicks

No subscription, no credentials committed, no automatic live publishing. Start with workflow_dispatch previews. Each public post needs an explicit ASIN, platform and publish=true, and repository variable SOCIAL_PUBLISH_ENABLED=true. Do not retry a failed/uncertain publication until checking the provider dashboard. No automatic schedule yet: token refresh, duplicate prevention and publication testing are prerequisites.

| Network | Setup | GitHub configuration |
|---|---|---|
| Facebook | https://developers.facebook.com/apps/ — Page access token with pages_manage_posts and pages_read_engagement; authorize the correct Page | FB_PAGE_ID variable, FB_PAGE_TOKEN secret |
| Threads | https://developers.facebook.com/apps/ — Threads use case, threads_basic and threads_content_publish | THREADS_USER_ID variable, THREADS_ACCESS_TOKEN secret |
| Pinterest | https://developers.pinterest.com/ — business account, approved app access, OAuth pins:write, boards:read | PINTEREST_BOARD_ID variable, PINTEREST_ACCESS_TOKEN secret |
| Instagram | https://developers.facebook.com/apps/ — Instagram Login for professional account, instagram_business_basic, instagram_business_content_publish | IG_USER_ID variable, IG_ACCESS_TOKEN secret |
| YouTube | https://console.cloud.google.com/ — enable YouTube Data API v3, OAuth youtube.upload, original video and audit as required | Manual draft only until video pipeline and approval |
| X | https://developer.x.com/ — paid usage | Manual only, no cost incurred |
| TikTok | https://developers.tiktok.com/ — Direct Post guidelines disallow internal/private-use apps | Manual only |

Secrets: https://github.com/Ab1132/newestpicks/settings/secrets/actions . IDs and activation: repository Actions variables. Do not paste passwords/tokens into chat or commit them. Access tokens may expire; rotate and test manually. App review/permissions and availability vary.

The preview selects up to three recently reported offers from catalogo.json, with a 24-hour maximum age and expiry check, excluding categories with greater advertising-policy risk. No unverified price/discount claims or third-party photos are copied to social posts. Every post points to NewestPicks with campaign parameters and affiliate disclosure. Facebook/Threads use text and site links. Pinterest/Instagram require original rights-cleared JPEG hosted at /social-assets/<ASIN>.jpg (not currently generated or deployed). Use a correct bio link for Instagram. Review every draft, platform rules, disclosure and actual offer before enabling a post. Never claim endorsement by Amazon. Add social accounts to Associates as applicable.

This branch does not change the storefront or production deploy. Live calls have not been verified with authorized accounts. Run a preview, then test one authorized network at a time. YouTube, TikTok and X need manual posting.