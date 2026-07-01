"""
Pandas statistics and GPT competitor analysis.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from config import AppConfig, validate_config
from parser import ParsedProduct, parsed_product_to_dict
from prompt import get_competitor_analysis_prompt


AnalysisResult = dict[str, float | int | str | None]


def _products_to_dataframe(products: list[ParsedProduct | dict[str, Any]]) -> pd.DataFrame:
    """
    Convert parsed products or dictionaries to a Pandas DataFrame.

    Args:
        products: Parsed product data.

    Returns:
        DataFrame containing product rows.
    """
    rows: list[dict[str, Any]] = []
    for product in products:
        if isinstance(product, ParsedProduct):
            rows.append(parsed_product_to_dict(product))
        else:
            rows.append(dict(product))

    return pd.DataFrame(rows)


def _safe_float(value: Any) -> float | None:
    """
    Convert a Pandas scalar to a rounded float or None.

    Args:
        value: Pandas scalar value.

    Returns:
        Rounded float, or None when the value is missing.
    """
    if pd.isna(value):
        return None

    return round(float(value), 2)


def _safe_int(value: Any) -> int | None:
    """
    Convert a Pandas scalar to an integer or None.

    Args:
        value: Pandas scalar value.

    Returns:
        Integer, or None when the value is missing.
    """
    if pd.isna(value):
        return None

    return int(value)


def _top_field_by_metric(
    dataframe: pd.DataFrame,
    metric_column: str,
    field_column: str,
) -> str | None:
    """
    Return a field value from the row with the highest metric.

    Args:
        dataframe: Product DataFrame.
        metric_column: Numeric metric column used for ranking.
        field_column: Field column returned from the top row.

    Returns:
        Field value, or None when unavailable.
    """
    if metric_column not in dataframe.columns or field_column not in dataframe.columns:
        return None

    metric_series = pd.to_numeric(dataframe[metric_column], errors="coerce")
    if metric_series.dropna().empty:
        return None

    top_index = metric_series.idxmax()
    value = dataframe.loc[top_index, field_column]
    if pd.isna(value):
        return None

    return str(value)


def analyze_products(products: list[ParsedProduct | dict[str, Any]]) -> AnalysisResult:
    """
    Analyze parsed product data with Pandas.

    Args:
        products: Parsed products or dictionaries containing parsed product keys.

    Returns:
        Statistics dictionary.
    """
    dataframe = _products_to_dataframe(products)
    if dataframe.empty:
        return {
            "avg_price": None,
            "max_price": None,
            "min_price": None,
            "highest_rating": None,
            "most_reviews": None,
            "most_reviews_title": None,
            "brand_count": 0,
            "shop_count": 0,
            "product_count": 0,
        }

    price_series = pd.to_numeric(dataframe.get("price_value"), errors="coerce")
    rating_series = pd.to_numeric(dataframe.get("rating_value"), errors="coerce")
    reviews_series = pd.to_numeric(dataframe.get("reviews_count"), errors="coerce")

    brand_count = (
        int(dataframe["brand"].dropna().nunique())
        if "brand" in dataframe.columns
        else 0
    )
    shop_count = (
        int(dataframe["shop"].dropna().nunique())
        if "shop" in dataframe.columns
        else 0
    )

    return {
        "avg_price": _safe_float(price_series.mean()),
        "max_price": _safe_float(price_series.max()),
        "min_price": _safe_float(price_series.min()),
        "highest_rating": _safe_float(rating_series.max()),
        "most_reviews": _safe_int(reviews_series.max()),
        "most_reviews_title": _top_field_by_metric(
            dataframe,
            metric_column="reviews_count",
            field_column="title",
        ),
        "brand_count": brand_count,
        "shop_count": shop_count,
        "product_count": len(dataframe),
    }


def build_gpt_analysis_input(products: list[ParsedProduct | dict[str, Any]]) -> str:
    """
    Build JSON input for GPT competitor analysis.

    Args:
        products: Parsed products or dictionaries containing product data.

    Returns:
        Pretty-printed JSON string.
    """
    rows: list[dict[str, Any]] = []
    for product in products:
        if isinstance(product, ParsedProduct):
            rows.append(parsed_product_to_dict(product))
        else:
            rows.append(dict(product))

    return json.dumps(rows, ensure_ascii=False, indent=2)


def analyze_with_gpt(
    products: list[ParsedProduct | dict[str, Any]],
    config: AppConfig,
    client: Any | None = None,
) -> str:
    """
    Analyze competitors with the OpenAI API and return Markdown.

    Args:
        products: Parsed products or dictionaries containing product data.
        config: Application configuration containing OpenAI credentials.
        client: Optional injected OpenAI-compatible client for tests.

    Raises:
        ValueError: If required OpenAI configuration is missing.
        RuntimeError: If the OpenAI package is missing.

    Returns:
        Markdown analysis string.
    """
    validate_config(config, require_openai_key=True)

    if client is None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "The openai package is not installed. Run pip install -r requirements.txt."
            ) from exc

        client_kwargs = {"api_key": config.openai_api_key}
        if config.openai_base_url:
            client_kwargs["base_url"] = config.openai_base_url

        client = OpenAI(**client_kwargs)

    prompt = get_competitor_analysis_prompt()
    product_json = build_gpt_analysis_input(products)
    response = client.chat.completions.create(
        model=config.model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": product_json},
        ],
        temperature=0.2,
    )

    content = response.choices[0].message.content
    if not content:
        return ""

    return str(content).strip()


def describe_module() -> str:
    """
    Return a short module description.

    Returns:
        Human-readable module description.
    """
    return "Pandas statistics and GPT competitor analysis."


if __name__ == "__main__":
    print(describe_module())
