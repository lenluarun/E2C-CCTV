## Windows and browser verification

The reference checkout at 987ec12 contains seven tracked changes. Its two uncommitted JSX syntax fixes are included here. The other local changes affect analytics, tracker and geofence compatibility. They were left in the reference checkout.

The original browser uses a server camera registry and WebSocket frames. Its snapshot is a browser download. Its CSV contains detection boxes. The Windows dashboard opens sources through OpenCV, snapshots to a local catalog, checks SHA-256 and exports evidence metadata. Its Ollama and cloud requests summarize aggregate metrics. Browser analytics profiles select detection settings. The two model controls perform different operations. Installing the reference Python dependencies does not by itself start an analytics server.

### Commands and observations

- Ran `npm.cmd ci --prefix frontend --no-audit --no-fund` and `npm.cmd --prefix frontend run build` against unmodified main. See windows-parity-baseline.txt for actual Vite output.
- After the fixes the browser production build passed. Served with `npm.cmd --prefix frontend run preview -- --host 127.0.0.1 --port 4176 --strictPort`. Edge rendered the network host form. An unavailable localhost endpoint displayed Server Unavailable. With a **mocked health endpoint**, the dashboard rendered and retained the forensic mode across reload.
- Ran `python -m unittest discover -s desktop -p "test_*.py"`. Five tests passed. The update unit test uses mocked bytes.
- Generated a repeatable moving recording with `ffmpeg -f lavfi -i testsrc2=size=320x180:rate=12 -t 4 -c:v mjpeg recording.avi`. Against DashboardAPI, selected the recording, observed 20 different previews, paused, resumed, captured a 320 by 180 PNG, verified the row, parsed its CSV, and matched the digest to the saved PNG. The native save dialog was substituted for this export test. A fresh API instance read the non-default setting.
- DirectShow camera index 0 (HP Wide Vision HD Camera) returned a physical 1920 by 1080 frame. No physical RTSP or HTTP camera endpoint was supplied.
- Host hardware was a Ryzen 7 8845HS with Radeon 780M and GeForce RTX 4060 Laptop GPU. The localhost Ollama version request timed out. OPENAI_API_KEY was absent. No successful model completion or model digest was measured.
- WebView2 runtime 158.0.4370.61 was present. Built the Windows React bundle, PyInstaller directory and Inno Setup installer. Missing-WebView2 installation, real update notification/download/restart, and physical camera end-to-end coverage require further verification.
- Edge displayed the HP camera as a 1920 by 1080 live stream from the real loopback backend launched using the system Python and `python -m uvicorn --app-dir backend main:app --host 127.0.0.1 --port 8000`. The reference virtual environment failed to import aiohttp. The server reported **MockEngine** for analytics. Camera frames were real.
- Added browser recording playback and snapshot catalog review. Converted the fixture with `ffmpeg -i recording.avi -c:v libx264 -pix_fmt yuv420p recording.mp4`. In Edge, Playwright loaded the MP4, observed time advancing, paused and resumed the video, changed zoom to 1.25, downloaded a 320 by 180 PNG, selected it for verification, downloaded CSV, and compared its SHA-256 to the PNG. Verified status survived reload. Browser verification requires selecting the downloaded file. Windows verification reopens the catalogued path.
- The locally packaged Windows executable returned 0 from `E2C.exe --smoke-test`. The upgrade workflow downloads and hashes the original published 1.3.0 installer, seeds a catalog and preferences on a fresh Windows runner, runs the candidate installer directly, checks the desktop link and compares the before/after file hashes. This workflow uses a manual installer invocation. It does not assert an update notification from the production feed.
- On this Windows host, ran the actual requirements installation against a fresh private Python 3.11 environment. All 18 manifest entries reported installed and pip check succeeded. The rebuilt executable smoke test also exercised pause, resume, zoom and requirement status rendering.
### Local model compatibility

Windows, AMD Ryzen 7 8845HS CPU, GeForce RTX 4060 Laptop and Radeon graphics present. OpenCV DNN 4.12.0 used its default CPU backend. Each test passed one float32 zero tensor of shape (1, 3, 320, 320) to the desktop benchmark. Files came from onnxruntime 1.32.0 test datasets.

| File | SHA-256 | Observed result |
|---|---|---|
| sigmoid.onnx | 5340aba67a7e3475162ad794378af55f1718f55f9a5d74b4af60ecc7f7a624b6 | Forward pass completed in 15 ms |
| mul_1.onnx | 71f431c4e9321ec6fbeb158d02ed240459a7dcc98673fa79a4f439ce42efaf10 | Incompatible input shapes, elementwise broadcast failed |
| logreg_iris.onnx | 8224784c98d73412d9fd99abcd57a38568bd590980d0fbe5916464531c52e8fc | OpenCV rejected the output type during import |
