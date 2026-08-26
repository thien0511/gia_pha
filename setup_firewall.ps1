$ErrorActionPreference = "Stop"
$RuleName = "Gia pha gia dinh - TCP 8000"
$IsAdministrator = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

if (-not $IsAdministrator) {
    throw "Hay mo PowerShell bang Run as administrator roi chay lai script nay."
}

$ExistingRule = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
if ($ExistingRule) {
    $ExistingRule | Set-NetFirewallRule -Enabled True -Profile Private -Action Allow
    Write-Host "Da bat lai quyen truy cap ung dung tren mang Private."
} else {
    New-NetFirewallRule `
        -DisplayName $RuleName `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort 8000 `
        -Action Allow `
        -Profile Private | Out-Null
    Write-Host "Da cho phep ung dung dung cong 8000 tren mang Private."
}

Write-Host "Khong mo cong cho mang Public."
