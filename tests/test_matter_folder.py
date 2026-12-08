import json
import tempfile
import unittest
from pathlib import Path

from src.matters.matter_folder import LocalMatterFolder


class TestMatterFolder(unittest.TestCase):
    def test_create_list_and_isolate(self):
        with tempfile.TemporaryDirectory() as tmp:
            folders = LocalMatterFolder(tmp)
            a = folders.create_or_open("WP 1234/2026", "Delhi High Court", "A v. B")
            b = folders.create_or_open("CRL.A 5/2025")
            self.assertNotEqual(a, b)
            self.assertTrue((a / "originals").is_dir())
            self.assertEqual(json.loads((a / "manifest.json").read_text())["forum"], "Delhi High Court")
            self.assertEqual(len(folders.list_matters()), 2)
            self.assertTrue(str(a).startswith(tmp))

    def test_path_traversal_is_neutralised(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = LocalMatterFolder(tmp).create_or_open("../../etc")
            self.assertEqual(Path(path).parent, Path(tmp))

    def test_empty_id_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                LocalMatterFolder(tmp).create_or_open("///")


if __name__ == "__main__":
    unittest.main()
