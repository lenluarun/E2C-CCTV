import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from catalog import Catalog


class CatalogTests(unittest.TestCase):
    def test_baseline_survives_reopen_change_and_missing_file(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "catalog.sqlite3"
            clip = Path(folder) / "=clip.mp4"
            clip.write_bytes(b"abc")
            catalog = Catalog(db)
            self.assertEqual(catalog.inspect(clip), "Catalogued")
            catalog.db.close()
            catalog = Catalog(db)
            self.addCleanup(catalog.db.close)
            self.assertEqual(catalog.inspect(clip), "Verified")
            clip.write_bytes(b"changed")
            self.assertEqual(catalog.inspect(clip), "Changed")
            clip.unlink()
            self.assertEqual(catalog.inspect(clip), "Missing")
            target = Path(folder) / "report.csv"
            catalog.export(target)
            with target.open(encoding="utf-8-sig", newline="") as report:
                row, = csv.DictReader(report)
            self.assertEqual(row["name"], "'=clip.mp4")
            self.assertEqual(row["bytes"], "3")
            self.assertEqual(row["sha256"], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
            with self.assertRaises(FileExistsError):
                catalog.export(target)
            catalog.db.close()
