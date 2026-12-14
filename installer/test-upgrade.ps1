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
Run-Checked $previous "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /MERGETASKS=desktopicon"
Run-Checked "$install\E2C.exe" "--smoke-test"
$env:PYTHONPATH = (Resolve-Path desktop).Path
python installer/test-dashboard.py seed
if ($LASTEXITCODE) { throw "Baseline setup failed" }
function Inventory { (Get-ChildItem -File -Recurse $data | Sort-Object FullName | Get-FileHash | ForEach-Object { "$($_.Path) $($_.Hash)" }) -join "`n" }
$before = Inventory
Write-Output $before
if ($env:E2C_VERIFY_PUBLISHED -eq "true") {
    $env:E2C_GITHUB_TOKEN = $env:GH_TOKEN
    python installer/test-dashboard.py update
    if ($LASTEXITCODE) { throw "Published update notification or download failed" }
    $asset = gh api "repos/$env:GITHUB_REPOSITORY/releases/latest" --jq '.assets[] | select(.name=="E2C-CCTV-Windows-x64.exe") | .digest'
    $download = Get-ChildItem "$env:TEMP/E2C-update-*/E2C-CCTV-Windows-x64.exe" | Where-Object { ("sha256:" + (Get-FileHash $_.FullName).Hash.ToLowerInvariant()) -eq $asset } | Select-Object -First 1
    if (!$download) { throw "Updater did not leave the verified published installer" }
    # Switch the interactive wizard started by 1.3.0 to unattended setup on this VM.
    $wizard = Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -eq $download.FullName }
    if (!$wizard) { Write-Warning "Interactive wizard process was not observed. Relaunching the verified download explicitly." }
    foreach ($proc in $wizard) { taskkill /PID $proc.ProcessId /T /F }
    Run-Checked $download.FullName "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /MERGETASKS=desktopicon"
    Write-Output "Production feed, notification, download and digest passed. Installation completed via explicit unattended relaunch."
} else {
    Run-Checked ".\dist\installer\E2C-CCTV-Windows-x64.exe" "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /MERGETASKS=desktopicon"
}
$lnk = Join-Path ([Environment]::GetFolderPath("DesktopDirectory")) "E2C CCTV.lnk"
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if (!(Test-Path $lnk) -or $shortcut.TargetPath -ne "$install\E2C.exe") { throw "Incorrect desktop shortcut" }
Run-Checked $lnk "--smoke-test"
python installer/test-dashboard.py inspect
if ($LASTEXITCODE) { throw "Candidate could not reopen the baseline data" }
if ((Inventory) -ne $before) { throw "Upgrade changed evidence or preferences" }
Write-Output "Verified shortcut launch and preserved catalog, recording, cameras and preferences."
