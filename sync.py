"""Save free Substack posts as local markdown files."""
import argparse
import html
import json
import sys
import time
import tomllib
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from bs4 import BeautifulSoup
from markdownify import markdownify

CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"
# exists only while the last real run had a failure; ~/.zshrc prints it in every new terminal
FAILED_FLAG = Path("~/Library/Logs/substack-sync.failed").expanduser()


@dataclass
class Post:
    slug: str
    title: str
    subtitle: str
    date: datetime
    url: str
    html: str


@dataclass
class Stats:
    written: int = 0
    unchanged: int = 0
    skipped: int = 0


# Both sources yield None for a post that must be skipped (paid, or a restack in the archive), so it gets counted.
def rss_posts(pub, fetch):
    root = ET.fromstring(fetch(f"https://{pub}.substack.com/feed"))
    for item in root.iterfind("./channel/item"):
        url = item.findtext("link")
        body = item.findtext(CONTENT) or ""
        if is_paywalled_preview(body, url):
            yield None
            continue
        yield Post(
            slug=url.rstrip("/").rsplit("/p/", 1)[1],
            title=html.unescape(item.findtext("title")),
            subtitle=html.unescape(item.findtext("description") or ""),
            date=parsedate_to_datetime(item.findtext("pubDate")),
            url=url,
            html=body,
        )


def is_paywalled_preview(body, url):
    """Paid posts in RSS are cut off and end with a "Read more" link back to the post."""
    links = BeautifulSoup(body, "html.parser").find_all("a")
    if not links or links[-1].get_text(strip=True) != "Read more":
        return False
    return urlsplit(links[-1].get("href", ""))._replace(query="", fragment="").geturl().rstrip("/") == url.rstrip("/")


def archive_posts(pub, fetch):
    """Every post via Substack's unofficial archive API; the list has no bodies, so each post is fetched."""
    base = f"https://{pub}.substack.com/api/v1"
    cursor = None
    used = set()
    while True:
        query = {"sort": "new", "limit": 20}
        if cursor:
            query["cursor"] = cursor
        page = json.loads(fetch(f"{base}/archive?{urlencode(query)}"))
        for entry in page["posts"]:
            if entry["type"] == "restack" or entry["audience"] != "everyone":
                yield None
                continue
            post = json.loads(fetch(f"{base}/posts/{entry['slug']}"))
            yield Post(
                slug=post["slug"],
                title=post["title"],
                subtitle=post["description"] or "",
                date=datetime.fromisoformat(post["post_date"]),
                url=post["canonical_url"],
                html=post["body_html"],
            )
        if cursor:
            used.add(cursor)
        cursor = page.get("nextCursor")
        if not cursor or not page["posts"]:
            return
        if cursor in used:
            raise RuntimeError(f"archive paging looped back to cursor {cursor}")


def to_markdown(post, pub):
    soup = BeautifulSoup(post.html, "html.parser")
    for link in soup.select("a.image-link"):
        link.unwrap()
    body = markdownify(str(soup), heading_style="ATX", bullets="-").strip()
    frontmatter = "\n".join([
        "---",
        f"title: {json.dumps(post.title, ensure_ascii=False)}",
        f"subtitle: {json.dumps(post.subtitle, ensure_ascii=False)}",
        f"date: {post.date.astimezone(timezone.utc):%Y-%m-%d}",
        f"url: {post.url}",
        f"pub: {pub}",
        "---",
    ])
    return f"{frontmatter}\n\n{body}\n"


def sync(pub, out_dir, fetch, backfill=False, dry_run=False):
    stats = Stats()
    posts = archive_posts(pub, fetch) if backfill else rss_posts(pub, fetch)
    for post in posts:
        if post is None:
            stats.skipped += 1
            continue
        path = Path(out_dir) / f"{post.date.astimezone(timezone.utc):%Y-%m-%d}-{post.slug}.md"
        text = to_markdown(post, pub)
        if path.exists() and path.read_text() == text:
            stats.unchanged += 1
            continue
        if not dry_run:
            path.write_text(text)
        stats.written += 1
    return stats


def http_fetch(url):
    time.sleep(1)  # be polite to Substack during a backfill of every post
    request = urllib.request.Request(url, headers={"User-Agent": "substack-sync/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backfill", action="store_true", help="walk the full archive instead of the RSS feed")
    parser.add_argument("--dry-run", action="store_true", help="count what would change without writing")
    args = parser.parse_args()

    pubs = tomllib.loads((Path(__file__).parent / "pubs.toml").read_text())
    failed = []
    for pub, folder in pubs.items():
        out_dir = Path(folder).expanduser()
        try:
            if not args.dry_run:
                out_dir.mkdir(exist_ok=True)
            stats = sync(pub, out_dir, http_fetch, backfill=args.backfill, dry_run=args.dry_run)
        except Exception as error:
            failed.append(pub)
            print(f"{datetime.now():%Y-%m-%d %H:%M} {pub}: FAILED {error!r}", file=sys.stderr)
            continue
        print(f"{datetime.now():%Y-%m-%d %H:%M} {pub}: {stats.written} written, "
              f"{stats.unchanged} unchanged, {stats.skipped} skipped{' (dry run)' if args.dry_run else ''}")
    if args.dry_run:
        sys.exit(1 if failed else 0)
    if failed:
        FAILED_FLAG.write_text(f"{datetime.now():%Y-%m-%d %H:%M} {', '.join(failed)}\n")
        sys.exit(1)
    FAILED_FLAG.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
