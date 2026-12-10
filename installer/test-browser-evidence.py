"""Exercise the built browser Evidence Desk with local files and real downloads."""
import argparse
import csv
import hashlib
import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


def check(browser, url, folder):
    page = browser.new_page(accept_downloads=True)
    page.goto(url)
    open_desk = page.get_by_role("button", name="Recordings and Evidence Desk")
    open_desk.click()

    original = folder / '=café,"one".mp4' if sys.platform != "win32" else folder / "=café,one.mp4"
    other = folder / "another.mp4"
    original.write_bytes(b"frames" * 400_000)
    other.write_bytes(b"unselected")
    baseline = hashlib.sha256(original.read_bytes()).hexdigest()
    baseline_size = original.stat().st_size
    page.get_by_label("Add evidence files").set_input_files([original, other])
    status = page.get_by_role("status")
    expect(status).to_have_text("Evidence catalog updated.")
    verify = page.get_by_label("Verify evidence files")
    verify.set_input_files([original, other])
    expect(status).to_contain_text("2 verified")
    page.reload()
    open_desk.click()
    original.write_bytes(b"different" * 80)
    unknown = folder / "unregistered.mp4"
    unknown.write_bytes(b"unknown")
    verify.set_input_files([original, unknown])
    expect(status).to_have_text("Audit complete. 0 verified · 1 modified · 0 unreadable · 1 not selected · 1 uncatalogued.")

    for fmt in ("csv", "json"):
        with page.expect_download() as download:
            page.get_by_role("button", name="Export " + fmt.upper()).click()
        target = folder / download.value.suggested_filename
        download.value.save_as(target)
        if fmt == "csv":
            with target.open(encoding="utf-8-sig", newline="") as stream:
                records = list(csv.DictReader(stream))
            expected_name = "'" + original.name
        else:
            report = json.loads(target.read_text(encoding="utf-8"))
            assert report["algorithm"] == "SHA-256"
            records = report["records"]
            expected_name = original.name
        assert len(records) == 2
        changed = next(r for r in records if r["name"] == expected_name)
        omitted = next(r for r in records if r["name"] == other.name)
        assert changed["sha256"] == baseline and int(changed["bytes"]) == baseline_size
        assert changed["batch_result"] == changed["integrity"] == "MODIFIED"
        assert omitted["batch_result"] == "NOT_SELECTED" and omitted["integrity"] == "VERIFIED"
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser-path")
    args = parser.parse_args()
    build = Path(__file__).resolve().parents[1] / "frontend" / "dist"
    if not (build / "index.html").is_file():
        parser.error("Build the frontend before running this check.")
    handler = partial(SimpleHTTPRequestHandler, directory=str(build))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with TemporaryDirectory() as temp, sync_playwright() as playwright:
                options = {"executable_path": args.browser_path} if args.browser_path else {}
                if not options and sys.platform == "win32":
                    options["channel"] = "msedge"
                browser = playwright.chromium.launch(**options)
                try:
                    check(browser, f"http://127.0.0.1:{server.server_port}", Path(temp))
                finally:
                    browser.close()
        finally:
            server.shutdown()
            thread.join()
    print("Browser evidence audit and CSV/JSON downloads passed.")
