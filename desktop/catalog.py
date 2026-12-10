"""Local evidence catalog. Each worker opens its own SQLite connection."""
import csv
import hashlib
import json
import os
import sqlite3
import stat
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


INTEGRITY = {
    "Catalogued": "BASELINE",
    "Verified": "VERIFIED",
    "Changed": "MODIFIED",
    "Missing": "MISSING",
    "Unreadable": "UNREADABLE",
}
REPORT_COLUMNS = ("name", "path", "sha256", "bytes", "status", "checked", "integrity")


def fingerprint(path):
    if not stat.S_ISREG(os.stat(path).st_mode):
        raise OSError("Choose a regular evidence file.")
    with open(path, "rb") as source:
        before = os.fstat(source.fileno())
        digest = hashlib.file_digest(source, "sha256").hexdigest()
        after = os.stat(path)
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
        after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns
    ):
        raise OSError("File changed while reading. Retry when recording has finished.")
    return digest, before.st_size


def spreadsheet_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


class Catalog:
    def __init__(self, database):
        self.db = sqlite3.connect(database, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS evidence (
            path TEXT PRIMARY KEY, name TEXT NOT NULL, sha256 TEXT NOT NULL,
            bytes INTEGER NOT NULL, status TEXT NOT NULL, checked TEXT NOT NULL)""")

    def inspect(self, path):
        path = os.path.normcase(os.path.abspath(path))
        read_error = None
        try:
            digest, size = fingerprint(path)
        except OSError as error:
            read_error = error

        # Hash outside the write transaction. Competing imports must agree on
        # the first baseline committed for this path.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            known = self.db.execute("SELECT sha256 FROM evidence WHERE path=?", (path,)).fetchone()
            if known is None:
                if read_error:
                    raise read_error
                status = "Catalogued"
                self.db.execute("""INSERT INTO evidence (path, name, sha256, bytes, status, checked)
                    VALUES (?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%SZ','now'))""",
                    (path, Path(path).name, digest, size, status))
            else:
                if isinstance(read_error, (FileNotFoundError, NotADirectoryError)):
                    status = "Missing"
                elif read_error:
                    status = "Unreadable"
                else:
                    status = "Verified" if digest == known["sha256"] else "Changed"
                self.db.execute("""UPDATE evidence SET status=?,
                    checked=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE path=?""", (status, path))
        return status

    def records(self):
        return self.db.execute("SELECT * FROM evidence ORDER BY name COLLATE NOCASE, path")

    def audit(self, paths=None):
        selected = None if paths is None else set(paths)
        known = [row["path"] for row in self.records() if selected is None or row["path"] in selected]
        return dict(Counter(INTEGRITY[self.inspect(path)] for path in known))

    def export(self, target, report_format="csv"):
        if report_format not in ("csv", "json"):
            raise ValueError("Choose CSV or JSON.")
        records = []
        for row in self.records():
            records.append({**dict(row), "integrity": INTEGRITY.get(row["status"], "UNKNOWN")})
        encoding = "utf-8-sig" if report_format == "csv" else "utf-8"
        stream = open(target, "x", encoding=encoding, newline="")
        try:
            with stream:
                if report_format == "csv":
                    writer = csv.writer(stream)
                    writer.writerow(REPORT_COLUMNS)
                    writer.writerows([spreadsheet_cell(row[key]) for key in REPORT_COLUMNS] for row in records)
                else:
                    json.dump({
                        "algorithm": "SHA-256",
                        "exported_at": datetime.now(timezone.utc).isoformat(),
                        "records": records,
                    }, stream, indent=2, ensure_ascii=False)
                    stream.write("\n")
        except OSError:
            Path(target).unlink(missing_ok=True)
            raise
