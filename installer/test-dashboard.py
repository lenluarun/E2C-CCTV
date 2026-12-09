"""Drive the installed WebView2 dashboard on the disposable Windows runner."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import time

import cv2
from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["seed", "inspect", "update"])
    args = parser.parse_args()
    data = Path(os.environ["LOCALAPPDATA"]) / "Lenlu Groups/E2C Evidence Desk"
    exe = Path(os.environ["LOCALAPPDATA"]) / "Programs/E2C Evidence Desk/E2C.exe"
    env = dict(os.environ, WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS="--remote-debugging-port=19232")
    env.pop("GH_TOKEN", None)
    process = subprocess.Popen([str(exe)], env=env)
    try:
        with sync_playwright() as playwright:
            for attempt in range(60):
                try:
                    browser = playwright.chromium.connect_over_cdp("http://127.0.0.1:19232", timeout=1500)
                    break
                except Exception:
                    if process.poll() is not None or attempt == 59:
                        raise
                    time.sleep(.5)
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.wait_for_event("page")
            button = page.get_by_role
            expect(page.get_by_text("Dashboard ready.", exact=True)).to_be_visible(timeout=30000)
            if args.phase == "update":
                button("button", name="Model settings", exact=True).click()
                button("button", name="Check now", exact=True).click()
                install = button("button", name="Install update", exact=True)
                expect(install).to_be_visible(timeout=60000)
                install.click()
                assert process.wait(timeout=180) == 0
                return
            if args.phase == "seed":
                # Supply the recording path through the app's normal bridge. Exercise playback via its UI.
                from windows_app import smoke_fixture
                from dashboard_api import DashboardAPI
                smoke_fixture(DashboardAPI(data), data)
                page.reload()
                camera = button("button", name="Fixture recording", exact=True)
                camera.click(timeout=30000)
                frame = page.locator("#camera-frame")
                expect(frame).to_be_visible(timeout=30000)
                button("button", name="Snap Frame", exact=True).click()
                expect(page.get_by_text("Snapshot added to Evidence Desk.")).to_be_visible()
            button("button", name="Evidence Desk", exact=True).click()
            checkbox = page.locator("td input[type=checkbox]").first
            expect(checkbox).to_be_visible()
            if args.phase == "seed":
                checkbox.check()
                button("button", name="Verify selected", exact=True).click()
            expect(page.get_by_role("cell", name="Verified", exact=True)).to_be_visible()
            button("button", name="Model settings", exact=True).click()
            size = page.get_by_label("Test input size")
            if args.phase == "seed":
                size.select_option("320")
                page.get_by_label("Check at startup and daily").uncheck()
                button("button", name="Save settings", exact=True).click()
                expect(page.get_by_text("Settings saved.", exact=True)).to_be_visible()
            else:
                expect(size).to_have_value("320")
                expect(page.get_by_label("Check at startup and daily")).not_to_be_checked()
                expect(page.get_by_text("Install requirements", exact=True)).to_be_visible()
            # Inspect persisted data independently of the UI.
            from catalog import Catalog
            catalog = Catalog(data / "catalog.sqlite3")
            target = Path(os.environ["RUNNER_TEMP"]) / (args.phase + ".csv")
            catalog.export(target)
            catalog.db.close()
            with target.open(encoding="utf-8-sig") as stream:
                row = next(csv.DictReader(stream))
            path = Path(row["path"])
            assert cv2.imread(str(path)).shape[:2] == (60, 80)
            assert row["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
            print(args.phase, row, "size=320, updates=False", flush=True)
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=30)


if __name__ == "__main__":
    main()
