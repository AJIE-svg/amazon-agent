"""
Amazon product crawler strategy.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from crawler import CrawlError, ProductCrawler, ProductData, empty_product_data


AMAZON_PRICE_SELECTORS = (
    "#corePrice_feature_div .a-offscreen",
    "#apex_desktop .a-offscreen",
    "#priceblock_ourprice",
    "#priceblock_dealprice",
    "#price_inside_buybox",
    ".a-price .a-offscreen",
    ".a-offscreen",
)

AMAZON_BRAND_SELECTORS = (
    "#bylineInfo",
    "a#bylineInfo",
    "#brand",
    "tr.po-brand td.a-span9 span",
    "#productOverview_feature_div tr:has-text('Brand') td.a-span9 span",
)


class AmazonCrawler(ProductCrawler):
    """
    Playwright crawler for Amazon product detail pages.
    """

    def __init__(
        self,
        timeout_ms: int = 30_000,
        headless: bool = True,
        screenshot_file: Path | str = "output/amazon_product.png",
        html_file: Path | str = "output/page.html",
        playwright_factory: Callable[[], Any] | None = None,
    ) -> None:
        """
        Initialize the Amazon crawler.

        Args:
            timeout_ms: Navigation timeout in milliseconds.
            headless: Whether the browser should run in headless mode.
            screenshot_file: Path used to save the product page screenshot.
            html_file: Path used to save the page HTML.
            playwright_factory: Optional factory for tests.
        """
        self.timeout_ms = timeout_ms
        self.headless = headless
        self.screenshot_file = Path(screenshot_file)
        self.html_file = Path(html_file)
        self.playwright_factory = playwright_factory

    def crawl(self, url: str) -> ProductData:
        """
        Crawl an Amazon product detail page.

        Args:
            url: Amazon product URL.

        Raises:
            CrawlError: If Playwright is unavailable, Robot Check is detected,
                or the page cannot be crawled.

        Returns:
            Product information with missing fields set to None.
        """
        try:
            with self._create_playwright_context() as playwright:
                browser = playwright.chromium.launch(headless=self.headless)
                try:
                    page = browser.new_page()
                    page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
                    save_amazon_debug_artifacts(
                        page,
                        screenshot_file=self.screenshot_file,
                        html_file=self.html_file,
                    )

                    if is_robot_check_page(page):
                        raise CrawlError("Amazon Robot Check detected.")

                    return extract_amazon_product_data_from_page(page)
                finally:
                    browser.close()
        except CrawlError:
            raise
        except Exception as exc:
            raise CrawlError(f"Failed to crawl Amazon product {url}: {exc}") from exc

    def _create_playwright_context(self) -> Any:
        """
        Create a Playwright context manager.

        Raises:
            CrawlError: If Playwright is not installed.

        Returns:
            Playwright context manager.
        """
        if self.playwright_factory is not None:
            return self.playwright_factory()

        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise CrawlError("Playwright is not installed.") from exc

        return sync_playwright()


def _clean_text(value: str | None) -> str | None:
    """
    Normalize crawled text.

    Args:
        value: Raw text value.

    Returns:
        Clean text, or None when blank.
    """
    if value is None:
        return None

    text = " ".join(value.split())
    return text or None


def _first_text(page: Any, selectors: tuple[str, ...]) -> str | None:
    """
    Return text from the first matching selector.

    Args:
        page: Playwright page object.
        selectors: CSS selectors to try in order.

    Returns:
        Clean text, or None when all selectors fail.
    """
    for selector in selectors:
        try:
            locator = page.locator(selector).first
            if locator.count() == 0:
                continue

            text = _clean_text(locator.inner_text(timeout=1_000))
            if text:
                return text
        except Exception:
            continue

    return None


def _all_text(page: Any, selector: str) -> list[str]:
    """
    Return clean text values for all matching elements.

    Args:
        page: Playwright page object.
        selector: CSS selector.

    Returns:
        Clean text values.
    """
    values: list[str] = []

    try:
        locator = page.locator(selector)
        for index in range(locator.count()):
            text = _clean_text(locator.nth(index).inner_text(timeout=1_000))
            if text:
                values.append(text)
    except Exception:
        return values

    return values


def is_robot_check_page(page: Any) -> bool:
    """
    Detect Amazon Robot Check or CAPTCHA pages.

    Args:
        page: Playwright page object.

    Returns:
        True when robot detection is present.
    """
    try:
        title = page.title()
    except Exception:
        title = ""

    robot_text = _first_text(
        page,
        (
            "h1",
            "form[action*='validateCaptcha']",
            "#captchacharacters",
        ),
    )
    combined_text = f"{title} {robot_text or ''}".lower()

    return (
        "robot check" in combined_text
        or "captcha" in combined_text
        or "validatecaptcha" in combined_text
    )


def save_amazon_debug_artifacts(
    page: Any,
    screenshot_file: Path | str = "output/amazon_product.png",
    html_file: Path | str = "output/page.html",
) -> None:
    """
    Save Amazon page screenshot and HTML for debugging.

    Args:
        page: Playwright page object.
        screenshot_file: Screenshot output path.
        html_file: HTML output path.

    Returns:
        None.
    """
    screenshot_path = Path(screenshot_file)
    html_path = Path(html_file)
    screenshot_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.parent.mkdir(parents=True, exist_ok=True)

    page.screenshot(path=str(screenshot_path), full_page=True)
    html_path.write_text(page.content(), encoding="utf-8")


def extract_amazon_product_data_from_page(page: Any) -> ProductData:
    """
    Extract Amazon product fields from a Playwright page.

    Args:
        page: Playwright page object.

    Returns:
        Product information with all expected keys present.
    """
    data = empty_product_data()
    description_items = _all_text(page, "#feature-bullets li")

    data["title"] = _first_text(page, ("#productTitle",))
    data["price"] = _first_text(page, AMAZON_PRICE_SELECTORS)
    data["rating"] = _first_text(page, (".a-icon-alt",))
    data["reviews"] = _first_text(page, ("#acrCustomerReviewText",))
    data["brand"] = _first_text(page, AMAZON_BRAND_SELECTORS)
    data["description"] = "\n".join(description_items) if description_items else None

    return data
