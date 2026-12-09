# E2C Sentinel CCTV for Windows

E2C Sentinel CCTV is a Lenlu Groups digital product. Both installers omit detector weights. Open **Local models** to download a detector, then choose **Start locally**.

| Installer | Contents |
| --- | --- |
| E2C-Sentinel-x64-Light.exe | Dashboard, launcher, backend and setup script. First-time requirements setup downloads missing dependencies. |
| E2C-Sentinel-x64-With-Requirements.exe | Also bundles the Python 3.11 x64 installer, WebView2 x64 installer and Python wheels for a local CPU installation. |

Choose the requirements step at the end of setup or launch Sentinel and accept the first-run prompt. The dashboard also has an **Install requirements** button. Setup displays progress in a Windows console. Model downloads and online map tiles require networking. Closing the app releases the camera and server. Startup diagnostics are in logs/desktop.log.

The local inference stack targets Windows x64. Windows 11 ARM64 offers x64 emulation. This build has been tested on x64 only. The decord dependency supplies only x64 Windows wheels. Windows x86 and ARM32 are unsupported.

To build, run the steps in .github/workflows/prototype-installer.yml. Compile Sentinel.iss for the light installer or pass /DBundleRequirements after preparing prereqs and installer-wheels for the bundled installer.
