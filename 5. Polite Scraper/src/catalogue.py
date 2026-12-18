"""Stage 2: follow the next links and deduplicate book URLs."""
from urllib.parse import urljoin, urldefrag, urlsplit
from bs4 import BeautifulSoup
from .fetcher import FIRST_PAGE, allowed_url


def absolute_url(page_url, href):
    url = urldefrag(urljoin(page_url, href)).url
    if not allowed_url(url):
        raise ValueError(f"Unexpected link outside sandbox: {url}")
    parts = urlsplit(url)
    return parts._replace(query="").geturl()


def discover(fetcher, on_error):
    url = FIRST_PAGE
    books = {}  # product URL -> first catalogue page where it was found
    discovered = 0
    catalogue_pages = 0
    for number in range(1, 4):
        try:
            page = fetcher.fetch(url, f"catalogue-page-{number}.html")
            soup = BeautifulSoup(page.html, "html.parser")
            links = soup.select("article.product_pod h3 a[href]")
            if not links:
                raise ValueError("No book links found")
            for link in links:
                product = absolute_url(url, link["href"])
                books.setdefault(product, url)
                discovered += 1
            catalogue_pages += 1
            if number < 3:
                next_link = soup.select_one("li.next a[href]")
                if next_link is None:
                    raise ValueError("Missing next catalogue link")
                url = absolute_url(url, next_link["href"])
        except Exception as exc:
            on_error(url, exc)
            break  # cannot discover the next page without its link
    print(f"catalogue_pages={catalogue_pages}, discovered={discovered}, unique_urls={len(books)}")
    return books, catalogue_pages, discovered
