"""
Tests for configuration loading.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config import DEFAULT_MODEL, AppConfig, load_config, mask_secret, validate_config


class ConfigTest(unittest.TestCase):
    """
    Validate configuration defaults, environment overrides, and validation.
    """

    def test_load_config_uses_defaults_when_env_is_blank(self) -> None:
        """
        Confirm default values are used when no environment variables are set.
        """
        with patch.dict(os.environ, {}, clear=True):
            config = load_config(env_file=Path("missing.env"))

        self.assertIsInstance(config, AppConfig)
        self.assertIsNone(config.openai_api_key)
        self.assertIsNone(config.openai_base_url)
        self.assertEqual(config.model, DEFAULT_MODEL)
        self.assertEqual(config.products_file, Path("data/products.txt"))
        self.assertEqual(config.raw_data_file, Path("data/raw.json"))
        self.assertEqual(config.excel_report_file, Path("output/report.xlsx"))
        self.assertEqual(config.markdown_report_file, Path("output/report.md"))
        self.assertEqual(config.log_file, Path("logs/app.log"))

    def test_load_config_reads_environment_values(self) -> None:
        """
        Confirm environment variables override default configuration values.
        """
        env_values = {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_BASE_URL": "https://api.example.com/v1",
            "MODEL": "gpt-test",
        }

        with patch.dict(os.environ, env_values, clear=True):
            config = load_config(env_file=Path("missing.env"))

        self.assertEqual(config.openai_api_key, "test-key")
        self.assertEqual(config.openai_base_url, "https://api.example.com/v1")
        self.assertEqual(config.model, "gpt-test")

    def test_load_config_reads_dotenv_file(self) -> None:
        """
        Confirm values can be loaded from a dotenv file.
        """
        with tempfile.TemporaryDirectory() as temporary_directory:
            env_file = Path(temporary_directory) / ".env"
            env_file.write_text(
                "OPENAI_API_KEY=file-key\nMODEL=gpt-file\n",
                encoding="utf-8",
            )

            with patch.dict(os.environ, {}, clear=True):
                config = load_config(env_file=env_file)

        self.assertEqual(config.openai_api_key, "file-key")
        self.assertEqual(config.model, "gpt-file")

    def test_validate_config_requires_openai_key(self) -> None:
        """
        Confirm strict validation fails when OPENAI_API_KEY is missing.
        """
        with patch.dict(os.environ, {}, clear=True):
            config = load_config(env_file=Path("missing.env"))

        with self.assertRaises(ValueError):
            validate_config(config)

    def test_validate_config_can_skip_openai_key(self) -> None:
        """
        Confirm non-GPT workflows can skip API key validation.
        """
        with patch.dict(os.environ, {}, clear=True):
            config = load_config(env_file=Path("missing.env"))

        validate_config(config, require_openai_key=False)

    def test_mask_secret_hides_sensitive_value(self) -> None:
        """
        Confirm secrets are masked before console output.
        """
        self.assertEqual(mask_secret(None), "")
        self.assertEqual(mask_secret("short"), "****")
        self.assertEqual(mask_secret("1234567890abcdef"), "1234****cdef")


if __name__ == "__main__":
    unittest.main()
