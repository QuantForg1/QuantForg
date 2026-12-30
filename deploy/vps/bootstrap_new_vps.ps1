# QuantForg - step 1 of 2 on a brand-new Windows Server VPS.
#
# Run from PowerShell opened with "Run as Administrator":
#   irm https://raw.githubusercontent.com/QuantForg1/QuantForg/main/deploy/vps/bootstrap_new_vps.ps1 | iex
#
# What it does (no secrets, no orders, safe to re-run):
#   1. Keeps the VPS awake and stops Windows Update from rebooting it while signed in.
#   2. Installs Git, Python 3.13, cloudflared and MetaTrader 5 (skips what is already there).
#   3. Downloads QuantForg into C:\QuantForg (or updates it).
#   4. Installs the Python packages (.venv) including MetaTrader5.
#   5. Creates the config files from their examples WITHOUT secret values.
#
# Step 2 (deploy\vps\configure_vps.ps1) asks for the tokens and starts everything.

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = "C:\QuantForg"
$Downloads = "C:\QuantForg-Setup"
$PythonVersion = "3.13.1"
$Mt5Exe = "C:\Program Files\MetaTrader 5\terminal64.exe"

function Step($text) { Write-Host ""; Write-Host "==> $text" -ForegroundColor Cyan }
function Ok($text) { Write-Host "    OK  $text" -ForegroundColor Green }

function Refresh-Path {
  $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
  $user = [Environment]::GetEnvironmentVariable("Path", "User")
  $env:Path = "$machine;$user"
}

function Download($url, $file) {
  $dest = Join-Path $Downloads $file
  Write-Host "    downloading $file ..."
  Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing
  return $dest
}

$principal = New-Object Security.Principal.WindowsPrincipal(
  [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  throw "Open PowerShell with 'Run as Administrator' and run this again."
}
New-Item -ItemType Directory -Force -Path $Downloads | Out-Null

Step "1/5 Keep the VPS awake, no surprise reboots"
powercfg /change standby-timeout-ac 0 | Out-Null
powercfg /change hibernate-timeout-ac 0 | Out-Null
powercfg /hibernate off 2>$null | Out-Null
$au = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
New-Item -Path $au -Force | Out-Null
New-ItemProperty -Path $au -Name "NoAutoRebootWithLoggedOnUsers" -Value 1 -PropertyType DWord -Force | Out-Null
Ok "sleep off, no automatic reboot while signed in"

Step "2/5 Install Git, Python $PythonVersion, cloudflared, MetaTrader 5"
Refresh-Path
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/git-for-windows/git/releases/latest" -UseBasicParsing
  $asset = $rel.assets | Where-Object { $_.name -match '^Git-[\d\.]+-64-bit\.exe$' } | Select-Object -First 1
  if (-not $asset) { throw "Could not find the Git installer." }
  $f = Download $asset.browser_download_url "git-setup.exe"
  Start-Process -FilePath $f -ArgumentList "/VERYSILENT", "/NORESTART", "/SUPPRESSMSGBOXES" -Wait
  Refresh-Path
}
Ok ("git " + ((git --version) -replace 'git version ', ''))

$hasPy = $false
try { $v = (& py -3.13 --version 2>$null | Out-String).Trim(); if ($v -match '3\.13') { $hasPy = $true } } catch {}
if (-not $hasPy) {
  $f = Download "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-amd64.exe" "python-setup.exe"
  Start-Process -FilePath $f -ArgumentList "/quiet", "InstallAllUsers=1", "PrependPath=1", "Include_launcher=1", "Include_test=0" -Wait
  Refresh-Path
}
Ok ((& py -3.13 --version | Out-String).Trim())

$cf = @("C:\Program Files (x86)\cloudflared\cloudflared.exe", "C:\Program Files\cloudflared\cloudflared.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $cf) {
  $f = Download "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.msi" "cloudflared.msi"
  Start-Process -FilePath "msiexec.exe" -ArgumentList "/i", "`"$f`"", "/qn", "/norestart" -Wait
  Refresh-Path
}
Ok "cloudflared installed"

if (-not (Test-Path $Mt5Exe)) {
  $f = Download "https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe" "mt5setup.exe"
  Start-Process -FilePath $f -ArgumentList "/auto" -Wait
  for ($i = 0; $i -lt 60 -and -not (Test-Path $Mt5Exe); $i++) { Start-Sleep -Seconds 5 }
}
if (Test-Path $Mt5Exe) { Ok "MetaTrader 5 installed" }
else { Write-Warning "MetaTrader 5 not found yet at $Mt5Exe. Install it by hand, then re-run this script." }

Step "3/5 QuantForg code in $Root"
$ErrorActionPreference = "Continue"
if (Test-Path (Join-Path $Root ".git")) {
  git -C $Root fetch --quiet origin main
  git -C $Root checkout --quiet main
  git -C $Root pull --quiet --ff-only origin main
} else {
  git clone --quiet https://github.com/QuantForg1/QuantForg.git $Root
}
if (-not (Test-Path (Join-Path $Root "pyproject.toml"))) { throw "Download of the QuantForg code failed." }
Ok ("version " + (git -C $Root rev-parse --short HEAD))

Step "4/5 Python packages (.venv)"
Set-Location $Root
$ErrorActionPreference = "Continue"
& py -3.13 -m pip install --quiet --upgrade pip poetry
& py -3.13 -m poetry config virtualenvs.in-project true
& py -3.13 -m poetry install --no-interaction --only main
if ($LASTEXITCODE -ne 0) { & py -3.13 -m poetry install --no-interaction }
$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) { throw "The .venv was not created." }
& $venvPy -m pip install --quiet "MetaTrader5>=5.0.45" "httpx>=0.27" "cryptography>=42"
& $venvPy -c "import MetaTrader5, fastapi, uvicorn, services.mt5_gateway; print('imports ok')"
if ($LASTEXITCODE -ne 0) { throw "Python packages are not complete." }
$ErrorActionPreference = "Stop"
Ok "packages ready"

Step "5/5 Config files (no secrets yet)"
$gwEnv = Join-Path $Root ".env"
if (-not (Test-Path $gwEnv)) {
  Copy-Item (Join-Path $Root "deploy\mt5_gateway\gateway.env.example") $gwEnv
}
$wEnv = Join-Path $Root "deploy\mt5_worker_agent\local.production.env"
if (-not (Test-Path $wEnv)) {
  Copy-Item (Join-Path $Root "deploy\mt5_worker_agent\local.production.env.example") $wEnv
}
Ok "config files ready (tokens are added in step 2)"

Write-Host ""
Write-Host "STEP 1 DONE. Nothing was traded and no secret was used." -ForegroundColor Green
Write-Host "Next, in this same window:"
Write-Host "  powershell -ExecutionPolicy Bypass -File C:\QuantForg\deploy\vps\configure_vps.ps1" -ForegroundColor Yellow
