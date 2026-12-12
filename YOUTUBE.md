# NewestPicks YouTube integration

Only add videos owned or authorized by NewestPicks that are public or unlisted and allow embedding. Never put API tokens or video files in this repository.

`youtube-videos.json` is an array of records with `id` (the exact 11-character YouTube ID), `title` (display title), and `pages` (an array of existing generated page paths ending in `/`, e.g. `/`, `/br/`, or a relevant editorial page). The empty array deliberately renders no video section. Use the correct language and market for each video.

The Vercel build inserts responsive privacy-enhanced, lazy-loaded YouTube players and direct watch links. The catalog, prices and affiliate links are unchanged. The integration does not upload videos or dynamically associate hash-based product routes. Publishing to YouTube and verifying each video ID is a separate step.
