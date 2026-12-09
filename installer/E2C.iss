[Setup]
AppId={{6E01B796-99D0-42BE-8CF1-DAB6202007FD}
AppName=E2C CCTV
AppVersion=1.3.0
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
Source: "..\dist\E2C\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
Type: files; Name: "{userprograms}\E2C Evidence Desk.lnk"

[Icons]
Name: "{userprograms}\E2C CCTV"; Filename: "{app}\E2C.exe"
