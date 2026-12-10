"""Local evidence catalog. Each worker opens its own SQLite connection."""
import csv
import hashlib
import os
import sqlite3
from pathlib import Path


def fingerprint(path):
    with open(path, "rb") as source:
        before = os.fstat(source.fileno())
        digest = hashlib.file_digest(source, "sha256").hexdigest()
        after = os.stat(path)
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
        after.st_size, after.st_mtime_ns, after.st_ino
    ):
        raise OSError("File changed while reading. Retry when recording has finished.")
    return digest, before.st_size


class Catalog:
    def __init__(self, database):
        self.db = sqlite3.connect(database, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS evidence (
            path TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT NOT NULL,
            bytes INTEGER NOT NULL, status TEXT NOT NULL, checked TEXT NOT NULL)""")

    def inspect(self, path):
        path = os.path.normcase(os.path.abspath(path))
        known = self.db.execute("SELECT sha256 FROM evidence WHERE path=?", (path,)).fetchone()
        try:
            digest, size = fingerprint(path)
        except FileNotFoundError:
            if known is None:
                raise
            status = "Missing"
        else:
            status = "Catalogued" if known is None else (
                "Verified" if digest == known["sha256"] else "Changed"
            )
        with self.db:
            if known is None:
                self.db.execute("""INSERT INTO evidence VALUES
                    (?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%SZ','now'))""",
                    (path, Path(path).name, digest, size, status))
            else:
                self.db.execute("""UPDATE evidence SET status=?,
                    checked=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE path=?""", (status, path))
        return status

    def records(self):
        return self.db.execute("SELECT * FROM evidence ORDER BY name COLLATE NOCASE, path")

    def export(self, target):
        fields = ["name", "path", "sha256", "bytes", "status", "checked"]
        with open(target, "x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(fields)
            for row in self.records():
                # Spreadsheet programs can interpret file names as formulas.
                writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(
                    ("=", "+", "-", "@")) else v for v in (row[f] for f in fields)])
