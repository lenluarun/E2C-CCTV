"""Run the React dashboard and its camera API in one Windows application."""
import ctypes
import os
from pathlib import Path
import secrets
import site
import socket
import subprocess
import sys
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
# Reuse Windows ML and WebView packages installed with this Python distribution.
if sys.prefix != sys.base_prefix:
    site.addsitedir(str(Path(sys.base_prefix) / "Lib/site-packages"))
sys.path.insert(0, str(ROOT / "backend"))


def run():
    import uvicorn
    import webview
    from fastapi.staticfiles import StaticFiles
    from main import app

    from fastapi.responses import RedirectResponse
    from starlette.responses import PlainTextResponse
    from http.cookies import SimpleCookie
    token = secrets.token_urlsafe(32)

    @app.get("/launch/" + token, include_in_schema=False)
    async def enter_desktop():
        response = RedirectResponse("/desktop/")
        response.set_cookie("sentinel_session", token, httponly=True, samesite="strict")
        return response

    async def desktop_app(scope, receive, send):
        if scope["type"] in {"http", "websocket"}:
            headers = dict(scope["headers"])
            cookies = SimpleCookie()
            cookies.load(headers.get(b"cookie", b"").decode("latin1"))
            session = cookies.get("sentinel_session")
            if scope["path"] != "/launch/" + token and (not session or session.value != token):
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 1008})
                else:
                    await PlainTextResponse("Open Sentinel.exe to connect", 403)(scope, receive, send)
                return
        await app(scope, receive, send)

    from fastapi import Header, HTTPException
    setup_process = None

    @app.post("/desktop-setup")
    async def setup_requirements(x_sentinel_setup: str = Header(default=""), origin: str = Header(default="")):
        nonlocal setup_process
        if x_sentinel_setup != "1" or origin != f"http://127.0.0.1:{port}":
            raise HTTPException(403)
        if setup_process is None or setup_process.poll() is not None:
            setup_process = subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                                              "-File", str(ROOT / "Install-Requirements.ps1")],
                                             cwd=ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE)
        return {"opened": True}

    app.mount("/desktop", StaticFiles(directory=ROOT / "windows-ui", html=True))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(desktop_app, log_config=None, access_log=False))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            while not server.started:
                if not worker.is_alive():
                    raise RuntimeError("Camera API failed to start")
                time.sleep(.1)
            webview.settings["ALLOW_DOWNLOADS"] = True
            webview.create_window("Sentinel CCTV", f"http://127.0.0.1:{port}/launch/{token}", width=1440, height=920)
            webview.start(gui="edgechromium", icon=str(ROOT / "frontend/src/brand/app.ico"))
        finally:
            server.should_exit = True
            worker.join(10)


if __name__ == "__main__":
    try:
        (ROOT / "logs").mkdir(exist_ok=True)
        with (ROOT / "logs/desktop.log").open("a", encoding="utf8", buffering=1) as log:
            sys.stderr = sys.stdout = log
            try:
                run()
            except Exception:
                traceback.print_exc()
                raise
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(None, str(exc) + "\nSee logs/desktop.log", "Sentinel CCTV", 16)
