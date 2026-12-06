#!/usr/bin/env python3
"""Build the What God Is Like static site from posts.json + site.json.

Run:  python3 build.py        (idempotent; regenerates every page, the index,
                                sitemap.xml, feed.xml and robots.txt)
New day: python3 add_post.py ...   (adds an entry to posts.json, then rebuilds)
"""
from __future__ import annotations
import html, json, re, shutil
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent
SITE = json.loads((ROOT / "site.json").read_text())
BASE = SITE["base_url"].rstrip("/")
NAME = SITE["name"]
HANDLE = SITE["x_handle"]
X_URL = f"https://x.com/{HANDLE}"
NKJV = ("Scripture taken from the New King James Version®. Copyright © 1982 by Thomas Nelson. "
        "Used by permission. All rights reserved.")
e = html.escape

KIT_EMBED = '<script async data-uid="281d86413c" src="https://what-god-is-like.kit.com/281d86413c/index.js"></script>'
KIT_FORM = "https://what-god-is-like.kit.com/281d86413c"


def subscribe_block(with_id=False):
    sid = ' id="subscribe"' if with_id else ""
    return f"""<section class="subscribe"{sid}>
<div class="eyebrow">newsletter</div>
<h2>Get the daily devotional</h2>
<p>A short reflection in your inbox each morning, pointing to God as He really is.</p>
{KIT_EMBED}
<noscript><p><a href="{KIT_FORM}">Subscribe to the daily devotional</a></p></noscript>
</section>
"""


def slugify(title: str) -> str:
    s = title.lower().replace("’ll", " will").replace("'ll", " will").replace("’", "").replace("'", "")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def nice_date(d: str) -> str:
    dt = datetime.strptime(d, "%Y-%m-%d")
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def gateway(ref: str) -> str:
    r = ref.replace("–", "-").replace("—", "-")
    return f"https://www.biblegateway.com/passage/?search={quote(r, safe='')}&version=NKJV"


def load_posts():
    posts = json.loads((ROOT / "posts.json").read_text())
    posts.sort(key=lambda p: p["date"])
    for p in posts:
        p["slug"] = f"{p['date']}-{slugify(p['title'])}"
        p["url"] = f"/devotionals/{p['slug']}/"
        p["excerpt"] = p["text"].split("\n\n")[0].strip()
    return posts


def head(title, desc, path, image=None, kind="website", extra=""):
    full = NAME if title == NAME else f"{title} · {NAME}"
    img = BASE + (image or "/assets/og-default.png")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}{path}">
<meta name="theme-color" content="#0d162d">
<meta property="og:site_name" content="{e(NAME)}">
<meta property="og:type" content="{kind}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@{HANDLE}">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{img}">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="{e(NAME)}" href="/feed.xml">
<link rel="preload" href="/assets/fonts/playfair.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/style.css">
{extra}</head>
"""


def shell(inner, active=""):
    def a(href, label, key):
        cur = ' aria-current="page"' if active == key else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    return f"""<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap">
<a class="brand" href="/">What God <span>Is</span> Like</a>
<nav class="main" aria-label="Main">
{a('/devotionals/', 'Devotionals', 'dev')}
{a('/about/', 'About', 'about')}
{a('/further-reading/', 'Further reading', 'read')}
<a href="/#subscribe">Subscribe</a>
<a href="{X_URL}" rel="me noopener">@{HANDLE}</a>
</nav></div></header>
<main id="main">
{inner}
</main>
<footer class="site"><div class="wrap">
<p>A quiet daily invitation to look at God as He really is.</p>
<p><a href="{X_URL}" rel="me noopener">Follow @{HANDLE} on X</a> · <a href="/#subscribe">Subscribe</a> · <a href="/feed.xml">RSS</a> · <a href="/devotionals/">Archive</a></p>
<p>{e(NKJV)}</p>
</div></footer>
</body>
</html>
"""


def write(path: str, content: str):
    out = ROOT / path.strip("/")
    if path.endswith("/"):
        out = out / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")


def paras(text):
    return "\n".join(f"<p>{e(p).replace(chr(10), '<br>')}</p>" for p in text.split("\n\n") if p.strip())


def alt(p):
    return f"Devotional card: {p['title']}. “{p['verse_quote']}” {p['verse_ref']} (NKJV)"


# ---------------------------------------------------------------- pages
def home(posts):
    last = posts[-1]
    recent = list(reversed(posts))[:4]
    rows = "".join(f"""<li><a class="row" href="{p['url']}"><img src="/{p['card']}" alt="" loading="lazy" width="72" height="90">
<div><div class="date">{nice_date(p['date'])}</div><h3>{e(p['title'])}</h3><p>{e(p['excerpt'][:150])}{'…' if len(p['excerpt'])>150 else ''}</p></div></a></li>""" for p in recent)
    ld = {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": BASE + "/",
          "description": SITE["tagline"], "sameAs": [X_URL]}
    desc = ("A quiet daily invitation to look at God as He really is: good, free, truthful, and overflowing "
            "with love. Short reflections with Scripture, one for every day.")
    inner = f"""<div class="wrap">
<section class="hero">
<div class="eyebrow">a daily invitation</div>
<h1>What God Is Like</h1>
<p class="lead">Look at Jesus, and you see the heart of God.</p>
<div class="rule"></div>
<div class="btns"><a class="btn primary" href="{last['url']}">Read today’s reflection</a><a class="btn" href="/devotionals/">Browse the archive</a></div>
</section>

<p>Every day a short reflection goes out on X, and every one of them is kept here, so it is always easy to find, share, and come back to. Each reflection rests on Scripture and points to one thing: God is exactly as good as Jesus shows Him to be.</p>
<p>This is a quiet place. We keep our eyes on Jesus, and we stay in the background.</p>

<div class="verse">“He who has seen Me has seen the Father.”<cite>John 14:9, NKJV</cite></div>

{subscribe_block(with_id=True)}
<h2>What we keep coming back to</h2>
<div class="grid">
<div class="panel"><h3>God is love</h3><p>He is good, free, and truthful, and His love is not a reward for the worthy. It is who He is, before we ever respond.</p></div>
<div class="panel"><h3>Look at Jesus</h3><p>Jesus did not come only to rescue us. He came to show us what the Father is really like. To see Him is to see God.</p></div>
<div class="panel"><h3>A war over trust</h3><p>Behind our story is a great controversy: a lie about God’s character, and a God who answers it with truth and self-giving love, never with force.</p></div>
<div class="panel"><h3>One story of love</h3><p>From Genesis to Revelation, the whole Bible is one story of redeeming love, and every page can be read in the light of the cross.</p></div>
</div>

<h2>Latest reflection</h2>
<div class="featured panel">
<a href="{last['url']}"><img class="cardimg" src="/{last['card']}" alt="{e(alt(last))}" width="1080" height="1350"></a>
<div><div class="date">{nice_date(last['date'])}</div><h3><a href="{last['url']}" style="text-decoration:none">{e(last['title'])}</a></h3>
{paras(last['excerpt'])}<p><a href="{last['url']}">Read it with Scripture →</a></p></div>
</div>

<h2>Recent days</h2>
<ul class="list">{rows}</ul>
<p><a href="/devotionals/">See every reflection →</a></p>

<h2>Walk with us</h2>
<p>New reflections are posted daily on X. Follow <a href="{X_URL}" rel="me noopener">@{HANDLE}</a>, or subscribe by <a href="/feed.xml">RSS</a>. If a reflection helps you, share it with someone who needs to hear that God is good.</p>
</div>"""
    return head(NAME, desc, "/", extra=f'<script type="application/ld+json">{json.dumps(ld)}</script>\n') + shell(inner)


def about():
    inner = f"""<div class="wrap">
<section class="post-head">
<div class="eyebrow">about</div>
<h1>Why this exists</h1>
<p>Many people carry a picture of God that is harsh, distant, or watching for mistakes. That picture was never true. <strong>What God Is Like</strong> is a small daily reminder of who He really is, according to the whole witness of the Bible and most clearly in Jesus.</p>
</section>

<h2>What we keep coming back to</h2>
<h3>God’s character is love, goodness, freedom, and truth</h3>
<p>He does not rule by fear or force, and He never hides. “God is love” is not a slogan. It is the heart of everything else Scripture says about Him (1 John 4:8).</p>
<h3>Our eyes belong on Jesus</h3>
<p>Jesus is the clearest picture of the Father we will ever have. When we are unsure what God is like, we look at how Jesus welcomed the outcast, healed the hurting, told the truth gently, and laid down His life.</p>
<h3>The great controversy</h3>
<p>The Bible describes a conflict that began long before us. At its center is not a question of who is strongest, but of who can be trusted. A lie about God’s character was told, and God answered it not by overpowering anyone but by showing the truth, finally at the cross.</p>
<h3>One story of redeeming love</h3>
<p>The Old and New Testaments are not two different Gods. They are one story, and its goal is to restore trust and bring all things back to the love they were made for.</p>

<div class="verse">“For God so loved the world that He gave His only begotten Son, that whoever believes in Him should not perish but have everlasting life.”<cite>John 3:16, NKJV</cite></div>

<h2>How the daily reflections work</h2>
<p>Each day has a short reflection of a few lines, a card with one verse, the Scripture passages it rests on (each with a link to read it in full), and a recommended reading to go deeper. All Bible quotations are from the New King James Version. Reflections draw on the Bible first, and then on a handful of books and teachings listed on the <a href="/further-reading/">further reading</a> page.</p>
<p>Everything is also posted on X at <a href="{X_URL}" rel="me noopener">@{HANDLE}</a>. This site is the permanent home of the archive.</p>

<h2>A note on who we are</h2>
<p>There is no personality here to follow. The account and this site are intentionally anonymous, because the point is not a person, a church, or a brand. The point is God.</p>
<p><a class="btn primary" href="/devotionals/">Read the reflections</a></p>
{subscribe_block()}
</div>"""
    return head("About", "Why What God Is Like exists: a quiet daily invitation to see God as He really is, as shown in Jesus. Love, goodness, freedom, and truth.", "/about/") + shell(inner, "about")


def archive(posts):
    rows = "".join(f"""<li><a class="row" href="{p['url']}"><img src="/{p['card']}" alt="" loading="lazy" width="72" height="90">
<div><div class="date">{nice_date(p['date'])}</div><h3>{e(p['title'])}</h3><p>{e(p['excerpt'][:180])}{'…' if len(p['excerpt'])>180 else ''}</p></div></a></li>""" for p in reversed(posts))
    inner = f"""<div class="wrap">
<section class="post-head">
<div class="eyebrow">archive</div>
<h1>Daily reflections</h1>
<p>Every reflection posted on <a href="{X_URL}" rel="me noopener">@{HANDLE}</a>, newest first. {len(posts)} so far.</p>
</section>
<ul class="list">{rows}</ul>
</div>"""
    return head("Daily reflections", f"The full archive of What God Is Like: {len(posts)} short daily reflections on God’s character, with Scripture and further reading.", "/devotionals/") + shell(inner, "dev")


def post_page(posts, i):
    p = posts[i]
    prev_p = posts[i - 1] if i > 0 else None
    next_p = posts[i + 1] if i + 1 < len(posts) else None
    refs = "".join(f'<li><a href="{gateway(r)}" rel="noopener">{e(r)}</a></li>' for r in p["refs"])
    nav = '<div class="pn">'
    nav += (f'<a class="prev" href="{prev_p["url"]}"><small>← Previous</small>{e(prev_p["title"])}</a>' if prev_p else "<span></span>")
    nav += (f'<a class="next" href="{next_p["url"]}"><small>Next →</small>{e(next_p["title"])}</a>' if next_p else "")
    nav += "</div>"
    f = p["further"]
    xpost = f"{X_URL}/status/{p['post_id']}"
    norm = lambda s: re.sub(r"[^a-z]", "", s.lower())
    already = norm(p["verse_quote"])[:60] in norm(p["text"])
    verse_block = "" if already else f"<div class=\"verse\">“{e(p['verse_quote'])}”<cite>{e(p['verse_ref'])}, NKJV</cite></div>\n"
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": p["title"],
          "datePublished": p["created_at"] if p.get("created_at") else p["date"],
          "description": p["excerpt"], "image": BASE + "/" + p["card"],
          "mainEntityOfPage": BASE + p["url"], "inLanguage": "en",
          "author": {"@type": "Organization", "name": NAME}, "publisher": {"@type": "Organization", "name": NAME}}
    inner = f"""<article class="wrap">
<header class="post-head">
<div class="crumbs"><a href="/">Home</a> / <a href="/devotionals/">Devotionals</a></div>
<div class="date">{nice_date(p['date'])}</div>
<h1>{e(p['title'])}</h1>
</header>
<div class="cardwrap"><img class="cardimg" src="/{p['card']}" alt="{e(alt(p))}" width="1080" height="1350"></div>
<div class="post-body">
{paras(p['text'])}
</div>
{verse_block}<h2>Scripture for today</h2>
<ul class="refs">{refs}</ul>
<p class="note">Each link opens the full passage in the NKJV on Bible Gateway.</p>
<div class="src panel"><h3>Go deeper</h3>
<p style="margin:0">Further reading: <a href="{e(f['url'])}" rel="noopener">{e(f['title'])}</a>{(' by ' + e(f['author'])) if f.get('author') else ''}.</p></div>
<p class="note" style="margin-top:1.2rem">Originally posted on X: <a href="{xpost}" rel="noopener">view the post</a>.</p>
{subscribe_block()}
{nav}
</article>"""
    return head(p["title"], p["excerpt"], p["url"], image="/" + p["card"], kind="article",
                extra=f'<meta property="article:published_time" content="{p["date"]}">\n<script type="application/ld+json">{json.dumps(ld)}</script>\n') + shell(inner, "dev")


def further(posts):
    by = {}
    for p in posts:
        by.setdefault(p["further"]["url"], {"f": p["further"], "posts": []})["posts"].append(p)
    blocks = ""
    for u, v in by.items():
        f = v["f"]
        li = "".join(f'<li><a href="{p["url"]}">{e(p["title"])}</a> <span class="note">({nice_date(p["date"])})</span></li>' for p in reversed(v["posts"]))
        blocks += f"""<div class="panel src"><h3><a href="{e(u)}" rel="noopener">{e(f['title'])}</a></h3>
<p class="note" style="margin:0 0 .4rem">{e(f.get('author',''))}</p><ul>{li}</ul></div>\n"""
    inner = f"""<div class="wrap">
<section class="post-head">
<div class="eyebrow">further reading</div>
<h1>Go deeper</h1>
<p>Scripture comes first. These are the books and teachings the reflections have pointed to so far, each with the days that drew on it. Read them the way we hope you will read anything: with the Bible open, testing everything by it.</p>
</section>
{blocks}
</div>"""
    return head("Further reading", "Books and teachings that the daily What God Is Like reflections point to, with the days that drew on them.", "/further-reading/") + shell(inner, "read")


def not_found():
    inner = """<div class="wrap"><section class="hero"><div class="eyebrow">404</div><h1>Page not found</h1>
<p class="lead">That page is not here, but God is.</p><div class="btns"><a class="btn primary" href="/">Go home</a><a class="btn" href="/devotionals/">Browse the archive</a></div></section></div>"""
    return head("Page not found", "Page not found.", "/404.html").replace('<meta name="description"', '<meta name="robots" content="noindex">\n<meta name="description"') + shell(inner)


def sitemap(posts):
    urls = [("/", posts[-1]["date"], "daily", "1.0"), ("/devotionals/", posts[-1]["date"], "daily", "0.9"),
            ("/about/", posts[-1]["date"], "monthly", "0.6"), ("/further-reading/", posts[-1]["date"], "weekly", "0.5")]
    urls += [(p["url"], p["date"], "yearly", "0.8") for p in reversed(posts)]
    body = "\n".join(f"  <url><loc>{BASE}{u}</loc><lastmod>{d}</lastmod><changefreq>{c}</changefreq><priority>{pr}</priority></url>" for u, d, c, pr in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'


def feed(posts):
    items = ""
    for p in list(reversed(posts))[:30]:
        dt = datetime.fromisoformat(p["created_at"].replace("Z", "+00:00")) if p.get("created_at") else datetime.strptime(p["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        items += f"""<item><title>{e(p['title'])}</title><link>{BASE}{p['url']}</link><guid>{BASE}{p['url']}</guid><pubDate>{format_datetime(dt)}</pubDate><description>{e(p['text'])}</description></item>\n"""
    now = format_datetime(datetime.now(timezone.utc))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{e(NAME)}</title><link>{BASE}/</link><description>{e(SITE['tagline'])}</description><language>en</language><lastBuildDate>{now}</lastBuildDate>
{items}</channel></rss>
"""


def main():
    posts = load_posts()
    write("/", home(posts))
    write("/about/", about())
    write("/devotionals/", archive(posts))
    write("/further-reading/", further(posts))
    for i, p in enumerate(posts):
        write(p["url"], post_page(posts, i))
    write("/404.html", not_found())
    (ROOT / "sitemap.xml").write_text(sitemap(posts), encoding="utf-8")
    (ROOT / "feed.xml").write_text(feed(posts), encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    pages = 4 + len(posts) + 1
    print(f"built {pages} HTML pages ({len(posts)} devotionals) for {BASE}")


if __name__ == "__main__":
    main()
