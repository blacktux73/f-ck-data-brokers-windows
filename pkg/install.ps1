# Per-user installer for Fuck Data Brokers. No admin needed.
param([string]$Dir = (Join-Path $env:LOCALAPPDATA 'Programs\FuckDataBrokers'), [switch]$NoDesktop, [switch]$Quiet)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
if ($env:FDB_SETUP_QUIET) { $Quiet = $true }
if ($env:FDB_SETUP_DIR) { $Dir = $env:FDB_SETUP_DIR }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$name = 'Fuck Data Brokers'
$exe = Join-Path $Dir 'fuck-data-brokers.exe'
$gui = Join-Path $Dir 'fuck-data-brokers-gui.exe'
New-Item -ItemType Directory -Force $Dir | Out-Null
Copy-Item (Join-Path $here 'fuck-data-brokers.exe') $exe -Force
Copy-Item (Join-Path $here 'fuck-data-brokers-gui.exe') $gui -Force
Copy-Item (Join-Path $here 'uninstall.ps1') (Join-Path $Dir 'uninstall.ps1') -Force
foreach ($f in 'LICENSE-upstream.txt', 'NOTICE.txt') { Copy-Item (Join-Path $here $f) (Join-Path $Dir $f) -Force }

# Shortcuts open a console that stays open (cmd /k) so the menu is usable.
function New-Link($path, $console) {
    $s = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
    if ($console) { $s.TargetPath = "$env:ComSpec"; $s.Arguments = "/k `"$exe`""; $s.IconLocation = "$exe,0" }
    else { $s.TargetPath = $gui; $s.IconLocation = "$gui,0" }
    $s.WorkingDirectory = $env:USERPROFILE
    $s.Save()
}
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) "$name.lnk"
New-Link $menu $false
New-Link (Join-Path ([Environment]::GetFolderPath('Programs')) "$name (console).lnk") $true
if (-not $NoDesktop) {
    $ask = $Quiet -or ([System.Windows.Forms.MessageBox]::Show('Create a Desktop shortcut?', 'Fuck Data Brokers Setup', 'YesNo', 'Question') -eq 'Yes')
    if ($ask) { New-Link (Join-Path ([Environment]::GetFolderPath('Desktop')) "$name.lnk") $false }
}

# Apps & features entry (current user).
$key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FuckDataBrokers'
New-Item -Force $key | Out-Null
$ver = (& $exe --version) -replace '^\S+\s+', ''
$props = @{
    DisplayName = $name; DisplayVersion = $ver; Publisher = 'fuck_data_brokers contributors'
    InstallLocation = $Dir; DisplayIcon = $gui
    UninstallString = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$Dir\uninstall.ps1`""
}
foreach ($k in $props.Keys) { Set-ItemProperty $key $k $props[$k] }
Set-ItemProperty $key NoModify 1 -Type DWord
Set-ItemProperty $key NoRepair 1 -Type DWord
Write-Host "Installed to $Dir"
if (-not $Quiet) { [void][System.Windows.Forms.MessageBox]::Show("Installed to $Dir`nOpen it from the Start Menu.`n`nBased on f-ck_data_brokers by gary23w (MIT license). Unofficial wrapper.", 'Fuck Data Brokers Setup') }
