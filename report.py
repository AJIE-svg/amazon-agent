"""
Report generation for raw data, Excel, and Markdown outputs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from analyzer import AnalysisResult
from parser import ParsedProduct, parsed_product_to_dict


REPORT_COLUMNS = (
    ("title", "标题"),
    ("price", "价格"),
    ("rating", "评分"),
    ("reviews", "评论"),
    ("brand", "品牌"),
    ("shop", "店铺"),
)

SUMMARY_LABELS = {
    "avg_price": "Average Price",
    "max_price": "Max Price",
    "min_price": "Min Price",
    "highest_rating": "Highest Rating",
    "most_reviews": "Most Reviews",
    "most_reviews_title": "Most Reviewed Product",
    "brand_count": "Brand Count",
    "shop_count": "Shop Count",
    "product_count": "Product Count",
}


def _product_to_dict(product: ParsedProduct | dict[str, Any]) -> dict[str, Any]:
    """
    Convert a product object to a dictionary.

    Args:
        product: Parsed product or product dictionary.

    Returns:
        Product dictionary.
    """
    if isinstance(product, ParsedProduct):
        return parsed_product_to_dict(product)

    return dict(product)


def _products_to_dicts(products: list[ParsedProduct | dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Convert product objects to dictionaries.

    Args:
        products: Parsed products or dictionaries.

    Returns:
        Product dictionaries.
    """
    return [_product_to_dict(product) for product in products]


def save_raw_data(products: list[dict[str, Any]], output_file: Path | str) -> None:
    """
    Save raw crawled product data as JSON.

    Args:
        products: Raw product dictionaries.
        output_file: JSON output path.

    Returns:
        None.
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(products, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _style_header(sheet: Any, row_number: int, column_count: int) -> None:
    """
    Apply a simple header style to a worksheet row.

    Args:
        sheet: openpyxl worksheet.
        row_number: Header row number.
        column_count: Number of header columns.

    Returns:
        None.
    """
    fill = PatternFill("solid", fgColor="D9EAF7")
    font = Font(bold=True)

    for column_index in range(1, column_count + 1):
        cell = sheet.cell(row=row_number, column=column_index)
        cell.fill = fill
        cell.font = font


def _autosize_columns(sheet: Any) -> None:
    """
    Autosize worksheet columns within practical limits.

    Args:
        sheet: openpyxl worksheet.

    Returns:
        None.
    """
    for column_cells in sheet.columns:
        column_letter = get_column_letter(column_cells[0].column)
        max_length = max(len(str(cell.value or "")) for cell in column_cells)
        sheet.column_dimensions[column_letter].width = min(max(max_length + 2, 10), 45)


def generate_excel_report(
    products: list[ParsedProduct | dict[str, Any]],
    analysis: AnalysisResult,
    output_file: Path | str,
) -> None:
    """
    Generate an Excel competitor analysis report.

    Args:
        products: Parsed product data.
        analysis: Statistics dictionary.
        output_file: Excel output path.

    Returns:
        None.
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Competitor Analysis"

    for column_index, (_, header) in enumerate(REPORT_COLUMNS, start=1):
        sheet.cell(row=1, column=column_index, value=header)
    _style_header(sheet, row_number=1, column_count=len(REPORT_COLUMNS))

    for row_index, product in enumerate(_products_to_dicts(products), start=2):
        for column_index, (field_name, _) in enumerate(REPORT_COLUMNS, start=1):
            sheet.cell(row=row_index, column=column_index, value=product.get(field_name))

    summary_start_row = len(products) + 4
    sheet.cell(row=summary_start_row, column=1, value="统计分析")
    sheet.cell(row=summary_start_row, column=1).font = Font(bold=True, size=12)
    sheet.cell(row=summary_start_row + 1, column=1, value="Metric")
    sheet.cell(row=summary_start_row + 1, column=2, value="Value")
    _style_header(sheet, row_number=summary_start_row + 1, column_count=2)

    for row_offset, (key, label) in enumerate(SUMMARY_LABELS.items(), start=2):
        sheet.cell(row=summary_start_row + row_offset, column=1, value=label)
        sheet.cell(row=summary_start_row + row_offset, column=2, value=analysis.get(key))

    _autosize_columns(sheet)
    workbook.save(output_path)


def generate_markdown_report(
    analysis: AnalysisResult,
    gpt_markdown: str,
    output_file: Path | str,
) -> None:
    """
    Generate a Markdown competitor analysis report.

    Args:
        analysis: Statistics dictionary.
        gpt_markdown: GPT-generated Markdown suggestions.
        output_file: Markdown output path.

    Returns:
        None.
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    content = f"""# Competitor Analysis Report

## Summary

- Product Count: {analysis.get("product_count")}
- Brand Count: {analysis.get("brand_count")}
- Shop Count: {analysis.get("shop_count")}
- Highest Rating: {analysis.get("highest_rating")}
- Most Reviews: {analysis.get("most_reviews")}
- Most Reviewed Product: {analysis.get("most_reviews_title")}

## Price Analysis

- Average Price: {analysis.get("avg_price")}
- Max Price: {analysis.get("max_price")}
- Min Price: {analysis.get("min_price")}

## Market Opportunity

Use the statistics above and GPT suggestions below to evaluate market entry,
pricing, product positioning, and differentiation opportunities.

## GPT Suggestions

{gpt_markdown.strip() if gpt_markdown else "No GPT suggestions generated."}
"""

    output_path.write_text(content, encoding="utf-8")


def describe_module() -> str:
    """
    Return a short module description.

    Returns:
        Human-readable module description.
    """
    return "Excel, Markdown, and raw JSON report generation."


if __name__ == "__main__":
    print(describe_module())
