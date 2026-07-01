"""
Tests for product crawler strategies.
"""

from __future__ import annotations

import unittest

from crawler import (
    PRODUCT_FIELDS,
    CrawlError,
    ProductCrawler,
    crawl_product,
    crawl_products,
    empty_product_data,
)


class SuccessfulFakeCrawler(ProductCrawler):
    """
    Fake crawler returning partial product data.
    """

    def crawl(self, url: str) -> dict[str, str | None]:
        """
        Return partial product data for tests.

        Args:
            url: Product URL.

        Returns:
            Partial product data.
        """
        return {
            "title": f"Title for {url}",
            "price": "$10.00",
        }


class FailingFakeCrawler(ProductCrawler):
    """
    Fake crawler raising a crawl error.
    """

    def crawl(self, url: str) -> dict[str, str | None]:
        """
        Raise a crawl error for tests.

        Args:
            url: Product URL.

        Raises:
            CrawlError: Always raised by this fake.

        Returns:
            Product data. This method never returns normally.
        """
        raise CrawlError("fake failure")


class ProductCrawlerTest(unittest.TestCase):
    """
    Validate crawler result normalization and failure isolation.
    """

    def test_empty_product_data_contains_all_fields(self) -> None:
        """
        Confirm every required product field is present and set to None.
        """
        data = empty_product_data()

        self.assertEqual(set(data.keys()), set(PRODUCT_FIELDS))
        self.assertTrue(all(value is None for value in data.values()))

    def test_crawl_product_normalizes_missing_fields(self) -> None:
        """
        Confirm missing fields are filled with None after a successful crawl.
        """
        result = crawl_product(
            "https://example.com/product1",
            crawler=SuccessfulFakeCrawler(),
        )

        self.assertTrue(result.success)
        self.assertIsNone(result.error)
        self.assertEqual(result.data["title"], "Title for https://example.com/product1")
        self.assertEqual(result.data["price"], "$10.00")
        self.assertIsNone(result.data["rating"])

    def test_crawl_product_returns_failure_result(self) -> None:
        """
        Confirm a failed product crawl returns a structured failure.
        """
        result = crawl_product(
            "https://example.com/product1",
            crawler=FailingFakeCrawler(),
        )

        self.assertFalse(result.success)
        self.assertEqual(result.error, "fake failure")
        self.assertEqual(result.data, empty_product_data())

    def test_crawl_products_continues_after_failure(self) -> None:
        """
        Confirm multiple product crawling returns one result per input URL.
        """
        urls = [
            "https://example.com/product1",
            "https://example.com/product2",
        ]

        results = crawl_products(urls, crawler=FailingFakeCrawler())

        self.assertEqual(len(results), 2)
        self.assertEqual(sum(result.success for result in results), 0)
        self.assertEqual(sum(not result.success for result in results), 2)


if __name__ == "__main__":
    unittest.main()
