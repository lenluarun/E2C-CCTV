"""Windows entry point. Host only the locally built React bundle in WebView2."""
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

import cv2
import numpy as np
import webview

from dashboard_api import DashboardAPI


def dashboard_html():
    bundle = Path(__file__).resolve().parent / "ui"
    if not bundle.is_dir() and not getattr(sys, "frozen", False):
        bundle = Path(__file__).resolve().parents[1] / "frontend" / "dist-windows"
    css = (bundle / "dashboard.css").read_text(encoding="utf8")
    js = (bundle / "dashboard.js").read_text(encoding="utf8").replace("</script", "<\\/script")
    return f"""<!doctype html><html><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; img-src data:; form-action 'none'; base-uri 'none'">
    <title>E2C CCTV</title><style>{css}</style></head>
    <body><div id="root"></div><script>{js}</script></body></html>"""


def smoke_fixture(api, directory):
    path = directory / "fixture.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (80, 60))
    if not writer.isOpened():
        raise RuntimeError("Video fixture unavailable.")
    for shade in range(25):
        writer.write(np.full((60, 80, 3), shade*8, dtype=np.uint8))
    writer.release()
    api.save_camera(dict(sourceType="file", source=str(path), camera_id="fixture",
                         name="Fixture recording", fps_target=25), "")


def installed_smoke(window, result):
    def wait_for(expression):
        limit = time.monotonic() + 25
        while time.monotonic() < limit:
            if window.evaluate_js(expression):
                return
            time.sleep(.15)
        raise RuntimeError("React UI timeout: " + expression + "\n" + str(window.evaluate_js("document.body.innerText")))
    def click(label):
        import json
        selector = f"Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim()==={json.dumps(label)} && !b.disabled)"
        wait_for(f"Boolean({selector})")
        window.evaluate_js(f"{selector}.click()")
    try:
        click("Fixture recording")
        wait_for("document.querySelector('#camera-frame')?.naturalWidth > 0")
        click("Pause")
        wait_for("document.body.innerText.includes('Resume')")
        click("Resume")
        click("+")
        wait_for("document.body.innerText.includes('1.20x')")
        click("Snap Frame")
        wait_for("document.body.innerText.includes('Snapshot added')")
        click("Evidence Desk")
        wait_for("document.querySelector('td input[type=checkbox]') !== null")
        window.evaluate_js("document.querySelector('td input').click()")
        click("Verify selected")
        wait_for("document.body.innerText.includes('Verified')")
        click("Audit all files")
        wait_for("document.body.innerText.includes('Audit complete. 1 verified')")
        click("Model settings")
        wait_for("document.body.innerText.includes('Install requirements') && document.body.innerText.includes('fastapi>=0.100.0')")
        click("Save settings")
        wait_for("document.body.innerText.includes('Settings saved.')")
        result.append(0)
    except Exception:
        Path(tempfile.gettempdir(), "e2c-dashboard-smoke.log").write_text(traceback.format_exc(), encoding="utf8")
    finally:
        window.destroy()


def main():
    smoke = "--smoke-test" in sys.argv
    scratch = tempfile.TemporaryDirectory() if smoke else None
    directory = Path(scratch.name) if smoke else Path(os.environ["LOCALAPPDATA"]) / "Lenlu Groups" / "E2C Evidence Desk"
    directory.mkdir(parents=True, exist_ok=True)
    api = DashboardAPI(directory)
    if smoke:
        smoke_fixture(api, directory)
    window = webview.create_window("E2C CCTV", html=dashboard_html(), js_api=api, width=1280, height=820,
                                   min_size=(840, 560), confirm_close=False)
    api._window = window
    window.events.closing += api.stop
    result = []
    webview.start(installed_smoke if smoke else None, args=(window,result) if smoke else None,
                  gui="edgechromium", private_mode=True)
    if scratch:
        scratch.cleanup()
    return int(smoke and not result)


if __name__ == "__main__":
    sys.exit(main())
