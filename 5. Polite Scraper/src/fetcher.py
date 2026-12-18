"""HTTP, cache, robots rules and politeness (Stages 0 and 1)."""
import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

BASE = "https://books.toscrape.com/"
FIRST_PAGE = BASE + "catalogue/page-1.html"
ROBOTS = BASE + "robots.txt"
AGENT_NAME = "FlyRankInternship-BE-05"


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def allowed_url(url):
    parts = urlsplit(url)
    return parts.scheme == "https" and parts.netloc == "books.toscrape.com"


class FetchError(Exception):
    pass


@dataclass
class Page:
    html: str
    fetched_at: str


class Fetcher:
    def __init__(self, cache_dir, contact, session=None):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = session if session is not None else requests.Session()
        self.headers = {"User-Agent": f"{AGENT_NAME}/1.0 (+{contact})"}
        self.last_request_end = None
        self.delay = 0.5
        self.pages_fetched = 0  # successful real HTML downloads only
        self.cache_hits = 0
        self.http_attempts = 0  # includes robots and retries
        self.robot_rules = None
        self.robots_checked = False

    def _request(self, url):
        if not allowed_url(url):
            raise FetchError(f"Outside the allowed sandbox: {url}")
        for attempt in range(2):
            if self.last_request_end is not None:
                time.sleep(max(0, self.delay - (time.monotonic() - self.last_request_end)))
            self.http_attempts += 1
            print(f"FETCH {url} (attempt {attempt + 1})")
            try:
                response = self.session.get(url, headers=self.headers, timeout=8,
                                            allow_redirects=False)
            except requests.Timeout as exc:
                if attempt == 0:
                    print("RETRY timeout")
                    continue
                raise FetchError(f"Timeout: {url}") from exc
            except requests.RequestException as exc:
                raise FetchError(f"Request failed: {exc}") from exc
            finally:
                self.last_request_end = time.monotonic()
            print(f"HTTP {response.status_code}: {len(response.content)} bytes")
            if 500 <= response.status_code < 600 and attempt == 0:
                print("RETRY server error")
                continue
            return response
        raise FetchError(f"No response: {url}")

    def check_robots(self, refresh=False):
        path = self.cache_dir / "robots-result.json"
        if path.exists() and not refresh:
            result = json.loads(path.read_text(encoding="utf-8"))
        else:
            response = self._request(ROBOTS)
            status = response.status_code
            if status not in (200, 404, 410):
                raise FetchError(f"robots.txt returned HTTP {status}; stopping safely")
            result = {"status": status, "checked_at": utc_now(),
                      "text": response.content.decode("utf-8", errors="replace") if status == 200 else ""}
            path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        if result["status"] == 200:
            rules = RobotFileParser(ROBOTS)
            rules.parse(result["text"].splitlines())
            self.robot_rules = rules
            crawl_delay = rules.crawl_delay(AGENT_NAME)
            self.delay = max(0.5, crawl_delay or 0)
            print("ROBOTS: HTTP 200; checking rules for each URL")
        elif result["status"] in (404, 410):
            self.robot_rules = None
            self.delay = 0.5
            print(f"ROBOTS: HTTP {result['status']}; no robots file found")
        else:
            raise FetchError("Unknown robots result; stopping safely")
        self.robots_checked = True
        return result

    def fetch(self, url, cache_name=None):
        if not self.robots_checked:
            raise FetchError("Check robots.txt before fetching pages")
        if not allowed_url(url):
            raise FetchError(f"Outside the allowed sandbox: {url}")
        if self.robot_rules and not self.robot_rules.can_fetch(AGENT_NAME, url):
            raise FetchError(f"robots.txt disallows {url}")
        name = cache_name or hashlib.sha256(url.encode()).hexdigest() + ".html"
        path = self.cache_dir / name
        metadata = path.with_suffix(".json")
        if path.exists() and metadata.exists():
            info = json.loads(metadata.read_text(encoding="utf-8"))
            if info["url"] == url:
                data = path.read_bytes()
                self.cache_hits += 1
                print(f"CACHE HIT {url}: {len(data)} bytes")
                return Page(data.decode("utf-8"), info["fetched_at"])
        response = self._request(url)
        if response.status_code != 200:
            raise FetchError(f"HTTP {response.status_code}: {url}")
        # Books to Scrape serves UTF-8 HTML. Decode explicitly to preserve £.
        html = response.content.decode("utf-8")
        timestamp = utc_now()
        path.write_bytes(response.content)
        metadata.write_text(json.dumps({"url": url, "fetched_at": timestamp}), encoding="utf-8")
        self.pages_fetched += 1
        return Page(html, timestamp)
