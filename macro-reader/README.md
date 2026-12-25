# Macro Reader

A free personal RSS and news reader. GitHub fetches your sources every 3 hours and
publishes a web page you can open from any browser, at work or at home. Nothing runs
on your own computer, and it costs nothing.

## What's inside

| File | What it does |
|---|---|
| `sources.yaml` | Your list of feeds. Edit this to add or remove sources. |
| `fetch.py` | Pulls every feed and saves new items to `site/items.json`. |
| `site/index.html` | The reader page: tabs, search, source filters, unread and starred. |
| `.github/workflows/update.yml` | The schedule that runs the fetch and publishes the page. |

## One-time setup (about 10 minutes)

1. **Create a GitHub account** at github.com if you don't have one. Use your personal email, not your work one.
2. **Create a new repository.** Click **New**, name it something like `macro-reader`, choose **Public**, and click **Create repository**.
   - Why public: GitHub Pages is free only for public repositories. The page only shows public feeds, but anyone who finds the address can see your source list. Pick an unguessable repo name if that bothers you. A private repo with Pages needs a paid GitHub plan.
3. **Upload the files.** On the new repo page, click **uploading an existing file**, then drag in everything from this folder **including the hidden `.github` folder**. If your file browser hides it, upload `update.yml` separately into a folder you create called `.github/workflows/` (use **Add file → Create new file** and type `.github/workflows/update.yml` as the name, then paste the contents). Click **Commit changes**.
4. **Turn on Pages.** Go to **Settings → Pages**. Under **Build and deployment → Source**, choose **GitHub Actions**.
5. **Allow the workflow to save data.** Go to **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, and save.
6. **Run it once.** Go to the **Actions** tab, click **Update feeds** on the left, then **Run workflow**. It takes about a minute.
7. **Open your reader** at `https://<your-username>.github.io/<repo-name>/`. Bookmark it on your work and home browsers, and your phone.

After that it updates itself every 3 hours.

## Everyday use

- **Tabs** filter by category. **Search** with the box or press `/`.
- **Clicking a title** opens it and marks it read. Use the star to save things.
- **New since last visit** shows items that arrived since you last opened the page on that browser.
- **Unticking a source** hides it on the page but keeps collecting it.
- Read and starred items are saved **in each browser separately**, so your work and home browsers keep their own read history.

## Adding or fixing sources

Edit `sources.yaml` on GitHub (click the file, then the pencil icon), add an entry, and commit. The page refreshes within a couple of minutes.

```yaml
  - name: Bruegel
    category: Institutions
    type: rss
    url: https://www.bruegel.org/rss.xml
```

- Any Substack: `https://<name>.substack.com/feed`
- Keep only matching headlines with `keywords: [inflation, gdp]`
- Turn a source off with `enabled: false`

If a source fails, the page shows a yellow banner naming it and the error. Two sources are
still unverified (BoJ and IMF) and may show there on the first run. Fix the URL or
set `enabled: false`.

## Limits and good practice

- **Public pages only.** Don't add anything behind a login or paywall, or any work or client
  material. The page itself is public.
- **Check work rules.** Opening a public website at work is usually fine, but if your firm
  blocks `github.io`, use it on your phone or ask IT.
- **Scheduling:** GitHub may skip runs on repos with no activity for 60 days. Committing any
  small change, or clicking **Run workflow**, keeps it going.
- **Storage:** items older than 120 days are dropped automatically.
