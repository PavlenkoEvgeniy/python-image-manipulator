; Inno Setup script for the legacy Windows 7/8 installer (32-bit payload).
; Build with:
;   ISCC.exe /DMyAppVersion=1.13.0 /DRepoRoot=<repo> \
;       /DSourceDir=<repo>\dist\ImageManipulator \
;       /DOutputDir=<repo>\dist\installers packaging\windows\image-manipulator-legacy.iss
;
; The payload is built with Python 3.8.10 (x86) so it runs on both 32-bit and
; 64-bit Windows 7 SP1, Windows 8, and Windows 8.1. Windows 10/11 use the
; modern installer in image-manipulator.iss instead.

#define MyAppName "Image Manipulator"
#define MyAppPublisher "Pavlenko Evgeniy"
#define MyAppURL "https://github.com/PavlenkoEvgeniy/python-image-manipulator"

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#ifndef RepoRoot
  #define RepoRoot "."
#endif
#ifndef SourceDir
  #define SourceDir "dist\ImageManipulator"
#endif
#ifndef OutputDir
  #define OutputDir "dist\installers"
#endif

[Setup]
AppId={{B7A2C0E4-5D3F-4E86-9C1A-2F7D8B4E6A31}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\Image Manipulator
DefaultGroupName=Image Manipulator
DisableProgramGroupPage=yes
PrivilegesRequired=admin
OutputDir={#OutputDir}
OutputBaseFilename=ImageManipulator-{#MyAppVersion}-windows7-setup
SetupIconFile={#RepoRoot}\assets\icon.ico
UninstallDisplayIcon={app}\ImageManipulator.exe
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x86compatible x64compatible
MinVersion=6.1sp1
VersionInfoVersion={#MyAppVersion}.0
; See image-manipulator.iss: Windows 11 path redirection and [Run] postinstall
; compatibility.
#if Ver >= EncodeVer(6, 7, 0)
RedirectionGuard=no
#endif

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#RepoRoot}\LICENSE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Image Manipulator"; Filename: "{app}\ImageManipulator.exe"
Name: "{autodesktop}\Image Manipulator"; Filename: "{app}\ImageManipulator.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ImageManipulator.exe"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
