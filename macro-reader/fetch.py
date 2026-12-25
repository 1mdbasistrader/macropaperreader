"""Macro Reader fetcher.

Reads sources.yaml, pulls every feed, merges new items into site/items.json,
and writes site/status.json (last update time + any failing sources).

Run locally:  pip install -r requirements.txt && python fetch.py
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin

import feedparser
import requests
import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
SOURCES_FILE = ROOT / "sources.yaml"
ITEMS_FILE = ROOT / "site" / "items.json"
STATUS_FILE = ROOT / "site" / "status.json"

KEEP_DAYS = 120          # drop items older than this
MAX_ITEMS = 6000         # hard cap on stored items
SUMMARY_CHARS = 280      # summary length shown on the page
TIMEOUT = 25
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.9, */*;q=0.8",
}

TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")
DMO_DATE_RE = re.compile(r"\((\d{2})/(\d{2})/(\d{4})\)\s*$")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def clean_text(raw: str | None, limit: int | None = None) -> str:
    if not raw:
        return ""
    text = html.unescape(TAG_RE.sub(" ", raw))
    text = SPACE_RE.sub(" ", text).strip()
    if limit and len(text) > limit:
        text = text[: limit - 1].rsplit(" ", 1)[0] + "…"
    return text


def item_id(link: str, title: str) -> str:
    return hashlib.sha1((link or title).encode("utf-8")).hexdigest()[:16]


def to_iso(struct_time) -> str | None:
    if not struct_time:
        return None
    try:
        return datetime(*struct_time[:6], tzinfo=timezone.utc).isoformat()
    except (TypeError, ValueError):
        return None


def fetch_rss(src: dict) -> list[dict]:
    resp = requests.get(src["url"], headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    feed = feedparser.parse(resp.content)
    if feed.bozo and not feed.entries:
        raise ValueError(f"could not parse feed ({feed.bozo_exception.__class__.__name__})")
    items = []
    for e in feed.entries:
        title = clean_text(e.get("title"))
        link = e.get("link") or ""
        if not title or not link:
            continue
        published = to_iso(e.get("published_parsed") or e.get("updated_parsed"))
        summary = clean_text(e.get("summary") or e.get("description"), SUMMARY_CHARS)
        items.append({"title": title, "link": link, "published": published, "summary": summary})
    return items


def fetch_dmo(src: dict) -> list[dict]:
    """DMO has no RSS: pick links whose text ends with a (DD/MM/YYYY) date."""
    resp = requests.get(src["url"], headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    # pass raw bytes so BeautifulSoup detects the encoding (avoids "Â£" mojibake)
    soup = BeautifulSoup(resp.content, "html.parser")
    items, seen = [], set()
    for a in soup.find_all("a", href=True):
        text = clean_text(a.get_text(" "))
        m = DMO_DATE_RE.search(text)
        if not m:
            continue
        link = urljoin(src["url"], a["href"])
        if link in seen:
            continue
        seen.add(link)
        dd, mm, yyyy = m.groups()
        title = DMO_DATE_RE.sub("", text).strip()
        try:
            published = datetime(int(yyyy), int(mm), int(dd), tzinfo=timezone.utc).isoformat()
        except ValueError:
            published = None
        items.append({"title": title, "link": link, "published": published, "summary": ""})
    if not items:
        raise ValueError("no dated links found; the page layout may have changed")
    return items


def fetch_scrape(src: dict) -> list[dict]:
    if "dmo.gov.uk" in src["url"]:
        return fetch_dmo(src)
    raise ValueError("no scraper written for this site yet")


def fetch_source(src: dict) -> tuple[dict, list[dict], str | None]:
    try:
        raw = fetch_rss(src) if src.get("type", "rss") == "rss" else fetch_scrape(src)
        keywords = [k.lower() for k in src.get("keywords", [])]
        if keywords:
            raw = [i for i in raw if any(k in i["title"].lower() for k in keywords)]
        return src, raw, None
    except Exception as exc:  # noqa: BLE001 - one bad source must not stop the run
        return src, [], f"{exc.__class__.__name__}: {str(exc)[:160]}"


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def main() -> int:
    config = yaml.safe_load(SOURCES_FILE.read_text(encoding="utf-8"))
    sources = [s for s in config.get("sources", []) if s.get("enabled", True)]

    existing = {i["id"]: i for i in load_json(ITEMS_FILE, [])}
    run_at = now_utc()
    run_iso = run_at.isoformat()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(fetch_source, sources))

    failures, ok, new_count = [], 0, 0
    for src, items, err in results:
        if err:
            failures.append({"name": src["name"], "url": src["url"], "error": err})
            print(f"FAIL  {src['name']}: {err}", file=sys.stderr)
            continue
        ok += 1
        for it in items:
            iid = item_id(it["link"], it["title"])
            if iid in existing:
                # refresh fields that can change, keep first_seen
                existing[iid].update({k: v for k, v in it.items() if v})
                continue
            existing[iid] = {
                "id": iid,
                "source": src["name"],
                "category": src.get("category", "Other"),
                "first_seen": run_iso,
                **it,
            }
            new_count += 1
        print(f"ok    {src['name']}: {len(items)} items")

    # prune old items and cap size
    cutoff = run_at - timedelta(days=KEEP_DAYS)

    def sort_key(i):
        return i.get("published") or i.get("first_seen") or ""

    kept = []
    for i in existing.values():
        stamp = sort_key(i)
        try:
            if stamp and datetime.fromisoformat(stamp) < cutoff:
                continue
        except ValueError:
            pass
        kept.append(i)
    kept.sort(key=sort_key, reverse=True)
    kept = kept[:MAX_ITEMS]

    ITEMS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ITEMS_FILE.write_text(json.dumps(kept, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    STATUS_FILE.write_text(
        json.dumps(
            {
                "updated_at": run_iso,
                "sources_ok": ok,
                "sources_total": len(sources),
                "new_items": new_count,
                "failures": failures,
                "sources": [
                    {"name": s["name"], "category": s.get("category", "Other"), "group": s.get("group", s["name"])}
                    for s in sources
                ],
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"\n{ok}/{len(sources)} sources ok, {new_count} new items, {len(kept)} stored")
    return 0


if __name__ == "__main__":
    sys.exit(main())
