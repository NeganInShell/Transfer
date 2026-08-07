iss_content = r"""[Setup]
AppName=Negan Transfer
AppVersion=1.0
AppPublisher=NeganInShell
DefaultDirName={autopf}\Negan Transfer
DefaultGroupName=Negan Transfer
OutputDir=Output
OutputBaseFilename=NeganTransfer_Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\run\run.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\run\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Negan Transfer"; Filename: "{app}\run.exe"
Name: "{autodesktop}\Negan Transfer"; Filename: "{app}\run.exe"; Tasks: desktopicon

[Run]
Filename: "netsh.exe"; Parameters: "advfirewall firewall add rule name=""Negan Transfer"" dir=in action=allow program=""{app}\run.exe"" enable=yes"; Flags: runhidden
Filename: "{app}\run.exe"; Description: "{cm:LaunchProgram,Negan Transfer}"; Flags: nowait postinstall skipifsilent
"""

with open("setup.iss", "w", encoding="utf-8") as f:
    f.write(iss_content)

print("setup.iss created successfully!")
