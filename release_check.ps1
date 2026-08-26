$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$ProjectDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExecutable = Join-Path $ProjectDirectory ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $PythonExecutable)) {
    throw "Khong co moi truong .venv. Hay lam theo README.md truoc."
}

Set-Location -LiteralPath $ProjectDirectory
& $PythonExecutable "manage.py" release_check
if ($LASTEXITCODE -ne 0) { throw "Kiem tra Django chua dat." }

$PrivateProfiles = @(Get-NetConnectionProfile -ErrorAction SilentlyContinue | Where-Object { $_.NetworkCategory -eq "Private" })
if ($PrivateProfiles.Count -gt 0) {
    Write-Host "[PASS] Co mang Windows loai Private."
} else {
    Write-Warning "[WARN] Chua thay mang Private. Hay doi Wi-Fi gia dinh sang Private."
}

$FirewallRule = Get-NetFirewallRule -DisplayName "Gia pha gia dinh - TCP 8000" -ErrorAction SilentlyContinue
if ($FirewallRule -and $FirewallRule.Enabled -eq "True") {
    Write-Host "[PASS] Firewall rule TCP 8000 dang bat."
} else {
    Write-Warning "[WARN] Chua bat Firewall rule. Chay setup_firewall.ps1 bang PowerShell Administrator."
}

Write-Host "Tiep theo: chay rehearse_backup.ps1 roi thu tren dien thoai cung Wi-Fi."
