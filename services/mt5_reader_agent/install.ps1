# QuantForg MT5 reader: one-time setup on a Windows machine (PowerShell as Administrator).
# It needs: Python 3.12 (python.org) and a MetaTrader 5 terminal (free from your broker or metaquotes.net).
param(
  [Parameter(Mandatory=$true)][string]$ReaderToken,
  [string]$ApiBase = "https://quantforg-production-a5773849.up.railway.app/api/v1",
  [string]$Terminal = "C:\QuantForgReader\MT5\terminal64.exe"
)
$ErrorActionPreference = "Stop"
$root = "C:\QuantForgReader"
New-Item -ItemType Directory -Force -Path $root | Out-Null
Copy-Item -Recurse -Force "$PSScriptRoot\..\..\services" "$root\services"
python -m pip install --upgrade -r "$PSScriptRoot\requirements.txt"
[Environment]::SetEnvironmentVariable("QF_API_BASE", $ApiBase, "Machine")
[Environment]::SetEnvironmentVariable("QF_READER_TOKEN", $ReaderToken, "Machine")
[Environment]::SetEnvironmentVariable("MT5_TERMINAL", $Terminal, "Machine")
$action = New-ScheduledTaskAction -Execute "python.exe" -Argument "-m services.mt5_reader_agent.reader" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -AtStartup
$settings = New-ScheduledTaskSettingsSet -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName "QuantForgReader" -Action $action -Trigger $trigger -Settings $settings -User "SYSTEM" -Force | Out-Null
Start-ScheduledTask -TaskName "QuantForgReader"
Write-Host "QuantForg reader installed and started."
