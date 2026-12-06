#!/usr/bin/env python3
"""Send the daily What God Is Like devotional as a Kit v4 broadcast.

Reads posts from ../posts.json and the Kit v4 API key from
/workspace/secrets/kit_whatgodislike_v4.key (or $KIT_API_KEY_FILE /
$KIT_API_KEY). Never prints the key.

  python3 newsletter/send_newsletter.py --dry-run
      Render HTML for the latest (or --date) post to newsletter/out-<date>.html.
      No API call.

  python3 newsletter/send_newsletter.py --date 2026-12-05 --draft
      Create a Kit draft (send_at omitted) and print its id. Not logged as sent.

  python3 newsletter/send_newsletter.py --send
      Create a public broadcast with send_at=now, to all subscribers, and
      record the date in newsletter/sent.json. Refuses a date already logged
      unless --force is also given.

Kit notes (v4, https://developers.kit.com/v4):
  - Header: X-Kit-Api-Key
  - email_template_id is optional; the account default is used if omitted.
    Classic/HTML templates wrap `content` and add Kit's unsubscribe + address
    footer. Starting point templates expect a full email including
    {{ unsubscribe_url }} and {{ address }}. This script prefers an HTML
    template so Kit can add the footer itself.
  - subscriber_filter is optional; omitting it sends to all subscribers.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SENT_LOG = HERE / "sent.json"
DEFAULT_KEY_FILE = Path("/workspace/secrets/kit_whatgodislike_v4.key")
API_BASE = "https://api.kit.com/v4"

NAVY = "#0d162d"
PANEL = "#18284c"
GOLD = "#c4ac7a"
CREAM = "#f3e6c8"
# Body copy on a light email background (cream/gold text is for dark site pages).
INK = "#1c2438"
MUTED = "#5c6478"
PAGE = "#f4efe4"

e = html.escape


def slugify(title: str) -> str:
    s = title.lower().replace("’ll", " will").replace("'ll", " will")
    s = s.replace("’", "").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def nice_date(d: str) -> str:
    dt = datetime.strptime(d, "%Y-%m-%d")
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def load_posts() -> list[dict]:
    posts = json.loads((ROOT / "posts.json").read_text())
    posts.sort(key=lambda p: p["date"])
    return posts


def find_post(posts: list[dict], date: str | None) -> dict:
    if date:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            sys.exit("--date must be YYYY-MM-DD")
        for p in posts:
            if p["date"] == date:
                return p
        sys.exit(f"no post in posts.json for {date}")
    if not posts:
        sys.exit("posts.json is empty")
    return posts[-1]


def first_line(text: str) -> str:
    for line in text.replace("\r\n", "\n").split("\n"):
        line = line.strip()
        if line:
            return line
    return text.strip()


def site_origin(base_url: str) -> str:
    """Prefer https when the custom-domain certificate actually validates."""
    https = "https://whatgodislike.org"
    http = "http://whatgodislike.org"
    configured = (base_url or https).rstrip("/")
    probe = https if configured.startswith("https://") else configured
    if probe.startswith("https://"):
        try:
            req = urllib.request.Request(probe + "/", method="HEAD")
            with urllib.request.urlopen(req, timeout=12) as resp:
                if 200 <= resp.status < 400:
                    return https
        except Exception:
            pass
        # Some hosts reject HEAD; try a short GET.
        try:
            with urllib.request.urlopen(probe + "/", timeout=12) as resp:
                if 200 <= resp.status < 400:
                    return https
        except Exception:
            pass
    return http


def post_url(origin: str, post: dict) -> str:
    slug = f"{post['date']}-{slugify(post['title'])}"
    return f"{origin}/devotionals/{slug}/"


def card_url(origin: str, post: dict) -> str | None:
    card = post.get("card") or ""
    if not card:
        return None
    return f"{origin}/{card.lstrip('/')}"


def paragraphs_html(text: str) -> str:
    blocks = re.split(r"\n\s*\n", text.strip())
    out = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        inner = e(block).replace("\n", "<br>\n")
        out.append(
            f'<p style="margin:0 0 18px 0;font-family:Georgia,\'Times New Roman\',Times,serif;'
            f'font-size:18px;line-height:1.7;color:{INK};">{inner}</p>'
        )
    return "\n".join(out)


def render_body(post: dict, origin: str, include_kit_footer: bool = False) -> str:
    """Inner HTML for Kit `content` (Classic/HTML templates wrap this)."""
    title = e(post["title"])
    date = e(nice_date(post["date"]))
    url = post_url(origin, post)
    verse = e(post.get("verse_quote") or "").strip()
    verse_ref = e(post.get("verse_ref") or "").strip()
    card = card_url(origin, post)
    alt = e(f"{post['title']} — {post.get('verse_ref') or ''}".strip(" —"))

    card_block = ""
    if card:
        card_block = f"""
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 28px 0;">
  <tr>
    <td align="center">
      <a href="{e(url)}" target="_blank" style="text-decoration:none;">
        <img src="{e(card)}" alt="{alt}" width="540" style="display:block;width:100%;max-width:540px;height:auto;border:0;border-radius:4px;">
      </a>
    </td>
  </tr>
</table>"""

    verse_block = ""
    if verse:
        ref_html = f" — {verse_ref}" if verse_ref else ""
        verse_block = f"""
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:8px 0 28px 0;">
  <tr>
    <td style="border-left:3px solid {GOLD};padding:4px 0 4px 18px;">
      <p style="margin:0 0 8px 0;font-family:Georgia,'Times New Roman',Times,serif;font-size:18px;line-height:1.65;font-style:italic;color:{NAVY};">“{verse}”</p>
      <p style="margin:0;font-family:Georgia,'Times New Roman',Times,serif;font-size:14px;letter-spacing:0.04em;color:{GOLD};">{ref_html and (verse_ref + ' (NKJV)') or ''}</p>
    </td>
  </tr>
</table>"""

    footer = ""
    if include_kit_footer:
        footer = f"""
<p style="margin:36px 0 0 0;font-family:Georgia,'Times New Roman',Times,serif;font-size:12px;line-height:1.6;color:{MUTED};">
  <a href="{{{{ unsubscribe_url }}}}" style="color:{MUTED};">Unsubscribe</a><br>
  {{{{ address }}}}
</p>"""

    return f"""
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:{PAGE};">
  <tr>
    <td align="center" style="padding:24px 12px;">
      <table role="presentation" width="600" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;background:#ffffff;">
        <tr>
          <td style="background:{NAVY};padding:22px 32px;text-align:center;border-bottom:3px solid {GOLD};">
            <p style="margin:0;font-family:Georgia,'Times New Roman',Times,serif;font-size:13px;letter-spacing:0.22em;text-transform:uppercase;color:{GOLD};">What God Is Like</p>
          </td>
        </tr>
        <tr>
          <td style="padding:36px 32px 40px 32px;">
            <p style="margin:0 0 10px 0;font-family:Georgia,'Times New Roman',Times,serif;font-size:13px;letter-spacing:0.08em;text-transform:uppercase;color:{GOLD};">{date}</p>
            <h1 style="margin:0 0 28px 0;font-family:Georgia,'Times New Roman',Times,serif;font-size:28px;line-height:1.3;font-weight:normal;color:{NAVY};">{title}</h1>
            {card_block}
            {paragraphs_html(post.get("text") or "")}
            {verse_block}
            <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:8px 0 28px 0;">
              <tr>
                <td style="background:{NAVY};border-radius:3px;">
                  <a href="{e(url)}" target="_blank" style="display:inline-block;padding:14px 26px;font-family:Georgia,'Times New Roman',Times,serif;font-size:16px;line-height:1;color:{CREAM};text-decoration:none;border-radius:3px;">Read on whatgodislike.org</a>
                </td>
              </tr>
            </table>
            <p style="margin:0;font-family:Georgia,'Times New Roman',Times,serif;font-size:16px;line-height:1.7;color:{MUTED};">Until tomorrow — a quiet invitation to keep looking at God as He really is.</p>
            {footer}
          </td>
        </tr>
        <tr>
          <td style="background:{PANEL};padding:14px 32px;text-align:center;">
            <p style="margin:0;font-family:Georgia,'Times New Roman',Times,serif;font-size:11px;letter-spacing:0.14em;text-transform:uppercase;color:{GOLD};">What God Is Like</p>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>
""".strip()


def render_preview_html(post: dict, origin: str) -> str:
    body = render_body(post, origin, include_kit_footer=False)
    title = e(post["title"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — What God Is Like</title>
</head>
<body style="margin:0;padding:0;background:{PAGE};">
{body}
</body>
</html>
"""


def load_key() -> str:
    env_key = os.environ.get("KIT_API_KEY", "").strip()
    if env_key:
        return env_key
    path = Path(os.environ.get("KIT_API_KEY_FILE") or DEFAULT_KEY_FILE)
    if not path.is_file():
        sys.exit(f"Kit API key file not found: {path}")
    key = path.read_text().strip()
    if not key:
        sys.exit(f"Kit API key file is empty: {path}")
    return key


def api(method: str, path: str, body: dict | None = None, key: str | None = None) -> tuple[int, object]:
    """Call Kit v4. Returns (status, parsed JSON or None). Never logs the key."""
    key = key or load_key()
    url = API_BASE + path
    data = None
    headers = {
        "X-Kit-Api-Key": key,
        "Accept": "application/json",
    }
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            status = resp.status
            payload = json.loads(raw.decode()) if raw else None
            return status, payload
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            payload = json.loads(raw.decode()) if raw else {"errors": [err.reason]}
        except json.JSONDecodeError:
            payload = {"errors": [raw.decode("utf-8", "replace")[:500] or err.reason]}
        return err.code, payload
    except urllib.error.URLError as err:
        sys.exit(f"Kit API request failed: {err.reason}")


def format_errors(payload: object) -> str:
    if isinstance(payload, dict) and "errors" in payload:
        errs = payload["errors"]
        if isinstance(errs, list):
            return "; ".join(str(x) for x in errs)
        return str(errs)
    return json.dumps(payload) if payload is not None else "(no body)"


def choose_template(templates: list[dict]) -> tuple[int | None, str, bool]:
    """Return (template_id or None, reason, include_kit_footer_liquid)."""
    default = next((t for t in templates if t.get("is_default")), None)
    html_templates = [t for t in templates if (t.get("category") or "").lower() == "html"]
    if default and (default.get("category") or "").lower() != "starting point":
        return (
            default["id"],
            f"account default {default.get('name')!r} ({default.get('category')})",
            False,
        )
    for name in ("Classic", "Text Only", "Modern", "Card"):
        t = next((x for x in html_templates if x.get("name") == name), None)
        if t:
            reason = f"{t['name']!r} (HTML)"
            if default:
                reason += f"; default was {default.get('name')!r} ({default.get('category')})"
            return t["id"], reason, False
    if html_templates:
        t = html_templates[0]
        return t["id"], f"{t.get('name')!r} (HTML)", False
    if default:
        return (
            default["id"],
            f"account default {default.get('name')!r} ({default.get('category')}); including Liquid unsubscribe/address",
            True,
        )
    return None, "no templates listed; omitting email_template_id; including Liquid unsubscribe/address", True


def load_sent() -> dict:
    if not SENT_LOG.exists():
        return {}
    try:
        data = json.loads(SENT_LOG.read_text())
    except json.JSONDecodeError:
        sys.exit(f"could not parse {SENT_LOG}")
    return data if isinstance(data, dict) else {}


def write_sent(log: dict) -> None:
    SENT_LOG.write_text(json.dumps(log, indent=2, ensure_ascii=False) + "\n")


def build_payload(post: dict, origin: str, *, public: bool, send_at: str | None,
                  template_id: int | None, include_kit_footer: bool) -> dict:
    payload = {
        "subject": post["title"],
        "preview_text": first_line(post.get("text") or post["title"]),
        "description": f"Daily devotional for {post['date']}",
        "content": render_body(post, origin, include_kit_footer=include_kit_footer),
        "public": public,
        "send_at": send_at,
        "thumbnail_url": card_url(origin, post),
        "thumbnail_alt": f"{post['title']} — {post.get('verse_ref') or 'What God Is Like'}".strip(" —"),
    }
    if template_id is not None:
        payload["email_template_id"] = template_id
    # subscriber_filter omitted on purpose: Kit then sends to all subscribers.
    return payload


def resolve_template(key: str) -> tuple[int | None, str, bool, list[dict]]:
    status, data = api("GET", "/email_templates?per_page=100", key=key)
    if status != 200 or not isinstance(data, dict):
        print(f"warning: GET /v4/email_templates returned {status}: {format_errors(data)}", file=sys.stderr)
        return None, "could not list templates; omitting email_template_id", False, []
    templates = data.get("email_templates") or []
    tid, reason, liquid = choose_template(templates)
    return tid, reason, liquid, templates


def cmd_dry_run(post: dict, origin: str) -> Path:
    out = HERE / f"out-{post['date']}.html"
    out.write_text(render_preview_html(post, origin), encoding="utf-8")
    print(f"dry-run: wrote {out}")
    print(f"  subject: {post['title']}")
    print(f"  preview: {first_line(post.get('text') or post['title'])}")
    print(f"  post:    {post_url(origin, post)}")
    card = card_url(origin, post)
    if card:
        print(f"  card:    {card}")
    return out


def cmd_draft_or_send(post: dict, origin: str, *, send: bool, force: bool) -> int:
    date = post["date"]
    log = load_sent()
    if send and date in log and not force:
        prev = log[date]
        sys.exit(
            f"{date} was already sent as broadcast {prev.get('broadcast_id')} "
            f"at {prev.get('sent_at')} (pass --force to send again)"
        )

    key = load_key()
    tid, reason, liquid, _templates = resolve_template(key)
    print(f"email template: {reason}" + (f" [id={tid}]" if tid is not None else ""))

    if send:
        send_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        public = True
    else:
        send_at = None
        public = False

    payload = build_payload(
        post, origin, public=public, send_at=send_at,
        template_id=tid, include_kit_footer=liquid,
    )
    status, data = api("POST", "/broadcasts", body=payload, key=key)
    if status not in (200, 201) or not isinstance(data, dict) or "broadcast" not in data:
        sys.exit(f"POST /v4/broadcasts failed ({status}): {format_errors(data)}")

    broadcast = data["broadcast"]
    bid = broadcast.get("id")
    print(f"{'sent' if send else 'draft'} broadcast id: {bid}")
    print(f"  subject: {broadcast.get('subject')}")
    print(f"  send_at: {broadcast.get('send_at')}")
    print(f"  public:  {broadcast.get('public')}")
    tmpl = broadcast.get("email_template") or {}
    if tmpl:
        print(f"  template:{tmpl.get('id')} {tmpl.get('name')}")

    if send:
        log[date] = {
            "broadcast_id": bid,
            "subject": post["title"],
            "sent_at": send_at,
            "post_url": post_url(origin, post),
        }
        write_sent(log)
        print(f"  logged:  {SENT_LOG}")
    return int(bid)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--date", help="YYYY-MM-DD (default: latest post in posts.json)")
    mode = a.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="write HTML preview; no API call")
    mode.add_argument("--draft", action="store_true", help="create a Kit draft (no send_at); print its id")
    mode.add_argument("--send", action="store_true", help="create a public broadcast with send_at=now")
    a.add_argument("--force", action="store_true", help="allow --send to resend a date already in sent.json")
    n = a.parse_args()

    if n.force and not n.send:
        sys.exit("--force is only valid with --send")

    site = json.loads((ROOT / "site.json").read_text())
    posts = load_posts()
    post = find_post(posts, n.date)
    origin = site_origin(site.get("base_url") or "http://whatgodislike.org")
    print(f"post {post['date']}: {post['title']}")
    print(f"site origin: {origin}")

    if n.dry_run:
        cmd_dry_run(post, origin)
        return
    cmd_draft_or_send(post, origin, send=n.send, force=n.force)


if __name__ == "__main__":
    main()
