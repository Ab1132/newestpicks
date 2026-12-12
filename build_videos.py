"""Embed approved NewestPicks YouTube videos into generated HTML pages."""
from pathlib import Path
from html import escape
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
PAGE = re.compile(r"/(?:[A-Za-z0-9_-]+/)*\Z")

def apply(dest, entries):
    grouped = {}
    for item in entries:
        video_id, title = item["id"], item["title"]
        if not VIDEO_ID.fullmatch(video_id) or not isinstance(title, str) or not title.strip():
            raise ValueError("Invalid YouTube video ID or title")
        for page in item["pages"]:
            if not PAGE.fullmatch(page):
                raise ValueError("Invalid video page: " + page)
            grouped.setdefault(page, {})[video_id] = title.strip()
    for page, videos in grouped.items():
        target = dest / page.strip("/") / "index.html"
        if not target.is_file():
            raise ValueError("Unknown video page: " + page)
        html = target.read_text(encoding="utf-8")
        if 'id="np-youtube-videos"' in html:
            raise ValueError("Duplicate video section: " + page)
        pt = page.startswith("/br/")
        heading = "Vídeos do NewestPicks" if pt else "NewestPicks videos"
        watch = "Assistir no YouTube" if pt else "Watch on YouTube"
        cards = []
        for video_id, title in videos.items():
            label = escape(title, quote=True)
            cards.append(f'<article style="min-width:0;max-width:520px"><h3 style="font-size:1rem;margin:0 0 10px">{label}</h3><iframe title="{label}" src="https://www.youtube-nocookie.com/embed/{video_id}" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen style="display:block;width:100%;aspect-ratio:16/9;border:0;border-radius:12px;background:#161616"></iframe><p><a href="https://www.youtube.com/watch?v={video_id}" target="_blank" rel="noopener noreferrer">{watch}</a></p></article>')
        block = f'<section id="np-youtube-videos" aria-labelledby="np-videos-title" style="max-width:1200px;margin:32px auto;padding:24px 16px"><h2 id="np-videos-title">{heading}</h2><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:24px">{"".join(cards)}</div></section>'
        # Last real closing body, not markup fragments inside storefront JavaScript.
        before, marker, after = html.rpartition("</body>")
        if not marker:
            raise ValueError("Missing closing body: " + page)
        target.write_text(before + block + marker + after, encoding="utf-8")
    return len(grouped)

if __name__ == "__main__":
    entries = json.loads((ROOT / "youtube-videos.json").read_text(encoding="utf-8"))
    print("YouTube video sections:", apply(Path(sys.argv[1]), entries))
