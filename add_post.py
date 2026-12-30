#!/usr/bin/env python3
"""Add one day's devotional to the site, then rebuild every page, the archive,
the sitemap and the RSS feed.

Example (what the daily routine runs after Randall's main post is live):

  python3 add_post.py \\
    --date 2026-12-06 \\
    --title "Title From The Card" \\
    --post-id 2129500000000000000 \\
    --reply-id 2129500000000000001 \\
    --text-file /tmp/post.txt \\
    --refs "John 3:16; Romans 5:8" \\
    --verse-quote "For God so loved the world..." \\
    --verse-ref "John 3:16" \\
    --card /workspace/gabriel-devotional/cards/daily/2026-12-06.png \\
    --further-title 'Steps to Christ, chapter 1, “God’s Love for Man”' \\
    --further-author "Ellen G. White" \\
    --further-url https://m.egwwritings.org/en/book/108.21

--text may be given inline instead of --text-file (use \\n\\n for paragraph breaks).
Any trailing t.co link on the post text is stripped automatically.
Re-running with an existing --date replaces that day's entry (safe to repeat).
Add --git to also `git add -A && git commit` (never pushes; the routine pushes).
"""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--date", required=True, help="YYYY-MM-DD (Pacific date of the post)")
    a.add_argument("--title", required=True)
    a.add_argument("--post-id", required=True, help="X id of the main post")
    a.add_argument("--reply-id", default=None, help="X id of the source reply (optional)")
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--text")
    g.add_argument("--text-file")
    a.add_argument("--refs", required=True, help='semicolon-separated, e.g. "John 12:32; Colossians 1:20"')
    a.add_argument("--verse-quote", required=True, help="the verse shown on the card (NKJV), without quote marks")
    a.add_argument("--verse-ref", required=True)
    a.add_argument("--card", required=True, help="path to the 1080x1350 card PNG")
    a.add_argument("--further-title", required=True)
    a.add_argument("--further-url", required=True)
    a.add_argument("--further-author", default="")
    a.add_argument("--created-at", default=None, help="ISO UTC time of the post, e.g. 2026-12-06T14:10:00.000Z")
    a.add_argument("--git", action="store_true")
    n = a.parse_args()

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", n.date):
        sys.exit("--date must be YYYY-MM-DD")
    text = Path(n.text_file).read_text() if n.text_file else n.text.replace("\\n", "\n")
    text = re.sub(r"\s*https://t\.co/\S+\s*$", "", text.strip()).strip()
    card = Path(n.card)
    if not card.exists():
        sys.exit(f"card not found: {card}")
    dest = ROOT / "assets" / "cards" / f"{n.date}.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(card, dest)

    entry = dict(date=n.date, title=n.title.strip(), post_id=n.post_id, reply_id=n.reply_id, text=text,
                 refs=[r.strip() for r in n.refs.split(";") if r.strip()],
                 verse_quote=n.verse_quote.strip(), verse_ref=re.sub(r",?\s*NKJV\s*$", "", n.verse_ref.strip()).strip(),
                 further=dict(title=n.further_title, author=n.further_author, url=n.further_url),
                 card=f"assets/cards/{n.date}.png", created_at=n.created_at)
    pj = ROOT / "posts.json"
    posts = json.loads(pj.read_text())
    posts = [p for p in posts if p["date"] != n.date] + [entry]
    posts.sort(key=lambda p: p["date"])
    pj.write_text(json.dumps(posts, indent=1, ensure_ascii=False) + "\n")
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)
    print(f"added {n.date}: /devotionals/{n.date}-…/  ({len(posts)} posts total)")
    if n.git:
        subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-m", f"Add devotional {n.date}: {n.title}"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
