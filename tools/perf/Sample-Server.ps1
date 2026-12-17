param([string]$Out)
# Samples the perf-run authority process (command line contains state\test-work\perf-) twice a second.
# When the authority uses no CPU for two samples while the client is busy, records its thread wait reasons.
$seen = $false; $missing = 0; $end = (Get-Date).AddSeconds(400); $idle = 0; $last = -1.0; $lastGodot = 0.0; $dumps = 0
'time,pid,cpuSeconds,threads,workingSetMB,writeBytes,godotCpuSeconds,godotThreads' | Set-Content -Encoding utf8 $Out
while ((Get-Date) -lt $end) {
    $p = Get-CimInstance Win32_Process -Filter "Name='dotnet.exe'" | Where-Object { $_.CommandLine -match 'Reimagined\.Server\.dll' -and $_.CommandLine -match 'perf-' } | Select-Object -First 1
    if ($p) {
        $seen = $true; $missing = 0
        $g = Get-Process -Name 'Godot*' -ErrorAction SilentlyContinue | Sort-Object CPU -Descending | Select-Object -First 1
        $cpu = ($p.KernelModeTime + $p.UserModeTime) / 1e7
        $godot = $(if($g){$g.CPU}else{0})
        "{0:HH:mm:ss.fff},{1},{2:F2},{3},{4:F0},{5},{6:F2},{7}" -f (Get-Date),$p.ProcessId,$cpu,$p.ThreadCount,($p.WorkingSetSize/1MB),$p.WriteTransferCount,$godot,$(if($g){$g.Threads.Count}else{0}) | Add-Content -Encoding utf8 $Out
        if ($last -ge 0 -and ($cpu - $last) -lt 0.011 -and ($godot - $lastGodot) -gt 1.5) { $idle++ } else { $idle = 0 }
        if ($idle -ge 1 -and $dumps -lt 12) {
            $dumps++
            $threads = (Get-Process -Id $p.ProcessId).Threads | Group-Object ThreadState,WaitReason | ForEach-Object { "$($_.Name)=$($_.Count)" }
            $files = Get-ChildItem -Path (Join-Path $PSScriptRoot '..\..\state\test-work\perf-*\*') -File -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Name):$($_.Length)" }
            "# {0:HH:mm:ss.fff} STALL threads: {1} | files: {2}" -f (Get-Date),($threads -join '; '),($files -join ' ') | Add-Content -Encoding utf8 $Out
        }
        $last = $cpu; $lastGodot = $godot
    } elseif ($seen) { $missing++; if ($missing -gt 6) { break } }
    Start-Sleep -Milliseconds 450
}
