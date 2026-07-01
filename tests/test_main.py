"""
Tests for the main application pipeline.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from config import AppConfig
from crawler import CrawlError, ProductCrawler
from main import run_pipeline


class MixedFakeCrawler(ProductCrawler):
    """
    Fake crawler that succeeds for one product and fails for another.
    """

    def crawl(self, url: str) -> dict[str, str | None]:
        """
        Return product data or raise an error based on URL.

        Args:
            url: Product URL.

        Raises:
            CrawlError: When the URL contains "fail".

        Returns:
            Product data.
        """
        if "fail" in url:
            raise CrawlError("fake crawl failure")

        return {
            "title": "Product A",
            "price": "$10",
            "rating": "4.5",
            "reviews": "100 reviews",
            "stock": "In stock",
            "brand": "Brand A",
            "shop": "Shop A",
            "description": "Description A",
        }


def fake_gpt_analyzer(
    products: list[dict[str, object]],
    config: AppConfig,
) -> str:
    """
    Return deterministic GPT Markdown for tests.

    Args:
        products: Parsed product dictionaries.
        config: Application configuration.

    Returns:
        Markdown analysis.
    """
    return "# GPT Suggestions\n\nTest suggestion."


class MainPipelineTest(unittest.TestCase):
    """
    Validate the full pipeline with injected dependencies.
    """

    def test_run_pipeline_generates_outputs_and_counts_failures(self) -> None:
        """
        Confirm the pipeline continues after a failed product crawl.
        """
        with tempfile.TemporaryDirectory() as temporary_directory:
            base_path = Path(temporary_directory)
            products_file = base_path / "data" / "products.txt"
            products_file.parent.mkdir(parents=True, exist_ok=True)
            products_file.write_text(
                "https://example.com/pass\nhttps://example.com/fail\n",
                encoding="utf-8",
            )
            config = AppConfig(
                openai_api_key="test-key",
                openai_base_url=None,
                model="gpt-test",
                products_file=products_file,
                raw_data_file=base_path / "data" / "raw.json",
                excel_report_file=base_path / "output" / "report.xlsx",
                markdown_report_file=base_path / "output" / "report.md",
                log_file=base_path / "logs" / "app.log",
            )

            result = run_pipeline(
                config=config,
                crawler=MixedFakeCrawler(),
                gpt_analyzer=fake_gpt_analyzer,
            )

            raw_data = json.loads(config.raw_data_file.read_text(encoding="utf-8"))
            markdown = config.markdown_report_file.read_text(encoding="utf-8")
            log_text = config.log_file.read_text(encoding="utf-8")
            excel_report_exists = config.excel_report_file.exists()

        self.assertEqual(result.success_count, 1)
        self.assertEqual(result.failure_count, 1)
        self.assertEqual(len(raw_data), 1)
        self.assertTrue(excel_report_exists)
        self.assertIn("Test suggestion.", markdown)
        self.assertIn("Success count: 1", log_text)
        self.assertIn("Failure count: 1", log_text)


if __name__ == "__main__":
    unittest.main()
