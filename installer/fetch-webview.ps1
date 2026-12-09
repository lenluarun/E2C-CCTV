$ErrorActionPreference = "Stop"
$target = Join-Path $PSScriptRoot "../dist/MicrosoftEdgeWebview2Setup.exe"
New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
Invoke-WebRequest "https://go.microsoft.com/fwlink/p/?LinkId=2124703" -OutFile $target
$signature = Get-AuthenticodeSignature $target
if ($signature.Status -ne "Valid" -or $signature.SignerCertificate.Subject -notmatch "CN=Microsoft Corporation,") {
    throw "Invalid Microsoft WebView2 installer signature"
}
