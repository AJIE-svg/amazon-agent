"""
Tests for report generation.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook

from analyzer import analyze_products
from parser import parse_products
from report import generate_excel_report, generate_markdown_report, save_raw_data


class ReportTest(unittest.TestCase):
    """
    Validate JSON, Excel, and Markdown report outputs.
    """

    def test_save_raw_data_writes_json(self) -> None:
        """
        Confirm raw product data is saved as UTF-8 JSON.
        """
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_file = Path(temporary_directory) / "raw.json"
            save_raw_data([{"title": "产品 A", "price": "$10"}], output_file)

            data = json.loads(output_file.read_text(encoding="utf-8"))

        self.assertEqual(data[0]["title"], "产品 A")
        self.assertEqual(data[0]["price"], "$10")

    def test_generate_excel_report_writes_products_and_summary(self) -> None:
        """
        Confirm Excel report contains product rows and statistics.
        """
        products = parse_products(
            [
                {
                    "title": "Product A",
                    "price": "$10",
                    "rating": "4.5",
                    "reviews": "100 reviews",
                    "brand": "Brand A",
                    "shop": "Shop A",
                }
            ]
        )
        analysis = analyze_products(products)

        with tempfile.TemporaryDirectory() as temporary_directory:
            output_file = Path(temporary_directory) / "report.xlsx"
            generate_excel_report(products, analysis, output_file)

            workbook = load_workbook(output_file)
            sheet = workbook["Competitor Analysis"]

        self.assertEqual(sheet["A1"].value, "标题")
        self.assertEqual(sheet["A2"].value, "Product A")
        self.assertEqual(sheet["B2"].value, "$10")
        self.assertEqual(sheet["A5"].value, "统计分析")
        self.assertEqual(sheet["A7"].value, "Average Price")
        self.assertEqual(sheet["B7"].value, 10.0)

    def test_generate_markdown_report_writes_required_sections(self) -> None:
        """
        Confirm Markdown report contains required report sections.
        """
        analysis = {
            "avg_price": 10.0,
            "max_price": 10.0,
            "min_price": 10.0,
            "highest_rating": 4.5,
            "most_reviews": 100,
            "most_reviews_title": "Product A",
            "brand_count": 1,
            "shop_count": 1,
            "product_count": 1,
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            output_file = Path(temporary_directory) / "report.md"
            generate_markdown_report(
                analysis,
                "# GPT Analysis\n\nGood opportunity.",
                output_file,
            )

            content = output_file.read_text(encoding="utf-8")

        self.assertIn("# Competitor Analysis Report", content)
        self.assertIn("## Summary", content)
        self.assertIn("## Price Analysis", content)
        self.assertIn("## Market Opportunity", content)
        self.assertIn("## GPT Suggestions", content)
        self.assertIn("Good opportunity.", content)


if __name__ == "__main__":
    unittest.main()
