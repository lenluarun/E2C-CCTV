#ifdef BundleRequirements
#define Edition "With-Requirements"
#else
#define Edition "Light"
#endif

[Setup]
SourceDir=..\..
AppPublisher=Lenlu Groups
SetupIconFile=public\assets\brand\app.ico
AppId=SentinelCCTVPrototype
AppName=E2C Sentinel CCTV
AppVersion=1.4.0
DefaultDirName={localappdata}\Programs\Sentinel CCTV Prototype
DefaultGroupName=Sentinel CCTV Prototype
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=installer-output
OutputBaseFilename=E2C-Sentinel-x64-{#Edition}
Compression=zip
WizardStyle=modern
UninstallDisplayIcon={app}\Sentinel.exe

[Files]
Source: "models\*.pt"; DestDir: "{app}\models"
Source: "check_requirements.py"; DestDir: "{app}"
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
Source: "public\assets\brand\*"; DestDir: "{app}\public\assets\brand"
Source: "Install-Requirements.ps1"; DestDir: "{app}"
#ifdef BundleRequirements
Source: "installer-wheels\*.whl"; DestDir: "{app}\installer-wheels"; Flags: nocompression
Source: "prereqs\*.exe"; DestDir: "{app}\prereqs"; Flags: nocompression
#endif

[Icons]
Name: "{group}\Sentinel CCTV"; Filename: "{app}\Sentinel.exe"; WorkingDir: "{app}"; AppUserModelID: "LenluGroups.Sentinel.CCTV"
Name: "{group}\Set up Python dependencies"; Filename: "{cmd}"; Parameters: "/c """"{app}\Setup-Windows.cmd"""""; WorkingDir: "{app}"

[Run]
Filename: "{app}\Sentinel.exe"; WorkingDir: "{app}"; Description: "Open E2C Sentinel CCTV"; Flags: postinstall nowait skipifsilent
