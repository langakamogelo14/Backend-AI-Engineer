# Week 5 / BE-05 — The polite scraper

Python 3.10+ • Requests • Beautiful Soup • Pydantic 2 • JSON

This is a standalone addition to the internship Task Manager API repository. It does not use the database, FastAPI, Docker or Supabase. Run the commands below from this project directory.

## Target classification (Stage 0)

- Target: https://books.toscrape.com/ — the fictional bookstore listed at https://toscrape.com/ as a sandbox specifically for practicing web scraping.
- Scope: exactly the first three catalogue pages, starting at `https://books.toscrape.com/catalogue/page-1.html`; follow the site's next links and visit the 60 unique product pages. Collect title, URL, price, availability, rating, description and provenance only. The explicit practice purpose and small scope make this appropriate.
- Robots URL: https://books.toscrape.com/robots.txt. **Live result pending:** this development environment could not resolve the host, and the web lookup could not retrieve the file. Do not report a 404 as a fact until you run Stage 0 on your own machine. If it returns 404/410, record “no robots file found” with the status and date; absence is not permission. If it returns 200, inspect `cache/robots-result.json` and obey the rules; other errors stop the scraper safely.
- I will not reuse this code on another site without checking its rules and terms first.

## Install and run (Windows PowerShell)

From this project directory, run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SCRAPER_CONTACT = "https://github.com/YOUR-USERNAME/YOUR-REPO"
python -m src.main
```

Replace the GitHub URL with your real repository URL before making requests. The first run checks robots.txt, then downloads the pages. The single run command is `python -m src.main` once the environment variable is configured. On macOS/Linux, activate with `source .venv/bin/activate` and set the contact using `export SCRAPER_CONTACT="https://github.com/YOUR-USERNAME/YOUR-REPO"`.

## Stage checkpoints

| Stage | Command | What to check |
|---|---|---|
| 0 | `python -m src.main --stage 0` | Actual robots status, cached result and date; update this README. |
| 1 | `python -m src.main --stage 1` (twice) | FETCH then CACHE HIT; response size and `cache/catalogue-page-1.html`. |
| 2 | `python -m src.main --stage 2` | catalogue_pages=3, discovered=60, unique_urls=60. |
| 3 | `python -m src.main --stage 3` | One raw record with all 8 keys and detail_pages=60. |
| 4 | `python -m src.main --stage 4` (twice) | 60 validated unique books; same records on rerun. |
| 5 | `python -m src.main --inject-failure` | 60 valid, failed_pages=1, missing URL in errors.json. |
| 6 | `python -m src.main` | Clean report and sample output to commit with the README. |

Stage 0–3 reports have a stage suffix so they cannot overwrite the final report. Stage 4 and 5 write `output/books.json`, `output/errors.json`, and `output/run-report.json`. `--inject-failure` adds one intentionally nonexistent product URL and does not replace a real book. Run normally again afterward to restore clean evidence. A partial or failed full run exits nonzero; the intentional failure demonstration exits successfully when all 60 good books survive and exactly one page fails. Inspect `complete` and `failed_pages` to distinguish the test from a clean run. In the rare case robots checking fails before collection, any previous books.json is left alone; the new report is not proof that those older books are fresh.

## Record schema

| Field | Type / rule |
|---|---|
| title | Nonempty string |
| product_url | Absolute HTTPS sandbox URL; canonical identity |
| price_text | Original string, such as `£51.77` |
| availability_text | Nonempty string |
| rating_text | One, Two, Three, Four or Five |
| description | String or JSON null; key always present |
| source_page | Absolute HTTPS catalogue URL |
| fetched_at | Timezone-aware ISO 8601 timestamp of original HTML download |
| price_gbp | Nonnegative finite number derived from price_text |

A dictionary keyed by product URL prevents duplicates; the output JSON is replaced rather than appended on each completed collection attempt. Failed fetches and invalid records go to errors.json, with a reason. `detail_pages` counts successfully retrieved detail HTML (cached or live), not necessarily valid records. `pages_fetched` counts successful network HTML downloads, `cache_hits` counts reused HTML pages, and `http_attempts` includes robots requests, retries and failed responses. The robots check is counted separately by `robots_status`.

## Politeness and limitations

Every real HTTP request identifies itself with `FlyRankInternship-BE-05/1.0 (+your-repo-URL)`, uses an 8-second Requests timeout, checks HTTP status and waits at least 500 ms after the preceding real request ends. Timeout and 5xx receive at most one retry; 403, 404 and 429 are not retried. The scraper only follows HTTPS URLs on the sandbox host, does not follow redirects and does not bypass robots rules. Cache hits do not need network requests or delays. Cached timestamps reflect original fetch time. No browser is needed because the data is already in the HTML sent by the server; a browser would only add cost.

Limitations: selectors depend on the current site HTML. The cache has no automatic expiry, so an ordinary rerun demonstrates idempotency rather than freshness. For a genuinely new collection, delete the cache locally and rerun only when necessary; `--refresh-robots` rechecks the robots rules without discarding HTML. The simple retry policy is deliberately limited to the assignment requirements. No full live scrape has been verified in the development sandbox.

## Ethics

Use an official API when one is available. Never bypass logins, paywalls, or blocks. Collect only necessary information and respect site rules, terms and rate limits. The target's prices and ratings are demonstration data, not real market information.

## Tests and evidence

```powershell
python -m unittest discover -s tests -v
```

The supplied nine offline tests pass against simulated HTML and HTTP responses. They cover 60 records, a cached rerun, an extra failed URL, invalid records, robots disallow rules, price normalization, URL joining, missing descriptions, duplicates, whitespace, malformed HTML and retry rules. The mock sleep makes these tests fast; real requests use the actual delay. They do not prove that the live site still returns the expected HTML or status.

**Before submission:** replace this paragraph with the actual clean `output/run-report.json` copied after running on your machine. Update the robots result above with the actual HTTP status and check date. Commit the real sample `output/books.json`, `output/errors.json` and `output/run-report.json` but not `cache/` or `.env`. No simulated output is presented as live evidence.

