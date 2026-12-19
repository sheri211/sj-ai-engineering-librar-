#define AppName "SJ Trader"
#define AppVersion "0.2.0"
#define AppPublisher "SJ"
#define AppExeName "SJTrader.exe"

[Setup]
AppId={{6E4E76D2-57AF-4D76-9F4B-1C80F9D0A8E2}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\SJ Trader
DefaultGroupName=SJ Trader
OutputDir=Output
OutputBaseFilename=SJTrader-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
CloseApplications=force
RestartApplications=no
Uninstallable=yes
UninstallDisplayIcon={app}\{#AppExeName}

[Files]
Source: "..\..\reference-implementation\dist\SJTrader\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\SJ Trader"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\SJ Trader"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch SJ Trader"; Flags: postinstall nowait skipifsilent
