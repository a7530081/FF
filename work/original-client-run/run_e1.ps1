param([int]$Seconds=80,[int]$WorldId=0)
$ErrorActionPreference='Stop'
$run="D:\Download\remake\work\original-client-run"
$hosts = (1..12 + 98 | ForEach-Object { "DEV.LobbyHost{0:D2}=127.0.0.1 DEV.LobbyPort{0:D2}=54994" -f $_ }) -join ' '
$a = "DEV.TestSID=0000000000000000000000000000000000000000000000000000000000000000 $hosts DEV.GMServerHost=127.0.0.1 DEV.SaveDataBankHost=127.0.0.1 SYS.resetConfig=0 DEV.DataPathType=1 DEV.UseSqPack=1 DEV.MaxEntitledExpansionID=5 ver=2026.11.05.0000.0000 UserPath=$run\userdata"
if ($WorldId -gt 0) { $a += " SYS.WorldId=$WorldId" }   # stage C experiment: lobby slot from World row (see docs/original-client-e1.md)
$env:PYTHONIOENCODING='utf-8'
$out = & "D:\Download\remake\work\original-client-study\venv\Scripts\python.exe" -B "$run\launch_mem.py" "$run\game\ffxiv_dx11.exe" $a "$run\game"
if ($LASTEXITCODE -ne 0 -or -not ($out -match '^\d+$')) { "LAUNCH FAILED: $out"; exit 1 }
$gpid=[int]$out; $p=Get-Process -Id $gpid
$log="$run\logs\conn-watch.log"; "start $(Get-Date -Format o) pid=$gpid" | Out-File $log -Append -Encoding utf8
$ErrorActionPreference='SilentlyContinue'
$killed=$false; $sw=[Diagnostics.Stopwatch]::StartNew(); $seen=@{}; $markAt=$false; $vpy="D:\Download\remake\work\original-client-study\venv\Scripts\python.exe"
"E14_NET_GUARD=$(if ($env:E14_NET_GUARD) { $env:E14_NET_GUARD } else { 'default 1' }) E5_NO_NET_VERIFY=$(if ($env:E5_NO_NET_VERIFY) { $env:E5_NO_NET_VERIFY } else { 'default 1' })" | Out-File $log -Append -Encoding utf8
while ($sw.Elapsed.TotalSeconds -lt $Seconds -and -not $p.HasExited) {
  $c = @(); try { $c = Get-NetTCPConnection -OwningProcess $gpid -ErrorAction Stop } catch { $c = @() }; $c = $c | Where-Object { $_.State -ne 'Listen' }
  foreach ($x in $c) { $k="$($x.RemoteAddress):$($x.RemotePort) $($x.State)"; if (-not $seen[$k]) { $seen[$k]=1; "$([int]$sw.Elapsed.TotalSeconds)s $k" | Out-File $log -Append -Encoding utf8 }
    if ($x.RemoteAddress -notin '127.0.0.1','::1','0.0.0.0','::') {
      Stop-Process -Id $gpid -Force; $killed=$true      # E5: kill first, then record what it was (local resolver cache only, no lookups)
      $dns = Get-DnsClientCache -ErrorAction SilentlyContinue | Where-Object { $_.Data -eq $x.RemoteAddress } | ForEach-Object { "$($_.Entry) ($($_.Type) ttl $($_.TimeToLive))" }
      "$([int]$sw.Elapsed.TotalSeconds)s NON-LOOPBACK remote=$($x.RemoteAddress):$($x.RemotePort) state=$($x.State) local=$($x.LocalAddress):$($x.LocalPort) dnsCache=[$($dns -join '; ')] -> killed" | Out-File $log -Append -Encoding utf8 } }
  if ($killed) { break }
  if (-not $markAt -and $sw.Elapsed.TotalSeconds -ge 25) { $markAt=$true; "$([int]$sw.Elapsed.TotalSeconds)s verifytrust markers: $(& $vpy -B "$run\read_marker.py" $gpid 2>&1)" | Out-File $log -Append -Encoding utf8; "$([int]$sw.Elapsed.TotalSeconds)s $(& $vpy -B "$run\net_guard_read.py" $gpid 2>&1)" | Out-File $log -Append -Encoding utf8 }
  Start-Sleep -Milliseconds 250
}
if (-not $p.HasExited) { "$([int]$sw.Elapsed.TotalSeconds)s verifytrust markers at end: $(& $vpy -B "$run\read_marker.py" $gpid 2>&1)" | Out-File $log -Append -Encoding utf8; "$([int]$sw.Elapsed.TotalSeconds)s at end $(& $vpy -B "$run\net_guard_read.py" $gpid "$run\logs\net-guard-$gpid.txt" 2>&1)" | Out-File $log -Append -Encoding utf8 }
$r=Get-Process -Id $gpid
"pid=$gpid exited=$($p.HasExited) killed=$killed ws=$(if($r){[int]($r.WorkingSet64/1MB)})MB cpu=$(if($r){$r.CPU})"
if($r){ "gpu modules: " + (($r.Modules | Where-Object { $_.ModuleName -match '^nv|^ig' } | ForEach-Object ModuleName) -join ',') }
Get-Content $log | Select-Object -Last 10
