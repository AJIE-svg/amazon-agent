"""
Shared utility helpers.
"""

from __future__ import annotations

from pathlib import Path


PROJECT_DIRECTORIES = (
    Path("logs"),
    Path("data"),
    Path("output"),
    Path("tests"),
)


def ensure_project_directories() -> None:
    """
    Ensure required project directories exist.

    Returns:
        None.
    """
    for directory in PROJECT_DIRECTORIES:
        directory.mkdir(parents=True, exist_ok=True)


def read_product_urls(products_file: Path | str) -> list[str]:
    """
    Read product URLs from a text file.

    Args:
        products_file: Text file containing one product URL per line.

    Returns:
        Cleaned product URL list. Empty lines are ignored. If the file does not
        exist, an empty list is returned.
    """
    file_path = Path(products_file)
    if not file_path.exists():
        return []

    # Keep the reader intentionally simple: one URL per line, blank lines ignored.
    return [
        line.strip()
        for line in file_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def describe_module() -> str:
    """
    Return a short module description.

    Returns:
        Human-readable module description.
    """
    return "Shared project utilities."


if __name__ == "__main__":
    ensure_project_directories()
    print(describe_module())
