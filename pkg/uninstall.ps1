param([switch]$Quiet, [switch]$DeleteData)
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
$name = 'Fuck Data Brokers'
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
foreach ($p in @([Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('Desktop'))) {
    Remove-Item (Join-Path $p "$name.lnk"), (Join-Path $p "$name (console).lnk") -Force -ErrorAction SilentlyContinue
}
Remove-Item 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FuckDataBrokers' -Recurse -Force -ErrorAction SilentlyContinue
$data = Join-Path $env:USERPROFILE '.fuck_data_brokers'
if (-not $Quiet -and (Test-Path $data)) {
    $a = [System.Windows.Forms.MessageBox]::Show("Also delete your data in $data ?`nLetters, requests and settings will be lost.", 'Uninstall Fuck Data Brokers', 'YesNo', 'Warning', 'Button2')
    if ($a -eq 'Yes') { $DeleteData = $true }
}
if ($DeleteData -and (Test-Path $data)) { Remove-Item $data -Recurse -Force }
# Delete the install folder after this script exits.
Start-Process cmd.exe -ArgumentList "/c ping 127.0.0.1 -n 3 >nul & rd /s /q `"$dir`"" -WindowStyle Hidden
Write-Host 'Uninstalled.'

