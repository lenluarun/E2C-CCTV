import csv
import hashlib
import json
import os
import sqlite3
from contextlib import closing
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


    def test_batch_preserves_legacy_baselines_and_exports_observed_states(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            db = root / "catalog.sqlite3"
            paths = [root / name for name in ("=café,clip.mp4", "modified.mp4", "missing.mp4", "locked.mp4")]
            original = b"original"
            baseline = hashlib.sha256(original).hexdigest()
            # Seed a pre-upgrade database, including a previously changed row.
            with closing(sqlite3.connect(db)) as old, old:
                old.execute("CREATE TABLE evidence (path TEXT PRIMARY KEY, name TEXT NOT NULL, "
                            "sha256 TEXT NOT NULL, bytes INTEGER NOT NULL, status TEXT NOT NULL, checked TEXT NOT NULL)")
                for path in paths:
                    path.write_bytes(original)
                    old.execute("INSERT INTO evidence VALUES (?,?,?,?,?,?)",
                                (os.path.normcase(str(path)), path.name, baseline, len(original), "Changed", "2020-01-01T00:00:00Z"))
            paths[1].write_bytes(b"modified")
            paths[2].unlink()
            paths[3].unlink()
            paths[3].mkdir()
            catalog = Catalog(db)
            with closing(catalog.db):
                first_path = next(row["path"] for row in catalog.records() if row["name"] == paths[0].name)
                self.assertEqual(catalog.audit([first_path, "never-catalogued"]), {"VERIFIED": 1})
                self.assertEqual(catalog.audit([]), {})
                self.assertEqual(catalog.audit(), {"VERIFIED": 1, "MODIFIED": 1, "MISSING": 1, "UNREADABLE": 1})
                for fmt in ("csv", "json"):
                    catalog.export(root / ("audit." + fmt), fmt)
                    with self.assertRaises(FileExistsError):
                        catalog.export(root / ("audit." + fmt), fmt)
                with self.assertRaises(ValueError):
                    catalog.export(root / "unsupported", "xml")
                with self.assertRaises(FileNotFoundError):
                    catalog.inspect(root / "new-file")

            report = json.loads((root / "audit.json").read_text(encoding="utf-8"))
            self.assertEqual(report["algorithm"], "SHA-256")
            self.assertIn("exported_at", report)
            rows = {r["name"]: r for r in report["records"]}
            with (root / "audit.csv").open(encoding="utf-8-sig", newline="") as stream:
                csv_rows = list(csv.DictReader(stream))
            self.assertEqual(csv_rows[0]["name"], "'" + paths[0].name)
            self.assertEqual(len(csv_rows), len(rows))
            for path, status in zip(paths, ("VERIFIED", "MODIFIED", "MISSING", "UNREADABLE")):
                row = rows[path.name]
                self.assertEqual((row["integrity"], row["sha256"], row["bytes"]), (status, baseline, len(original)))
                csv_row = next(r for r in csv_rows if r["path"] == row["path"])
                self.assertEqual(csv_row["integrity"], status)
                self.assertEqual(csv_row["checked"], row["checked"])

            paths[2].write_bytes(original)
            reopened = Catalog(db)
            with closing(reopened.db):
                self.assertEqual(reopened.inspect(paths[2]), "Verified")
