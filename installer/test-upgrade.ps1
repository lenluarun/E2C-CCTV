$ErrorActionPreference = "Stop"
function Run-Checked($file, $arguments) {
    $process = Start-Process -FilePath $file -ArgumentList $arguments -PassThru
    if (!$process.WaitForExit(180000)) { $process.Kill(); throw "$file timed out" }
    if ($process.ExitCode -ne 0) { throw "$file exited with $($process.ExitCode)" }
}
$install = "$env:LOCALAPPDATA\Programs\E2C Evidence Desk"
$data = "$env:LOCALAPPDATA\Lenlu Groups\E2C Evidence Desk"
if ((Test-Path $install) -or (Test-Path $data)) { throw "Upgrade test requires a fresh Windows runner." }
gh release download windows-v1.3.0 --repo $env:GITHUB_REPOSITORY --pattern E2C-CCTV-Windows-x64.exe --dir $env:RUNNER_TEMP
if ($LASTEXITCODE) { throw "Could not download the published baseline" }
$previous = Join-Path $env:RUNNER_TEMP E2C-CCTV-Windows-x64.exe
if ((Get-FileHash $previous).Hash -ne "73f3ae2ca42bf4ca7675145fb2fa78b20d220b3bc029587d59c55d764c3811af") { throw "Baseline digest mismatch" }
Run-Checked $previous "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"
Run-Checked "$install\E2C.exe" "--smoke-test"
New-Item -ItemType Directory $data | Out-Null
$env:E2C_TEST_DIRECTORY = $data
@"
import json, os, sys
from pathlib import Path
sys.path.insert(0, 'desktop')
from dashboard_api import DashboardAPI
from windows_app import smoke_fixture
directory = Path(os.environ['E2C_TEST_DIRECTORY'])
api = DashboardAPI(directory)
smoke_fixture(api, directory)
with api._catalog() as catalog:
    assert catalog.inspect(directory / 'fixture.avi') == 'Catalogued'
    assert catalog.inspect(directory / 'fixture.avi') == 'Verified'
settings = api.settings()
settings.update(size='320', updates=False)
api.save_settings(settings)
print(api.evidence(), api.settings())
"@ | python -
if ($LASTEXITCODE) { throw "Baseline setup failed" }
function Inventory { (Get-ChildItem -File -Recurse $data | Sort-Object FullName | Get-FileHash | ForEach-Object { "$($_.Path) $($_.Hash)" }) -join "`n" }
$before = Inventory
Write-Output $before
Run-Checked ".\dist\installer\E2C-CCTV-Windows-x64.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART"
$lnk = Join-Path ([Environment]::GetFolderPath("DesktopDirectory")) "E2C CCTV.lnk"
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if (!(Test-Path $lnk) -or $shortcut.TargetPath -ne "$install\E2C.exe") { throw "Incorrect desktop shortcut" }
Run-Checked $lnk "--smoke-test"
if ((Inventory) -ne $before) { throw "Upgrade changed evidence or preferences" }
Write-Output "Verified shortcut launch and preserved catalog, recording, cameras and preferences."
