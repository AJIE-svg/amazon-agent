"""
Application configuration loading.

This module is intentionally small: it only reads environment variables,
normalizes project paths, and validates required settings when a caller asks
for strict validation.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dependency is declared in requirements.
    load_dotenv = None  # type: ignore[assignment]


DEFAULT_MODEL = "gpt-4.1"
DEFAULT_PRODUCTS_FILE = Path("data/products.txt")
DEFAULT_RAW_DATA_FILE = Path("data/raw.json")
DEFAULT_EXCEL_REPORT_FILE = Path("output/report.xlsx")
DEFAULT_MARKDOWN_REPORT_FILE = Path("output/report.md")
DEFAULT_LOG_FILE = Path("logs/app.log")


@dataclass(frozen=True)
class AppConfig:
    """
    Store runtime configuration for the application.

    Attributes:
        openai_api_key: API key used by the OpenAI client.
        openai_base_url: Optional custom OpenAI-compatible API base URL.
        model: Model name used for GPT competitor analysis.
        products_file: Input file containing one product URL per line.
        raw_data_file: JSON file used to store raw crawled product data.
        excel_report_file: Excel report output path.
        markdown_report_file: Markdown report output path.
        log_file: Application log file path.
    """

    openai_api_key: str | None
    openai_base_url: str | None
    model: str
    products_file: Path
    raw_data_file: Path
    excel_report_file: Path
    markdown_report_file: Path
    log_file: Path


def _read_env_value(name: str) -> str | None:
    """
    Read and normalize one environment variable.

    Args:
        name: Environment variable name.

    Returns:
        Stripped value, or None when the variable is missing or blank.
    """
    value = os.getenv(name)
    if value is None:
        return None

    normalized_value = value.strip()
    return normalized_value or None


def _load_dotenv_fallback(dotenv_path: Path) -> None:
    """
    Load simple KEY=VALUE lines when python-dotenv is unavailable.

    Args:
        dotenv_path: Path to the dotenv file.

    Returns:
        None.
    """
    for line in dotenv_path.read_text(encoding="utf-8").splitlines():
        stripped_line = line.strip()
        if not stripped_line or stripped_line.startswith("#"):
            continue

        key, separator, value = stripped_line.partition("=")
        if not separator:
            continue

        normalized_key = key.strip()
        normalized_value = value.strip().strip('"').strip("'")
        os.environ.setdefault(normalized_key, normalized_value)


def load_config(env_file: Path | str = ".env") -> AppConfig:
    """
    Load application configuration from `.env` and process environment.

    Args:
        env_file: Path to a dotenv file. Existing process environment values
            take priority over values loaded from this file.

    Returns:
        Application configuration.
    """
    dotenv_path = Path(env_file)

    if dotenv_path.exists():
        if load_dotenv is not None:
            load_dotenv(dotenv_path=dotenv_path, override=False)
        else:
            # Keep the module independently testable before dependencies are
            # installed. Production installs still use python-dotenv above.
            _load_dotenv_fallback(dotenv_path)

    return AppConfig(
        openai_api_key=_read_env_value("OPENAI_API_KEY"),
        openai_base_url=_read_env_value("OPENAI_BASE_URL"),
        model=_read_env_value("MODEL") or DEFAULT_MODEL,
        products_file=DEFAULT_PRODUCTS_FILE,
        raw_data_file=DEFAULT_RAW_DATA_FILE,
        excel_report_file=DEFAULT_EXCEL_REPORT_FILE,
        markdown_report_file=DEFAULT_MARKDOWN_REPORT_FILE,
        log_file=DEFAULT_LOG_FILE,
    )


def validate_config(config: AppConfig, require_openai_key: bool = True) -> None:
    """
    Validate configuration values required by a runtime workflow.

    Args:
        config: Application configuration to validate.
        require_openai_key: Whether OPENAI_API_KEY must be present.

    Raises:
        ValueError: If a required configuration value is missing.

    Returns:
        None.
    """
    if require_openai_key and not config.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required.")


def mask_secret(value: str | None) -> str:
    """
    Mask a secret value for safe console output.

    Args:
        value: Secret value to mask.

    Returns:
        Masked secret, or an empty string when the value is missing.
    """
    if not value:
        return ""

    if len(value) <= 8:
        return "****"

    return f"{value[:4]}****{value[-4:]}"


def describe_module() -> str:
    """
    Return a short module description.

    Returns:
        Human-readable module description.
    """
    return "Load environment-based application configuration."


if __name__ == "__main__":
    app_config = load_config()
    print(describe_module())
    print(f"MODEL={app_config.model}")
    print(f"OPENAI_API_KEY={mask_secret(app_config.openai_api_key)}")
