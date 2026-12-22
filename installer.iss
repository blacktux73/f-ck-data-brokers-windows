; Inno Setup script for Fuck Data Brokers.  Compile with:  ISCC installer.iss  (build_all.ps1 does it)
; Pass /DAppVersion=1.2.3 to override the version shown in the wizard and in Apps & features.
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{6F1D8F2B-3C0E-4B6A-9E5D-2A7C41B0F5D3}
AppName=Fuck Data Brokers
AppVersion={#AppVersion}
AppPublisher=fuck_data_brokers contributors (unofficial installer)
AppPublisherURL=https://github.com/gary23w/f-ck_data_brokers
AppSupportURL=https://github.com/gary23w/f-ck_data_brokers/issues
DefaultDirName={localappdata}\Programs\FuckDataBrokers
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=app.ico
UninstallDisplayIcon={app}\fuck-data-brokers-gui.exe
LicenseFile=pkg\LICENSE-upstream.txt
InfoBeforeFile=pkg\NOTICE.txt
OutputDir=pkg
OutputBaseFilename=FuckDataBrokers-Setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\fuck-data-brokers.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\fuck-data-brokers-gui.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "pkg\LICENSE-upstream.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "pkg\LICENSE-wrapper.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "pkg\NOTICE.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Fuck Data Brokers"; Filename: "{app}\fuck-data-brokers-gui.exe"; WorkingDir: "{%USERPROFILE}"
Name: "{autoprograms}\Fuck Data Brokers (console)"; Filename: "{cmd}"; Parameters: "/k ""{app}\fuck-data-brokers.exe"""; IconFilename: "{app}\fuck-data-brokers.exe"; WorkingDir: "{%USERPROFILE}"
Name: "{autodesktop}\Fuck Data Brokers"; Filename: "{app}\fuck-data-brokers-gui.exe"; WorkingDir: "{%USERPROFILE}"; Tasks: desktopicon

[Run]
Filename: "{app}\fuck-data-brokers-gui.exe"; Description: "Start Fuck Data Brokers"; Flags: nowait postinstall skipifsilent

[Code]
// An older install (made by the previous script installer) left its own Apps & features entry. Remove it so there is only one.
procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
    RegDeleteKeyIncludingSubkeys(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\FuckDataBrokers');
end;

// Uninstall keeps your records unless you say otherwise.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Data: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    Data := ExpandConstant('{%USERPROFILE}\.fuck_data_brokers');
    if (not UninstallSilent) and DirExists(Data) then
      if MsgBox('Also delete your data in ' + Data + '?' + #13#10 + 'Letters, requests and settings will be lost.',
                mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(Data, True, True, True);
  end;
end;
