# QuantForg - one-time setup for the owner's trading PC (the PC that runs MT5).
#
# Run ONCE from an elevated PowerShell (Run as Administrator):
#   cd C:\QuantForg
#   powershell -ExecutionPolicy Bypass -File deploy\mt5_gateway\setup_trading_pc.ps1
#
# What it does:
#   1. Keeps the PC awake on mains power (no sleep / hibernate; screen may turn off).
#   2. Stops Windows Update from rebooting the PC while a user is signed in.
#   3. Pulls the latest QuantForg code (git pull origin main).
#   4. Runs deploy_production_vps.ps1 (works on any Windows PC), which registers:
#        - MT5 terminal task      (starts MetaTrader 5 at sign-in)
#        - Gateway task           (starts the QuantForg MT5 gateway)
#        - Watchdog task          (every few minutes: restarts MT5 / gateway /
#                                  tunnel if they stopped)
#        - Cloudflared service    (tunnel restarts automatically)
#   5. Checks the public gateway health URL.
#
# It never sends orders, never prints tokens or passwords and never restarts
# the PC. Re-running it is safe.

param(
  [string]$RepoRoot = "",
  [string]$TerminalPath = "C:\Program Files\MetaTrader 5\terminal64.exe",
  [string]$PublicHealthUrl = "https://gateway.quantforg.com/health/live",
  [switch]$SkipGitPull
)

$ErrorActionPreference = "Stop"

function Step($text) { Write-Host ""; Write-Host "==> $text" -ForegroundColor Cyan }

$principal = New-Object Security.Principal.WindowsPrincipal(
  [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  throw "Run this script from PowerShell opened with 'Run as Administrator'."
}

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
  $RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
}
if (-not (Test-Path (Join-Path $RepoRoot "pyproject.toml"))) {
  throw "QuantForg folder not found. Pass -RepoRoot C:\path\to\QuantForg"
}
Set-Location $RepoRoot

Step "1/5 Keep the PC awake on mains power"
powercfg /change standby-timeout-ac 0 | Out-Null
powercfg /change hibernate-timeout-ac 0 | Out-Null
powercfg /hibernate off 2>$null | Out-Null
Write-Host "Sleep and hibernate disabled on AC power (the screen may still turn off)."

Step "2/5 No automatic Windows Update reboot while signed in"
$au = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
New-Item -Path $au -Force | Out-Null
New-ItemProperty -Path $au -Name "NoAutoRebootWithLoggedOnUsers" -Value 1 `
  -PropertyType DWord -Force | Out-Null
Write-Host "Windows Update will wait for you to restart."

Step "3/5 Latest QuantForg code"
if (-not $SkipGitPull) {
  git fetch origin main
  git pull --ff-only origin main
} else {
  Write-Host "Skipped (-SkipGitPull)."
}

Step "4/5 Register MT5, gateway, watchdog and tunnel"
& powershell -NoProfile -ExecutionPolicy Bypass `
  -File (Join-Path $RepoRoot "deploy\mt5_gateway\deploy_production_vps.ps1") `
  -RepoRoot $RepoRoot -TerminalPath $TerminalPath
if ($LASTEXITCODE -ne 0) {
  Write-Warning "deploy_production_vps.ps1 exited with code $LASTEXITCODE - see its report above."
}

Step "5/5 Public gateway health"
$ok = $false
for ($i = 1; $i -le 12; $i++) {
  try {
    $r = Invoke-WebRequest -Uri $PublicHealthUrl -UseBasicParsing -TimeoutSec 10
    if ($r.StatusCode -eq 200) { $ok = $true; break }
  } catch {}
  Start-Sleep -Seconds 10
}
if ($ok) {
  Write-Host "Gateway reachable from the internet: $PublicHealthUrl" -ForegroundColor Green
  Write-Host "Next: QuantForg Admin -> Control -> enable Live Trading."
} else {
  Write-Warning "Gateway not reachable yet at $PublicHealthUrl."
  Write-Host "Check that MetaTrader 5 is signed in to your broker account and that"
  Write-Host "the 'cloudflared' service is running (services.msc)."
}
Write-Host ""
Write-Host "NO ORDER IS SENT by this script."
