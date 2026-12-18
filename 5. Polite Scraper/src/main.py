"""Run with python -m src.main from the scraper directory."""
import argparse
import json
import os
import time
from pathlib import Path
from .catalogue import discover
from .fetcher import BASE, FIRST_PAGE, Fetcher, utc_now
from .parser import extract_book
from .schema import validate_book

ROOT = Path(__file__).resolve().parents[1]
FAKE_URL = BASE + "catalogue/flyrank-test-missing-book/index.html"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def run(fetcher, output_dir, stage=5, inject_failure=False, refresh_robots=False):
    started_at = utc_now()
    start = time.monotonic()
    errors = []
    valid = {}
    invalid = failed = detail_pages = catalogue_pages = discovered = unique_urls = 0
    first_raw = None
    robots_status = None
    fatal = False

    def page_error(url, exc):
        nonlocal failed
        failed += 1
        print(f"SKIP {url}: {exc}")
        errors.append({"kind": "failed_page", "url": url, "reason": str(exc)})

    try:
        result = fetcher.check_robots(refresh=refresh_robots)
        robots_status = result["status"]
        if stage == 0:
            print(json.dumps({"status": robots_status, "checked_at": result["checked_at"]}, indent=2))
        elif stage == 1:
            fetcher.fetch(FIRST_PAGE, "catalogue-page-1.html")
            catalogue_pages = 1
        else:
            books, catalogue_pages, discovered = discover(fetcher, page_error)
            unique_urls = len(books)
            if inject_failure:
                books[FAKE_URL] = FIRST_PAGE
            if stage >= 3:
                for url, source in books.items():
                    try:
                        page = fetcher.fetch(url)
                        detail_pages += 1
                        raw = extract_book(page, url, source)
                    except Exception as exc:
                        page_error(url, exc)
                        continue
                    if first_raw is None:
                        first_raw = raw
                    if stage >= 4:
                        try:
                            valid[url] = validate_book(raw)
                        except (ValueError, TypeError) as exc:
                            invalid += 1
                            errors.append({"kind": "invalid_record", "url": url, "reason": str(exc), "record": raw})
                            print(f"INVALID {url}: {exc}")
                if first_raw is not None:
                    print(json.dumps(first_raw, ensure_ascii=False, indent=2))
                print(f"detail_pages={detail_pages}")
    except Exception as exc:
        fatal = True
        page_error(FIRST_PAGE if robots_status is not None else BASE + "robots.txt", exc)
    finally:
        report = {
            "started_at": started_at,
            "duration_seconds": round(time.monotonic() - start, 3),
            "stage": stage,
            "robots_status": robots_status,
            "catalogue_pages": catalogue_pages,
            "discovered": discovered,
            "unique_urls": unique_urls,
            "detail_pages": detail_pages,
            "pages_fetched": fetcher.pages_fetched,
            "cache_hits": fetcher.cache_hits,
            "http_attempts": fetcher.http_attempts,
            "valid_records": len(valid),
            "invalid_records": invalid,
            "failed_pages": failed,
            "injected_failure": inject_failure,
            "complete": stage >= 4 and catalogue_pages == 3 and unique_urls == 60 and len(valid) == 60 and invalid == 0 and failed == 0,
        }
        output_dir = Path(output_dir)
        if stage >= 4 and not fatal:
            write_json(output_dir / "books.json", list(valid.values()))
        # Early checkpoints use their own reports and never overwrite final evidence.
        suffix = "" if stage >= 4 else f"-stage-{stage}"
        write_json(output_dir / f"errors{suffix}.json", errors)
        write_json(output_dir / f"run-report{suffix}.json", report)
        print(json.dumps(report, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=int, choices=range(6), default=5)
    parser.add_argument("--contact", default=os.getenv("SCRAPER_CONTACT"), help="Your public GitHub repository URL")
    parser.add_argument("--inject-failure", action="store_true", help="Add exactly one deliberately missing book URL")
    parser.add_argument("--refresh-robots", action="store_true")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "cache")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    if not args.contact or not args.contact.startswith("https://") or any(c.isspace() for c in args.contact):
        parser.error("Provide your public repo URL using --contact or SCRAPER_CONTACT")
    if args.inject_failure and args.stage < 4:
        parser.error("--inject-failure needs stage 4 or 5")
    report = run(Fetcher(args.cache_dir, args.contact), args.output_dir, args.stage,
                 args.inject_failure, args.refresh_robots)
    if args.stage >= 4:
        passed = report["complete"] or (args.inject_failure and report["catalogue_pages"] == 3 and report["unique_urls"] == 60 and report["valid_records"] == 60 and report["invalid_records"] == 0 and report["failed_pages"] == 1)
    else:
        passed = report["failed_pages"] == 0
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
