#Requires -Version 5.1
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitOperatingSystem) {
    throw 'E2C CCTV requires 64-bit Windows.'
}

# Windows PowerShell 5.1 can inherit a system default older than GitHub's TLS minimum.
if ($PSVersionTable.PSEdition -eq 'Desktop') {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
}

function Invoke-CheckedCommand {
    param([string]$FilePath, [string[]]$Arguments)

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$FilePath exited with code $LASTEXITCODE."
    }
}

function Get-AnalyticsPython {
    $userPython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'
    if (Test-Path -LiteralPath $userPython -PathType Leaf) {
        return $userPython
    }

    $pythonCommands = Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue
    foreach ($python in $pythonCommands) {
        if ($python.Source -like '*\Microsoft\WindowsApps\*') { continue }
        $version = & $python.Source -c 'import sys; print(sys.version_info[:2] == (3, 11))'
        if ($LASTEXITCODE -eq 0 -and $version -eq 'True') {
            return $python.Source
        }
    }

    $launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($launcher) {
        $resolved = $null
        try {
            $resolved = & $launcher.Source -3.11 -c 'import sys; print(sys.executable)' 2>$null
        } catch {
            Write-Verbose 'The Python launcher did not resolve Python 3.11.'
        }
        if ($resolved -and $LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $resolved -PathType Leaf)) {
            return $resolved
        }
    }

    $winget = Get-Command winget.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $winget) {
        throw 'Python 3.11 or Windows App Installer (winget) is required to install the analytics packages.'
    }

    Write-Host 'Installing Python 3.11 for E2C CCTV analytics...'
    Invoke-CheckedCommand $winget.Source @(
        'install', '--id', 'Python.Python.3.11', '--exact', '--scope', 'user',
        '--source', 'winget', '--silent', '--accept-package-agreements',
        '--accept-source-agreements', '--disable-interactivity'
    ) | Out-Host
    if (-not (Test-Path -LiteralPath $userPython -PathType Leaf)) {
        throw 'Python 3.11 was not found after installation.'
    }
    return $userPython
}

$repository = 'lenluarun/E2C-CCTV'
$installerName = 'E2C-CCTV-Windows-x64.exe'
Write-Host 'Checking for the latest stable E2C CCTV Windows package...'
$releases = Invoke-RestMethod -UseBasicParsing -Uri "https://api.github.com/repos/$repository/releases?per_page=100"
# The repository also publishes Sentinel prototype releases.
$release = $releases | Where-Object {
    -not $_.draft -and -not $_.prerelease -and $_.tag_name -match '^windows-v\d+\.\d+\.\d+$' -and
    $_.assets.name -contains $installerName
} | Sort-Object { [version]($_.tag_name -replace '^windows-v', '') } -Descending | Select-Object -First 1
if (-not $release) {
    throw 'No stable E2C CCTV Windows installer was found.'
}
$asset = $release.assets | Where-Object { $_.name -eq $installerName }
if ($asset.size -le 0 -or $asset.digest -notmatch '^sha256:[a-f0-9]{64}$') {
    throw 'The release does not include a valid installer size and SHA-256 digest.'
}

$temporaryDirectory = Join-Path ([IO.Path]::GetTempPath()) ('E2C-install-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $temporaryDirectory | Out-Null
try {
    $installer = Join-Path $temporaryDirectory $installerName
    $log = Join-Path $env:TEMP 'E2C-CCTV-Setup.log'
    Write-Host "Downloading E2C CCTV $($release.tag_name)..."
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/$repository/releases/download/$($release.tag_name)/$installerName" -OutFile $installer
    if ((Get-Item -LiteralPath $installer).Length -ne $asset.size -or
        (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash -ne $asset.digest.Substring(7)) {
        throw 'The installer failed the published size or SHA-256 check.'
    }

    Write-Host 'Installing E2C CCTV and creating the desktop shortcut...'
    $setup = Start-Process -FilePath $installer -ArgumentList @(
        '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/MERGETASKS=desktopicon', ('/LOG="{0}"' -f $log)
    ) -Wait -PassThru
    if ($setup.ExitCode -ne 0) {
        throw "E2C CCTV setup exited with code $($setup.ExitCode). See $log."
    }
} finally {
    Remove-Item -LiteralPath $temporaryDirectory -Recurse -Force
}

$shortcutPath = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'E2C CCTV.lnk'
if (-not (Test-Path -LiteralPath $shortcutPath -PathType Leaf)) {
    throw "Setup did not create the desktop shortcut. See $log."
}
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($shortcutPath)
$app = $shortcut.TargetPath
if ([IO.Path]::GetFileName($app) -ne 'E2C.exe' -or -not (Test-Path -LiteralPath $app -PathType Leaf)) {
    throw "The desktop shortcut does not point to the installed app. See $log."
}

$manifest = Join-Path (Split-Path -Parent $app) '_internal\requirements.txt'
if (-not (Test-Path -LiteralPath $manifest -PathType Leaf)) {
    throw "The installation is missing its analytics requirements manifest: $manifest"
}
# Use the same environment as the dashboard's Install requirements button.
$data = Join-Path $env:LOCALAPPDATA 'Lenlu Groups\E2C Evidence Desk'
$analytics = Join-Path $data 'analytics-runtime'
$analyticsPython = Join-Path $analytics 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $analyticsPython -PathType Leaf) -or
    -not (Test-Path -LiteralPath (Join-Path $analytics 'Lib\site-packages\pip\__init__.py') -PathType Leaf)) {
    $python = Get-AnalyticsPython
    Invoke-CheckedCommand $python @('-m', 'venv', $analytics)
}

Write-Host 'Installing the analytics requirements. This may take several minutes...'
Invoke-CheckedCommand $analyticsPython @('-m', 'pip', 'install', '--disable-pip-version-check', '--progress-bar', 'off', '-r', $manifest)
Invoke-CheckedCommand $analyticsPython @('-m', 'pip', 'check')
Write-Host "E2C CCTV is ready. Open the desktop shortcut: $shortcutPath"
