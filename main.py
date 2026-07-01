"""
Application entry point for Competitor Analysis Agent.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

from analyzer import analyze_products, analyze_with_gpt
from config import AppConfig, load_config
from crawler import CrawlResult, ProductCrawler, crawl_products
from parser import parse_products
from report import generate_excel_report, generate_markdown_report, save_raw_data
from utils import ensure_project_directories, read_product_urls


GptAnalyzer = Callable[[list[dict[str, Any]], AppConfig], str]


@dataclass(frozen=True)
class PipelineResult:
    """
    Store the final pipeline outcome.

    Attributes:
        success_count: Number of successfully crawled products.
        failure_count: Number of failed product crawls.
    """

    success_count: int
    failure_count: int


def setup_logging(config: AppConfig) -> None:
    """
    Configure file logging for the application.

    Args:
        config: Application configuration containing the log path.

    Returns:
        None.
    """
    config.log_file.parent.mkdir(parents=True, exist_ok=True)
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        handler.close()
        root_logger.removeHandler(handler)
    logging.basicConfig(
        filename=config.log_file,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
    )


def _default_gpt_analyzer(products: list[dict[str, Any]], config: AppConfig) -> str:
    """
    Run the default GPT analyzer.

    Args:
        products: Parsed product dictionaries.
        config: Application configuration.

    Returns:
        GPT Markdown analysis.
    """
    return analyze_with_gpt(products, config=config)


def _print_product_status(index: int, result: CrawlResult) -> None:
    """
    Print one product crawl status for the CLI.

    Args:
        index: One-based product index.
        result: Crawl result.

    Returns:
        None.
    """
    if result.success:
        print(f"Product {index} OK")
    else:
        print(f"Product {index} FAILED")


def run_pipeline(
    config: AppConfig,
    crawler: ProductCrawler | None = None,
    gpt_analyzer: GptAnalyzer | None = None,
) -> PipelineResult:
    """
    Run the full competitor analysis workflow.

    Args:
        config: Application configuration.
        crawler: Optional crawler strategy for dependency injection.
        gpt_analyzer: Optional GPT analysis function for dependency injection.

    Returns:
        Pipeline outcome.
    """
    ensure_project_directories()
    setup_logging(config)
    start_time = datetime.now()
    logging.info("Start time: %s", start_time.isoformat())

    print("Loading products...")
    product_urls = read_product_urls(config.products_file)
    print(f"{len(product_urls)} products found.")

    print("Start crawling...")
    crawl_results = crawl_products(product_urls, crawler=crawler)
    for index, result in enumerate(crawl_results, start=1):
        _print_product_status(index, result)
        if not result.success:
            logging.error("Product %s failed: %s", index, result.error)

    success_results = [result for result in crawl_results if result.success]
    failure_results = [result for result in crawl_results if not result.success]
    raw_products = [result.data for result in success_results]

    save_raw_data(raw_products, config.raw_data_file)
    parsed_products = parse_products(raw_products)
    parsed_product_dicts = [
        {
            "title": product.title,
            "price": product.price,
            "price_value": product.price_value,
            "rating": product.rating,
            "rating_value": product.rating_value,
            "reviews": product.reviews,
            "reviews_count": product.reviews_count,
            "stock": product.stock,
            "brand": product.brand,
            "shop": product.shop,
            "description": product.description,
        }
        for product in parsed_products
    ]
    analysis = analyze_products(parsed_products)

    print("Generating report...")
    selected_gpt_analyzer = gpt_analyzer or _default_gpt_analyzer
    try:
        gpt_markdown = selected_gpt_analyzer(parsed_product_dicts, config)
    except Exception as exc:
        logging.error("GPT analysis failed: %s", exc)
        gpt_markdown = f"GPT analysis failed: {exc}"

    generate_excel_report(parsed_products, analysis, config.excel_report_file)
    generate_markdown_report(analysis, gpt_markdown, config.markdown_report_file)

    success_count = len(success_results)
    failure_count = len(failure_results)
    end_time = datetime.now()
    logging.info("End time: %s", end_time.isoformat())
    logging.info("Success count: %s", success_count)
    logging.info("Failure count: %s", failure_count)
    logging.shutdown()

    print("Done.")
    print(f"Success: {success_count}")
    print(f"Failed: {failure_count}")

    return PipelineResult(success_count=success_count, failure_count=failure_count)


def main() -> None:
    """
    Load configuration and run the full workflow.

    Returns:
        None.
    """
    config = load_config()
    run_pipeline(config)


if __name__ == "__main__":
    main()
