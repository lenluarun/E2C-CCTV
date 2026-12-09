# Sentinel CCTV for Windows

On the configured workstation, open Sentinel.exe. The executable starts the local camera API and opens the React dashboard in a WebView2 window. Keep the executable alongside desktop.pyw, windows-ui, backend and models.

On another Windows x64 PC, extract the entire ZIP, install Python 3.11 x64 with the Python launcher and the Microsoft Edge WebView2 Runtime, then run Setup-Windows.cmd. Setup downloads the Python packages and launches Sentinel. Subsequent launches use Sentinel.exe. Model inference runs locally. First-time setup and model downloads require internet access.

Choose Local models and click Start locally for the detector you want. The Windows package includes YOLOv8 Nano, Small and Medium. NVIDIA LocateAnything-3B is available through Download from Hugging Face. Its two weight shards use about 7.7 GB of disk space. The model page recognizes an existing installation in models/LocateAnything-3B. Stop a running detector before loading a different large model on a memory-constrained GPU.

Live Stream uses the selected camera. Still Image accepts an image and detection query. YOLO recognizes its training classes, such as person and bus. LocateAnything supports free-text grounding. Incident search filters received alerts. Detection profile import accepts a JSON array of descriptions or an object containing a query string. The GIS panel starts at the original prototype's reference location and uses online map tiles.

Startup diagnostics are written to logs/desktop.log. Closing the application releases its camera and local server. To rebuild the packaged React UI from the source checkout, run npm.cmd --prefix frontend run build:desktop.
