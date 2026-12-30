# QuantForg - step 2 of 2 on the Windows VPS (after bootstrap_new_vps.ps1).
#
# Run from PowerShell opened with "Run as Administrator":
#   powershell -ExecutionPolicy Bypass -File C:\QuantForg\deploy\vps\configure_vps.ps1
#
# It asks for four values (paste each one; nothing is shown on screen or printed):
#   1. MT5_GATEWAY_TOKEN     - Railway -> QuantForg service -> Variables
#   2. WORKER_SERVICE_TOKEN  - Railway -> QuantForg service -> Variables
#   3. QF_READER_TOKEN       - Railway -> QuantForg service -> Variables
#   4. Cloudflare tunnel token - Cloudflare Zero Trust -> Networks -> Tunnels
#      -> your gateway tunnel -> Configure -> the long value after "service install"
# Press Enter on an empty prompt to keep a value that is already set.
#
# Then it registers and starts: MT5 terminal, gateway, watchdog, tunnel,
# reader and the customer worker. It never sends an order and never
# turns Live Trading on (that stays an owner action in QuantForg Admin).

$ErrorActionPreference = "Stop"
$Root = "C:\QuantForg"
$Api = "https://quantforg-production-a5773849.up.railway.app/api/v1"
$ApiBase = "https://quantforg-production-a5773849.up.railway.app"
$Mt5Dir = "C:\Program Files\MetaTrader 5"

function Step($text) { Write-Host ""; Write-Host "==> $text" -ForegroundColor Cyan }
function Ok($text) { Write-Host "    OK  $text" -ForegroundColor Green }

function Ask-Secret($label) {
  $s = Read-Host -Prompt "Paste $label (Enter = keep current)" -AsSecureString
  $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
  try { return ([Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)).Trim() }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b) }
}

function Set-EnvLine($file, $key, $value) {
  $lines = @()
  if (Test-Path $file) { $lines = @(Get-Content $file) }
  $found = $false
  $out = foreach ($l in $lines) {
    if ($l -match "^\s*$([regex]::Escape($key))\s*=") { $found = $true; "$key=$value" } else { $l }
  }
  if (-not $found) { $out = @($out) + "$key=$value" }
  Set-Content -Path $file -Value $out -Encoding ASCII
}

function Get-EnvValue($file, $key) {
  if (-not (Test-Path $file)) { return "" }
  foreach ($l in Get-Content $file) {
    if ($l -match "^\s*$([regex]::Escape($key))\s*=(.*)$") { return $Matches[1].Trim() }
  }
  return ""
}

function Is-Placeholder($v) { return ([string]::IsNullOrWhiteSpace($v) -or $v -match '^replace-with') }

$principal = New-Object Security.Principal.WindowsPrincipal(
  [Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  throw "Open PowerShell with 'Run as Administrator' and run this again."
}
if (-not (Test-Path (Join-Path $Root ".venv\Scripts\python.exe"))) {
  throw "Run step 1 first (bootstrap_new_vps.ps1)."
}
Set-Location $Root
$gwEnv = Join-Path $Root ".env"
$wEnv = Join-Path $Root "deploy\mt5_worker_agent\local.production.env"

Step "1/6 Tokens (hidden while you paste)"
$t = Ask-Secret "MT5_GATEWAY_TOKEN"
if ($t) { Set-EnvLine $gwEnv "MT5_GATEWAY_TOKEN" $t }
if (Is-Placeholder (Get-EnvValue $gwEnv "MT5_GATEWAY_TOKEN")) { throw "MT5_GATEWAY_TOKEN is still empty." }
Set-EnvLine $gwEnv "MT5_GATEWAY_HOST" "127.0.0.1"
Set-EnvLine $gwEnv "MT5_GATEWAY_PORT" "8765"
Ok "gateway token saved in C:\QuantForg\.env"

$t = Ask-Secret "WORKER_SERVICE_TOKEN"
if ($t) { Set-EnvLine $wEnv "WORKER_SERVICE_TOKEN" $t }
if (Is-Placeholder (Get-EnvValue $wEnv "WORKER_SERVICE_TOKEN")) { throw "WORKER_SERVICE_TOKEN is still empty." }
Set-EnvLine $wEnv "QUANTFORG_API_BASE_URL" $ApiBase
Set-EnvLine $wEnv "QF_ALLOW_WORKER_ON_LIVE_TERMINAL" "false"
Set-EnvLine $wEnv "QF_WORKER_HOST_CODE" "contabo-vps-1"
Ok "worker token saved"

$readerToken = Ask-Secret "QF_READER_TOKEN"
if (-not $readerToken) { $readerToken = [Environment]::GetEnvironmentVariable("QF_READER_TOKEN", "Machine") }
if (-not $readerToken) { throw "QF_READER_TOKEN is empty." }
Ok "reader token received"

$tunnel = Ask-Secret "Cloudflare tunnel token"
foreach ($f in @($gwEnv, $wEnv)) {
  $acl = Get-Acl $f; $acl.SetAccessRuleProtection($true, $false)
  foreach ($who in @("BUILTIN\Administrators", "NT AUTHORITY\SYSTEM")) {
    $acl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($who, "FullControl", "Allow")))
  }
  Set-Acl $f $acl
}
Ok "config files readable by administrators only"

Step "2/6 Cloudflare tunnel"
$cf = @("C:\Program Files (x86)\cloudflared\cloudflared.exe", "C:\Program Files\cloudflared\cloudflared.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $cf) { throw "cloudflared is missing. Re-run step 1." }
if ($tunnel) {
  $ErrorActionPreference = "Continue"
  if (Get-Service cloudflared -ErrorAction SilentlyContinue) {
    & $cf service uninstall *> $null
    Start-Sleep -Seconds 3
  }
  & $cf service install $tunnel *> $null
  $ErrorActionPreference = "Stop"
  Start-Sleep -Seconds 5
}
$svc = Get-Service cloudflared -ErrorAction SilentlyContinue
if ($svc -and $svc.Status -eq "Running") { Ok "tunnel service running" }
else { Write-Warning "cloudflared service is not running yet (check the tunnel token)." }

Step "3/6 MetaTrader 5 + gateway + watchdog"
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "deploy\mt5_gateway\setup_trading_pc.ps1") -RepoRoot $Root -SkipGitPull
if ($LASTEXITCODE -ne 0) { Write-Warning "Gateway setup reported a problem (see above). Continuing." }

Step "4/6 Reader"
$readerMt5 = "C:\QuantForgReader\MT5"
if (-not (Test-Path (Join-Path $readerMt5 "terminal64.exe"))) {
  New-Item -ItemType Directory -Force -Path $readerMt5 | Out-Null
  Get-ChildItem $Mt5Dir | Where-Object { $_.Name -notin @("Bases", "Config", "Logs", "Tester") } |
    Copy-Item -Destination $readerMt5 -Recurse -Force
}
$sysPy = (Get-Command python -ErrorAction SilentlyContinue)
if (-not $sysPy) { throw "python is not on PATH. Close PowerShell, open a new one as Administrator, re-run." }
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "services\mt5_reader_agent\install.ps1") `
  -ReaderToken $readerToken -ApiBase $Api -Terminal (Join-Path $readerMt5 "terminal64.exe")
$readerToken = $null
Ok "reader task installed"

Step "5/6 Customer worker (demo slots first)"
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "deploy\mt5_worker_agent\prepare_production_slots.ps1")
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "deploy\mt5_worker_agent\install_production_worker_task.ps1")
Ok "worker task installed"

Step "6/6 Checks"
try {
  $r = Invoke-WebRequest -Uri "http://127.0.0.1:8765/health/live" -UseBasicParsing -TimeoutSec 10
  Ok ("local gateway answers ({0})" -f $r.StatusCode)
} catch { Write-Warning "Local gateway not answering yet. Sign in to your broker in MetaTrader 5, wait 1 minute, then re-run this script and press Enter at each prompt." }
try {
  $r = Invoke-WebRequest -Uri "https://gateway.quantforg.com/health/live" -UseBasicParsing -TimeoutSec 15
  Ok ("public gateway answers ({0})" -f $r.StatusCode)
} catch { Write-Warning "Public gateway not reachable yet (tunnel or gateway still starting)." }
Get-ScheduledTask | Where-Object { $_.TaskName -like "QuantForg*" } |
  ForEach-Object { Write-Host ("    task {0}: {1}" -f $_.TaskName, $_.State) }

Write-Host ""
Write-Host "STEP 2 DONE. No order was sent. Live Trading is still OFF." -ForegroundColor Green
Write-Host "Last thing: open MetaTrader 5 and sign in to your broker account (File -> Login to Trade Account)."
