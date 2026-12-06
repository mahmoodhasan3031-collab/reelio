; Inno Setup script for Reelio
; Compile with Inno Setup Compiler (ISCC.exe) after running build.ps1.
; Output: Reelio_Setup.exe

[Setup]
AppId={{D4A7B2F1-6C3E-4B8A-9E2D-1F5C8A7B3E90}
AppName=Reelio
AppVersion=1.0.1
AppPublisher=Reelio
DefaultDirName={autopf}\Reelio
DefaultGroupName=Reelio
DisableProgramGroupPage=yes
SetupIconFile=ui\assets\reelio.ico
UninstallDisplayIcon={app}\Reelio.exe
OutputBaseFilename=Reelio_Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; \
    GroupDescription: "Additional icons:"

[Files]
Source: "dist\Reelio\*"; DestDir: "{app}"; \
    Flags: recursesubdirs createallsubdirs
; The browser extension ships next to the app so it can be loaded unpacked
; from chrome://extensions or edge://extensions.
Source: "extension\*"; DestDir: "{app}\extension"; \
    Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Reelio"; Filename: "{app}\Reelio.exe"
Name: "{group}\Browser extension (load unpacked)"; Filename: "{app}\extension"
Name: "{autodesktop}\Reelio"; Filename: "{app}\Reelio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Reelio.exe"; Description: "Launch Reelio"; \
    Flags: nowait postinstall skipifsilent
