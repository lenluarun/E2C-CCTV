param([switch]$Launch, [switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$mutex = New-Object Threading.Mutex($false, 'Local\E2CSentinelRequirements')
if (!$mutex.WaitOne(0)) { Write-Host 'Setup is already running.'; exit 1 }
function Get-Installer($name, $url, $publisher) {
    $path = Join-Path $PSScriptRoot "prereqs\$name.exe"
    if (!(Test-Path -LiteralPath $path)) {
        New-Item -Force -Type Directory (Split-Path $path) | Out-Null
        $partial = "$path.download"
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $partial
        Move-Item -Force -LiteralPath $partial -Destination $path
    }
    $sig = Get-AuthenticodeSignature -LiteralPath $path
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notlike "CN=$publisher,*") {
        throw "Invalid publisher signature on $path"
    }
    return $path
}
try {
    $python = Join-Path $PSScriptRoot 'runtime\python.exe'
    $edge = @("HKCU:\Software\Microsoft\EdgeUpdate\Clients","HKLM:\Software\WOW6432Node\Microsoft\EdgeUpdate\Clients","HKLM:\Software\Microsoft\EdgeUpdate\Clients") |
        ForEach-Object { Get-ChildItem $_ -ErrorAction SilentlyContinue } |
        Where-Object { $_.GetValue('name') -like '*WebView2*' -and $_.GetValue('pv') }
    $envPython = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    $pythonReady = $false
    $packagesReady = $false
    if (Test-Path $envPython) {
        & $envPython -c "import sys,struct; sys.exit(0 if sys.version_info[:2]==(3,11) and struct.calcsize('P')==8 else 1)"
        $pythonReady = $LASTEXITCODE -eq 0
    }
    if ($pythonReady) { Write-Output 'Python 3.11 x64 environment: installed, skip.' }
    else { Write-Output 'Python 3.11 x64 environment: setup required.' }
    if ($edge) { Write-Output 'WebView2: installed, skip.' }
    else { Write-Output 'WebView2: installation required.' }
    if ($pythonReady) {
        & $envPython 'check_requirements.py'
        $packagesReady = $LASTEXITCODE -eq 0
    } else { Write-Output 'Dashboard packages: will check after Python setup.' }
    if ($packagesReady) { Write-Output 'Dashboard packages: installed, skip.' }
    if ($CheckOnly) {
        if ($pythonReady -and $edge -and $packagesReady) { Write-Output 'Ready. Open the dashboard to continue.'; exit 0 }
        exit 2
    }
    if (!$pythonReady) {
        if (!(Test-Path $python) -and (Get-Command py -ErrorAction SilentlyContinue)) {
            $existing = & py -3.11-64 -c 'import sys; print(sys.executable)'
            if ($LASTEXITCODE -eq 0 -and $existing) { $python = $existing }
        }
        if (!(Test-Path $python)) {
            $installer = Get-Installer python 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' 'Python Software Foundation'
            $job = Start-Process $installer -ArgumentList "/quiet InstallAllUsers=0 TargetDir=`"$PSScriptRoot\runtime`" Include_launcher=0 Include_test=0 AssociateFiles=0 Shortcuts=0" -Wait -PassThru
            if (!(Test-Path $python)) {
                $python = & py -3.11-64 -c 'import sys; print(sys.executable)'
                if (!$python) { throw "Python 3.11 x64 installation failed ($($job.ExitCode))." }
            }
        }
        & $python -m venv .venv
        if ($LASTEXITCODE) { throw 'Could not create Python environment.' }
    }
    if (!$edge) {
        $installer = Get-Installer webview 'https://go.microsoft.com/fwlink/?LinkId=2124701' 'Microsoft Corporation'
        $job = Start-Process $installer -ArgumentList '/silent /install' -Wait -PassThru
        if ($job.ExitCode -ne 0) { throw "WebView2 installation returned $($job.ExitCode)." }
    }
    $options = @()
    if (Test-Path 'installer-wheels\*.whl') { $options = @('--no-index','--find-links','installer-wheels') }
    if (!$packagesReady) {
        & .venv\Scripts\python.exe -m pip install @options -r requirements-windows.txt
        if ($LASTEXITCODE) { throw 'Python dependency installation failed.' }
    }
    & .venv\Scripts\python.exe -c "import runpy; runpy.run_path('desktop.pyw'); import main, webview"
    if ($LASTEXITCODE) { throw 'Python runtime validation failed.' }
    Set-Content -LiteralPath '.venv\sentinel-ready' -Value '1'
    Write-Host 'Requirements installed.'
    if ($Launch) { Start-Process "$PSScriptRoot\Sentinel.exe" }
} catch {
    Write-Host $_ -ForegroundColor Red

    exit 1
} finally { $mutex.ReleaseMutex(); $mutex.Dispose() }
