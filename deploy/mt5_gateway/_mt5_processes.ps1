# Which running MT5 terminals belong to the gateway. Read only: starts and stops nothing.
#
# The reader (C:\QuantForgReader\MT5) and the worker slots (mt5_worker_slots*) run
# their own portable terminals on the same machine. Counting those as "MT5 is
# running" would leave the gateway's terminal closed after a crash.
# A terminal whose path cannot be read still counts, so a duplicate is never started.

$script:NonGatewayMt5PathPattern = '\\QuantForgReader\\|\\mt5_worker_slots[^\\]*\\'

function Test-IsGatewayMt5Path {
  param([string]$Path)
  if ([string]::IsNullOrWhiteSpace($Path)) { return $true }
  return ($Path -notmatch $script:NonGatewayMt5PathPattern)
}

function Get-GatewayMt5Processes {
  $found = @(Get-Process -Name "terminal64","terminal" -ErrorAction SilentlyContinue)
  return @($found | Where-Object { Test-IsGatewayMt5Path -Path $_.Path })
}
