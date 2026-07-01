"""
Tests for shared utility helpers.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from utils import read_product_urls


class ProductUrlReaderTest(unittest.TestCase):
    """
    Validate product URL file reading behavior.
    """

    def test_read_product_urls_returns_clean_urls(self) -> None:
        """
        Confirm blank lines are ignored and URL whitespace is stripped.
        """
        with tempfile.TemporaryDirectory() as temporary_directory:
            products_file = Path(temporary_directory) / "products.txt"
            products_file.write_text(
                "\n"
                " https://example.com/product1 \n"
                "\n"
                "https://example.com/product2\n",
                encoding="utf-8",
            )

            urls = read_product_urls(products_file)

        self.assertEqual(
            urls,
            [
                "https://example.com/product1",
                "https://example.com/product2",
            ],
        )

    def test_read_product_urls_returns_empty_list_for_missing_file(self) -> None:
        """
        Confirm a missing products file does not crash the caller.
        """
        urls = read_product_urls(Path("missing-products.txt"))

        self.assertEqual(urls, [])

    def test_read_product_urls_returns_empty_list_for_blank_file(self) -> None:
        """
        Confirm a blank products file returns an empty list.
        """
        with tempfile.TemporaryDirectory() as temporary_directory:
            products_file = Path(temporary_directory) / "products.txt"
            products_file.write_text("\n \n\t\n", encoding="utf-8")

            urls = read_product_urls(products_file)

        self.assertEqual(urls, [])


if __name__ == "__main__":
    unittest.main()
