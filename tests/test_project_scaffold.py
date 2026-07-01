"""
Tests for the initial project scaffold.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from prompt import get_competitor_analysis_prompt
from utils import ensure_project_directories


class ProjectScaffoldTest(unittest.TestCase):
    """
    Validate that the first iteration is runnable and structurally complete.
    """

    def test_required_files_exist(self) -> None:
        """
        Confirm required top-level project files exist.
        """
        required_files = [
            "README.md",
            "requirements.txt",
            ".env.example",
            ".gitignore",
            "main.py",
            "config.py",
            "crawler.py",
            "parser.py",
            "analyzer.py",
            "report.py",
            "prompt.py",
            "utils.py",
        ]

        for file_name in required_files:
            with self.subTest(file_name=file_name):
                self.assertTrue(Path(file_name).is_file())

    def test_required_directories_exist(self) -> None:
        """
        Confirm required project directories exist.
        """
        ensure_project_directories()
        required_directories = ["logs", "data", "output", "tests"]

        for directory_name in required_directories:
            with self.subTest(directory_name=directory_name):
                self.assertTrue(Path(directory_name).is_dir())

    def test_prompt_contains_required_role(self) -> None:
        """
        Confirm the GPT prompt contains the required expert role.
        """
        prompt = get_competitor_analysis_prompt()

        self.assertIn("跨境电商运营专家", prompt)


if __name__ == "__main__":
    unittest.main()
