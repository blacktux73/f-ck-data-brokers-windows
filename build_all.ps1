# Rebuilds everything: CLI exe, GUI exe, installer.   powershell -File build_all.ps1
# Needs: python + pyinstaller (pip install pyinstaller), IExpress (built into Windows).
param([string]$Upstream, [switch]$LegacyInstaller)
if (-not $Upstream) { $Upstream = Join-Path (Split-Path $PSScriptRoot) 'f-ck_data_brokers-main' }
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$src  = Join-Path $Upstream 'src'
if (-not (Test-Path (Join-Path $src 'fuck_data_brokers\cli.py'))) { throw "Upstream source not found: $src" }
Set-Location $root

function Run($label, [scriptblock]$cmd) {
    Write-Host "== $label" -ForegroundColor Cyan
    & $cmd
    if ($LASTEXITCODE -ne 0) { throw "$label failed (exit $LASTEXITCODE)" }
}

# 1. CLI exe (entry.py + upstream package)
Run 'CLI exe' {
    python -m PyInstaller --noconfirm --onefile --console --name fuck-data-brokers --icon "$root\app.ico" `
        --paths $src --distpath dist --workpath build\cli --specpath build entry.py
}

# 2. Command list for the GUI, generated from the CLI itself
Write-Host '== fdb_commands.json' -ForegroundColor Cyan
$env:PYTHONPATH = $src
$json = (python entry.py --dump-commands) -join "`n"
if ($LASTEXITCODE -ne 0) { throw 'dump-commands failed' }
[IO.File]::WriteAllText("$root\fdb_commands.json", $json, (New-Object Text.UTF8Encoding($false)))
Remove-Item Env:PYTHONPATH

# 3. GUI exe
Run 'GUI exe' {
    python -m PyInstaller --noconfirm --onefile --windowed --name fuck-data-brokers-gui --icon "$root\app.ico" `
        --add-data "$root\fdb_commands.json;." --add-data "$root\app.ico;." `
        --distpath dist --workpath build\gui --specpath build fdb_gui.py
}

# 4. Installer. Inno Setup wizard by default; -LegacyInstaller builds the old IExpress one instead.
Copy-Item dist\fuck-data-brokers.exe, dist\fuck-data-brokers-gui.exe pkg -Force
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if ($LegacyInstaller -or -not $iscc) {
    if (-not $LegacyInstaller) { Write-Warning 'Inno Setup not found (winget install JRSoftware.InnoSetup); building the old IExpress installer.' }
    Run 'Installer (IExpress)' { powershell -NoProfile -File (Join-Path $root 'build_installer.ps1') }
} else {
    $version = ((& dist\fuck-data-brokers.exe --version) -replace '^\S+\s+', '').Trim()
    Run 'Installer (Inno Setup)' { & $iscc "/DAppVersion=$version" installer.iss }
}
Write-Host 'Done: pkg\FuckDataBrokers-Setup.exe' -ForegroundColor Green
