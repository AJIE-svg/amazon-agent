"""
Product crawling strategies.

The module uses a small strategy interface so new platforms can be added by
creating modules such as `crawler_amazon.py` without changing the orchestration
code. The default strategy is intentionally generic and best-effort.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse


ProductData = dict[str, str | None]

PRODUCT_FIELDS = (
    "title",
    "price",
    "rating",
    "reviews",
    "stock",
    "brand",
    "shop",
    "description",
)


class CrawlError(RuntimeError):
    """
    Raised when a product page cannot be crawled.
    """


@dataclass(frozen=True)
class CrawlResult:
    """
    Store the result of crawling a single product URL.

    Attributes:
        url: Product URL.
        success: Whether crawling succeeded.
        data: Crawled product data, with all required keys present.
        error: Error message when crawling failed.
    """

    url: str
    success: bool
    data: ProductData
    error: str | None = None


class ProductCrawler(ABC):
    """
    Abstract product crawler strategy.
    """

    @abstractmethod
    def crawl(self, url: str) -> ProductData:
        """
        Crawl a product page.

        Args:
            url: Product URL.

        Returns:
            Product information with missing fields set to None.
        """


class GenericPlaywrightCrawler(ProductCrawler):
    """
    Best-effort generic crawler powered by Playwright.
    """

    def __init__(self, timeout_ms: int = 30_000, headless: bool = True) -> None:
        """
        Initialize the generic Playwright crawler.

        Args:
            timeout_ms: Navigation timeout in milliseconds.
            headless: Whether the browser should run in headless mode.
        """
        self.timeout_ms = timeout_ms
        self.headless = headless

    def crawl(self, url: str) -> ProductData:
        """
        Crawl a product page with Playwright.

        Args:
            url: Product URL.

        Raises:
            CrawlError: If Playwright is unavailable or crawling fails.

        Returns:
            Product information with missing fields set to None.
        """
        try:
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise CrawlError("Playwright is not installed.") from exc

        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=self.headless)
                page = browser.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                data = extract_product_data_from_page(page)
                browser.close()
                return data
        except PlaywrightTimeoutError as exc:
            raise CrawlError(f"Timed out while crawling {url}.") from exc
        except Exception as exc:
            raise CrawlError(f"Failed to crawl {url}: {exc}") from exc


def empty_product_data() -> ProductData:
    """
    Create an empty product data dictionary.

    Returns:
        Product dictionary containing every required field with None values.
    """
    return {field: None for field in PRODUCT_FIELDS}


def _first_text(page: Any, selectors: tuple[str, ...]) -> str | None:
    """
    Return text from the first matching selector.

    Args:
        page: Playwright page object.
        selectors: CSS selectors to try in order.

    Returns:
        Clean text content, or None when no selector matches.
    """
    for selector in selectors:
        locator = page.locator(selector).first
        if locator.count() == 0:
            continue

        text = locator.inner_text(timeout=1_000).strip()
        if text:
            return text

    return None


def _meta_content(page: Any, selectors: tuple[str, ...]) -> str | None:
    """
    Return content from the first matching meta selector.

    Args:
        page: Playwright page object.
        selectors: CSS selectors to try in order.

    Returns:
        Meta content value, or None when no selector matches.
    """
    for selector in selectors:
        locator = page.locator(selector).first
        if locator.count() == 0:
            continue

        content = locator.get_attribute("content", timeout=1_000)
        if content and content.strip():
            return content.strip()

    return None


def extract_product_data_from_page(page: Any) -> ProductData:
    """
    Extract generic product fields from a Playwright page.

    Args:
        page: Playwright page object.

    Returns:
        Product information with all expected keys present.
    """
    data = empty_product_data()
    data["title"] = _meta_content(
        page,
        (
            "meta[property='og:title']",
            "meta[name='twitter:title']",
        ),
    ) or _first_text(page, ("h1", "[data-testid*='title']", ".product-title"))
    data["price"] = _meta_content(
        page,
        ("meta[property='product:price:amount']", "meta[itemprop='price']"),
    ) or _first_text(page, ("[itemprop='price']", ".price", "[class*='price']"))
    data["rating"] = _first_text(
        page,
        ("[itemprop='ratingValue']", "[class*='rating']", "[aria-label*='rating']"),
    )
    data["reviews"] = _first_text(
        page,
        ("[itemprop='reviewCount']", "[class*='review']", "[aria-label*='review']"),
    )
    data["stock"] = _first_text(
        page,
        ("[itemprop='availability']", "[class*='stock']", "[class*='availability']"),
    )
    data["brand"] = _first_text(
        page,
        ("[itemprop='brand']", "[class*='brand']", "[data-testid*='brand']"),
    )
    data["shop"] = _first_text(
        page,
        ("[class*='shop']", "[class*='seller']", "[data-testid*='seller']"),
    )
    data["description"] = _meta_content(
        page,
        ("meta[property='og:description']", "meta[name='description']"),
    ) or _first_text(
        page,
        ("[itemprop='description']", ".description", "[class*='description']"),
    )

    return data


def select_crawler(url: str) -> ProductCrawler:
    """
    Select a crawler strategy for a product URL.

    Args:
        url: Product URL.

    Returns:
        Product crawler strategy.
    """
    domain = urlparse(url).netloc.lower()

    if "amazon." in domain:
        from crawler_amazon import AmazonCrawler

        return AmazonCrawler()

    return GenericPlaywrightCrawler()


def crawl_product(url: str, crawler: ProductCrawler | None = None) -> CrawlResult:
    """
    Crawl one product URL and convert errors into a structured result.

    Args:
        url: Product URL.
        crawler: Optional crawler strategy. If omitted, a strategy is selected
            from the URL.

    Returns:
        Structured crawl result.
    """
    selected_crawler = crawler or select_crawler(url)

    try:
        data = selected_crawler.crawl(url)
    except Exception as exc:
        return CrawlResult(
            url=url,
            success=False,
            data=empty_product_data(),
            error=str(exc),
        )

    normalized_data = empty_product_data()
    normalized_data.update({key: data.get(key) for key in PRODUCT_FIELDS})

    return CrawlResult(
        url=url,
        success=True,
        data=normalized_data,
    )


def crawl_products(urls: list[str], crawler: ProductCrawler | None = None) -> list[CrawlResult]:
    """
    Crawl multiple product URLs without stopping on individual failures.

    Args:
        urls: Product URLs.
        crawler: Optional crawler strategy used for every URL, mainly for tests.

    Returns:
        List of structured crawl results.
    """
    return [crawl_product(url, crawler=crawler) for url in urls]


def describe_module() -> str:
    """
    Return a short module description.

    Returns:
        Human-readable module description.
    """
    return "Playwright product crawler strategies."


if __name__ == "__main__":
    print(describe_module())
