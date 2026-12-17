; The Windows installer around dist\Wink, made by `pnpm installer`. It installs only for
; the person running it, so it never asks for an administrator.
; The text is in the voice of docs/brand/voice.md and the colors are in docs/brand/tokens.json.

#ifndef Version
  #error Run pnpm installer, which knows the version
#endif

[Setup]
AppId={{6B0F0C0E-3B7D-4C4E-9B1B-57494E4B0001}
AppName=Wink
AppVersion={#Version}
AppPublisher=Daniel Guilger
AppPublisherURL=https://github.com/DanGuilger/wink
AppSupportURL=https://github.com/DanGuilger/wink/issues
VersionInfoVersion={#Version}
DefaultDirName={autopf}\Wink
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
DisableWelcomePage=no
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
CloseApplications=force
RestartApplications=no
SourceDir=..\..
OutputDir=dist
OutputBaseFilename=Wink-Setup-{#Version}
Compression=lzma2/max
SolidCompression=yes
SetupIconFile=backend\src\wink\wink.ico
UninstallDisplayIcon={app}\Wink.exe
UninstallDisplayName=Wink
WizardStyle=modern dark hidebevels
WizardBackColor=#211a30
WizardImageFile=backend\installer\welcome.png
WizardSmallImageFile=backend\installer\symbol.png

[Files]
Source: "dist\Wink\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[InstallDelete]
; What an older version had and this one does not.
Type: filesandordirs; Name: "{app}\_internal"

[Tasks]
Name: desktop; Description: "Put Wink on the desktop too"

[Icons]
Name: "{autoprograms}\Wink"; Filename: "{app}\Wink.exe"; AppUserModelID: "Wink"
Name: "{autodesktop}\Wink"; Filename: "{app}\Wink.exe"; AppUserModelID: "Wink"; Tasks: desktop

[Run]
Filename: "{app}\Wink.exe"; Description: "Open Wink"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; It may be next to the clock, without a window.
Filename: "{app}\Wink.exe"; Parameters: "--leave"; RunOnceId: "Leave"; Flags: runhidden

[Registry]
; Written by Wink itself when the person asks for it. It has to go with the program.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "Wink"; ValueType: none; Flags: uninsdeletevalue dontcreatekey

[Messages]
SetupWindowTitle=Wink
WelcomeLabel1=Hello. I am Wink.
WelcomeLabel2=I read the news of the world and tell you what happened today, in plain words.%n%nEverything stays on this computer: what I read, what I write and what you tell me.%n%nI take about 60 MB, and I do not need an administrator.
WizardSelectTasks=Where to find me
SelectTasksDesc=I will be in the Start menu.
SelectTasksLabel2=The desktop is up to you.
WizardInstalling=Moving in
InstallingLabel=This takes a few seconds.
FinishedHeadingLabel=I am home.
FinishedLabel=You will find me in the Start menu. The first time I go out for the news takes about half a minute.
FinishedLabelNoIcons=The first time I go out for the news takes about half a minute.
ClickNext=
ClickFinish=
ButtonInstall=&Install
ButtonFinish=&Done

[Code]
const
  // What draws the window: part of Windows 11 and of nearly every Windows 10.
  EngineKey = 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  EngineSetup = 'https://go.microsoft.com/fwlink/p/?LinkId=2124703';

// An older Wink may be next to the clock, and its files cannot change while it is there.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\Wink.exe')) then
    Exec(ExpandConstant('{app}\Wink.exe'), '--leave', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function HasVersion(Root: Integer; Key: String): Boolean;
var
  Found: String;
begin
  Result := RegQueryStringValue(Root, Key, 'pv', Found) and (Found <> '') and (Found <> '0.0.0.0');
end;

function HasEngine: Boolean;
begin
  Result := HasVersion(HKLM, 'SOFTWARE\WOW6432Node\' + EngineKey)
    or HasVersion(HKCU, 'Software\' + EngineKey);
end;

// Without it Wink still opens, in the browser, so a failure here never stops the installation.
procedure BringEngine;
var
  Code: Integer;
begin
  WizardForm.StatusLabel.Caption := 'Getting the part of Windows that draws my window.';
  try
    DownloadTemporaryFile(EngineSetup, 'engine.exe', '', nil);
    Exec(ExpandConstant('{tmp}\engine.exe'), '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, Code);
  except
    Log('The engine could not be installed: ' + GetExceptionMessage);
  end;
end;

procedure CurStepChanged(Step: TSetupStep);
begin
  if (Step = ssPostInstall) and not HasEngine then
    BringEngine;
end;

// What the person said is theirs: it only goes when they say so.
procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Memory: String;
begin
  Memory := ExpandConstant('{localappdata}\Wink');
  if (Step = usPostUninstall) and DirExists(Memory) and not UninstallSilent then
    if MsgBox('Should I also forget the news I kept and what you told me interests you?',
      mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Memory, True, True, True);
end;
