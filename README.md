# What God Is Like — site

Static, no-framework site for the anonymous X ministry **@WhatGodIsLike**.
Plain HTML/CSS (self-hosted fonts, no trackers, no third-party requests), built by Python from `posts.json`.

```
site.json        name, base_url (the live domain), X handle
posts.json       one entry per day's devotional (single source of truth)
build.py         regenerates EVERY page + sitemap.xml + feed.xml + robots.txt (idempotent)
add_post.py      adds/replaces one day in posts.json, copies the card, rebuilds
make_assets.py   one-time: favicon, apple-touch-icon, default social image
assets/          style.css, fonts, cards/YYYY-MM-DD.png, og-default.png
CNAME            custom domain for GitHub Pages (currently the recommended placeholder)
.nojekyll        tells GitHub Pages to serve files as-is
preview/         headless-Chrome screenshots (not needed for publishing)
```

## Daily publish (what the routine runs once the main post is live)

```
cd /workspace/whatgodislike-site
python3 add_post.py --date YYYY-MM-DD --title "…" --post-id <main id> --reply-id <source reply id> \
  --text-file /tmp/post.txt --refs "John 3:16; Romans 5:8" \
  --verse-quote "…NKJV text on the card…" --verse-ref "John 3:16" \
  --card /workspace/gabriel-devotional/cards/daily/YYYY-MM-DD.png \
  --further-title "…" --further-author "…" --further-url https://…
git add -A && git commit -m "Add devotional YYYY-MM-DD" && git push
```
(`--git` does the add + commit; push stays a separate step.) See `python3 add_post.py -h`.

## Changing the domain
Edit `base_url` in `site.json` and the one line in `CNAME`, then `python3 build.py`.
All internal links are root-relative, so the site must live at a domain root (custom domain or a
`<user>.github.io` user-site repo), not a `github.io/<repo>/` project path.

## Going live: see the report (buy domain → GitHub account → push → Pages → DNS → Search Console → X bio).
