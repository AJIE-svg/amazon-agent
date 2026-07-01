"""
Tests for product data parsing.
"""

from __future__ import annotations

import unittest

from parser import (
    ParsedProduct,
    clean_text,
    parse_number,
    parse_price,
    parse_product,
    parse_products,
    parse_rating,
    parse_review_count,
    parsed_product_to_dict,
)


class ParserTest(unittest.TestCase):
    """
    Validate product field parsing and normalization.
    """

    def test_clean_text_normalizes_blank_and_spacing(self) -> None:
        """
        Confirm text cleanup strips extra whitespace and blank values.
        """
        self.assertIsNone(clean_text(None))
        self.assertIsNone(clean_text("  \n\t  "))
        self.assertEqual(clean_text("  Product   Name \n Test "), "Product Name Test")

    def test_parse_number_extracts_first_numeric_value(self) -> None:
        """
        Confirm the first numeric value is extracted from text.
        """
        self.assertEqual(parse_number("$1,299.50"), 1299.50)
        self.assertEqual(parse_number("Rating 4.8 out of 5"), 4.8)
        self.assertIsNone(parse_number("No number here"))

    def test_parse_price_returns_float_or_none(self) -> None:
        """
        Confirm price parsing handles common currency text.
        """
        self.assertEqual(parse_price("US $15.20"), 15.20)
        self.assertEqual(parse_price("EUR 1,000"), 1000.0)
        self.assertIsNone(parse_price(None))

    def test_parse_rating_returns_float_or_none(self) -> None:
        """
        Confirm rating parsing handles common rating text.
        """
        self.assertEqual(parse_rating("4.7 stars"), 4.7)
        self.assertIsNone(parse_rating("No rating"))

    def test_parse_review_count_handles_suffixes(self) -> None:
        """
        Confirm review count parsing handles separators and suffixes.
        """
        self.assertEqual(parse_review_count("1,234 reviews"), 1234)
        self.assertEqual(parse_review_count("1.2k reviews"), 1200)
        self.assertEqual(parse_review_count("2m reviews"), 2_000_000)
        self.assertEqual(parse_review_count("3.5万条评论"), 35_000)
        self.assertIsNone(parse_review_count("No reviews yet"))

    def test_parse_product_returns_parsed_product(self) -> None:
        """
        Confirm one raw product is converted into a parsed product.
        """
        parsed_product = parse_product(
            {
                "title": "  Test Product ",
                "price": "$19.99",
                "rating": "4.5 stars",
                "reviews": "1.5k reviews",
                "stock": "In stock",
                "brand": "Brand A",
                "shop": "Shop A",
                "description": "  Useful product. ",
            }
        )

        self.assertIsInstance(parsed_product, ParsedProduct)
        self.assertEqual(parsed_product.title, "Test Product")
        self.assertEqual(parsed_product.price_value, 19.99)
        self.assertEqual(parsed_product.rating_value, 4.5)
        self.assertEqual(parsed_product.reviews_count, 1500)

    def test_parse_products_returns_list(self) -> None:
        """
        Confirm a raw product list is parsed into a parsed product list.
        """
        parsed_products = parse_products([{"title": "A"}, {"title": "B"}])

        self.assertEqual(len(parsed_products), 2)
        self.assertEqual(parsed_products[0].title, "A")
        self.assertEqual(parsed_products[1].title, "B")

    def test_parsed_product_to_dict_returns_dictionary(self) -> None:
        """
        Confirm parsed product dataclasses can be converted to dictionaries.
        """
        parsed_product = parse_product({"title": "A", "price": "$1"})
        parsed_product_dict = parsed_product_to_dict(parsed_product)

        self.assertEqual(parsed_product_dict["title"], "A")
        self.assertEqual(parsed_product_dict["price_value"], 1.0)


if __name__ == "__main__":
    unittest.main()
