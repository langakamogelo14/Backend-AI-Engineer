import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import requests
from src.catalogue import absolute_url, discover
from src.fetcher import BASE, FIRST_PAGE, ROBOTS, Fetcher, FetchError, Page
from src.main import FAKE_URL, run
from src.parser import extract_book
from src.schema import normalize_price, validate_book

STAMP = "2026-01-01T00:00:00Z"
CONTACT = "https://example.com/test-only"


def detail_html(description=True, price="£51.77"):
    desc = '<div id="product_description"></div><p> Sample   text </p>' if description else ''
    return f'''<article class="product_page"><div class="product_main">
    <h1> Sample book </h1><p class="price_color">{price}</p>
    <p class="availability"> In stock (22 available) </p>
    <p class="star-rating Three"></p></div>{desc}</article>'''


class FakeSession:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        value = self.routes.get(url, (404, "Not found"))
        if isinstance(value, list):
            value = value.pop(0)
        if isinstance(value, Exception):
            raise value
        response = requests.Response()
        response.status_code, body = value
        response._content = body.encode("utf-8")
        return response


def catalogue_routes():
    routes = {ROBOTS: (404, "")}
    for number in range(1, 4):
        links = []
        for i in range((number - 1) * 20, number * 20):
            links.append(f'<article class="product_pod"><h3><a href="book-{i}/index.html">book</a></h3></article>')
            routes[BASE + f"catalogue/book-{i}/index.html"] = (200, detail_html())
        links.append(f'<li class="next"><a href="page-{number+1}.html">next</a></li>')
        routes[BASE + f"catalogue/page-{number}.html"] = (200, "".join(links))
    return routes


class ScraperTests(unittest.TestCase):
    def test_price(self):
        self.assertEqual(normalize_price("£51.77"), 51.77)
        for value in ("$51.77", "£broken", None, "£-1.00"):
            with self.assertRaises(ValueError):
                normalize_price(value)

    def test_absolute_url(self):
        self.assertEqual(absolute_url(FIRST_PAGE, "book/index.html#top"), BASE + "catalogue/book/index.html")
        with self.assertRaises(ValueError):
            absolute_url(FIRST_PAGE, "https://example.com/book")

    def test_missing_description(self):
        raw = extract_book(Page(detail_html(False), STAMP), BASE + "catalogue/book/index.html", FIRST_PAGE)
        self.assertEqual(len(raw), 8)
        self.assertIsNone(raw["description"])
        self.assertEqual(validate_book(raw)["price_gbp"], 51.77)

    def test_whitespace_and_malformed_record(self):
        raw = extract_book(Page(detail_html(), STAMP), BASE + "catalogue/book/index.html", FIRST_PAGE)
        self.assertEqual(raw["description"], "Sample text")
        raw["title"] = None
        with self.assertRaises(ValueError):
            validate_book(raw)
        with self.assertRaises(ValueError):
            extract_book(Page("<html></html>", STAMP), BASE, FIRST_PAGE)

    @patch("src.fetcher.time.sleep")
    def test_duplicates(self, sleep):
        routes = catalogue_routes()
        routes[FIRST_PAGE] = (200, routes[FIRST_PAGE][1] + '<article class="product_pod"><h3><a href="book-0/index.html">duplicate</a></h3></article>')
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            fetcher = Fetcher(folder, CONTACT, FakeSession(routes))
            fetcher.check_robots()
            books, pages, count = discover(fetcher, lambda url, exc: self.fail(str(exc)))
        self.assertEqual((len(books), pages, count), (60, 3, 61))

    @patch("src.fetcher.time.sleep")
    def test_full_run_rerun_and_fake_url(self, sleep):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            root = Path(folder)
            session = FakeSession(catalogue_routes())
            report = run(Fetcher(root / "cache", CONTACT, session), root / "output")
            books = json.loads((root / "output/books.json").read_text())
            self.assertEqual(len(books), 60)
            self.assertEqual(len({book["product_url"] for book in books}), 60)
            self.assertEqual((report["pages_fetched"], report["http_attempts"], report["failed_pages"]), (63, 64, 0))
            self.assertTrue(report["complete"])
            self.assertTrue(all(call[1]["timeout"] == 8 and "FlyRankInternship" in call[1]["headers"]["User-Agent"] for call in session.calls))
            self.assertEqual(sleep.call_count, 63)
            self.assertTrue(all(0 <= call.args[0] <= 0.5 for call in sleep.call_args_list))
            self.assertNotIn(BASE + "catalogue/page-4.html", [url for url, _ in session.calls])
            second = run(Fetcher(root / "cache", CONTACT, session), root / "output")
            self.assertEqual((second["cache_hits"], second["http_attempts"]), (63, 0))
            self.assertEqual(books, json.loads((root / "output/books.json").read_text()))
            third = run(Fetcher(root / "cache", CONTACT, session), root / "output", inject_failure=True)
            self.assertEqual((third["valid_records"], third["failed_pages"], third["http_attempts"]), (60, 1, 1))
            self.assertEqual(session.calls[-1][0], FAKE_URL)
            self.assertEqual(json.loads((root / "output/errors.json").read_text())[0]["kind"], "failed_page")

    @patch("src.fetcher.time.sleep")
    def test_invalid_record_is_quarantined(self, sleep):
        routes = catalogue_routes()
        routes[BASE + "catalogue/book-0/index.html"] = (200, detail_html(price="bad"))
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            root = Path(folder)
            report = run(Fetcher(root / "cache", CONTACT, FakeSession(routes)), root / "output")
            errors = json.loads((root / "output/errors.json").read_text())
            self.assertEqual((report["valid_records"], report["invalid_records"], report["failed_pages"]), (59, 1, 0))
            self.assertEqual(errors[0]["kind"], "invalid_record")

    @patch("src.fetcher.time.sleep")
    def test_retry_rules(self, sleep):
        for first in (requests.Timeout(), (503, "temporary")):
            with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
                session = FakeSession({ROBOTS: (404, ""), FIRST_PAGE: [first, (200, "ok")]})
                fetcher = Fetcher(folder, CONTACT, session)
                fetcher.check_robots()
                self.assertEqual(fetcher.fetch(FIRST_PAGE).html, "ok")
                self.assertEqual(len(session.calls), 3)
        for status in (403, 404):
            with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
                session = FakeSession({ROBOTS: (404, ""), FIRST_PAGE: (status, "no")})
                fetcher = Fetcher(folder, CONTACT, session)
                fetcher.check_robots()
                with self.assertRaises(FetchError):
                    fetcher.fetch(FIRST_PAGE)
                self.assertEqual(len(session.calls), 2)

    @patch("src.fetcher.time.sleep")
    def test_robots_disallow(self, sleep):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            session = FakeSession({ROBOTS: (200, "User-agent: *\nDisallow: /catalogue/")})
            fetcher = Fetcher(folder, CONTACT, session)
            fetcher.check_robots()
            with self.assertRaises(FetchError):
                fetcher.fetch(FIRST_PAGE)
            self.assertEqual(len(session.calls), 1)


if __name__ == "__main__":
    unittest.main()
