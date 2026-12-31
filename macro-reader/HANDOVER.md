# Macro Reader: handover notes

Read this first if you are picking up this project in a new chat or session.
It records how the project is built, what has changed, what is broken, and what is planned.
Last updated: 31 December 2026.

---

## 1. What this is

A free, personal RSS and news reader for macro and rates research.
GitHub Actions fetches a list of sources every 3 hours and publishes a static page on
GitHub Pages, so it can be read from any browser (work, home, phone) with nothing
running on a personal computer.

- **Live page:** `https://<github-username>.github.io/macropaperreader/`
- **Repo:** `macropaperreader` (public, because free Pages needs a public repo)
- **Cost:** £0. Future AI features would use a Claude API key (pennies to a few pounds a month).

## 2. How it works

```
schedule (every 3h) or a push to the files below
        │
        ▼
GitHub Actions ──► fetch.py reads sources.yaml
                     ├─ RSS feeds via feedparser
                     └─ scrapers for sites with no RSS (currently only the DMO)
                   merges new items into site/items.json (deduped by link, 120-day window, 6,000 cap)
                   writes site/status.json (update time, failing sources, source list with groups)
        │
        ▼
commits items.json + status.json back to the repo, then deploys the site/ folder to Pages
        │
        ▼
site/index.html (single file: HTML, CSS, JS) loads the two JSON files and renders the reader
```

Read and starred state lives in each browser's localStorage, so it does **not** sync across devices.

## 3. Repo layout (important: files are nested)

The files were uploaded inside a `macro-reader/` folder, not at the repo root.
The workflow has to sit at the root, so it points into that folder.

```
macropaperreader/
├── .github/workflows/main.yml     ← the live workflow (root level, uses working-directory: macro-reader)
└── macro-reader/
    ├── HANDOVER.md                ← this file
    ├── README.md                  ← setup and everyday-use guide
    ├── sources.yaml               ← the feed list (edit this to add/remove sources)
    ├── fetch.py                   ← fetcher
    ├── requirements.txt           ← feedparser, requests, PyYAML, beautifulsoup4
    ├── index.html                 ← STRAY COPY uploaded by mistake; unused, safe to delete
    └── site/
        ├── index.html             ← the real reader page
        ├── items.json             ← generated, do not edit by hand
        └── status.json            ← generated, do not edit by hand
```

There may also be an unused `macro-reader/.github/` folder from the original upload. GitHub ignores it.

The live workflow (root `.github/workflows/main.yml`):
- triggers: cron `17 */3 * * *`, manual **Run workflow**, and pushes to `macro-reader/sources.yaml`, `macro-reader/fetch.py`, `macro-reader/site/index.html`
- `defaults.run.working-directory: macro-reader`
- uploads `macro-reader/site` as the Pages artifact
- repo settings required: **Pages → Source = GitHub Actions**, **Actions → Workflow permissions = Read and write**

## 4. Sources (`sources.yaml`)

Fields per source: `name`, `category` (becomes a tab), `type` (`rss` or `scrape`), `url`,
optional `group`, `keywords`, `enabled`, `note`.

| Category | Sources |
|---|---|
| Central banks | BoE (publications, speeches, news, statistics), Fed (monetary policy, speeches & testimony, FEDS Notes, H.4.1), ECB (press, blog, publications), BoJ (what's new) |
| Statistics | ONS releases (gov.uk Atom feed, filtered by keywords to CPI, labour, GDP, retail, public finances, PPI, trade, wages), DMO announcements (scraper) |
| Institutions | BIS research, BIS media releases, BIS central bankers' speeches, IMF news |
| Substacks | 15 newsletters via `https://<name>.substack.com/feed` |
| Videos | YouTube: Odd Lots (playlist), The Diary Of A CEO, Council on Foreign Relations, Dwarkesh Patel, The Rest Is Politics, Capital Flows, Big Think, In Good Company (NBIM, playlist), Invest Like the Best, The Real Eisman Playbook |

YouTube feed formats: `https://www.youtube.com/feeds/videos.xml?channel_id=UC...` (channel), `?playlist_id=PL...` (playlist), or `?user=<name>` (legacy username). Feeds list roughly the latest 15 uploads; older ones stay in `items.json` once collected.

Groups: the BoE, Fed, ECB and BoJ feeds carry `group: BoE` / `Fed` / `ECB` / `BoJ`, so the sidebar shows
one tick box per bank. Everything else has no group and shows as its own tick box.

## 5. Change log

| Date | Change |
|---|---|
| 25 Dec 2026 | Initial build: fetcher, reader page, workflow, README. Tested locally against sample feeds (desktop, mobile, dark mode). |
| 25 Dec 2026 | Fixed DMO scraper encoding (£ showed as Â£): BeautifulSoup now reads raw bytes. |
| 25 Dec 2026 | Mobile layout: filters fold behind a "Filters and sources" button; shorter search placeholder. |
| 25 Dec 2026 | Repo created; files landed in a nested `macro-reader/` folder, so the root workflow was rewritten with `working-directory: macro-reader`. First run succeeded (~380 items). |
| 25 Dec 2026 | `fetch.py`: User-Agent changed from a bot string to a normal Chrome string, to get past Substack's bot check. Substack items now come through on some runs. |
| 25 Dec 2026 | Grouping: added `group` field. `fetch.py` writes each source's group into `status.json`; `index.html` sidebar shows one tick box per group (BoE, Fed, ECB, BoJ). Rows still name the exact feed. |
| 25 Dec 2026 | Sidebar: added a select-all tick box next to each category name (shows a dash when only some sources are on). |
| 25 Dec 2026 | Added this HANDOVER.md. |
| 26 Dec 2026 | Added a **Videos** category with 7 YouTube feeds (Odd Lots playlist plus 6 channels). `sources.yaml` only; no code changes needed, since tabs come from categories. Checked that feedparser reads YouTube's Atom format (title, link, date, description). |
| 29 Dec 2026 | Added 3 Videos feeds: In Good Company (NBIM playlist), Invest Like the Best (@ILTB_Podcast), The Real Eisman Playbook (@RealEismanPlaybook). Channel IDs taken from Social Blade, not checked on YouTube. `sources.yaml` only. |
| 29 Dec 2026 | A re-run of an old scheduled run failed at "Save collected items" (`! [rejected] main -> main (fetch first)`): it pushed from an out-of-date commit after new files had been uploaded. Fix: `git pull --rebase origin main` before `git push` in the root workflow, which is `.github/workflows/main.yml` (earlier notes called it update.yml). Use **Run workflow**, not **Re-run**, for a fresh run. |
| 31 Dec 2026 | A normal scheduled run also hit `fetch first`, so the push race isn't only from re-runs. Likely causes: two workflow files both running on the schedule, or an upload landing mid-run. "Save collected items" now does `git pull --rebase` (aborts cleanly on conflict) and treats a failed push as a warning, not a failure, so the site still deploys and the next run catches up. Check that `.github/workflows/` holds only one workflow. |

## 6. Known issues

| Issue | Status / next step |
|---|---|
| **Substack returns 403 on some runs** | Substack blocks GitHub's servers intermittently. Items that get through are kept. Reliable fix: route Substack via Gmail (see roadmap). |
| **IMF news returns 404** | Feed URL is wrong. Find the correct one on imf.org or set `enabled: false`. |
| **DMO scraper failed on one run** | May be intermittent or a layout change. Check the banner over the next few runs; if persistent, inspect dmo.gov.uk and update `fetch_dmo()`. |
| **Stray `macro-reader/index.html`** | Unused. Delete when convenient (open file → … → Delete file → commit twice). |
| **CFR video feed unconfirmed** | Uses `?user=cfr` because the channel ID couldn't be found. If it fails, get the ID (channel page → Share channel → Copy channel ID) and switch to `channel_id=`. |
| **YouTube feeds may be blocked like Substack** | Not yet tested from GitHub (couldn't be fetched from the assistant's tools). Watch the banner after the first run. |
| **Noisy video channels** | Capital Flows streams most weekdays; Diary of a CEO and CFR post often, including Shorts and clips. Use `keywords:` or untick in the sidebar if they swamp the tab. |
| **Read/starred don't sync** | By design for now (localStorage). Syncing needs a small backend; deprioritised. |
| **Scheduled runs pause after 60 days of no activity** | Unlikely to bite because the bot commits every run, but a manual run or any commit resets it. |

## 7. Roadmap (agreed, not yet built)

In the order agreed:

1. **Add more sources and recategorise the tabs.** Waiting on the owner's list of links and preferred tab names.
2. **AI layer** (needs a Claude API key stored as a GitHub Actions secret, never in the page):
   - 2-line summary, theme tags and a relevance score per new item
   - a "Top 5 today" strip and a "My coverage" tab (UK rates, SSAs, swaps)
3. **YouTube key takeaways:** channels are now in (see Videos). Next: pull transcripts, show 3-5 AI takeaways per video. Risk: YouTube may block transcript requests from GitHub, in which case run that step locally or add a "summarise this URL" box. Show short takeaways only, never full transcripts (the page is public).
4. **Central bank speech tracker:** score BoE/ECB/Fed speeches hawkish/dovish with a key quote; chart per MPC member on a second page (`site/speeches.html`).
5. **Morning email digest** (weekdays ~06:30): top items, video takeaways, the day's events.
6. **Calendar tab:** BoE/ECB/Fed meetings, ONS releases, DMO auctions.
7. **Substack via Gmail:** a Google Apps Script that reads Substack emails and publishes titles and links as a private feed for `fetch.py`.

Decided against for now: cross-device sync, podcast audio transcription.
Everything stays on **one site** (tabs or extra pages in this repo), not separate websites.

## 8. Rules for whoever works on this next

- **Change only what is asked.** Do not switch sources off, regroup things or "tidy up" unrequested. If something else looks worth changing, suggest it and wait.
- **Deliver whole files and say exactly where each goes** (`macro-reader/` vs `macro-reader/site/`). The owner updates the repo by uploading files with the same name into the right folder, or pasting into GitHub's editor.
- **Grouping needs all three files** (`sources.yaml`, `fetch.py`, `site/index.html`); keep them in step.
- **Test before handing over:** run `fetch.py` against local sample feeds and render the page headlessly (desktop, mobile, dark mode) to check for console errors.
- **Keep it public-safe:** public sources only; nothing behind logins or paywalls; no work or client material; no API keys in the page or repo files (use GitHub secrets).
- **Keep the free model:** GitHub Actions + Pages. Anything needing a paid service should be flagged first.
- Plain, direct explanations; brief unless asked for detail.
