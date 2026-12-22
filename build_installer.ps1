# Rebuilds pkg\FuckDataBrokers-Setup.exe with IExpress.
# IExpress cannot read a .sed whose path contains spaces (such as "C:\My Folder\..."), so this builds in a
# space-free temp folder and copies the result back. Run:  powershell -File build_installer.ps1
$ErrorActionPreference = 'Stop'
$pkg = Join-Path $PSScriptRoot 'pkg'
$tmp = Join-Path $env:TEMP 'fdbbuild'
if ($tmp -match '\s') { throw "Your TEMP folder path has a space ($tmp); set TMP to a folder without one." }

Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory $tmp | Out-Null
$files = 'fuck-data-brokers.exe', 'fuck-data-brokers-gui.exe', 'install.cmd', 'install.ps1', 'uninstall.ps1', 'LICENSE-upstream.txt', 'NOTICE.txt', 'setup.sed'
foreach ($f in $files) { Copy-Item (Join-Path $pkg $f) $tmp }

# Point the directive file at the temp folder.
(Get-Content "$tmp\setup.sed") `
    -replace '^TargetName=.*', "TargetName=$tmp\FuckDataBrokers-Setup.exe" `
    -replace '^SourceFiles0=.*', "SourceFiles0=$tmp\" | Set-Content "$tmp\setup.sed" -Encoding ASCII

iexpress.exe /N "$tmp\setup.sed"
for ($i = 0; $i -lt 60 -and -not (Test-Path "$tmp\FuckDataBrokers-Setup.exe"); $i++) { Start-Sleep 1 }
Start-Sleep 3
if (-not (Test-Path "$tmp\FuckDataBrokers-Setup.exe")) { throw 'IExpress did not produce the installer.' }
Copy-Item "$tmp\FuckDataBrokers-Setup.exe" $pkg -Force
Get-Item (Join-Path $pkg 'FuckDataBrokers-Setup.exe') | Select-Object Name, Length, LastWriteTime
