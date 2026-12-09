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
