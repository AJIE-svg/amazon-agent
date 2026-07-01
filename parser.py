"""
Product data parsing and normalization.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ParsedProduct:
    """
    Store normalized product data.

    Attributes:
        title: Product title.
        price: Original price text.
        price_value: Numeric price value used for statistics.
        rating: Original rating text.
        rating_value: Numeric rating value used for statistics.
        reviews: Original reviews text.
        reviews_count: Numeric review count used for statistics.
        stock: Stock text when available.
        brand: Product brand.
        shop: Product shop or seller.
        description: Product description.
    """

    title: str | None
    price: str | None
    price_value: float | None
    rating: str | None
    rating_value: float | None
    reviews: str | None
    reviews_count: int | None
    stock: str | None
    brand: str | None
    shop: str | None
    description: str | None


def clean_text(value: Any) -> str | None:
    """
    Normalize text values from crawled product data.

    Args:
        value: Raw value to normalize.

    Returns:
        Clean text, or None when the input is empty.
    """
    if value is None:
        return None

    text = " ".join(str(value).split())
    return text or None


def parse_number(value: Any) -> float | None:
    """
    Parse the first numeric value from text.

    Args:
        value: Raw text containing a number.

    Returns:
        Parsed number, or None when no number is found.
    """
    text = clean_text(value)
    if text is None:
        return None

    match = re.search(r"-?\d+(?:,\d{3})*(?:\.\d+)?|-?\d+(?:\.\d+)?", text)
    if not match:
        return None

    return float(match.group(0).replace(",", ""))


def parse_price(value: Any) -> float | None:
    """
    Parse a product price as a float.

    Args:
        value: Raw price text.

    Returns:
        Numeric price, or None when parsing fails.
    """
    return parse_number(value)


def parse_rating(value: Any) -> float | None:
    """
    Parse a product rating as a float.

    Args:
        value: Raw rating text.

    Returns:
        Numeric rating, or None when parsing fails.
    """
    rating = parse_number(value)
    if rating is None:
        return None

    return rating


def parse_review_count(value: Any) -> int | None:
    """
    Parse review count text as an integer.

    Args:
        value: Raw review count text.

    Returns:
        Numeric review count, or None when parsing fails.
    """
    text = clean_text(value)
    if text is None:
        return None

    normalized_text = text.lower().replace(",", "")
    number = parse_number(normalized_text)
    if number is None:
        return None

    multiplier = 1
    if re.search(r"\d(?:\.\d+)?\s*k\b", normalized_text):
        multiplier = 1_000
    elif re.search(r"\d(?:\.\d+)?\s*m\b", normalized_text):
        multiplier = 1_000_000
    elif "万" in normalized_text:
        multiplier = 10_000

    return int(number * multiplier)


def parse_product(raw_product: dict[str, Any]) -> ParsedProduct:
    """
    Parse one raw product dictionary.

    Args:
        raw_product: Raw product data from a crawler.

    Returns:
        Parsed product data.
    """
    price = clean_text(raw_product.get("price"))
    rating = clean_text(raw_product.get("rating"))
    reviews = clean_text(raw_product.get("reviews"))

    return ParsedProduct(
        title=clean_text(raw_product.get("title")),
        price=price,
        price_value=parse_price(price),
        rating=rating,
        rating_value=parse_rating(rating),
        reviews=reviews,
        reviews_count=parse_review_count(reviews),
        stock=clean_text(raw_product.get("stock")),
        brand=clean_text(raw_product.get("brand")),
        shop=clean_text(raw_product.get("shop")),
        description=clean_text(raw_product.get("description")),
    )


def parse_products(raw_products: list[dict[str, Any]]) -> list[ParsedProduct]:
    """
    Parse multiple raw product dictionaries.

    Args:
        raw_products: Raw product data list.

    Returns:
        Parsed product data list.
    """
    return [parse_product(raw_product) for raw_product in raw_products]


def parsed_product_to_dict(parsed_product: ParsedProduct) -> dict[str, Any]:
    """
    Convert a parsed product dataclass to a dictionary.

    Args:
        parsed_product: Parsed product instance.

    Returns:
        Dictionary representation of the parsed product.
    """
    return asdict(parsed_product)


def parsed_products_to_dicts(parsed_products: list[ParsedProduct]) -> list[dict[str, Any]]:
    """
    Convert parsed product dataclasses to dictionaries.

    Args:
        parsed_products: Parsed product instances.

    Returns:
        List of parsed product dictionaries.
    """
    return [parsed_product_to_dict(parsed_product) for parsed_product in parsed_products]


def describe_module() -> str:
    """
    Return a short module description.

    Returns:
        Human-readable module description.
    """
    return "Product parsing and normalization utilities."


if __name__ == "__main__":
    print(describe_module())
