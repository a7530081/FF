#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidatePattern('\Av2-[a-z0-9_-]{6,32}\z')][string]$Stage='v2-d0sw5_99',
    [ValidatePattern('\A[a-f0-9]{32}\z')][string]$Baseline
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
function Get-CheckedPath([string]$Name) {
    $path=$root
    foreach ($part in $Name.Split('/')) {
        if ($part -eq '.' -or $part -eq '..' -or $part -notmatch '\A[a-zA-Z0-9_.-]+\z') {throw 'Invalid component'}
        $path=Join-Path $path $part
        if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Unexpected link'}
    }
    return $path
}
$base='work/codex/integration/host-tick'
if ((Get-CheckedPath $base) -ne $PSScriptRoot) {throw 'Unexpected source'}
$net=Get-CheckedPath 'work/engine_route/dotnet/dotnet.exe'
$feed=Get-CheckedPath 'work/engine_route/nuget'
$config=Get-CheckedPath "$base/NuGet.Config"
$project=Get-CheckedPath "$base/HostTick.csproj"
$prefix="work/e27/suite/$Stage/package"
$package=Get-CheckedPath $prefix
$manifest=Get-CheckedPath "$prefix/manifest.json"
$meta=Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json -AsHashtable
if ($meta.release -cnotmatch '\Av2-[a-f0-9]{16}\z' -or $meta.selftest -cnotmatch '^SELFTEST ([1-9][0-9]*)/\1$') {throw 'Invalid package'}
if ($Stage -ceq 'v2-d0sw5_99' -and $meta.release -cne 'v2-03f1496dca856630') {throw 'Unexpected baseline'}
function Confirm-Assemblies([string]$Bin) {
    foreach ($part in 'OriginalFront','Combat','Server','Runs','Geometry') {
        $file="Reimagined.$part.dll"
        $source=Get-CheckedPath "$prefix/$file"
        $sha=$meta.sha256[$file]
        if ($sha -cnotmatch '\A[a-f0-9]{64}\z' -or (Get-FileHash -LiteralPath $source).Hash -ne $sha -or
            ($Bin -and (Get-FileHash -LiteralPath (Join-Path $Bin $file)).Hash -ne $sha)) {throw "Different assembly $part"}
    }
}
Confirm-Assemblies
if ($Baseline) {
    $path=Get-CheckedPath "$base/bin/$Baseline/summary.json"
    $before=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -AsHashtable
    $prior=Get-Content -LiteralPath (Get-CheckedPath "$base/bin/$Baseline/manifest.json") -Raw | ConvertFrom-Json -AsHashtable
    foreach ($part in 'OriginalFront','Combat','Server','Runs','Geometry') {
        $dll="Reimagined.$part.dll"
        if($before.modules[$dll] -cnotmatch '\A[a-f0-9]{64}\z' -or $before.modules[$dll] -cne $prior.sha256[$dll]) {throw 'Invalid reference DLL'}
    }
    if ($before.release -cne 'v2-03f1496dca856630' -or $before.release -cne $prior.release -or
        $before.windows.Count -ne 12 -or $before.full.TickGaps -ne 0 -or $before.tps -ne 60 -or
        $before.full.TickCount -ne 5212 -or $before.full.Messages -ne 786 -or $before.full.Snapshots -ne 87) {
        throw 'Invalid reference'
    }
}
$binRoot=Join-Path $PSScriptRoot 'bin'
if (!(Test-Path -LiteralPath $binRoot)) { [void](New-Item -ItemType Directory -Path $binRoot) }
$dir=Join-Path (Get-CheckedPath "$base/bin") ([guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $dir)
Write-Output "Output $Stage $($meta.release) $(Split-Path $dir -Leaf)"
Copy-Item -LiteralPath $manifest -Destination (Join-Path $dir 'manifest.json')
# Adapt the two test call sites only. Neither original tests nor the product
# are edited. A changed hook must be reviewed before any measurements.
$testHashes=[ordered]@{}
foreach ($part in 'Check','Combat','Recovery','Toggle','Driver') {
    $source=if ($part -eq 'Driver') {Get-CheckedPath "$base/Driver.cs"} else {
        Get-CheckedPath "work/codex/integration/archon-live-host/$part.cs"
    }
    $testHashes[$part]=(Get-FileHash -LiteralPath $source).Hash
    if ($part -in 'Recovery','Toggle','Driver') {continue}
    $s=[IO.File]::ReadAllText($source)
    if ($part -eq 'Check') {
        if ($s.Split('h.Drain().Select(', [StringSplitOptions]::None).Count -ne 2) {throw 'Drain hook changed'}
        $s=$s.Replace('h.Drain().Select(','Capture(h.Drain()).Select(')
    } else {
        if ($s.Split('h.Tick();', [StringSplitOptions]::None).Count -ne 3) {throw 'Tick hooks changed'}
        $s=$s.Replace('h.Tick();','MeasuredTick(h);')
    }
    [IO.File]::WriteAllText((Join-Path $dir "$part.cs"),$s)
}
$hashFile=Join-Path $dir 'test-hashes.json'
[IO.File]::WriteAllText($hashFile,($testHashes | ConvertTo-Json))
if ($Baseline -and (Get-FileHash $hashFile).Hash -ne (Get-FileHash (Get-CheckedPath "$base/bin/$Baseline/test-hashes.json")).Hash) {
    throw 'Different fixture'
}
function Invoke-Probe([string[]]$Arguments) {
    $info=[Diagnostics.ProcessStartInfo]::new($net)
    $info.WorkingDirectory=$dir
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    foreach ($key in @($info.Environment.Keys)) {
        if ($key -match '^(OF|FFXIV|DOTNET|REIMAGINED|NUGET|COMPlus|MSBuild)_' -or $key -in 'HostPackage','Fixture','ServerV2') {
            [void]$info.Environment.Remove($key)
        }
    }
    $envMap=@{
        DOTNET_ROOT=(Split-Path -Parent $net); DOTNET_NOLOGO='1'; DOTNET_CLI_HOME=$dir
        DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false'; DOTNET_MULTILEVEL_LOOKUP='0'
        DOTNET_CLI_TELEMETRY_OPTOUT='1'; DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true'
        DOTNET_GENERATE_ASPNET_CERTIFICATE='false'; DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
        DOTNET_PROCESSOR_COUNT='2'; DOTNET_DbgEnableMiniDump='0'
        APPDATA=$dir; LOCALAPPDATA=$dir; TEMP=$dir; TMP=$dir
        NUGET_PACKAGES=(Join-Path $dir 'packages'); MSBuildEnableWorkloadResolver='false'
        REIMAGINED_SAVE_VERIFY='1'; NuGetAudit='false'
    }
    foreach ($key in $envMap.Keys) {$info.Environment[$key]=$envMap[$key]}
    foreach ($item in $Arguments) {$info.ArgumentList.Add($item)}
    $child=[Diagnostics.Process]::Start($info)
    try {
        $stdout=$child.StandardOutput.ReadToEndAsync()
        $stderr=$child.StandardError.ReadToEndAsync()
        if (!$child.WaitForExit(180000)) {$child.Kill($true); throw 'Benchmark timed out'}
        $stdout.GetAwaiter().GetResult().Trim()
        $stderr.GetAwaiter().GetResult().Trim()
        if ($child.ExitCode) {throw "Benchmark failed $($child.ExitCode)"}
    } finally { $child.Dispose() }
}
Invoke-Probe @('build',$project,'--configfile',$config,'--source',$feed,'--artifacts-path',$dir,
    '--disable-build-servers','-c','Release','-v:q','-m:1','-p:NuGetAudit=false','-p:UseSharedCompilation=false',
    "-p:HostPackage=$package","-p:Fixture=$dir")
$bin=Join-Path $dir 'bin/HostTick/release'
Confirm-Assemblies $bin
Invoke-Probe @((Join-Path $bin 'HostTick.dll'),$root,$meta.release)
Confirm-Assemblies $bin
$after=Get-Content -LiteralPath (Join-Path $dir 'summary.json') -Raw | ConvertFrom-Json -AsHashtable
if ($after.release -cne $meta.release -or $after.modules.Count -ne 5 -or $after.full.TickGaps -ne 0 -or $after.windows.Count -ne 12 -or $after.tps -ne 60) {
    throw 'Incomplete run'
}
Write-Output ("PASS {0} ticks {1} 12 windows median {2:N2} us/tick {3:N1} B/tick" -f $after.release,$after.full.TickCount,$after.median.us,$after.median.bytes)
if ($Baseline) {
    foreach($key in 'TickCount','Messages','Snapshots','Assertions','MessagesSha256','SnapshotsSha256','MilestonesSha256') {
        if ($after.full[$key] -cne $before.full[$key]) {throw "Different behavior $key"}
    }
    $paired=@(0..11 | ForEach-Object {
        $a=$before.windows[$_]
        $b=$after.windows[$_]
        if($a.First -ne $b.First -or $a.Last -ne $b.Last) {throw 'Window boundaries changed'}
        [ordered]@{first=$a.First;last=$a.Last;usRatio=$b.Us/$a.Us;bytesRatio=$b.Bytes/$a.Bytes}
    })
    $result=[ordered]@{
        baseline=$before.release;candidate=$after.release;before=$before.median;after=$after.median
        percentLessTime=100*(1-$after.median.us/$before.median.us)
        percentLessBytes=100*(1-$after.median.bytes/$before.median.bytes)
        windows=$paired;equalBehavior=$true
    }
    [IO.File]::WriteAllText((Join-Path $dir 'comparison.json'),($result | ConvertTo-Json -Depth 8))
    Write-Output "PASS identical events, samples, awards and re-open checks"
    Write-Output ("median time reduction {0:N1}% allocation reduction {1:N1}%" -f $result.percentLessTime,$result.percentLessBytes)
}
