"""
Tests for product statistics and GPT analysis.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from analyzer import analyze_products, analyze_with_gpt, build_gpt_analysis_input
from config import AppConfig
from parser import parse_products


class FakeMessage:
    """
    Fake OpenAI message object.
    """

    content = "# GPT Suggestions\n\nEnter with caution."


class FakeChoice:
    """
    Fake OpenAI choice object.
    """

    message = FakeMessage()


class FakeResponse:
    """
    Fake OpenAI response object.
    """

    choices = [FakeChoice()]


class FakeCompletions:
    """
    Fake OpenAI chat completions resource.
    """

    def __init__(self) -> None:
        """
        Initialize fake completion storage.
        """
        self.last_kwargs: dict[str, object] | None = None

    def create(self, **kwargs: object) -> FakeResponse:
        """
        Store request arguments and return a fake response.

        Args:
            kwargs: OpenAI request keyword arguments.

        Returns:
            Fake response.
        """
        self.last_kwargs = kwargs
        return FakeResponse()


class FakeChat:
    """
    Fake OpenAI chat resource.
    """

    def __init__(self) -> None:
        """
        Initialize fake chat completions.
        """
        self.completions = FakeCompletions()


class FakeClient:
    """
    Fake OpenAI client.
    """

    def __init__(self) -> None:
        """
        Initialize fake chat resource.
        """
        self.chat = FakeChat()


def make_test_config(api_key: str | None = "test-key") -> AppConfig:
    """
    Build test application configuration.

    Args:
        api_key: API key used in the test config.

    Returns:
        Application configuration for tests.
    """
    return AppConfig(
        openai_api_key=api_key,
        openai_base_url=None,
        model="gpt-test",
        products_file=Path("data/products.txt"),
        raw_data_file=Path("data/raw.json"),
        excel_report_file=Path("output/report.xlsx"),
        markdown_report_file=Path("output/report.md"),
        log_file=Path("logs/app.log"),
    )


class AnalyzerTest(unittest.TestCase):
    """
    Validate Pandas statistics from parsed products.
    """

    def test_analyze_products_returns_empty_statistics(self) -> None:
        """
        Confirm empty input returns stable empty statistics.
        """
        result = analyze_products([])

        self.assertIsNone(result["avg_price"])
        self.assertIsNone(result["max_price"])
        self.assertIsNone(result["min_price"])
        self.assertIsNone(result["highest_rating"])
        self.assertIsNone(result["most_reviews"])
        self.assertIsNone(result["most_reviews_title"])
        self.assertEqual(result["brand_count"], 0)
        self.assertEqual(result["shop_count"], 0)
        self.assertEqual(result["product_count"], 0)

    def test_analyze_products_returns_statistics_from_parsed_products(self) -> None:
        """
        Confirm statistics are calculated from parsed product instances.
        """
        products = parse_products(
            [
                {
                    "title": "Product A",
                    "price": "$10",
                    "rating": "4.2",
                    "reviews": "100 reviews",
                    "brand": "Brand A",
                    "shop": "Shop A",
                },
                {
                    "title": "Product B",
                    "price": "$20",
                    "rating": "4.8",
                    "reviews": "1.5k reviews",
                    "brand": "Brand B",
                    "shop": "Shop A",
                },
                {
                    "title": "Product C",
                    "price": "$15",
                    "rating": "4.5",
                    "reviews": "300 reviews",
                    "brand": "Brand A",
                    "shop": "Shop B",
                },
            ]
        )

        result = analyze_products(products)

        self.assertEqual(result["avg_price"], 15.0)
        self.assertEqual(result["max_price"], 20.0)
        self.assertEqual(result["min_price"], 10.0)
        self.assertEqual(result["highest_rating"], 4.8)
        self.assertEqual(result["most_reviews"], 1500)
        self.assertEqual(result["most_reviews_title"], "Product B")
        self.assertEqual(result["brand_count"], 2)
        self.assertEqual(result["shop_count"], 2)
        self.assertEqual(result["product_count"], 3)

    def test_analyze_products_ignores_missing_numeric_values(self) -> None:
        """
        Confirm missing numeric values do not break statistics.
        """
        products = [
            {
                "title": "Product A",
                "price_value": None,
                "rating_value": None,
                "reviews_count": None,
                "brand": None,
                "shop": None,
            },
            {
                "title": "Product B",
                "price_value": 30,
                "rating_value": 4.0,
                "reviews_count": 20,
                "brand": "Brand B",
                "shop": "Shop B",
            },
        ]

        result = analyze_products(products)

        self.assertEqual(result["avg_price"], 30.0)
        self.assertEqual(result["max_price"], 30.0)
        self.assertEqual(result["min_price"], 30.0)
        self.assertEqual(result["highest_rating"], 4.0)
        self.assertEqual(result["most_reviews"], 20)
        self.assertEqual(result["brand_count"], 1)
        self.assertEqual(result["shop_count"], 1)

    def test_build_gpt_analysis_input_returns_json(self) -> None:
        """
        Confirm GPT input is formatted as JSON.
        """
        products = parse_products([{"title": "Product A", "price": "$10"}])

        product_json = build_gpt_analysis_input(products)

        self.assertIn('"title": "Product A"', product_json)
        self.assertIn('"price_value": 10.0', product_json)

    def test_analyze_with_gpt_uses_openai_client(self) -> None:
        """
        Confirm GPT analysis calls an OpenAI-compatible client.
        """
        fake_client = FakeClient()

        markdown = analyze_with_gpt(
            [{"title": "Product A", "price_value": 10.0}],
            config=make_test_config(),
            client=fake_client,
        )

        self.assertEqual(markdown, "# GPT Suggestions\n\nEnter with caution.")
        self.assertIsNotNone(fake_client.chat.completions.last_kwargs)
        self.assertEqual(fake_client.chat.completions.last_kwargs["model"], "gpt-test")

    def test_analyze_with_gpt_requires_api_key(self) -> None:
        """
        Confirm GPT analysis validates the OpenAI API key.
        """
        with self.assertRaises(ValueError):
            analyze_with_gpt(
                [],
                config=make_test_config(api_key=None),
                client=FakeClient(),
            )


if __name__ == "__main__":
    unittest.main()
