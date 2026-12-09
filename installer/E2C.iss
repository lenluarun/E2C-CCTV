[Setup]
AppId={{6E01B796-99D0-42BE-8CF1-DAB6202007FD}
AppName=E2C CCTV
AppVersion=1.3.1
AppPublisher=LENLU Groups
DefaultDirName={localappdata}\Programs\E2C Evidence Desk
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=E2C-CCTV-Windows-x64
SetupIconFile=..\desktop\lenlu.ico
UninstallDisplayIcon={app}\E2C.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\dist\MicrosoftEdgeWebview2Setup.exe"; Flags: dontcopy
Source: "..\dist\E2C\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
Type: files; Name: "{userprograms}\E2C Evidence Desk.lnk"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Icons]
Name: "{userprograms}\E2C CCTV"; Filename: "{app}\E2C.exe"
Name: "{userdesktop}\E2C CCTV"; Filename: "{app}\E2C.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\E2C.exe"; Description: "Launch E2C CCTV"; Flags: nowait postinstall skipifsilent

[Code]
function HasWebView: Boolean;
var
  Version: String;
  Key: String;
begin
  Key := 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  Result := (RegQueryStringValue(HKLM32, Key, 'pv', Version) or RegQueryStringValue(HKCU, Key, 'pv', Version)) and (Version <> '') and (Version <> '0.0.0.0');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  if HasWebView then exit;
  ExtractTemporaryFile('MicrosoftEdgeWebview2Setup.exe');
  if not Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe'), '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, Code) or not HasWebView then
    Result := Format('WebView2 setup failed (code %d). Check the internet connection and retry setup.', [Code]);
end;
