; Inno Setup script for Payroll Magic
; Builds PayrollMagic-Setup.exe: a per-user installer (no admin needed) that
; installs the app to the LOCAL drive and adds Start Menu + Desktop shortcuts.
; Installing to a local path is what avoids the "Windows cannot access ...
; network path" block when running from a redirected Downloads folder.

#define MyAppName "Payroll Magic"
#define MyAppVersion "1.0"
#define MyAppExe "Payroll Magic.exe"

[Setup]
AppId={{B7B2F1A4-5C3E-4D6A-9E2B-0A1C2D3E4F50}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=msabel
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=installer_out
OutputBaseFilename=PayrollMagic-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExe}

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "dist\{#MyAppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "Launch {#MyAppName} now"; Flags: nowait postinstall skipifsilent
