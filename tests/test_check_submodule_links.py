"""Tests for scripts/check_submodule_links.py."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_submodule_links as csl  # noqa: E402


def make_repo(root: Path, doc: str) -> None:
    (root / "scripts").mkdir()
    (root / "docs").mkdir()
    (root / "ap-tool").mkdir()
    (root / "ap-tool-extra").mkdir()
    (root / ".gitmodules").write_text(
        '[submodule "ap-tool"]\n\tpath = ap-tool\n\turl = https://example.invalid/x.git\n',
        encoding="utf-8",
    )
    (root / "docs" / "a.md").write_text(doc, encoding="utf-8")


def run_main(root: Path) -> int:
    fake = root / "scripts" / "check_submodule_links.py"
    with mock.patch.object(csl, "__file__", str(fake)):
        return csl.main()


class FindLinksTest(unittest.TestCase):
    def test_skips_external_and_anchor_links(self):
        text = "[a](https://x.y) [b](#top) [c](mailto:a@b) [d](x.md#h) [e](y.md)"
        self.assertEqual(csl.find_markdown_links(text), [("x.md", 1), ("y.md", 1)])


class IsInSubmoduleTest(unittest.TestCase):
    def test_prefix_sharing_path_is_not_inside(self):
        root = Path("/r")
        self.assertEqual(csl.is_in_submodule(root / "ap-tool" / "f.md", {"ap-tool"}, root), "ap-tool")
        self.assertIsNone(csl.is_in_submodule(root / "ap-tool-extra" / "f.md", {"ap-tool"}, root))


class MainTest(unittest.TestCase):
    def run_repo(self, doc: str) -> int:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            make_repo(root, doc)
            return run_main(root)

    def test_clean_repo_passes(self):
        self.assertEqual(self.run_repo("[ok](../ap-tool-extra/x.md) [w](https://e.x)"), 0)

    def test_submodule_link_fails(self):
        self.assertEqual(self.run_repo("[bad](../ap-tool/README.md)"), 1)

    def test_link_outside_repo_is_ignored(self):
        self.assertEqual(self.run_repo("[out](../../elsewhere.md)"), 0)

    def test_missing_gitmodules_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            make_repo(root, "x")
            (root / ".gitmodules").unlink()
            self.assertEqual(run_main(root), 1)

    def test_unreadable_markdown_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            make_repo(root, "x")
            (root / "docs" / "bad.md").write_bytes(b"\xff\xfe\x00bad\x80")
            self.assertEqual(run_main(root), 1)


if __name__ == "__main__":
    unittest.main()
