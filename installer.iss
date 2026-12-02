#define AppName "ComfyUI"
#define AppVersion "0.1.0"
#define AppPublisher "ComfyUI"
#define AppExeName "ComfyUI.exe"

[Setup]
AppId={{8C20D32D-7B4C-4A51-AE44-7D6A1B5E3A20}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\ComfyUI
DefaultGroupName=ComfyUI
OutputDir=Output
OutputBaseFilename=ComfyUI-Setup
SetupIconFile=comfyui.ico
UninstallDisplayIcon={app}\{#AppExeName}
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
DisableProgramGroupPage=yes
WizardStyle=modern

[Files]
Source: "dist\ComfyUI.exe"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
Name: "{app}\ComfyUI"; Permissions: users-modify
Name: "{app}\Runtime"; Permissions: users-modify
Name: "{app}\Plugins"; Permissions: users-modify
Name: "{app}\Models"; Permissions: users-modify
Name: "{app}\Data"; Permissions: users-modify
Name: "{app}\Updates"; Permissions: users-modify

[Icons]
Name: "{autoprograms}\ComfyUI"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\ComfyUI"; Filename: "{app}\{#AppExeName}"

[Run]
Filename: "{app}\{#AppExeName}"; Description: "启动 ComfyUI"; Flags: postinstall nowait
