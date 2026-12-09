[Setup]
AppId=SentinelCCTVPrototype
AppName=Sentinel CCTV Prototype
AppVersion=1.0
DefaultDirName={localappdata}\Programs\Sentinel CCTV Prototype
DefaultGroupName=Sentinel CCTV Prototype
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=installer-output
OutputBaseFilename=Sentinel-CCTV-Setup-x64
Compression=lzma2
WizardStyle=modern
UninstallDisplayIcon={app}\Sentinel.exe

[Files]
Source: "Sentinel.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "Setup-Windows.cmd"; DestDir: "{app}"
Source: "desktop.pyw"; DestDir: "{app}"
Source: "requirements-windows.txt"; DestDir: "{app}"
Source: "WINDOWS.md"; DestDir: "{app}"
Source: "README.md"; DestDir: "{app}"
Source: "backend\*.py"; DestDir: "{app}\backend"
Source: "backend\requirements.txt"; DestDir: "{app}\backend"
Source: "windows-ui\*"; DestDir: "{app}\windows-ui"; Flags: recursesubdirs
Source: "public\*.html"; DestDir: "{app}\public"
Source: "public\assets\logo.png"; DestDir: "{app}\public\assets"
Source: "docs\*.md"; DestDir: "{app}\docs"
Source: "models\yolov8n.pt"; DestDir: "{app}\models"
Source: "models\yolov8s.pt"; DestDir: "{app}\models"
Source: "models\yolov8m.pt"; DestDir: "{app}\models"

[Icons]
Name: "{group}\Sentinel CCTV"; Filename: "{app}\Sentinel.exe"; WorkingDir: "{app}"
Name: "{group}\Set up Python dependencies"; Filename: "{cmd}"; Parameters: "/c """"{app}\Setup-Windows.cmd"""""; WorkingDir: "{app}"

[Run]
Filename: "{cmd}"; Parameters: "/c """"{app}\Setup-Windows.cmd"""""; WorkingDir: "{app}"; Description: "Install Python dependencies and launch Sentinel (requires Python 3.11 x64 and WebView2)"; Flags: postinstall nowait skipifsilent
