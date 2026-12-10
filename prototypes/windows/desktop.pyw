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


def serve(window, closed):
    import asyncio
    import uvicorn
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
            setup_process = subprocess.Popen([str(ROOT / "Sentinel.exe"), "--requirements"], cwd=ROOT)
        return {"opened": True}

    host_server = None
    host_task = None
    host_url = ""
    share_token = None

    async def shared_app(scope, receive, send):
        path = scope["path"]
        if path.startswith("/desktop-") or path.startswith("/launch/"):
            await PlainTextResponse("Desktop only", 403)(scope, receive, send)
            return
        if share_token and path == "/join/" + share_token:
            response = RedirectResponse("/desktop/")
            response.set_cookie("sentinel_share", share_token, httponly=True, samesite="strict")
            await response(scope, receive, send)
            return
        cookies = SimpleCookie()
        cookies.load(dict(scope["headers"]).get(b"cookie", b"").decode("latin1"))
        value = cookies.get("sentinel_share")
        if share_token and value and secrets.compare_digest(value.value, share_token):
            await app(scope, receive, send)
        elif scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
        else:
            await PlainTextResponse("Use the link from desktop settings", 403)(scope, receive, send)

    @app.post("/desktop-host/{action}")
    async def network_host(action: str, origin: str = Header(default="")):
        nonlocal host_server, host_task, host_url, share_token
        if origin != f"http://127.0.0.1:{port}":
            raise HTTPException(403)
        if action == "start" and host_server is None:
            ip = socket.gethostbyname(socket.gethostname())
            sock = socket.socket()
            try:
                sock.bind((ip, 0))
                sock.listen()
            except OSError as exc:
                sock.close()
                raise HTTPException(503, str(exc)) from exc
            share_token = secrets.token_urlsafe(32)
            host_url = f"http://{ip}:{sock.getsockname()[1]}/join/{share_token}"
            host_server = uvicorn.Server(uvicorn.Config(shared_app, lifespan="off", log_config=None, access_log=False))
            host_task = asyncio.create_task(host_server.serve(sockets=[sock]))
        elif action == "stop" and host_server:
            share_token = None
            host_server.should_exit = True
            await host_task
            host_server = None
            host_url = ""
        return {"url": host_url}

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
            if not closed.is_set():
                window.load_url(f"http://127.0.0.1:{port}/launch/{token}")
                closed.wait()
        finally:
            server.should_exit = True
            worker.join(10)


def run():
    import base64
    import webview
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LenluGroups.Sentinel.CCTV")
    logo = base64.b64encode((ROOT / "public/assets/brand/loading.png").read_bytes()).decode()
    html = """<style>body{margin:0;background:white;height:100vh;display:grid;place-items:center}
    img{width:160px;animation:pulse 1.4s ease-in-out infinite alternate}
    @keyframes pulse{to{opacity:.4;transform:scale(.94)}}</style>
    <img alt="Loading dashboard" src="data:image/png;base64,""" + logo + '">'
    closed = threading.Event()
    webview.settings["ALLOW_DOWNLOADS"] = True
    window = webview.create_window("Sentinel CCTV", html=html, width=1440, height=920)
    window.events.closed += closed.set

    def start():
        try:
            serve(window, closed)
        except Exception as exc:
            traceback.print_exc()
            import html
            window.load_html("<p>Dashboard startup failed. " + html.escape(str(exc)) + "</p>")
    webview.start(start, gui="edgechromium", icon=str(ROOT / "public/assets/brand/app.ico"))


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
