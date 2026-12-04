from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from iib_parser_fixtures.cli import discover_images, sanitize_error


class CliTests(unittest.TestCase):
    def test_discover_images_is_recursive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "nested").mkdir()
            (root / "top.png").write_bytes(b"not-an-image")
            (root / "nested" / "child.avif").write_bytes(b"not-an-image")
            (root / "log.html").write_text("parser sidecar", encoding="utf-8")

            found = [path.relative_to(root).as_posix() for path in discover_images(root)]
            self.assertEqual(found, ["nested/child.avif", "top.png"])

    def test_sanitize_error_removes_home_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            fixtures = root / "fixtures"
            iib = root / "iib"
            fixtures.mkdir()
            iib.mkdir()

            fixtures_error = RuntimeError(str(fixtures / "broken.png"))
            iib_error = RuntimeError(str(iib / "scripts" / "parser.py"))
            self.assertNotIn(str(fixtures), sanitize_error(fixtures_error, fixtures, iib))
            self.assertNotIn(str(iib), sanitize_error(iib_error, fixtures, iib))

    def test_only_one_committed_json(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            ["git", "-C", str(repo_root), "ls-files", "*.json"],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.stdout.splitlines(), ["baseline/iib-main.json"])


if __name__ == "__main__":
    unittest.main()
