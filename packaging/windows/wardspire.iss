; WardSpire: the Windows installer, made by Inno Setup from PyInstaller's dist\WardSpire\.
;
; The release workflow runs it as: iscc /DAppVersion=1.0.0 packaging\windows\wardspire.iss
; It installs into Program Files (or the user's own folder, if they choose), adds WardSpire to
; the Start menu, and has an uninstaller. Saves live in the user's app data folder, so they
; stay when the app is updated or removed. Setup speaks English or Hebrew, chosen by the Windows
; display language (Hebrew.isl comes with Inno Setup 6).

#ifndef AppVersion
  #define AppVersion "1.1.1"
#endif

[Setup]
; The same id in every version, so a new installer updates the installed app in place.
AppId={{7B5FE6A1-2A42-422B-A3D6-A3D7F04BFCD8}
AppName=WardSpire
AppVersion={#AppVersion}
AppVerName=WardSpire {#AppVersion}
AppPublisher=NM Dev
AppPublisherURL=https://nitzanm23.github.io/wardspire/
AppSupportURL=https://github.com/nitzanm23/wardspire/issues
DefaultDirName={autopf}\WardSpire
DefaultGroupName=WardSpire
DisableProgramGroupPage=yes
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\..\installers
OutputBaseFilename=WardSpire-Windows-Setup
SetupIconFile=..\icons\wardspire.ico
UninstallDisplayIcon={app}\WardSpire.exe
LicenseFile=..\..\LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "hebrew"; MessagesFile: "compiler:Languages\Hebrew.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\dist\WardSpire\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\WardSpire"; Filename: "{app}\WardSpire.exe"
Name: "{autodesktop}\WardSpire"; Filename: "{app}\WardSpire.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\WardSpire.exe"; Description: "{cm:LaunchProgram,WardSpire}"; Flags: nowait postinstall skipifsilent
