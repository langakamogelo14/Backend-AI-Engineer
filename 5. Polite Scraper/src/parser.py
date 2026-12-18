"""Stage 3: extract the eight raw fields from product HTML."""
from bs4 import BeautifulSoup

RATINGS = {"One", "Two", "Three", "Four", "Five"}


def extract_book(page, product_url, source_page):
    soup = BeautifulSoup(page.html, "html.parser")
    product = soup.select_one("article.product_page")
    if product is None:
        raise ValueError("Missing product area")

    def text(selector):
        element = product.select_one(selector)
        return " ".join(element.get_text(" ", strip=True).split()) if element else None

    rating = product.select_one(".product_main p.star-rating")
    rating_text = next((value for value in rating.get("class", []) if value in RATINGS), None) if rating else None
    return {
        "title": text(".product_main h1"),
        "product_url": product_url,
        "price_text": text(".product_main p.price_color"),
        "availability_text": text(".product_main p.availability"),
        "rating_text": rating_text,
        "description": text("#product_description + p") or None,
        "source_page": source_page,
        "fetched_at": page.fetched_at,
    }
