# E21 store host connection watchdog (zero input, read-only): every second, list TCP connections of our own store host process tree
# (store-host.exe and the msedgewebview2.exe children whose command line names our store-host data folder) and of the Edge app-mode
# overlay (msedge.exe with store-overlay). Writes every non-loopback remote address it sees. Never touches other processes.
param([int]$Seconds = 200, [string]$Out = "work\e21\host-conn-watch.log")
$seen = @{}
"start $(Get-Date -Format o)" | Out-File -FilePath $Out -Encoding utf8
for ($i = 0; $i -lt $Seconds; $i++) {
  $ours = @(Get-CimInstance Win32_Process | Where-Object {
      $_.Name -eq 'store-host.exe' -or (($_.Name -in 'msedgewebview2.exe','msedge.exe') -and ($_.CommandLine -like '*store-host*' -or $_.CommandLine -like '*store-overlay*')) })
  $pids = $ours | ForEach-Object { $_.ProcessId }
  if ($pids.Count -gt 0) {
    if (-not $seen.ContainsKey('procs')) { $seen['procs'] = 1; "procs $($pids -join ',')" | Out-File -FilePath $Out -Append -Encoding utf8 }
    foreach ($c in @(Get-NetTCPConnection -ErrorAction SilentlyContinue | Where-Object { $pids -contains $_.OwningProcess })) {
      $key = "$($c.OwningProcess) $($c.RemoteAddress):$($c.RemotePort) $($c.State)"
      if (-not $seen.ContainsKey($key)) {
        $seen[$key] = 1
        $tag = if ($c.RemoteAddress -in '127.0.0.1','0.0.0.0','::','::1') { 'loopback/listen' } else { 'NON-LOOPBACK' }
        "$(Get-Date -Format o) $tag pid=$($c.OwningProcess) local=$($c.LocalAddress):$($c.LocalPort) remote=$($c.RemoteAddress):$($c.RemotePort) state=$($c.State)" | Out-File -FilePath $Out -Append -Encoding utf8
      }
    }
  }
  Start-Sleep -Seconds 1
}
"end $(Get-Date -Format o) ours-left=$(@(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'store-host.exe' -or (($_.Name -in 'msedgewebview2.exe','msedge.exe') -and ($_.CommandLine -like '*store-host*' -or $_.CommandLine -like '*store-overlay*')) }).Count)" | Out-File -FilePath $Out -Append -Encoding utf8
