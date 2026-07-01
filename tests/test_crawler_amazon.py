"""
Pytest tests for the Amazon crawler strategy.
"""

from __future__ import annotations

from pathlib import Path

from crawler import GenericPlaywrightCrawler, select_crawler
from crawler_amazon import (
    AmazonCrawler,
    extract_amazon_product_data_from_page,
    is_robot_check_page,
)


class FakeLocator:
    """
    Minimal fake Playwright locator.
    """

    def __init__(self, values: list[str] | None = None) -> None:
        """
        Initialize fake locator values.
        """
        self.values = values or []

    @property
    def first(self) -> "FakeLocator":
        """
        Return the first locator.
        """
        return FakeLocator(self.values[:1])

    def count(self) -> int:
        """
        Return fake locator count.
        """
        return len(self.values)

    def nth(self, index: int) -> "FakeLocator":
        """
        Return one indexed fake locator.
        """
        return FakeLocator([self.values[index]])

    def inner_text(self, timeout: int = 1_000) -> str:
        """
        Return fake text.
        """
        return self.values[0] if self.values else ""


class FakePage:
    """
    Minimal fake Playwright page.
    """

    def __init__(self, selectors: dict[str, list[str]], title: str = "") -> None:
        """
        Initialize fake page values.
        """
        self.selectors = selectors
        self._title = title
        self.screenshot_path: str | None = None

    def locator(self, selector: str) -> FakeLocator:
        """
        Return a fake locator for a selector.
        """
        return FakeLocator(self.selectors.get(selector, []))

    def title(self) -> str:
        """
        Return fake page title.
        """
        return self._title

    def goto(self, url: str, wait_until: str, timeout: int) -> None:
        """
        Fake page navigation.
        """

    def screenshot(self, path: str, full_page: bool = True) -> None:
        """
        Save a fake screenshot file.
        """
        self.screenshot_path = path
        Path(path).write_bytes(b"fake image")

    def content(self) -> str:
        """
        Return fake page HTML.
        """
        return "<html><body>fake amazon page</body></html>"


class FakeBrowser:
    """
    Minimal fake browser.
    """

    def __init__(self, page: FakePage) -> None:
        """
        Initialize fake browser.
        """
        self.page = page
        self.closed = False

    def new_page(self) -> FakePage:
        """
        Return fake page.
        """
        return self.page

    def close(self) -> None:
        """
        Mark browser as closed.
        """
        self.closed = True


class FakeChromium:
    """
    Minimal fake Chromium launcher.
    """

    def __init__(self, browser: FakeBrowser) -> None:
        """
        Initialize fake Chromium launcher.
        """
        self.browser = browser

    def launch(self, headless: bool = True) -> FakeBrowser:
        """
        Return fake browser.
        """
        return self.browser


class FakePlaywrightContext:
    """
    Minimal fake Playwright context manager.
    """

    def __init__(self, browser: FakeBrowser) -> None:
        """
        Initialize fake context.
        """
        self.chromium = FakeChromium(browser)

    def __enter__(self) -> "FakePlaywrightContext":
        """
        Enter fake Playwright context.
        """
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        """
        Exit fake Playwright context.
        """


def test_extract_amazon_product_data_from_page() -> None:
    """
    It extracts Amazon-specific product fields.
    """
    page = FakePage(
        {
            "#productTitle": ["  Test Product  "],
            "#corePrice_feature_div .a-offscreen": ["$19.99"],
            ".a-icon-alt": ["4.6 out of 5 stars"],
            "#acrCustomerReviewText": ["1,234 ratings"],
            "#bylineInfo": ["Brand: Test Brand"],
            "#feature-bullets li": [" First bullet ", "Second bullet"],
        }
    )

    data = extract_amazon_product_data_from_page(page)

    assert data["title"] == "Test Product"
    assert data["price"] == "$19.99"
    assert data["rating"] == "4.6 out of 5 stars"
    assert data["reviews"] == "1,234 ratings"
    assert data["brand"] == "Brand: Test Brand"
    assert data["description"] == "First bullet\nSecond bullet"


def test_is_robot_check_page_detects_amazon_captcha() -> None:
    """
    It detects Amazon Robot Check pages.
    """
    page = FakePage({"h1": ["Robot Check"]}, title="Amazon Robot Check")

    assert is_robot_check_page(page) is True


def test_amazon_crawler_saves_debug_artifacts(tmp_path: Path) -> None:
    """
    It saves screenshot and HTML artifacts during an Amazon crawl.
    """
    page = FakePage(
        {
            "#productTitle": ["Product A"],
            ".a-price .a-offscreen": ["$10"],
        },
        title="Product A",
    )
    browser = FakeBrowser(page)
    crawler = AmazonCrawler(
        screenshot_file=tmp_path / "amazon_product.png",
        html_file=tmp_path / "page.html",
        playwright_factory=lambda: FakePlaywrightContext(browser),
    )

    data = crawler.crawl("https://www.amazon.com/dp/example")

    assert data["title"] == "Product A"
    assert data["price"] == "$10"
    assert (tmp_path / "amazon_product.png").exists()
    assert (tmp_path / "page.html").read_text(encoding="utf-8") == (
        "<html><body>fake amazon page</body></html>"
    )
    assert browser.closed is True


def test_select_crawler_uses_amazon_crawler_for_amazon_domains() -> None:
    """
    It routes Amazon domains to AmazonCrawler.
    """
    crawler = select_crawler("https://www.amazon.com/dp/example")

    assert isinstance(crawler, AmazonCrawler)


def test_select_crawler_keeps_generic_crawler_for_other_domains() -> None:
    """
    It keeps non-Amazon domains on the generic crawler.
    """
    crawler = select_crawler("https://example.com/product")

    assert isinstance(crawler, GenericPlaywrightCrawler)
